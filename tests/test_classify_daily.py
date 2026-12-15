"""classify_daily.run_day: waits after service stops, caps them, ends on quota/finish/errors."""

from __future__ import annotations

import json
from datetime import datetime

from rca.classify_daily import run_day


def scripted(results):
    calls = []

    def run(argv):
        calls.append(argv)
        return results.pop(0)

    return run, calls


def day(results, tmp_path, max_stops=3):
    run, calls = scripted(list(results))
    sleeps: list[float] = []
    log = tmp_path / "runs.jsonl"
    reason = run_day(run, 20, max_stops, log, sleep=sleeps.append,
                     now=lambda: datetime(2026, 1, 1))  # fmt: skip
    recs = [json.loads(x) for x in log.read_text().splitlines()]
    return reason, calls, sleeps, recs


def test_service_stops_then_quota(tmp_path):
    reason, calls, sleeps, recs = day([(0, "api_error"), (0, "api_error"), (0, "quota")], tmp_path)
    assert reason == "quota" and len(calls) == 3 and sleeps == [1200, 1200]
    assert calls[0] == ["all", "--confirm"] and recs[-1]["action"] == "end of day: quota"


def test_gives_up_after_max_service_stops(tmp_path):
    reason, calls, sleeps, _ = day([(0, "api_error")] * 3, tmp_path, max_stops=3)
    assert reason == "max_service_stops" and len(calls) == 3 and len(sleeps) == 2


def test_finished_and_error_rate_end_at_once(tmp_path):
    assert day([(0, "")], tmp_path)[0] == "finished"
    reason, calls, sleeps, _ = day([(1, "error_rate")], tmp_path)
    assert reason == "error_rate" and len(calls) == 1 and sleeps == []
    assert day([(2, "")], tmp_path)[0] == "refused"
