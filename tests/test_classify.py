"""Batch runner: cache, ID-set check, single-item retry, quota stop, evidence check.
No network and no real database: a fake client and an in-memory DuckDB."""

from __future__ import annotations

import json
from datetime import datetime

import duckdb
import pandas as pd
import pytest

from rca.classify import (
    Runner,
    RunSpec,
    evidence_found,
    evidence_found_loose,
    main,
    make_batches,
    quota_estimate,
    split_to_fit,
)
from rca.llm.client import Completion, LLMError, QuotaExhausted, Usage

KEYS = ["RC-01", "RC-02", "RC-12"]
CATS = [{"key": k, "label": k, "definition": "d"} for k in KEYS]
CFG = {"limits": {"gemini": {"tpm": None}}, "est_chars_per_token": 4.0}


def rows(n: int) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "complaint_id": list(range(1, n + 1)),
            "sub_product": None,
            "issue": "Issue",
            "sub_issue": None,
            "narrative": [f"Narrative {i} says the payment was lost." for i in range(1, n + 1)],
        }
    )


def answer(ids, rc="RC-01", ev="the payment was lost", drop=(), extra=()):
    items = [
        {"id": str(i), "root_cause": rc, "secondary_root_cause": "NONE", "evidence": ev}
        for i in ids
        if i not in drop
    ]
    items += [
        {"id": str(i), "root_cause": rc, "secondary_root_cause": "NONE", "evidence": ev}
        for i in extra
    ]
    return json.dumps({"results": items})


class FakeClient:
    """Replays scripted answers. Each script entry: callable(sent_ids) -> text, or an
    exception instance to raise."""

    def __init__(self, script):
        self.script = list(script)
        self.calls: list[list[int]] = []

    def complete(self, system, user, schema, est_tokens=0, **meta):
        sent = [int(x["id"]) for x in json.loads(user)]
        self.calls.append(sent)
        step = self.script.pop(0) if self.script else (lambda ids: answer(ids))
        if isinstance(step, Exception):
            raise step
        return Completion(step(sent), Usage(100, 20, 0, 120), 5)


def runner(client, batch=10, run_id="dev-b10"):
    con = duckdb.connect(":memory:")
    spec = RunSpec("v1", run_id, batch, "gemini", "m")
    return con, Runner(con, spec, client, CATS, CFG, seed=42, now=lambda: datetime(2026, 1, 1))


def table(con) -> pd.DataFrame:
    return con.execute("SELECT * FROM core.labels ORDER BY complaint_id").df()


# ------------------------------------------------------------------ helpers


@pytest.mark.parametrize(
    "ev, ok",
    [
        ("the payment was lost", True),
        ("the   payment\nwas lost", True),
        ('"the payment was lost"', True),
        ("Narrative 1 ... was lost", True),
        ("the payment was LOST", False),
        ("payment was stolen", False),
        ("", False),
    ],
)
def test_evidence_found(ev, ok):
    assert evidence_found(ev, "Narrative 1 says the payment  was lost.") is ok


@pytest.mark.parametrize(
    "ev, ok",
    [
        ("the payment was LOST", True),  # case
        ("Chase's card", True),  # CFPB tokenised possessive "Chase 's"
        ("**the payment** was lost", True),  # markdown
        ("the payment was lost $500", False),  # a changed fact still fails
        ("", False),
    ],
)
def test_evidence_found_loose(ev, ok):
    # D-28: loose match = case-insensitive, " 's" -> "'s", markdown * removed
    nar = "Narrative 1 says Chase 's card: the payment  was lost. *Urgent*"
    assert evidence_found_loose(ev, nar) is ok


def test_loose_is_never_stricter():
    nar = "Narrative 1 says the payment  was lost."
    for ev in ["the payment was lost", "Narrative 1 ... was lost", "nope"]:
        assert evidence_found_loose(ev, nar) >= evidence_found(ev, nar)


def test_batches_deterministic_and_nested():
    ids = list(range(1, 81))
    b10, b40 = make_batches(ids, 10, 42), make_batches(ids[::-1], 40, 42)
    assert b10 == make_batches(ids, 10, 42)
    assert [len(b) for b in b10] == [10] * 8 and [len(b) for b in b40] == [40, 40]
    # same shuffled order whatever the batch size: b10 batches are slices of b40 batches
    assert sum(b10, []) == sum(b40, [])
    assert sorted(sum(b10, [])) == ids


def test_split_to_fit():
    parts = split_to_fit(list(range(8)), lambda b: 100 * len(b), 250)
    assert [len(p) for p in parts] == [2, 2, 2, 2]
    assert split_to_fit([1, 2], lambda b: 10**9, None) == [[1, 2]]


def test_quota_estimate():
    e = quota_estimate(3000, 40, 500.0, {"rpd": 20, "tpd": None})
    assert e["requests"] == 75 and e["tokens_est"] == 1_500_000 and e["days_of_quota"] == 4


# ------------------------------------------------------------------ runner


def test_all_ok_then_cache_skips():
    fc = FakeClient([])
    con, r = runner(fc)
    s = r.run(rows(12))
    t = table(con)
    assert s.statuses == {"ok": 12} and len(fc.calls) == 2
    assert t.evidence_found.all() and set(t.batch_size) == {10, 2}
    assert t.request_input_tokens.iloc[0] == 100
    # second run: everything cached, no requests
    fc2 = FakeClient([])
    r2 = Runner(con, r.spec, fc2, CATS, CFG, seed=42)
    assert r2.run(rows(12)).pending == 0 and fc2.calls == []


