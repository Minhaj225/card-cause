"""Day 5 export: the Parquet star schema reconciles to the marts (synthetic data, no LLM).

Also checks that measures.dax, RECONCILE.md and the docs only name columns and measures
that exist, because no DAX engine runs on Fedora.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import pytest
import yaml

from rca import export_powerbi as ex
from rca.config import ROOT, load_settings
from rca.marts import build
from test_marts import PARAMS, make_db

POWERBI = ROOT / "powerbi"
CATEGORIES = [
    {"key": k, "label": f"Label {k}", "definition": "d"} for k in ("RC-01", "RC-02", "RC-03")
]
DISPLAY = {k: {"short_label": f"Short {k}", "colour": "#000000"} for k in ("RC-02", "RC-01")}


def star_db() -> duckdb.DuckDBPyConnection:
    con = make_db()
    con.execute("ALTER TABLE stg.complaints ADD COLUMN date_received DATE")
    con.execute("UPDATE stg.complaints SET date_received = month + CAST(complaint_id % 28 AS INT)")
    build(con, PARAMS)
    display = DISPLAY | {"RC-03": {"short_label": "Short RC-03", "colour": "#111111"}}
    ex.build_star(con, ex.root_cause_frame(CATEGORIES, display), {"A": "Alpha", "B": "Beta"})
    return con


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    con, out = star_db(), tmp_path_factory.mktemp("exports")
    return con, out, ex.write_parquet(con, out, 50)


def pq(out: Path, sql: str):
    """Run SQL on the exported files only; {name} is replaced by the file's scan."""
    scans = {t: f"read_parquet('{out / f'{t}.parquet'}')" for t in ex.TABLES}
    return duckdb.sql(sql.format(**scans)).fetchall()


def test_row_counts_match_the_marts(exported):
    con, out, files = exported
    n = con.execute("SELECT count(*) FROM core.labels_weighted").fetchone()[0]
    assert files["fact_complaint.parquet"]["rows"] == n
    assert pq(out, "SELECT count(*), count(DISTINCT complaint_id) FROM {fact_complaint}") == [
        (n, n)
    ]
    groups = con.execute("SELECT count(DISTINCT company_group) FROM mart.company_group").fetchone()
    assert pq(out, "SELECT count(*) FROM {dim_company}") == [groups]


def test_weighted_totals_match_every_mart_cell(exported):
    con, out, _ = exported
    got = pq(
        out,
        "SELECT month_start, company_group, stream, sum(sample_weight) FROM {fact_complaint} "
        "JOIN {dim_date} USING (date_key) JOIN {dim_company} USING (company_key) "
        "JOIN {dim_stream} USING (stream_key) GROUP BY ALL ORDER BY ALL",
    )
    want = con.execute(
        "SELECT month, company_group, stream, complaints FROM mart.weight_cells ORDER BY ALL"
    ).fetchall()
    assert [r[:3] for r in got] == [r[:3] for r in want]
    assert [r[3] for r in got] == pytest.approx([r[3] for r in want])


def test_root_cause_estimates_match_the_outcomes_mart(exported):
    con, out, _ = exported
    got = pq(
        out,
        "SELECT stream, root_cause_key, sum(sample_weight), "
        "sum(sample_weight) FILTER (WHERE is_monetary_relief) / sum(sample_weight) "
        "FROM {fact_complaint} JOIN {dim_stream} USING (stream_key) GROUP BY ALL ORDER BY ALL",
    )
    want = con.execute(
        "SELECT stream, root_cause, est_complaints, monetary_relief_pct "
        "FROM mart.outcomes_root_cause ORDER BY stream, root_cause"
    ).fetchall()
    assert [r[:2] for r in got] == [r[:2] for r in want]
    for g, w in zip(got, want, strict=True):
        assert g[2:] == pytest.approx(w[2:])


def test_every_fact_key_exists_in_its_dimension(exported):
    _, out, _ = exported
    for dim, key in [
        ("dim_date", "date_key"),
        ("dim_company", "company_key"),
        ("dim_root_cause", "root_cause_key"),
        ("dim_stream", "stream_key"),
    ]:
        dup = f"SELECT count(*) - count(DISTINCT {key}) FROM {{{dim}}}"
        orphans = f"SELECT count(*) FROM {{fact_complaint}} ANTI JOIN {{{dim}}} USING ({key})"
        assert pq(out, dup) == [(0,)], dim
        assert pq(out, orphans) == [(0,)], dim


def test_dim_date_is_continuous_with_one_spike_month(exported):
    _, out, _ = exported
    assert pq(out, "SELECT max(date) - min(date) + 1 = count(*) FROM {dim_date}") == [(True,)]
    spikes = pq(
        out, "SELECT DISTINCT CAST(month_start AS TEXT) FROM {dim_date} WHERE is_spike_month"
    )
    assert spikes == [("2025-03-01",)]


