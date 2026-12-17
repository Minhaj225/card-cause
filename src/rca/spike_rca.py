"""Spike root-cause analysis (PLAN §12; D-13) from the Day 4 marts. Reads tables only.

Issuer stream only (D-33): the three nationwide credit bureaus are a separate stream and
are reported next to the issuer decomposition, not inside it.

Outputs:
- reports/metrics/spike_rca.json: the spike month, the decomposition, the driver cell(s) by
  the §12.2 rule, and the §12.3 artifact checks (all numbers the finding may quote).
- reports/figures/07_monthly_complaints_spike.png: monthly complaints, spike highlighted.
- reports/figures/08_spike_waterfall.png: m-1 total -> top 5 cells + all other -> m total.
- reports/rca/driver_narratives.md: 15 random narratives (seed) from the driver cell, for
  the qualitative read. Marked provisional while labels are partial (D-07 option B).
"""

from __future__ import annotations

import json
import logging
import re
import sys
from typing import Any

import duckdb
import pandas as pd

from rca.config import ROOT, load_settings, project_path

log = logging.getLogger(__name__)

OUT_JSON = ROOT / "reports" / "metrics" / "spike_rca.json"
FIG_SERIES = ROOT / "reports" / "figures" / "07_monthly_complaints_spike.png"
FIG_WATERFALL = ROOT / "reports" / "figures" / "08_spike_waterfall.png"
NARRATIVES_MD = ROOT / "reports" / "rca" / "driver_narratives.md"
N_NARRATIVES = 15