def test_missing_id_retried_alone():
    fc = FakeClient([lambda ids: answer(ids, drop=(ids[0],))])
    con, r = runner(fc)
    first = None

    def first_id(ids):
        nonlocal first
        first = ids[0]
        return answer(ids, drop=(ids[0],))

    fc.script = [first_id]
    s = r.run(rows(5))
    assert fc.calls[-1] == [first] and len(fc.calls) == 2
    assert s.statuses == {"ok": 5, "missing_in_batch": 1}  # overwritten by the retry
    assert (table(con).status == "ok").all()


def test_extra_id_rejects_and_resends_batch():
    fc = FakeClient([lambda ids: answer(ids, extra=(999,))])
    con, r = runner(fc)
    r.run(rows(4))
    assert len(fc.calls) == 2 and fc.calls[0] == fc.calls[1]
    assert (table(con).status == "ok").all()


def test_not_json_twice_then_single_retries():
    bad = lambda ids: "not json"  # noqa: E731
    fc = FakeClient([bad, bad])
    con, r = runner(fc)
    r.run(rows(3))
    assert [len(c) for c in fc.calls] == [3, 3, 1, 1, 1]
    assert (table(con).status == "ok").all()


def test_enum_violation_is_schema_error_and_retried():
    fc = FakeClient([lambda ids: answer(ids, rc="RC-99"), lambda ids: "nope", lambda ids: "nope"])
    con, r = runner(fc)
    r.run(rows(1))
    t = table(con)
    # batch of 1: enum error → single retry → not JSON twice → schema_error stays
    assert t.status.tolist() == ["schema_error"]


def test_api_error_stops_run_and_resumes():
    fc = FakeClient([lambda ids: answer(ids), LLMError("gave up")])
    con, r = runner(fc, batch=2)
    s = r.run(rows(6))
    t = table(con)
    # circuit breaker: no third batch, no single-item retries of the failed batch
    assert s.stopped == "api_error" and len(fc.calls) == 2
    assert t.status.value_counts().to_dict() == {"ok": 2, "api_error": 2}
    assert "gave up" in t[t.status == "api_error"].error.iloc[0]
    # next run: only the 4 rows without an ok label are sent
    fc2 = FakeClient([])
    s2 = Runner(con, r.spec, fc2, CATS, CFG, seed=42).run(rows(6))
    assert s2.pending == 4 and (table(con).status == "ok").all()


def test_quota_stop_saves_progress():
    fc = FakeClient([lambda ids: answer(ids), QuotaExhausted("daily")])
    con, r = runner(fc, batch=2)
    s = r.run(rows(6))
    assert s.stopped == "quota" and s.statuses == {"ok": 2}
    assert len(table(con)) == 2


def test_test_split_refused_without_flag():
    assert main(["gold", "--split", "test"]) == 2


def test_error_rate_stop_for_production_runs():
    # every batch of 10 drops 1 id (10% > 2%); the rate is judged once 200 items are in
    fc = FakeClient([lambda ids: answer(ids, drop=(ids[0],))] * 40)
    con = duckdb.connect(":memory:")
    spec = RunSpec("v1", "main", 10, "gemini", "m")
    r = Runner(con, spec, fc, CATS, CFG, seed=42, now=lambda: datetime(2026, 1, 1),
               max_error_rate=0.02)  # fmt: skip
    s = r.run(rows(400))
    assert s.stopped == "error_rate"
    assert len(fc.calls) == 20  # 20 batches = 180 ok + 20 missing = 200 items, rate 10%


def test_error_rate_ignored_without_limit():
    fc = FakeClient([lambda ids: answer(ids, drop=(ids[0],))] * 30)
    con, r = runner(fc)
    assert r.run(rows(300)).stopped == ""


def test_all_refused_unless_prompt_frozen():
    assert main(["all", "--prompt", "not-frozen", "--estimate"]) == 2


def prod_runner(con, fc, **kw):
    spec = RunSpec("v1", "main", 10, "gemini", "m")
    return Runner(con, spec, fc, CATS, CFG, seed=42, now=lambda: datetime(2026, 1, 1),
                  max_error_rate=0.02, **kw)  # fmt: skip


def test_error_rate_counts_the_whole_run_not_one_invocation():
    # D-32: 600 rows already ok; then the first batch is rejected twice (unknown id) =
    # 10 schema_error. Per invocation the rate is 10/210 = 4.8% once 200 items are in (old
    # rule stopped); over the whole 'main' run it is at most 10/610 = 1.6%, so it goes on.
    con = duckdb.connect(":memory:")
    prod_runner(con, FakeClient([])).run(rows(600))
    bad = lambda ids: answer(ids, extra=(9999,))  # noqa: E731
    fc = FakeClient([bad, bad])
    s = prod_runner(con, fc).run(rows(1000))
    assert s.stopped == ""
    assert (table(con).status == "ok").sum() == 1000


def test_target_stops_once_enough_ok_rows():
    # D-07 option B: stop at a fixed number of ok rows (seeded random order = SRS)
    con = duckdb.connect(":memory:")
    fc = FakeClient([])
    s = prod_runner(con, fc, target_ok=25).run(rows(100))
    assert s.stopped == "target" and len(fc.calls) == 3
    fc2 = FakeClient([])
    assert prod_runner(con, fc2, target_ok=25).run(rows(100)).stopped == "target"
    assert fc2.calls == []


def test_target_run_retries_earlier_failures_first():
    con = duckdb.connect(":memory:")
    enum_bad = lambda ids: answer(ids, rc="RC-99")  # noqa: E731
    prod_runner(con, FakeClient([enum_bad, QuotaExhausted("daily")])).run(rows(100))
    failed = set(table(con).query("status != 'ok'").complaint_id)
    assert len(failed) == 10
    fc = FakeClient([])
    prod_runner(con, fc, target_ok=50).run(rows(100))
    assert set(fc.calls[0]) == failed
