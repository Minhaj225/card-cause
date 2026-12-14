"""Load archive ZIPs into DuckDB `raw.complaints`, then build `stg.complaints`.

Design (D-04, D-19):
- The CSV inside each ZIP is streamed with pyarrow in record batches straight into DuckDB.
  Nothing is extracted to disk.
- raw.complaints keeps every row and every column of every product, as text, exactly as
  published, plus `source_file`. Column names are converted to snake_case (map below).
- Each ZIP is loaded once: `raw.load_log` stores its SHA-256 (from MANIFEST.csv). A file
  whose hash is already logged is skipped, so `make ingest` is idempotent and resumable.
- The header of every file must match the schema approved on Day 1; if it doesn't, the
  ingest stops instead of loading misaligned columns.
- stg.complaints is built by sql/staging/01_stg_complaints.sql via the SQL runner.
"""

from __future__ import annotations

import csv
import logging
import zipfile
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.csv as pacsv

from rca.config import load_settings, project_path
from rca.sql_runner import run_sql_file

log = logging.getLogger(__name__)

# Source header (approved Day 1, export #16) -> raw column name.
COLUMN_MAP: dict[str, str] = {
    "Date received": "date_received",
    "Product": "product",
    "Sub-product": "sub_product",
    "Issue": "issue",
    "Sub-issue": "sub_issue",
    "Consumer complaint narrative": "narrative",
    "Company public response": "company_public_response",
    "Company": "company",
    "State": "state",
    "ZIP code": "zip_code",
    "Tags": "tags",
    "Submitted via": "submitted_via",
    "Date sent to company": "date_sent_to_company",
    "Company response to consumer": "company_response",
    "Timely response?": "timely_response",
    "Complaint ID": "complaint_id",
}
RAW_COLUMNS = list(COLUMN_MAP.values())
BLOCK_SIZE = 64 << 20  # 64 MiB of CSV text per pyarrow block


def connect(db_path: Path | None = None) -> duckdb.DuckDBPyConnection:
    """Open the project DuckDB file (created if missing)."""
    path = db_path or project_path("db")
    path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path))


def init_raw(con: duckdb.DuckDBPyConnection) -> None:
    """Create the raw schema, table and load log if they don't exist."""
    cols = ",\n  ".join(f"{c} VARCHAR" for c in RAW_COLUMNS)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(f"CREATE TABLE IF NOT EXISTS raw.complaints (\n  {cols},\n  source_file VARCHAR)")
    con.execute(
        """CREATE TABLE IF NOT EXISTS raw.load_log (
             source_file VARCHAR PRIMARY KEY, export_no INTEGER, sha256 VARCHAR,
             rows_loaded BIGINT, loaded_at TIMESTAMP DEFAULT current_timestamp)"""
    )


def _csv_member(zf: zipfile.ZipFile) -> str:
    members = [n for n in zf.namelist() if n.lower().endswith(".csv")]
    if len(members) != 1:
        raise ValueError(f"expected exactly one CSV in ZIP, found {members}")
    return members[0]


def load_zip(con: duckdb.DuckDBPyConnection, zip_path: Path, export_no: int, sha256: str) -> int:
    """Stream one archive ZIP into raw.complaints. Returns rows loaded (0 if skipped)."""
    name = zip_path.name
    done = con.execute("SELECT sha256 FROM raw.load_log WHERE source_file = ?", [name]).fetchone()
    if done and done[0] == sha256:
        log.info("skip %s (already loaded)", name)
        return 0

    with zipfile.ZipFile(zip_path) as zf:
        member = _csv_member(zf)
        with zf.open(member) as fh:
            header = next(csv.reader([fh.readline().decode("utf-8-sig")]))
        if header != list(COLUMN_MAP):
            raise ValueError(f"{name}: header differs from the approved schema: {header}")

        con.execute("BEGIN")
        try:
            con.execute("DELETE FROM raw.complaints WHERE source_file = ?", [name])
            rows = 0
            with zf.open(member) as fh:
                reader = pacsv.open_csv(
                    fh,
                    read_options=pacsv.ReadOptions(
                        column_names=RAW_COLUMNS, skip_rows=1, block_size=BLOCK_SIZE
                    ),
                    parse_options=pacsv.ParseOptions(newlines_in_values=True),
                    convert_options=pacsv.ConvertOptions(
                        column_types={c: pa.string() for c in RAW_COLUMNS},
                        strings_can_be_null=False,
                    ),
                )
                for batch in reader:
                    con.register("batch_view", batch)
                    con.execute(
                        f"INSERT INTO raw.complaints SELECT {', '.join(RAW_COLUMNS)}, ? "
                        "FROM batch_view",
                        [name],
                    )
                    con.unregister("batch_view")
                    rows += batch.num_rows
            con.execute(
                "INSERT OR REPLACE INTO raw.load_log (source_file, export_no, sha256, rows_loaded)"
                " VALUES (?, ?, ?, ?)",
                [name, export_no, sha256, rows],
            )
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
    log.info("loaded %s: %d rows", name, rows)
    return rows


def _manifest_rows() -> list[dict[str, str]]:
    path = project_path("manifest")
    if not path.exists():
        raise SystemExit(f"{path} not found: run `make download` first")
    with open(path, newline="", encoding="utf-8") as fh:
        return sorted(csv.DictReader(fh), key=lambda r: int(r["export_no"]))


def build_staging(con: duckdb.DuckDBPyConnection) -> None:
    """Build stg.complaints from raw.complaints using the settings in settings.yaml."""
    s = load_settings()
    pf = s["product_filter"]
    if not pf["products"]:
        raise SystemExit("product_filter.products is empty in settings.yaml")
    run_sql_file(
        con,
        project_path("sql_dir") / "staging" / "01_stg_complaints.sql",
        {
            "products": pf["products"],
            # Sentinel keeps the list typed as VARCHAR[] when nothing is excluded.
            "exclude_sub_products": pf["exclude_sub_products"] or ["__none__"],
            "window_start": str(s["window"]["start"]),
            "window_end": str(s["window"]["end"]),
            "stored_until": str(s["window"]["stored_until"]),
        },
    )
    n = con.execute("SELECT count(*) FROM stg.complaints").fetchone()[0]
    log.info("stg.complaints: %d rows", n)


def run() -> None:
    """Load every ZIP listed in MANIFEST.csv, then rebuild staging."""
    raw_dir = project_path("raw_dir")
    with connect() as con:
        init_raw(con)
        for row in _manifest_rows():
            load_zip(con, raw_dir / row["file_name"], int(row["export_no"]), row["sha256"])
        build_staging(con)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()


if __name__ == "__main__":
    main()
