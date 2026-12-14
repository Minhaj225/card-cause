"""Run .sql files against DuckDB with named parameters.

SQL lives in files under sql/ (PLAN §2.4). Parameters are passed as DuckDB session
variables (`SET VARIABLE name = ?` with a bound value) and read in SQL with
`getvariable('name')`, so no values are pasted into SQL text.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

log = logging.getLogger(__name__)


def _set_vars(con: duckdb.DuckDBPyConnection, params: dict[str, Any] | None) -> None:
    for name, value in (params or {}).items():
        if not name.isidentifier():
            raise ValueError(f"bad parameter name: {name!r}")
        con.execute(f"SET VARIABLE {name} = ?", [value])


def run_sql_file(
    con: duckdb.DuckDBPyConnection, path: Path, params: dict[str, Any] | None = None
) -> None:
    """Set each param as a DuckDB variable, then execute every statement in `path`."""
    _set_vars(con, params)
    log.info("run %s", Path(path).name)
    con.execute(Path(path).read_text(encoding="utf-8"))


def query_sql_file(
    con: duckdb.DuckDBPyConnection, path: Path, params: dict[str, Any] | None = None
) -> pd.DataFrame:
    """Like run_sql_file, but for a single SELECT: returns a pandas DataFrame."""
    _set_vars(con, params)
    return con.execute(Path(path).read_text(encoding="utf-8")).df()
