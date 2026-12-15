"""Second opinion (PLAN §9 Day 3, D-06): agreement between two models on the same rows.

Compares the primary labels (Gemini, frozen prompt) with a second model's labels on the
test split and writes reports/metrics/second_opinion_<prompt>_<split>.json. It measures
model-vs-model agreement only: neither run is scored against the gold labels here, so this
is not another look at test metrics (CLAUDE.md §2.2).
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import UTC, datetime

import duckdb

from rca.config import load_settings, project_path
from rca.validate import load_run, run_agreement

log = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    llm = load_settings()["llm"]
    ap = argparse.ArgumentParser(description="Model-vs-model agreement on one split")
    ap.add_argument("--split", default="test")
    ap.add_argument("--prompt", default=llm.get("frozen_prompt_version") or llm["prompt_version"])
    ap.add_argument("--run", required=True, help="primary run_id (primary model)")
    ap.add_argument("--other-run", required=True, help="run_id of the second model")
    ap.add_argument("--model", default=llm["model"])
    ap.add_argument("--other-model", default=llm["fallback_model"])
    a = ap.parse_args(argv)

    with duckdb.connect(str(project_path("db")), read_only=True) as con:
        primary = load_run(con, a.prompt, a.model, a.run)
        other = load_run(con, a.prompt, a.other_model, a.other_run)
    if primary.empty or other.empty:
        log.error("run not found: %s/%s or %s/%s", a.model, a.run, a.other_model, a.other_run)
        return 2
    res = {
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "prompt_version": a.prompt,
        "split": a.split,
        "primary": {"model": a.model, "run_id": a.run},
        "second": {"model": a.other_model, "run_id": a.other_run},
        "note": "Model-vs-model agreement on root_cause; not scored against gold labels.",
        **run_agreement(primary, other),
    }
    out = project_path("metrics_dir") / f"second_opinion_{a.prompt}_{a.split}.json"
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    log.info("wrote %s: n %s, agreement %.4f, κ %.4f", out.name, res["n"],
             res.get("agreement", float("nan")), res.get("cohen_kappa", float("nan")))  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
