"""Unattended production labelling for one day (D-29).

Runs `classify all` (the labelling frame, frozen prompt, run_id 'main'). When the run stops
because the provider is overloaded (a batch failed all its attempts: 503s, dropped
connections), it waits `wait_minutes` and starts again. It gives up for the day after
`max_service_stops` such stops, so failed attempts can cost at most
max_service_stops × (max_retries + 1) requests of the daily quota. A daily-quota stop, a
finished frame, a refusal or the 2% schema/missing-ID stop end the day at once.

Every stop is appended to reports/metrics/labelling_runs.jsonl. Re-run it once a day
(after 13:30 IST) until the frame is done.
"""

from __future__ import annotations

import json
import logging
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from rca.classify import run_cli
from rca.config import load_settings, project_path

log = logging.getLogger(__name__)


def _append(path: Path, rec: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_day(
    run: Callable[[list[str]], tuple[int, str]],
    wait_minutes: float,
    max_service_stops: int,
    log_path: Path,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> str:
    """Loop over `run` until it ends the day. Returns the reason the day ended."""
    stops = 0
    while True:
        code, stopped = run(["all", "--confirm"])
        rec = {"ts_utc": now().isoformat(timespec="seconds"), "exit_code": code,
               "stopped": stopped or "finished", "service_stops_today": stops}  # fmt: skip
        if code != 0:
            reason = "error_rate" if stopped == "error_rate" else "refused"
        elif stopped == "api_error":
            stops += 1
            rec["service_stops_today"] = stops
            if stops < max_service_stops:
                _append(log_path, rec | {"action": f"wait {wait_minutes} min"})
                log.warning("service stop %d/%d: waiting %s min", stops, max_service_stops,
                            wait_minutes)  # fmt: skip
                sleep(wait_minutes * 60)
                continue
            reason = "max_service_stops"
        else:
            reason = stopped or "finished"  # quota | target (D-07 B) | finished
        _append(log_path, rec | {"action": f"end of day: {reason}"})
        log.info("day ended: %s", reason)
        return reason


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = load_settings()["llm"].get("daily_resume") or {}
    reason = run_day(
        run_cli,
        wait_minutes=float(cfg.get("wait_minutes", 20)),
        max_service_stops=int(cfg.get("max_service_stops", 10)),
        log_path=project_path("metrics_dir") / "labelling_runs.jsonl",
    )
    return 1 if reason in ("error_rate", "refused") else 0


if __name__ == "__main__":
    sys.exit(main())