def driver_cells(cells: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """§12.2: one (root cause, company) cell with >= 50% of the total change is the driver;
    otherwise the top cells (by change) that together reach >= 70%."""
    cells = cells.sort_values("delta", ascending=False).reset_index(drop=True)
    if not cells.empty and cells.share_of_total_delta.iloc[0] >= 0.5:
        return cells.iloc[:1], "single cell >= 50% of the change"
    reach = cells.share_of_total_delta.cumsum()
    n = int((reach < 0.7).sum()) + 1
    return cells.iloc[: min(n, len(cells))], "top cells reaching >= 70% of the change"


def near_duplicate_share(texts: list[str], prefix: int = 200) -> float:
    """Share of narratives whose normalised first `prefix` characters repeat another's."""
    if not texts:
        return 0.0
    keys = [re.sub(r"[^a-z]+", " ", t.lower()).strip()[:prefix] for t in texts]
    counts = pd.Series(keys).value_counts()
    return float(counts[counts > 1].sum() / len(keys))


TEMPLATE_MARKERS = re.compile(r"1681|fcra|fair credit reporting act|u\.?\s?s\.?\s?c", re.I)


def shingles(text: str, k: int = 5) -> set[str]:
    """Set of k-word shingles of the lower-cased letters-only text (redaction XXXX dropped)."""
    words = [w for w in re.sub(r"[^a-z]+", " ", text.lower()).split() if w != "xxxx"]
    return {" ".join(words[i : i + k]) for i in range(max(len(words) - k + 1, 1))}


def jaccard_near_duplicate_share(texts: list[str], threshold: float = 0.6) -> float:
    """Share of narratives with at least one other narrative at shingle Jaccard >= threshold.

    Catches templates whose first lines differ (names, dates), which the prefix check misses.
    O(n^2) pairs: callers cap n (a few hundred texts)."""
    sets = [shingles(t) for t in texts]
    hit = [False] * len(sets)
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            a, b = sets[i], sets[j]
            if a and b and len(a & b) / len(a | b) >= threshold:
                hit[i] = hit[j] = True
    return sum(hit) / len(sets) if sets else 0.0


def template_marker_share(texts: list[str]) -> float:
    """Share of narratives citing the FCRA / 15 U.S.C. 1681 (common in credit-repair letters)."""
    return sum(bool(TEMPLATE_MARKERS.search(t)) for t in texts) / len(texts) if texts else 0.0


def text_checks(texts: list[str], seed: int, cap: int = 400) -> dict:
    """Near-duplicate and template measures on at most `cap` texts (seeded sample)."""
    if len(texts) > cap:
        texts = pd.Series(texts).sample(cap, random_state=seed).tolist()
    return {
        "n": len(texts),
        "prefix_near_duplicate_share": near_duplicate_share(texts),
        "jaccard_near_duplicate_share": jaccard_near_duplicate_share(texts),
        "template_marker_share": template_marker_share(texts),
    }


def company_checks(con: duckdb.DuckDBPyConnection, m1: Any, drivers: pd.DataFrame,
                   seed: int) -> dict:  # fmt: skip
    """Extra §12.3 checks on all complaints (exact counts, no weights) and on the driver cells."""
    month = pd.Timestamp(m1).date()
    q = lambda sql, p=None: con.execute(sql, p or []).df()  # noqa: E731
    by_company = q(
        "WITH m AS (SELECT DISTINCT month FROM stg.complaints WHERE is_full_month), "
        "k AS (SELECT month, lag(month) OVER (ORDER BY month) AS prev, "
        "lead(month) OVER (ORDER BY month) AS nxt FROM m), "
        "c AS (SELECT g.company_group, s.month, count(*) AS n FROM stg.complaints s "
        "JOIN mart.company_group g USING (company) WHERE s.is_full_month GROUP BY ALL), "
        "gs AS (SELECT DISTINCT company_group, stream FROM mart.company_group) "
        "SELECT g.company_group, g.stream, "
        "coalesce(max(n) FILTER (WHERE c.month = k.prev), 0) AS before, "
        "coalesce(max(n) FILTER (WHERE c.month = k.month), 0) AS after, "
        "coalesce(max(n) FILTER (WHERE c.month = k.nxt), 0) AS next_month "
        "FROM gs g "
        "CROSS JOIN (SELECT * FROM k WHERE month = ?) k "
        "LEFT JOIN c ON c.company_group = g.company_group "
        "AND c.month IN (k.prev, k.month, k.nxt) GROUP BY g.company_group, g.stream",
        [month],
    )
    by_company["delta"] = by_company.after - by_company.before
    bureau = by_company[by_company.stream == "bureau"]
    by_company = by_company[by_company.stream == "issuer"].copy()
    total = by_company.delta.sum()  # issuer stream (D-33)
    by_company["share_of_total_delta"] = by_company.delta / total
    by_company = by_company.sort_values("delta", ascending=False)

    cells = []
    for r in drivers.itertuples():
        args = [month, r.root_cause, r.company_group]
        cell_sql = ("FROM core.labels_weighted w JOIN stg.complaints s USING (complaint_id) "
                    "WHERE w.month = ? AND w.root_cause = ? AND w.company_group = ?")  # fmt: skip
        texts = [t for (t,) in con.execute(f"SELECT s.narrative {cell_sql}", args).fetchall()]

        def top(col: str, cell_sql: str = cell_sql, args: list = args) -> list[dict]:
            return q(f"SELECT {col} AS value, count(*) AS n {cell_sql} GROUP BY 1 "
                     "ORDER BY 2 DESC, 1 LIMIT 3", args).to_dict("records")  # fmt: skip

        days = q(f"SELECT s.date_received AS d, count(*) AS n {cell_sql} GROUP BY 1", args)
        comp = q(
            "SELECT count(*) AS n, count(DISTINCT date_received) AS days, "
            "max(cnt) AS max_day FROM (SELECT date_received, count(*) OVER "
            "(PARTITION BY date_received) AS cnt FROM stg.complaints s JOIN mart.company_group g "
            "USING (company) WHERE s.month = ? AND g.company_group = ?)",
            [month, r.company_group],
        ).iloc[0]
        cells.append({
            "root_cause": r.root_cause,
            "company_group": r.company_group,
            "labelled_narratives": len(texts),
            **text_checks(texts, seed),
            "max_day_share_labelled": float(days.n.max() / days.n.sum()) if len(days) else None,
            "company_all_complaints_max_day_share": (
                float(comp.max_day / comp.n) if comp.n else None
            ),
            "top_issue": top("s.issue"),
            "top_sub_issue": top("s.sub_issue"),
            "top_submitted_via": top("s.submitted_via"),
        })  # fmt: skip
    driver_groups = sorted(set(drivers.company_group))
    base = [t for (t,) in con.execute(
        "SELECT s.narrative FROM core.labels_weighted w JOIN stg.complaints s "
        "USING (complaint_id) WHERE w.month = ? AND w.stream = 'issuer' "
        "AND w.company_group NOT IN "
        f"({','.join('?' * len(driver_groups))})", [month, *driver_groups],
    ).fetchall()]  # fmt: skip
    return {
        "company_all_complaints": by_company[
            ["company_group", "before", "after", "next_month", "delta", "share_of_total_delta"]
        ].to_dict("records"),
        "bureau_stream_all_complaints": bureau[
            ["company_group", "before", "after", "next_month", "delta"]
        ].to_dict("records"),
        "driver_cells": cells,
        "baseline_other_companies_same_month": text_checks(base, seed),
    }


def artifact_checks(con: duckdb.DuckDBPyConnection, m1: Any, drivers: pd.DataFrame) -> dict:
    """§12.3 checks that can be computed from the data."""
    q = lambda sql, p=None: con.execute(sql, p or []).df()  # noqa: E731
    issuer = (
        "FROM stg.complaints s JOIN mart.company_group g USING (company) "
        "WHERE g.stream = 'issuer' AND "
    )  # D-33: the spike is analysed on issuers
    monthly = q(
        "SELECT month, count(*) AS all_complaints, count(*) FILTER (WHERE has_narrative) "
        f"AS narratives {issuer} s.is_full_month GROUP BY month ORDER BY month"
    )
    monthly["month"] = pd.to_datetime(monthly.month)
    i = monthly.index[monthly.month == pd.Timestamp(m1)][0]
    prev, cur = monthly.iloc[i - 1], monthly.iloc[i]
    nxt = monthly.iloc[i + 1] if i + 1 < len(monthly) else None
    issues = q(
        f"SELECT month, list(DISTINCT issue ORDER BY issue) AS issues {issuer} "
        "s.month IN (?, ?) GROUP BY month ORDER BY month",
        [prev.month.date(), cur.month.date()],
    )
    before, after = (set(x) for x in issues.issues)
    texts: list[str] = []
    for r in drivers.itertuples():
        texts += [t for (t,) in con.execute(
            "SELECT s.narrative FROM core.labels_weighted w JOIN stg.complaints s "
            "USING (complaint_id) WHERE w.month = ? AND w.root_cause = ? "
            "AND w.company_group = ?", [cur.month.date(), r.root_cause, r.company_group],
        ).fetchall()]  # fmt: skip
    return {
        "all_complaints_mom_pct": float(cur.all_complaints / prev.all_complaints - 1),
        "narratives_mom_pct": float(cur.narratives / prev.narratives - 1),
        "issue_labels_added": sorted(after - before),
        "issue_labels_dropped": sorted(before - after),
        "driver_labelled_narratives": len(texts),
        "driver_near_duplicate_share": near_duplicate_share(texts),
        "next_month_all_complaints": None if nxt is None else int(nxt.all_complaints),
        "next_month_vs_spike_pct": None
        if nxt is None
        else float(nxt.all_complaints / cur.all_complaints - 1),
        "next_month_vs_before_pct": None
        if nxt is None
        else float(nxt.all_complaints / prev.all_complaints - 1),
    }


def plot(series: pd.DataFrame, decomp: pd.DataFrame, m1: Any) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    FIG_SERIES.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 4))
    x = pd.to_datetime(series.month)
    ax.plot(x, series.complaints, marker="o", color="#4a6fa5")
    hit = x == pd.Timestamp(m1)
    ax.scatter(x[hit], series.complaints[hit], s=120, color="#d1495b", zorder=3,
               label="spike month (D-13)")  # fmt: skip
    ax.set_title("Credit-card complaints per month against card issuers "
                 "(credit bureaus excluded, D-33; full months)")  # fmt: skip
    ax.set_ylabel("complaints")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG_SERIES, dpi=150)
    plt.close(fig)

    tot = decomp[decomp.level == "total"].iloc[0]
    cells = decomp[decomp.level == "root_cause_company"].sort_values("delta", ascending=False)
    top = cells.head(5)
    other = cells.delta.sum() - top.delta.sum()
    names = [f"{r.root_cause}\n{r.company_group[:18]}" for r in top.itertuples()]
    steps = list(top.delta) + [other]
    labels = ["before (m-1)"] + names + ["all other", "spike month"]
    fig, ax = plt.subplots(figsize=(11, 4.5))
    run = tot.before
    ax.bar(0, tot.before, color="#9aa5b1")
    for k, d in enumerate(steps, start=1):
        ax.bar(k, d, bottom=run if d >= 0 else run + d,
               color="#d1495b" if d >= 0 else "#2e8b57")  # fmt: skip
        run += d
    ax.bar(len(steps) + 1, tot.after, color="#9aa5b1")
    ax.set_xticks(range(len(labels)), labels, fontsize=8)
    ax.set_ylim(min(tot.before, tot.after) * 0.8, max(tot.before, tot.after, run) * 1.05)
    ax.set_title("Spike decomposition, card issuers: change by root cause x company "
                 "(estimated, D-31; bureaus excluded, D-33)")  # fmt: skip
    fig.tight_layout()
    fig.savefig(FIG_WATERFALL, dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    seed = int(load_settings()["project"]["seed"])
    with duckdb.connect(str(project_path("db")), read_only=True) as con:
        series = con.execute(
            "SELECT month, complaints, mom_delta, mom_pct, is_spike, spike_rule "
            "FROM mart.spike_months ORDER BY month"
        ).df()
        spike = series[series.is_spike].iloc[0]
        decomp = con.execute("SELECT * FROM mart.spike_decomposition").df()
        cells = decomp[decomp.level == "root_cause_company"]
        drivers, rule = driver_cells(cells)
        checks = artifact_checks(con, spike.month, drivers)
        checks["extra"] = company_checks(con, spike.month, drivers, seed)
        d = drivers.iloc[0]
        sample = con.execute(
            "SELECT w.complaint_id, s.narrative FROM core.labels_weighted w "
            "JOIN stg.complaints s USING (complaint_id) WHERE w.month = ? AND w.root_cause = ? "
            "AND w.company_group = ? ORDER BY hash(w.complaint_id + ?) LIMIT ?",
            [pd.Timestamp(spike.month).date(), d.root_cause, d.company_group, seed,
             N_NARRATIVES],
        ).fetchall()  # fmt: skip
        summary = json.loads((ROOT / "reports/metrics/marts_summary.json").read_text())

    plot(series, decomp, spike.month)
    rc = decomp[decomp.level == "root_cause"].sort_values("delta", ascending=False)
    cols = ["root_cause", "company_group", "before", "after", "delta", "share_of_total_delta"]
    out = {
        "provisional": summary.get("provisional", True),
        "labelled_ok_rows": summary.get("labelled_ok_rows"),
        "spike": {
            "month": str(pd.Timestamp(spike.month).date()),
            "complaints": int(spike.complaints),
            "mom_delta": int(spike.mom_delta),
            "mom_pct": float(spike.mom_pct),
            "rule": spike.spike_rule,
        },
        "by_root_cause": rc[cols[:1] + cols[2:]].to_dict("records"),
        "driver_rule": rule,
        "drivers": drivers[cols].to_dict("records"),
        "top_cells": cells.sort_values("delta", ascending=False).head(10)[cols].to_dict("records"),
        "artifact_checks": checks,
        "narratives_file": str(NARRATIVES_MD.relative_to(ROOT)),
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, default=str) + "\n", encoding="utf-8")
    NARRATIVES_MD.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Driver-cell narratives: {d.root_cause} at {d.company_group}, "
        f"{out['spike']['month'][:7]}",
        "",
        f"{len(sample)} random narratives (seed {seed}) from the driver cell (PLAN §12.3).",
        "Provisional: labels are partial until the D-07 option B target is reached."
        if out["provisional"]
        else "Final labels.",
        "",
    ]
    for cid, text in sample:
        lines += [f"## {cid}", "", " ".join(text.split()), ""]
    NARRATIVES_MD.write_text("\n".join(lines), encoding="utf-8")
    log.info("spike RCA written: %s", OUT_JSON)
    return 0


if __name__ == "__main__":
    sys.exit(main())
