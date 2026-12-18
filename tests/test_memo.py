"""Day 6 memo: placeholders fill from metrics, and the committed memo matches the metrics."""

from __future__ import annotations

import json
import re

import pytest

from rca import memo


def test_fill_formats_and_names_the_source():
    out = memo.fill(
        "{{memo.a.0.b|pct1}} and {{ memo.n | int }}", {"memo": {"a": [{"b": 0.1234}], "n": 1234.4}}
    )
    assert out == "12.3%<!-- memo_numbers.json: a.0.b --> and 1,234<!-- memo_numbers.json: n -->"


def test_fill_fails_on_unknown_key():
    with pytest.raises(KeyError):
        memo.fill("{{memo.missing|int}}", {"memo": {}})


def test_committed_memo_matches_metrics():
    sources = {
        k: json.loads((memo.METRICS_DIR / f).read_text("utf-8")) for k, f in memo.SOURCES.items()
    }
    template = memo.TEMPLATE.read_text("utf-8")
    assert memo.MEMO_MD.read_text("utf-8") == memo.fill(template, sources)


def test_dispute_and_fraud_lead_the_mix():
    """The memo's wording (largest, fastest growing, most late responses) still holds."""
    causes = json.loads((memo.METRICS_DIR / "memo_numbers.json").read_text("utf-8"))["root_causes"]
    for field in ("share", "yoy_l12m_pct", "untimely_est"):
        assert max(causes, key=lambda k: causes[k][field]) == "RC-02", field
    assert sorted(causes, key=lambda k: -causes[k]["share"])[:3] == ["RC-02", "RC-01", "RC-11"]
    assert sum(c["share"] for c in causes.values()) == pytest.approx(1)


def test_template_has_no_untagged_result_numbers():
    """A percentage typed by hand would have no source; only the CI level is allowed."""
    text = memo.PLACEHOLDER.sub("", memo.TEMPLATE.read_text("utf-8"))
    assert re.findall(r"\d[\d.,]*%", text) == ["95%"]


def test_percentages_use_one_decimal():
    """D-38: no whole-percent format, so no percentage is rounded to an integer."""
    assert "pct0" not in memo.FORMATS
    assert "|pct0}}" not in memo.TEMPLATE.read_text("utf-8")
