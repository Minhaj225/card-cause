"""Build the Day 4 marts from stg + core.labels (PLAN §9 Day 4, §12; D-13, D-21, D-30, D-31).

Runs sql/marts/*.sql in file order. Everything reads the cached labels (run_id 'main',
frozen prompt, production model); nothing here calls an LLM. Weights are post-stratified
by month x company group (D-31), so weighted totals reconcile to all credit-card
complaints in stg (D-21). A short summary goes to reports/metrics/marts_summary.json.
Labels may still be partial (D-07 option B): the marts simply refresh on the next build.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from rca.config import ROOT, load_settings, project_path
from rca.sql_runner import run_sql_file

log = logging.getLogger(__name__)

MARTS_DIR = ROOT / "sql" / "marts"
SUMMARY = ROOT / "reports" / "metrics" / "marts_summary.json"


def mart_params(settings: dict[str, Any]) -> dict[str, Any]:
    llm, marts = settings["llm"], settings.get("marts") or {}
    if not llm.get("frozen_prompt_version"):
        raise RuntimeError("no frozen prompt version: production labels are not defined yet")
    return {
        "label_prompt_version": llm["frozen_prompt_version"],
        "label_model": llm["model"],
        "label_run_id": marts.get("label_run_id", "main"),
        "top_n": int(marts.get("top_n", 10)),
        "spike_min_pct": float(marts.get("spike_min_pct", 0.30)),
        "bureau_companies": list(marts.get("bureau_companies") or []),  # D-33
    }


def build(con: duckdb.DuckDBPyConnection, params: dict[str, Any]) -> None:
    for i, path in enumerate(sorted(MARTS_DIR.glob("*.sql"))):
        run_sql_file(con, path, params if i == 0 else None)


def summary(con: duckdb.DuckDBPyConnection, params: dict[str, Any]) -> dict[str, Any]:
    q = lambda sql: con.execute(sql).fetchone()  # noqa: E731
    frame, ok = q("SELECT (SELECT count(*) FROM core.labelling_frame), "
                  "(SELECT count(*) FROM core.labels_final)")  # fmt: skip
    cells, empty, unalloc, total = q(
        "SELECT count(*), count(*) FILTER (WHERE weight IS NULL), "
        "coalesce(sum(complaints) FILTER (WHERE weight IS NULL), 0), sum(complaints) "
        "FROM mart.weight_cells"
    )
    streams = dict(
        con.execute(
            "SELECT stream, sum(complaints) FROM mart.weight_cells GROUP BY stream"
        ).fetchall()
    )
    spike = con.execute(
        "SELECT month, complaints, mom_delta, mom_pct, spike_rule FROM mart.spike_months "
        "WHERE is_spike"
    ).fetchone()
    return {
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "params": params,
        "frame_rows": frame,
        "labelled_ok_rows": ok,
        "label_coverage": ok / frame if frame else None,
        "weight_cells": cells,
        "weight_cells_without_labels": empty,
        "complaints_full_months": int(total),
        "complaints_unallocated": int(unalloc),
        "complaints_by_stream": {k: int(v) for k, v in streams.items()},  # D-33
        "spike_stream": "issuer",  # D-33
        "spike": None if spike is None else {
            "month": str(spike[0]), "complaints": spike[1], "mom_delta": spike[2],
            "mom_pct": spike[3], "rule": spike[4],
        },
        "provisional": True,  # until the D-07 B target is reached (GATE 3)
    }  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    s = load_settings()
    params = mart_params(s)
    with duckdb.connect(str(project_path("db"))) as con:
        build(con, params)
        out = summary(con, params)
    target = s["llm"].get("target_ok_rows")
    out["provisional"] = not (target and out["labelled_ok_rows"] >= target)
    Path(SUMMARY).write_text(json.dumps(out, indent=2, default=str) + "\n", encoding="utf-8")
    log.info("marts built: %s", json.dumps(out, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
