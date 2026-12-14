"""Smoke test (PLAN §9 Day 2): one batch of 5 READING-PACK rows per provider.

Checks that keys, the request format, the JSON schema and token counting work end to
end. It never touches gold rows, and its labels are not cached anywhere: they only go to
reports/metrics/smoke_test.json for inspection. Until the taxonomy is approved it uses
the draft taxonomy.md, and the output records that.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from datetime import UTC, datetime

import duckdb

from rca.config import load_settings, project_path
from rca.llm.client import LLMClient, LLMError
from rca.llm.prompt import build_schema, check_batch, system_text, user_text
from rca.sampling import _context, current_draw
from rca.taxonomy import TAXONOMY_MD, parse

log = logging.getLogger(__name__)
N_ROWS = 5


def run(providers: list[str] | None = None, version: str = "v1") -> dict:
    s = load_settings()
    llm = s["llm"]
    pairs = {llm["provider"]: llm["model"], llm["fallback_provider"]: llm["fallback_model"]}
    providers = providers or list(pairs)

    md = TAXONOMY_MD.read_text(encoding="utf-8")
    status = re.search(r"^\*\*Status:\s*(.+?)\*\*", md, re.M)
    cats = parse(md)
    keys = [c["key"] for c in cats]

    with duckdb.connect(str(project_path("db")), read_only=True) as con:
        d = current_draw(con)
        ids = d.reading_pack[:N_ROWS]
        assert not set(ids) & set(d.dev + d.test), "smoke rows must not be gold rows"
        rows = _context(con, ids).to_dict("records")

    system, user = system_text(version, cats), user_text(rows)
    schema = build_schema(cats)
    report: dict = {
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "prompt_version": version,
        "taxonomy_status": status.group(1) if status else "unknown",
        "rows": [str(i) for i in ids],
        "source": "reading pack (not gold)",
        "results": {},
    }
    for p in providers:
        entry: dict = {"model": pairs[p]}
        try:
            c = LLMClient(p, pairs[p]).complete(
                system, user, schema, prompt_version=version, purpose="smoke", n_items=len(ids)
            )
            chk = check_batch(c.text, [str(i) for i in ids], keys)
            entry |= {
                "ok": chk.ok,
                "missing": chk.missing,
                "extra": chk.extra,
                "invalid": chk.invalid,
                "labels": {k: v["root_cause"] for k, v in chk.labels.items()},
                "secondary": {k: v["secondary_root_cause"] for k, v in chk.labels.items()},
                "usage": vars(c.usage),
                "latency_ms": c.latency_ms,
            }
        except (LLMError, ValueError) as e:
            entry |= {"ok": False, "error": str(e)}
        log.info("%s %s: %s", p, pairs[p], "ok" if entry.get("ok") else entry)
        report["results"][p] = entry

    out = project_path("metrics_dir") / "smoke_test.json"
    if out.exists():  # keep other providers' last result (one provider per run is common)
        prev = json.loads(out.read_text(encoding="utf-8"))
        if prev.get("rows") == report["rows"]:
            report["results"] = prev.get("results", {}) | report["results"]
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    log.info("wrote %s", out)
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description="LLM smoke test on 5 reading-pack rows")
    ap.add_argument("--provider", action="append", help="gemini and/or groq (default: both)")
    run(ap.parse_args().provider)


if __name__ == "__main__":
    main()
