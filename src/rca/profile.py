"""Day-1 profiling (PLAN §7.4): run sql/profile/*.sql and write reports/metrics/profile.json.

Also computes the D-02 condition checks:
- export spill-over: rows whose month received lies outside the months named in their
  ZIP's file name (would mean the archive is split by publication date);
- right-censoring: credit-card volume and narrative coverage in the last full months
  versus the months before (publication lag would show up as a drop).
The profiling notebook (notebooks/01_profiling.ipynb) only reads this JSON and plots.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date
from typing import Any

import pandas as pd

from rca.config import load_settings, project_path
from rca.ingest import connect
from rca.sql_runner import query_sql_file

log = logging.getLogger(__name__)

MONTHS = {
    m: i
    for i, m in enumerate(
        [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ],
        start=1,
    )
}


def nominal_months(file_name: str) -> list[date]:
    """Months named in an export file name, e.g. '..._August_2024_through_October_2024.zip'."""
    found = re.findall(r"(" + "|".join(MONTHS) + r")_(\d{4})", file_name)
    if not found:
        raise ValueError(f"no month in file name: {file_name}")
    start = date(int(found[0][1]), MONTHS[found[0][0]], 1)
    end = date(int(found[-1][1]), MONTHS[found[-1][0]], 1)
    out, cur = [], start
    while cur <= end:
        out.append(cur)
        cur = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
    return out


def _records(df: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(df.to_json(orient="records", date_format="iso"))


def spill_check(rows_per_zip: pd.DataFrame, spread: pd.DataFrame) -> list[dict[str, Any]]:
    """Per export: rows inside vs outside the months named in its file name."""
    names = dict(zip(rows_per_zip.export_no, rows_per_zip.source_file, strict=True))
    out = []
    for no, g in spread.groupby("export_no"):
        nominal = set(nominal_months(names[no]))
        inside = g[g.month.dt.date.isin(nominal)]
        outside = g[~g.month.dt.date.isin(nominal)]
        out.append(
            {
                "export_no": int(no),
                "nominal_months": [m.isoformat()[:7] for m in sorted(nominal)],
                "rows_inside": int(inside.rows_all.sum()),
                "rows_outside": int(outside.rows_all.sum()),
                "cc_rows_outside": int(outside.rows_cc.sum()),
                "outside_months": [m.strftime("%Y-%m") for m in outside.month],
            }
        )
    return out


def censoring_check(monthly: pd.DataFrame, last_n: int = 3, base_n: int = 12) -> dict[str, Any]:
    """Compare the last `last_n` full months with the median of the `base_n` before them."""
    full = monthly[monthly.is_full_month].sort_values("month")
    last, base = full.tail(last_n), full.iloc[-(last_n + base_n) : -last_n]
    cols = ["cc_rows", "cc_narrative_rows", "cc_narrative_coverage", "all_narrative_coverage"]
    return {
        "last_months": [m.strftime("%Y-%m") for m in last.month],
        "baseline_months": f"{base.month.min():%Y-%m} to {base.month.max():%Y-%m}",
        "baseline_median": {c: float(base[c].median()) for c in cols},
        "last_values": {c: [float(v) for v in last[c]] for c in cols},
        "ratio_to_baseline_median": {
            c: [round(float(v) / float(base[c].median()), 4) for v in last[c]] for c in cols
        },
    }


def run() -> dict[str, Any]:
    sql = project_path("sql_dir") / "profile"
    with connect() as con:
        q = {p.stem: p for p in sorted(sql.glob("*.sql"))}
        rows_per_zip = query_sql_file(con, q["01_rows_per_zip"])
        spread = query_sql_file(con, q["02_zip_month_spread"])
        monthly = query_sql_file(con, q["03_monthly"])
        dups = query_sql_file(con, q["04_duplicates"])
        nulls_all = query_sql_file(con, q["05_null_rates"], {"narrative_only": False})
        nulls_nar = query_sql_file(con, q["05_null_rates"], {"narrative_only": True})
        length = query_sql_file(con, q["06_narrative_length"])
        labels = query_sql_file(con, q["07_product_labels"])
        companies = query_sql_file(con, q["08_companies"])
        variants = query_sql_file(con, q["09_company_variants"])
        issues = query_sql_file(con, q["10_issues_by_month"])
        edges = query_sql_file(con, q["11_daily_edges"])
        settings = load_settings()
        raw_cc_monthly = query_sql_file(
            con,
            q["12_raw_cc_monthly"],
            {
                "products": settings["product_filter"]["products"],
                "window_start": str(settings["window"]["start"]),
                "window_end": str(settings["window"]["end"]),
            },
        )

    for df in (spread, monthly, labels, issues, edges):
        for c in ("month", "date_received"):
            if c in df:
                df[c] = pd.to_datetime(df[c])

    full = monthly[monthly.is_full_month]
    nar_total = int(companies.rows_narrative.sum())
    top10 = companies.head(10)
    label_summary = (
        labels.groupby(["product", "sub_product"], dropna=False)
        .agg(
            rows_all=("rows_all", "sum"),
            rows_narrative=("rows_narrative", "sum"),
            first_month=("month", "min"),
            last_month=("month", "max"),
            n_months=("month", "nunique"),
        )
        .reset_index()
        .sort_values("rows_all", ascending=False)
    )
    issue_totals = (
        issues[issues.month.isin(full.month)]
        .groupby("issue")
        .rows_narrative.agg(["sum", "count"])
        .rename(columns={"sum": "rows_narrative", "count": "months_present"})
        .sort_values("rows_narrative", ascending=False)
        .reset_index()
    )

    profile: dict[str, Any] = {
        "generated_on": date.today().isoformat(),
        "overall": {
            "raw_rows": int(rows_per_zip.rows_all.sum()),
            "raw_cc_rows": int(rows_per_zip.rows_cc.sum()),
            "stg_rows": int(monthly.cc_rows.sum()),
            "stg_narrative_rows": int(monthly.cc_narrative_rows.sum()),
            "stg_rows_full_months": int(full.cc_rows.sum()),
            "stg_narrative_rows_full_months": int(full.cc_narrative_rows.sum()),
            "full_months": len(full),
        },
        "rows_per_zip": _records(rows_per_zip),
        "d02_spill_check": spill_check(rows_per_zip, spread),
        "d02_censoring_check": censoring_check(monthly),
        "monthly": _records(monthly),
        "duplicates": _records(dups)[0],
        "null_rates_all_rows": _records(nulls_all),
        "null_rates_narrative_rows": _records(nulls_nar),
        "narrative_length": _records(length)[0],
        "product_labels": _records(label_summary),
        "companies": {
            "n_companies_all": len(companies),
            "n_companies_with_narrative": int((companies.rows_narrative > 0).sum()),
            "narrative_rows_full_months": nar_total,
            "top10_narrative_share": round(float(top10.rows_narrative.sum()) / nar_total, 4),
            "top20": _records(companies.head(20)),
            "n_with_100plus_narratives": int((companies.rows_narrative >= 100).sum()),
            "n_with_1000plus_narratives": int((companies.rows_narrative >= 1000).sum()),
        },
        "company_name_variants": _records(variants.head(30)),
        "issues_full_months": _records(issue_totals),
        "issues_by_month": _records(issues),
        "daily_edges": _records(edges),
        "raw_cc_monthly_all_exports": _records(raw_cc_monthly),
    }
    out = project_path("metrics_dir") / "profile.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(profile, indent=2, default=str), encoding="utf-8")
    log.info("wrote %s", out)
    return profile


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()


if __name__ == "__main__":
    main()