def test_reconcile_numbers_agree_and_a_drift_is_caught(exported):
    con, out, _ = exported
    want = ex.mart_numbers(con)
    got = ex.export_numbers(out, want)
    assert ex.mismatches(want, got) == []
    assert got["yoy_l12m_pct"] is None  # only 4 months of synthetic data
    got["complaints_issuer"] += 1
    assert len(ex.mismatches(want, got)) == 1


def test_file_size_limit_is_enforced(exported, tmp_path):
    with pytest.raises(RuntimeError, match="D-14"):
        ex.write_parquet(exported[0], tmp_path, 0)


def test_display_settings_must_cover_the_taxonomy():
    with pytest.raises(ValueError, match="RC-03"):
        ex.root_cause_frame(CATEGORIES, DISPLAY)
    real = yaml.safe_load(ex.TAXONOMY.read_text(encoding="utf-8"))["categories"]
    frame = ex.root_cause_frame(real, load_settings()["star"]["root_causes"])
    assert frame["short_label"].is_unique and frame["colour"].is_unique


# ---- DAX and docs: names must exist ----


def columns(con) -> dict[str, set[str]]:
    return {t: {r[0] for r in con.execute(f"DESCRIBE star.{t}").fetchall()} for t in ex.TABLES}


def strip_dax(text: str) -> str:
    """Drop comments and string literals."""
    return re.sub(r'"[^"]*"', '""', re.sub(r"//[^\n]*", "", text))


def defined_measures() -> set[str]:
    text = (POWERBI / "measures.dax").read_text(encoding="utf-8")
    names = re.findall(r"MEASURE _Measures\[([^\]]+)\]", text)
    assert len(names) == len(set(names))
    return set(names)


def check_dax(code: str, cols: dict[str, set[str]], measures: set[str]) -> None:
    code = strip_dax(code)
    assert code.count("(") == code.count(")")
    for table, col in re.findall(r"(\w+)\[([^\]]+)\]", code):
        assert col in (measures if table == "_Measures" else cols[table]), f"{table}[{col}]"
    for name in re.findall(r"(?<![\w\]])\[([^\]]+)\]", code):
        assert name in measures or name.startswith("@"), name


def test_measures_dax_only_uses_existing_names(exported):
    text = (POWERBI / "measures.dax").read_text(encoding="utf-8")
    check_dax(text, columns(exported[0]), defined_measures())


def test_reconcile_md_is_current_and_its_query_uses_existing_names(exported):
    text = (POWERBI / "RECONCILE.md").read_text(encoding="utf-8")
    query = re.search(r"```dax\n(.*?)```", text, re.S).group(1)
    check_dax(query, columns(exported[0]), defined_measures())
    saved = json.loads(ex.METRICS.read_text(encoding="utf-8"))
    assert ex.mismatches(saved["marts"], saved["export"]) == []
    cats = yaml.safe_load(ex.TAXONOMY.read_text(encoding="utf-8"))["categories"]
    names = load_settings()["star"]["company_short_names"] | {"All other": "All other issuers"}
    labels = {c["key"]: c["label"] for c in cats}
    assert text == ex.reconcile_md(saved["marts"], labels, names)


def test_guide_spec_and_dictionary_match_the_model(exported):
    cols, measures = columns(exported[0]), defined_measures()
    for doc in ("BUILD_GUIDE.md", "model_spec.md"):
        text = (POWERBI / doc).read_text(encoding="utf-8")
        for table, col in re.findall(r"\b((?:dim|fact)_\w+)\[(\w+)\]", text):
            assert col in cols[table], f"{doc}: {table}[{col}]"
    guide = (POWERBI / "BUILD_GUIDE.md").read_text(encoding="utf-8")
    formats = guide.split("## 5. Formats")[1].split("## 6.")[0]
    listed = {
        m.strip()
        for row in re.findall(r"\| (?:Whole|Percentage|Decimal)[^|]*\|([^|]+)\|", formats)
        for m in row.split(",")
    }
    assert listed <= measures
    text_only = {m for m in measures - listed if not m.startswith("Title ")}
    assert text_only == {
        "Headline", "Period Label", "Second Root Cause", "Spike Note", "Top Root Cause",
    }  # fmt: skip
    dictionary = (POWERBI / "data_dictionary.md").read_text(encoding="utf-8")
    for table, names in cols.items():
        section = dictionary.split(f"## {table}")[1].split("\n## ")[0]
        assert set(re.findall(r"^\| (\w+) \| ", section, re.M)) - {"Column"} == names, table


def test_theme_is_valid_json_with_hex_colours():
    theme = json.loads((POWERBI / "theme.json").read_text(encoding="utf-8"))
    assert theme["name"] == "CardCause"
    assert all(re.fullmatch(r"#[0-9A-F]{6}", c) for c in theme["dataColors"])
