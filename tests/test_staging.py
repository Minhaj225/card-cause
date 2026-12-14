"""Staging tests (PLAN §9 Day 1 step 7, §17).

Part 1 builds a tiny synthetic archive ZIP, runs the real ingest + staging SQL in a temp
DuckDB, and checks the rules: dedupe, window bounds, product filter, partial-month flag,
has_narrative, idempotent reload, header guard.
Part 2 runs the same invariants on the real db/complaints.duckdb when it exists.
"""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import duckdb
import pytest

from rca import ingest
from rca.config import load_settings, project_path
from rca.sql_runner import run_sql_file

HEADER = list(ingest.COLUMN_MAP)
PARAMS = {
    "products": ["Credit card"],
    "exclude_sub_products": ["__none__"],
    "window_start": "2024-08-01",
    "window_end": "2026-07-31",
    "stored_until": "2026-08-14",
}
STG_SQL = Path(__file__).resolve().parents[1] / "sql" / "staging" / "01_stg_complaints.sql"


def _row(
    cid: int,
    received: str,
    product: str = "Credit card",
    narrative: str = "text",
    sub_product: str = "Store credit card",
    timely: str = "Yes",
) -> list[str]:
    values = {
        "Date received": received,
        "Product": product,
        "Sub-product": sub_product,
        "Issue": "Fees or interest",
        "Sub-issue": "",
        "Consumer complaint narrative": narrative,
        "Company public response": "",
        "Company": "ACME  BANK ",
        "State": "CA",
        "ZIP code": "90XXX",
        "Tags": "",
        "Submitted via": "Web",
        "Date sent to company": received,
        "Company response to consumer": "Closed with explanation",
        "Timely response?": timely,
        "Complaint ID": str(cid),
    }
    return [values[h] for h in HEADER]


def _make_zip(path: Path, rows: list[list[str]], header: list[str] = HEADER) -> Path:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(path.stem + ".csv", buf.getvalue())
    return path


@pytest.fixture
def con(tmp_path: Path):
    c = duckdb.connect(str(tmp_path / "t.duckdb"))
    ingest.init_raw(c)
    z1 = _make_zip(
        tmp_path / "e1.zip",
        [
            _row(1, "2024-07-31"),  # before window -> dropped
            _row(2, "2024-08-01"),  # first day -> kept
            _row(3, "2025-01-15", product="Prepaid card"),  # wrong product -> dropped
            _row(4, "2025-01-15", narrative=""),  # kept, has_narrative = false
            _row(5, "2025-01-16", narrative="old"),  # duplicated in e2
            _row(9, "2025-01-17", sub_product=""),  # blank sub-product -> kept
        ],
    )
    z2 = _make_zip(
        tmp_path / "e2.zip",
        [
            _row(5, "2025-01-16", narrative="new"),  # later export wins
            _row(6, "2026-07-31", timely="No"),  # last full day
            _row(7, "2026-08-14"),  # stored, not full month
            _row(8, "2026-08-15"),  # after stored_until -> dropped
        ],
    )
    ingest.load_zip(c, z1, 1, "sha-1")
    ingest.load_zip(c, z2, 2, "sha-2")
    run_sql_file(c, STG_SQL, PARAMS)
    yield c
    c.close()


def test_raw_keeps_everything(con):
    assert con.execute("SELECT count(*) FROM raw.complaints").fetchone()[0] == 10


def test_reload_is_skipped(con, tmp_path):
    assert ingest.load_zip(con, tmp_path / "e1.zip", 1, "sha-1") == 0
    assert con.execute("SELECT count(*) FROM raw.complaints").fetchone()[0] == 10


def test_header_guard(tmp_path):
    c = duckdb.connect()
    ingest.init_raw(c)
    bad = _make_zip(tmp_path / "bad.zip", [], header=HEADER[::-1])
    with pytest.raises(ValueError, match="header differs"):
        ingest.load_zip(c, bad, 99, "x")


def test_staging_rules(con):
    ids = [
        r[0] for r in con.execute("SELECT complaint_id FROM stg.complaints ORDER BY 1").fetchall()
    ]
    assert ids == [2, 4, 5, 6, 7, 9]


def test_dedupe_keeps_latest_export(con):
    row = con.execute("SELECT narrative, export_no FROM stg.complaints WHERE complaint_id = 5")
    assert row.fetchone() == ("new", 2)


def test_flags_and_types(con):
    rows = dict(
        con.execute(
            "SELECT complaint_id, (has_narrative, is_full_month, timely_response, company) "
            "FROM stg.complaints"
        ).fetchall()
    )
    assert rows[4][0] is False and rows[2][0] is True
    assert rows[6][1] is True and rows[7][1] is False
    assert rows[6][2] is False and rows[2][2] is True
    assert rows[2][3] == "ACME BANK"


# ---------- Part 2: invariants on the real database -------------------------------------

DB = project_path("db")
needs_db = pytest.mark.skipif(not DB.exists(), reason="db/complaints.duckdb not built")


@pytest.fixture(scope="module")
def real():
    c = duckdb.connect(str(DB), read_only=True)
    yield c
    c.close()


@needs_db
def test_real_no_duplicate_ids(real):
    n, d = real.execute(
        "SELECT count(*), count(DISTINCT complaint_id) FROM stg.complaints"
    ).fetchone()
    assert n == d > 0


@needs_db
def test_real_window_bounds(real):
    w = load_settings()["window"]
    lo, hi = real.execute(
        "SELECT min(date_received), max(date_received) FROM stg.complaints"
    ).fetchone()
    assert lo >= w["start"] and hi <= w["stored_until"]


@needs_db
def test_real_product_filter(real):
    products = {
        r[0] for r in real.execute("SELECT DISTINCT product FROM stg.complaints").fetchall()
    }
    assert products == set(load_settings()["product_filter"]["products"])


@needs_db
def test_real_partial_month_flag(real):
    w = load_settings()["window"]
    bad = real.execute(
        "SELECT count(*) FROM stg.complaints WHERE is_full_month <> (date_received <= ?)",
        [w["end"]],
    ).fetchone()[0]
    assert bad == 0
    # Every month flagged full must have data on its first and last calendar day.
    gaps = real.execute(
        """SELECT month FROM stg.complaints WHERE is_full_month GROUP BY month
           HAVING min(date_received) <> month
               OR max(date_received) <> last_day(month)"""
    ).fetchall()
    assert gaps == []


@needs_db
def test_real_row_count_reconciles_to_raw(real):
    """stg = distinct in-scope IDs in raw (after type cast and window filter)."""
    w = load_settings()["window"]
    products = load_settings()["product_filter"]["products"]
    expected = real.execute(
        """SELECT count(DISTINCT complaint_id) FROM raw.complaints
           WHERE list_contains(?, trim(product))
             AND CAST(date_received AS DATE) BETWEEN ? AND ?""",
        [products, w["start"], w["stored_until"]],
    ).fetchone()[0]
    got = real.execute("SELECT count(*) FROM stg.complaints").fetchone()[0]
    assert got == expected
