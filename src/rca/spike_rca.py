"""Spike root-cause analysis (PLAN §12; D-13) from the Day 4 marts. Reads tables only.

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


def artifact_checks(con: duckdb.DuckDBPyConnection, m1: Any, drivers: pd.DataFrame) -> dict:
    """§12.3 checks that can be computed from the data."""
    q = lambda sql, p=None: con.execute(sql, p or []).df()  # noqa: E731
    monthly = q(
        "SELECT month, count(*) AS all_complaints, count(*) FILTER (WHERE has_narrative) "
        "AS narratives FROM stg.complaints WHERE is_full_month GROUP BY month ORDER BY month"
    )
    monthly["month"] = pd.to_datetime(monthly.month)
    i = monthly.index[monthly.month == pd.Timestamp(m1)][0]
    prev, cur = monthly.iloc[i - 1], monthly.iloc[i]
    nxt = monthly.iloc[i + 1] if i + 1 < len(monthly) else None
    issues = q(
        "SELECT month, list(DISTINCT issue ORDER BY issue) AS issues FROM stg.complaints "
        "WHERE month IN (?, ?) GROUP BY month ORDER BY month",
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
    ax.set_title("Credit-card complaints per month (all complaints, full months)")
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
    ax.set_title("Spike decomposition: change by root cause x company (estimated, D-31)")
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
