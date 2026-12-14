"""LLM response parsing, error classification, throttling and quota stop, on recorded fake
responses. No network: the transport is injected."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from rca.llm.client import (
    GeminiAdapter,
    GroqAdapter,
    LLMClient,
    LLMError,
    QuotaExhausted,
    RateLimited,
    Throttle,
    classify_http_error,
)
from rca.llm.prompt import NONE_KEY, build_schema, check_batch, user_text

KEYS = ["RC-01", "RC-02", "RC-12"]
CATS = [{"key": k, "label": k, "definition": "d"} for k in KEYS]


def res(*items):
    return json.dumps(
        {
            "results": [
                dict(zip(("id", "root_cause", "secondary_root_cause", "evidence"), i, strict=True))
                for i in items
            ]
        }
    )  # noqa: E501


# ------------------------------------------------------------------ check_batch


def test_valid_batch():
    out = check_batch(
        res(("1", "RC-01", NONE_KEY, "q"), ("2", "RC-02", "RC-01", "q")), ["1", "2"], KEYS
    )
    assert out.ok
    assert out.labels["1"]["secondary_root_cause"] is None
    assert out.labels["2"]["secondary_root_cause"] == "RC-01"


def test_missing_id():
    out = check_batch(res(("1", "RC-01", NONE_KEY, "q")), ["1", "2"], KEYS)
    assert not out.ok and out.missing == ["2"] and set(out.labels) == {"1"}


def test_extra_id():
    out = check_batch(
        res(("1", "RC-01", NONE_KEY, "q"), ("99", "RC-01", NONE_KEY, "q")), ["1"], KEYS
    )
    assert not out.ok and out.extra == ["99"] and set(out.labels) == {"1"}


def test_duplicate_id_is_invalid():
    out = check_batch(
        res(("1", "RC-01", NONE_KEY, "q"), ("1", "RC-02", NONE_KEY, "q")), ["1"], KEYS
    )
    assert out.invalid == {"1": "duplicate id"} and not out.labels


def test_enum_violation_and_same_secondary():
    out = check_batch(
        res(("1", "RC-77", NONE_KEY, "q"), ("2", "RC-01", "RC-01", "q")), ["1", "2"], KEYS
    )
    assert "1" in out.invalid and out.invalid["2"] == "secondary equals primary"


@pytest.mark.parametrize("raw", ["not json", "[]", '{"labels": []}'])
def test_bad_json_raises(raw):
    with pytest.raises(ValueError):
        check_batch(raw, ["1"], KEYS)


def test_schema_enums_and_user_text_whitelist():
    s = build_schema(CATS)
    item = s["properties"]["results"]["items"]["properties"]
    assert item["root_cause"]["enum"] == KEYS
    assert item["secondary_root_cause"]["enum"] == KEYS + [NONE_KEY]
    sent = json.loads(
        user_text(
            [
                {
                    "complaint_id": 5,
                    "company": "ACME",
                    "narrative": "n",
                    "issue": "I",
                    "sub_issue": None,
                    "sub_product": "Store credit card",
                }
            ]
        )
    )
    assert sent == [{"id": "5", "product": "Store credit card", "issue": "I", "narrative": "n"}]


# ------------------------------------------------------------------ adapters


def test_gemini_parse_interactions_shape():
    data = {
        "status": "completed",
        "outputs": [
            {"type": "thought", "signature": "x"},
            {"type": "text", "text": '{"results": []}'},
        ],
        "usage": {
            "total_input_tokens": 100,
            "total_output_tokens": 20,
            "total_thought_tokens": 30,
            "total_tokens": 150,
        },
    }
    text, u = GeminiAdapter.parse(data)
    assert text == '{"results": []}'
    assert (u.input_tokens, u.output_tokens, u.thought_tokens, u.total_tokens) == (100, 20, 30, 150)


def test_gemini_parse_steps_shape():
    # Shape observed from the live API on 2026-12-14 (text shortened).
    data = {
        "status": "completed",
        "steps": [
            {"type": "thought", "signature": "s"},
            {"type": "model_output", "content": [{"type": "text", "text": '{"a":1}'}]},
        ],
        "usage": {
            "total_input_tokens": 14,
            "total_output_tokens": 5,
            "total_thought_tokens": 0,
            "total_tokens": 19,
        },
    }
    text, u = GeminiAdapter.parse(data)
    assert text == '{"a":1}' and u.total_tokens == 19


def test_gemini_request_has_no_temperature_and_strips_additional_properties():
    url, headers, body = GeminiAdapter({"max_output_tokens": 10, "thinking_level": "low"}).request(
        "k", "m", "sys", "usr", build_schema(CATS)
    )
    assert "temperature" not in json.dumps(body)
    assert "additionalProperties" not in json.dumps(body["response_format"]["schema"])
    assert body["generation_config"]["thinking_level"] == "low"
    assert headers["x-goog-api-key"] == "k"


def test_groq_parse():
    data = {
        "choices": [{"message": {"content": '{"results": []}'}}],
        "usage": {"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60},
    }
    text, u = GroqAdapter.parse(data)
    assert text == '{"results": []}' and u.total_tokens == 60


@pytest.mark.parametrize(
    "status,body,expected",
    [
        (429, {"error": {"code": "quota_exceeded", "message": "daily"}}, QuotaExhausted),
        (429, {"error": {"code": "rate_limit_exceeded", "message": "per minute"}}, RateLimited),
        (
            429,
            {
                "error": {
                    "message": "Rate limit reached on tokens per day (TPD): Limit 1",
                    "code": "rate_limit_exceeded",
                }
            },
            QuotaExhausted,
        ),
        (
            429,
            {
                "error": {
                    "message": "Rate limit reached on requests per minute (RPM)",
                    "code": "rate_limit_exceeded",
                }
            },
            RateLimited,
        ),
        (401, {"error": {"message": "bad key"}}, LLMError),
        (503, {"error": {"message": "overloaded"}}, Exception),
    ],
)
def test_classify_http_error(status, body, expected):
    assert isinstance(classify_http_error(status, {}, json.dumps(body)), expected)


# ------------------------------------------------------------------ client loop


class FakeTransport:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), 0

    def __call__(self, url, headers, body, timeout):
        self.calls += 1
        status, data = self.responses.pop(0)
        return status, {}, json.dumps(data)


GROQ_OK = (
    200,
    {
        "choices": [{"message": {"content": '{"results": []}'}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10},
    },
)
CFG = {
    "max_output_tokens": 10,
    "max_retries": 2,
    "timeout_s": 1,
    "limits": {"groq": {"rpm": None, "rpd": 2, "tpm": None, "tpd": None}},
}


def make_client(tmp_path, transport):
    return LLMClient(
        "groq",
        "m",
        CFG,
        transport=transport,
        log_path=tmp_path / "runs.csv",
        sleep=lambda s: None,
        key="k",
        now_utc=lambda: datetime(2026, 12, 14, tzinfo=UTC),
    )


def test_retry_after_minute_limit_then_ok_and_logged(tmp_path):
    t = FakeTransport([(429, {"error": {"message": "requests per minute"}}), GROQ_OK])
    c = make_client(tmp_path, t)
    out = c.complete("SYSTEM-SECRET-TEXT", "NARRATIVE-TEXT", {}, purpose="test", n_items=1)
    assert out.usage.total_tokens == 10 and t.calls == 2
    log_text = (tmp_path / "runs.csv").read_text()
    assert "RateLimited" in log_text and ",ok," in log_text
    assert "NARRATIVE-TEXT" not in log_text and "SYSTEM-SECRET-TEXT" not in log_text


def test_daily_quota_429_stops_without_retry(tmp_path):
    t = FakeTransport([(429, {"error": {"message": "tokens per day (TPD)"}}), GROQ_OK])
    with pytest.raises(QuotaExhausted):
        make_client(tmp_path, t).complete("s", "u", {})
    assert t.calls == 1


def test_own_rpd_count_stops_before_sending(tmp_path):
    t = FakeTransport([GROQ_OK, GROQ_OK, GROQ_OK])
    c = make_client(tmp_path, t)
    c.complete("s", "u", {})
    c.complete("s", "u", {})
    with pytest.raises(QuotaExhausted):
        c.complete("s", "u", {})
    assert t.calls == 2


def test_throttle_waits_for_rpm_window():
    now = [0.0]
    slept = []
    th = Throttle(
        rpm=2,
        tpm=None,
        clock=lambda: now[0],
        sleep=lambda s: (slept.append(s), now.__setitem__(0, now[0] + s)),
    )
    for _ in range(3):
        th.wait(0)
        th.record(0)
    assert slept and abs(sum(slept) - 60) < 1e-6


def test_interrupted_request_is_logged_for_the_daily_guard(tmp_path):
    def transport(url, headers, body, timeout):
        raise KeyboardInterrupt

    cfg = {"max_output_tokens": 10, "limits": {"gemini": {"rpd": 20}}}
    c = LLMClient("gemini", "m", cfg, transport=transport, log_path=tmp_path / "log.csv",
                  sleep=lambda s: None, key="k")  # fmt: skip
    with pytest.raises(KeyboardInterrupt):
        c.complete("s", "u", {}, purpose="t", n_items=1)
    assert c.used_last_24h() == (1, 0)
