"""Export the Power BI star schema as Parquet (PLAN §8.3, §13; D-12, D-14, D-33).

Runs sql/star/*.sql on top of the marts, writes one Parquet file per table to
powerbi/exports/, then reads those files back on their own and recomputes the
reconciliation numbers from them. If any differs from the marts, the export fails.
Writes reports/metrics/powerbi_export.json and powerbi/RECONCILE.md. No LLM calls.
"""

from __future__ import annotations

import json
import logging
import math
import sys
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import yaml

from rca.config import ROOT, load_settings, project_path
from rca.sql_runner import run_sql_file

log = logging.getLogger(__name__)

STAR_DIR = ROOT / "sql" / "star"
EXPORT_DIR = ROOT / "powerbi" / "exports"
RECONCILE_MD = ROOT / "powerbi" / "RECONCILE.md"
METRICS = ROOT / "reports" / "metrics" / "powerbi_export.json"
TAXONOMY = ROOT / "taxonomy" / "categories.yaml"
# table -> sort key (a stable row order keeps re-exports identical in git)
TABLES = {
    "dim_date": "date_key",
    "dim_stream": "stream_key",
    "dim_company": "company_key",
    "dim_root_cause": "sort_order",
    "fact_complaint": "complaint_id",
}


def root_cause_frame(categories: list[dict[str, Any]], display: dict[str, Any]) -> pd.DataFrame:
    """Taxonomy text + display settings, in the order of the settings file."""
    by_key = {c["key"]: c for c in categories}
    if set(by_key) != set(display):
        raise ValueError(f"star.root_causes != taxonomy keys: {set(by_key) ^ set(display)}")
    return pd.DataFrame(
        [
            {
                "root_cause_key": key,
                "root_cause": by_key[key]["label"],
                "short_label": d["short_label"],
                "definition": by_key[key]["definition"],
                "sort_order": i,
                "colour": d["colour"],
            }
            for i, (key, d) in enumerate(display.items(), start=1)
        ]
    )


def build_star(
    con: duckdb.DuckDBPyConnection, root_causes: pd.DataFrame, company_names: dict[str, str]
) -> None:
    names = pd.DataFrame(
        {"company_group": list(company_names), "company_short": list(company_names.values())},
        dtype="object",
    )
    con.register("star_root_causes", root_causes)
    con.register("star_company_names", names)
    for path in sorted(STAR_DIR.glob("*.sql")):
        run_sql_file(con, path)
    con.unregister("star_root_causes")
    con.unregister("star_company_names")


