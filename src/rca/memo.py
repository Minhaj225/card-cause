"""Build the one-page decision memo (PLAN §14.1, D-15).

Writes reports/metrics/memo_numbers.json from the marts, fills the placeholders in
reports/memo.template.md, and renders reports/memo.md to reports/memo.pdf (pandoc + xelatex).
A placeholder looks like {{memo.root_causes.RC-02.share|pct1}}; each filled number is followed
by an HTML comment naming its source, which pandoc drops from the PDF. No LLM calls.
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import duckdb

from rca.config import ROOT, project_path
from rca.sql_runner import query_sql_file

log = logging.getLogger(__name__)

SQL_DIR = ROOT / "sql" / "memo"
METRICS_DIR = ROOT / "reports" / "metrics"
TEMPLATE = ROOT / "reports" / "memo.template.md"
MEMO_MD = ROOT / "reports" / "memo.md"
MEMO_PDF = ROOT / "reports" / "memo.pdf"
# placeholder prefix -> metrics file
SOURCES = {
    "memo": "memo_numbers.json",
    "spike": "spike_rca.json",
    "marts": "marts_summary.json",
    "test": "validation_v2_test_test-b40.json",
}
FORMATS = {
    "int": lambda v: f"{v:,.0f}",
    "pct1": lambda v: f"{v:.1%}",
    "dec2": lambda v: f"{v:.2f}",
}
PLACEHOLDER = re.compile(r"\{\{\s*([^|{}]+?)\s*\|\s*(\w+)\s*\}\}")


def memo_numbers(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Figures the memo needs that no other metrics file holds."""
    causes = query_sql_file(con, SQL_DIR / "01_root_cause_trend.sql")
    exact = query_sql_file(con, SQL_DIR / "02_exact_counts.sql")
    by_issuer = query_sql_file(con, SQL_DIR / "03_dispute_growth_by_issuer.sql")
    gaps = query_sql_file(con, SQL_DIR / "04_benchmark_gaps.sql")
    named = by_issuer[by_issuer.company_group != "All other"]
    return {
        "scope": "issuer stream, full months; est_* and shares are weighted sample estimates",
        "root_causes": {r.pop("root_cause"): r for r in causes.to_dict("records")},
        "exact_counts": exact.to_dict("records")[0],
        "dispute_growth": {
            "named_issuers": len(named),
            "named_issuers_growing": int((named.yoy_l12m_pct > 0).sum()),
            "by_issuer": by_issuer.to_dict("records"),
        },
        "benchmark_top_gaps": gaps.to_dict("records"),
    }


def lookup(data: Any, path: str) -> Any:
    """Follow a dotted path; list items are addressed by index."""
    for part in path.split("."):
        data = data[int(part)] if isinstance(data, list) else data[part]
    return data


def fill(template: str, sources: dict[str, Any]) -> str:
    """Replace every placeholder with its number and a source comment."""

    def sub(m: re.Match[str]) -> str:
        prefix, path = m.group(1).split(".", 1)
        value = FORMATS[m.group(2)](lookup(sources[prefix], path))
        return f"{value}<!-- {SOURCES[prefix]}: {path} -->"

    return PLACEHOLDER.sub(sub, template)


def render_pdf(md: Path, pdf: Path) -> int:
    """Render with pandoc and return the page count."""
    subprocess.run(["pandoc", str(md), "-o", str(pdf), "--pdf-engine=xelatex"], check=True)
    info = subprocess.run(["pdfinfo", str(pdf)], check=True, capture_output=True, text=True)
    return int(re.search(r"^Pages:\s+(\d+)", info.stdout, re.M).group(1))


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with duckdb.connect(str(project_path("db")), read_only=True) as con:
        numbers = memo_numbers(con)
    (METRICS_DIR / SOURCES["memo"]).write_text(json.dumps(numbers, indent=2) + "\n", "utf-8")
    sources = {k: json.loads((METRICS_DIR / f).read_text("utf-8")) for k, f in SOURCES.items()}
    MEMO_MD.write_text(fill(TEMPLATE.read_text("utf-8"), sources), "utf-8")
    pages = render_pdf(MEMO_MD, MEMO_PDF)
    if pages != 1:
        log.error("memo.pdf has %d pages; it must fit on one", pages)
        return 1
    log.info("memo written: %s", MEMO_PDF)
    return 0


if __name__ == "__main__":
    sys.exit(main())