def write_parquet(
    con: duckdb.DuckDBPyConnection, out_dir: Path, max_mb: float
) -> dict[str, dict[str, int]]:
    """One Parquet file per star table (Snappy, format v1: what Power Query reads)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {}
    for table, key in TABLES.items():
        path = out_dir / f"{table}.parquet"
        target = str(path).replace("'", "''")
        con.execute(
            f"COPY (SELECT * FROM star.{table} ORDER BY {key}) TO '{target}' "
            "(FORMAT parquet, COMPRESSION snappy, PARQUET_VERSION v1)"
        )
        size = path.stat().st_size
        if size >= max_mb * 1024 * 1024:
            raise RuntimeError(f"{path.name} is {size} bytes, over the D-14 limit of {max_mb} MB")
        rows = con.execute(f"SELECT count(*) FROM star.{table}").fetchone()[0]
        files[path.name] = {"rows": rows, "bytes": size}
    return files


def mart_numbers(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """The expected values, read from the marts only."""
    q = lambda sql, p=None: con.execute(sql, p or []).fetchone()  # noqa: E731
    out: dict[str, Any] = dict(
        con.execute(
            "SELECT 'complaints_' || stream, CAST(sum(complaints) AS DOUBLE) "
            "FROM mart.weight_cells GROUP BY stream ORDER BY stream DESC"
        ).fetchall()
    )
    month, out["spike_mom_delta"], out["spike_mom_pct"] = q(
        "SELECT month, CAST(mom_delta AS DOUBLE), mom_pct FROM mart.spike_months WHERE is_spike"
    )
    out["spike_month"] = str(month)
    rows = con.execute(
        "SELECT root_cause, est_complaints / sum(est_complaints) OVER (), timely_pct, untimely_est "
        "FROM mart.outcomes_root_cause WHERE stream = 'issuer' ORDER BY est_complaints DESC LIMIT 2"
    ).fetchall()
    out["top_root_cause"], out["top_share"], out["top_timely_pct"], out["top_untimely"] = rows[0]
    out["second_root_cause"], out["second_share"] = rows[1][:2]
    # Index check: the largest spike-driver cell of a named issuer, in the spike month.
    rc, group = q(
        "SELECT root_cause, company_group FROM mart.spike_decomposition "
        "WHERE level = 'root_cause_company' AND company_group <> 'All other' "
        "ORDER BY rank_in_level LIMIT 1"
    )
    out["index_root_cause"], out["index_company_group"] = rc, group
    out["index_share"], out["index_peer_share"], out["index_vs_peer"] = q(
        "SELECT share_in_company, peer_share, index_vs_peer FROM mart.company_root_cause "
        "WHERE month = ? AND root_cause = ? AND company_group = ?",
        [month, rc, group],
    )
    # KPI cards: latest month MoM, latest 12 months vs the 12 before.
    out["latest_month"], out["latest_mom_pct"] = q(
        "SELECT CAST(month AS TEXT), mom_pct FROM mart.spike_months ORDER BY month DESC LIMIT 1"
    )
    cur, prev, n = q(
        "WITH r AS (SELECT complaints, row_number() OVER (ORDER BY month DESC) AS k "
        "FROM mart.spike_months) SELECT sum(complaints) FILTER (WHERE k <= 12), "
        "sum(complaints) FILTER (WHERE k BETWEEN 13 AND 24), count(*) FROM r"
    )
    out["yoy_l12m_pct"] = float(cur / prev - 1) if n >= 24 else None
    return out


def export_numbers(export_dir: Path, marts: dict[str, Any]) -> dict[str, Any]:
    """The same numbers from the Parquet files alone, the way the DAX measures compute them.

    `marts` only supplies the cell to look at for the index check.
    """
    con = duckdb.connect(":memory:")
    for table in TABLES:
        path = str(export_dir / f"{table}.parquet").replace("'", "''")
        con.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{path}')")
    con.execute(
        "CREATE VIEW f AS SELECT * FROM fact_complaint JOIN dim_date USING (date_key) "
        "JOIN dim_stream USING (stream_key) JOIN dim_company USING (company_key) "
        "JOIN dim_root_cause USING (root_cause_key)"
    )
    out: dict[str, Any] = dict(
        con.execute(
            "SELECT 'complaints_' || stream, sum(sample_weight) FROM f GROUP BY stream"
        ).fetchall()
    )
    con.execute(
        "CREATE VIEW m AS SELECT month_start, any_value(is_spike_month) AS spike, "
        "sum(sample_weight) AS c, lag(sum(sample_weight)) OVER (ORDER BY month_start) AS pm, "
        "row_number() OVER (ORDER BY month_start DESC) AS k "
        "FROM f WHERE stream = 'issuer' GROUP BY month_start"
    )
    q = lambda sql, p=None: con.execute(sql, p or []).fetchone()  # noqa: E731
    out["spike_month"], out["spike_mom_delta"], out["spike_mom_pct"] = q(
        "SELECT CAST(month_start AS TEXT), c - pm, (c - pm) / pm FROM m WHERE spike"
    )
    out["latest_month"], out["latest_mom_pct"] = q(
        "SELECT CAST(month_start AS TEXT), (c - pm) / pm FROM m WHERE k = 1"
    )
    cur, prev, n = q(
        "SELECT sum(c) FILTER (WHERE k <= 12), sum(c) FILTER (WHERE k BETWEEN 13 AND 24), "
        "count(*) FROM m"
    )
    out["yoy_l12m_pct"] = cur / prev - 1 if n >= 24 else None
    rows = con.execute(
        "SELECT root_cause_key, sum(sample_weight) / sum(sum(sample_weight)) OVER (), "
        "sum(sample_weight) FILTER (WHERE timely_response) / sum(sample_weight), "
        "coalesce(sum(sample_weight) FILTER (WHERE NOT timely_response), 0) "
        "FROM f WHERE stream = 'issuer' GROUP BY root_cause_key ORDER BY 2 DESC LIMIT 2"
    ).fetchall()
    out["top_root_cause"], out["top_share"], out["top_timely_pct"], out["top_untimely"] = rows[0]
    out["second_root_cause"], out["second_share"] = rows[1][:2]
    rc, group = marts["index_root_cause"], marts["index_company_group"]
    out["index_root_cause"], out["index_company_group"] = rc, group
    out["index_share"], out["index_peer_share"] = q(
        "SELECT sum(sample_weight) FILTER (WHERE company_group = $g AND root_cause_key = $rc) "
        "/ sum(sample_weight) FILTER (WHERE company_group = $g), "
        "sum(sample_weight) FILTER (WHERE root_cause_key = $rc) / sum(sample_weight) "
        "FROM f WHERE stream = 'issuer' AND is_spike_month",
        {"g": group, "rc": rc},
    )
    out["index_vs_peer"] = out["index_share"] / out["index_peer_share"]
    con.close()
    return out


def mismatches(expected: dict[str, Any], got: dict[str, Any]) -> list[str]:
    bad = []
    for key, want in expected.items():
        have = got.get(key)
        same = (
            math.isclose(want, have, rel_tol=1e-9, abs_tol=1e-9)
            if isinstance(want, float) and isinstance(have, (int, float))
            else want == have
        )
        if not same:
            bad.append(f"{key}: marts {want!r}, export {have!r}")
    return bad


def reconcile_md(n: dict[str, Any], labels: dict[str, str], companies: dict[str, str]) -> str:
    """powerbi/RECONCILE.md, generated so its numbers can't drift from the marts."""
    month = pd.Timestamp(n["spike_month"])
    latest = pd.Timestamp(n["latest_month"])
    top, idx_rc = labels[n["top_root_cause"]], labels[n["index_root_cause"]]
    idx_co = companies[n["index_company_group"]]
    second = labels[n["second_root_cause"]]
    headline = f"names **{top}** at {n['top_share']:.1%}, then **{second}** at "
    headline += f"{n['second_share']:.1%}"
    mom = f"{n['latest_mom_pct']:.1%} ({latest:%b %Y})"
    yoy = "n/a" if n["yoy_l12m_pct"] is None else f"{n['yoy_l12m_pct']:.1%}"
    rows = [
        (
            "Complaints per stream, all months",
            f"issuer **{n['complaints_issuer']:,.0f}** · bureau **{n['complaints_bureau']:,.0f}**",
            "`Issuer Complaints`, `Bureau Complaints`",
            "marts_summary.json → `complaints_by_stream`",
        ),
        (
            f"Spike month ({month:%b %Y}), issuers",
            f"MoM **{n['spike_mom_pct']:.1%}** · change **{n['spike_mom_delta']:+,.0f}**",
            "`MoM %`, `MoM Change`",
            "marts_summary.json → `spike.mom_pct`, `spike.mom_delta`",
        ),
        (
            "Top root cause, issuers, all months",
            f"**{top}** at **{n['top_share']:.2%}**",
            "`Top Root Cause`, `Root Cause Share %`",
            f"mart.outcomes_root_cause → issuer, {n['top_root_cause']}: "
            "`est_complaints` ÷ stream sum",
        ),
        (
            f"Outcomes of {top}, issuers",
            f"timely **{n['top_timely_pct']:.2%}** · untimely **{n['top_untimely']:,.0f}**",
            "`Timely Response %`, `Untimely Complaints`",
            f"mart.outcomes_root_cause → issuer, {n['top_root_cause']}: "
            "`timely_pct`, `untimely_est`",
        ),
        (
            f"{idx_co} × {idx_rc}, {month:%b %Y}",
            f"index **{n['index_vs_peer']:.2f}** (share {n['index_share']:.2%}, "
            f"peers {n['index_peer_share']:.2%})",
            "`Share Index vs Peers`",
            f"mart.company_root_cause → {month:%Y-%m}, {n['index_company_group']}, "
            f"{n['index_root_cause']}: `index_vs_peer`",
        ),
    ]
    table = "\n".join(
        f"| {i} | {a} | {b} | {c} | {d} |" for i, (a, b, c, d) in enumerate(rows, start=1)
    )
    return f"""# RECONCILE.md — five numbers that must match

Generated by `make export-powerbi`. Don't edit it or tick boxes here: the next export
overwrites it. Write your results in `powerbi/WINDOWS_NOTES.md`.

| # | What | Must show | Measure | Source |
|---|---|---|---|---|
{table}

The export step already recomputed all of these from the Parquet files and they equal the
marts (`reports/metrics/powerbi_export.json`). A mismatch in Power BI therefore points to a
relationship, a measure or a filter, not to the data.

## How to check

In Power BI Desktop open **DAX query view**, paste this into a new query tab and press **Run**.
It returns one row per value. Compare each with the table above.

```dax
EVALUATE
VAR spike =
    CALCULATETABLE ( VALUES ( dim_date[month_start] ), dim_date[is_spike_month] = TRUE () )
RETURN
    UNION (
        ROW ( "check", "1 issuer complaints", "value", FORMAT ( [Issuer Complaints], "#,0" ) ),
        ROW ( "check", "1 bureau complaints", "value", FORMAT ( [Bureau Complaints], "#,0" ) ),
        ROW ( "check", "2 spike MoM %", "value",
            FORMAT ( CALCULATE ( [MoM %], spike, dim_stream[stream] = "issuer" ), "0.0%" ) ),
        ROW ( "check", "2 spike change", "value",
            FORMAT ( CALCULATE ( [MoM Change], spike, dim_stream[stream] = "issuer" ),
                "+#,0;-#,0" ) ),
        ROW ( "check", "3 top root cause", "value",
            CALCULATE ( [Top Root Cause], dim_stream[stream] = "issuer" ) ),
        ROW ( "check", "3 top share", "value",
            FORMAT ( CALCULATE ( [Root Cause Share %], dim_stream[stream] = "issuer",
                dim_root_cause[root_cause_key] = "{n["top_root_cause"]}" ), "0.00%" ) ),
        ROW ( "check", "4 timely %", "value",
            FORMAT ( CALCULATE ( [Timely Response %], dim_stream[stream] = "issuer",
                dim_root_cause[root_cause_key] = "{n["top_root_cause"]}" ), "0.00%" ) ),
        ROW ( "check", "4 untimely", "value",
            FORMAT ( CALCULATE ( [Untimely Complaints], dim_stream[stream] = "issuer",
                dim_root_cause[root_cause_key] = "{n["top_root_cause"]}" ), "#,0" ) ),
        ROW ( "check", "5 index vs peers", "value",
            FORMAT ( CALCULATE ( [Share Index vs Peers], spike, dim_stream[stream] = "issuer",
                dim_company[company_group] = "{n["index_company_group"]}",
                dim_root_cause[root_cause_key] = "{n["index_root_cause"]}" ), "0.00" ) )
    )
```

## Then check the cards on page 1

Stream slicer on **Card issuers**, every other slicer cleared:

| Card | Must show | Source |
|---|---|---|
| Complaints | {n["complaints_issuer"]:,.0f} | marts_summary.json → `complaints_by_stream.issuer` |
| MoM % (Latest Month) | {mom} | mart.spike_months → `mom_pct` |
| YoY % (Last 12 Months) | {yoy} | mart.spike_months → `complaints`, last 12 ÷ previous 12 − 1 |
| Headline | {headline} | mart.outcomes_root_cause |

Switch the stream slicer to **Credit bureaus**: the headline must change. That proves it is
driven by a measure (GATE 5). Switch it back to **Card issuers** before saving.
"""


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    star = load_settings()["star"]
    categories = yaml.safe_load(TAXONOMY.read_text(encoding="utf-8"))["categories"]
    root_causes = root_cause_frame(categories, star["root_causes"])
    with duckdb.connect(str(project_path("db"))) as con:
        build_star(con, root_causes, star["company_short_names"])
        files = write_parquet(con, EXPORT_DIR, star["max_file_mb"])
        expected = mart_numbers(con)
        companies = dict(
            con.execute("SELECT company_group, company_short FROM star.dim_company").fetchall()
        )
    got = export_numbers(EXPORT_DIR, expected)
    if bad := mismatches(expected, got):
        raise RuntimeError("export does not reconcile to the marts: " + "; ".join(bad))
    labels = dict(zip(root_causes["root_cause_key"], root_causes["root_cause"], strict=True))
    RECONCILE_MD.write_text(reconcile_md(expected, labels, companies), encoding="utf-8")
    METRICS.write_text(
        json.dumps({"files": files, "marts": expected, "export": got}, indent=2) + "\n",
        encoding="utf-8",
    )
    log.info("exported and reconciled: %s", json.dumps(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
