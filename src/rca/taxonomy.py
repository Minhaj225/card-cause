"""Turn the approved taxonomy/taxonomy.md into taxonomy/categories.yaml.

taxonomy.md is the human-edited source of truth (D-09). The labelling app and the prompt
read categories.yaml, which this module derives from the markdown so the two never drift.
It refuses to run until the markdown's status line says APPROVED: approval is Minhaj's
decision gate, not something code can assume.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import yaml

from rca.config import ROOT

log = logging.getLogger(__name__)

TAXONOMY_MD = ROOT / "taxonomy" / "taxonomy.md"
CATEGORIES_YAML = ROOT / "taxonomy" / "categories.yaml"

_HEADING = re.compile(r"^## (RC-\d{2}) · (.+?)\s*$", re.M)
_FIELD = re.compile(r"^\*\*(Definition|Include|Exclude|Tie-break):\*\*\s*(.+?)\s*$", re.M)
_STATUS = re.compile(r"^\*\*Status:\s*APPROVED\b", re.M)


def parse(md: str) -> list[dict[str, str]]:
    """Category blocks from the markdown: key, label, definition, include, exclude."""
    heads = list(_HEADING.finditer(md))
    if not heads:
        raise ValueError("no '## RC-xx · Label' headings found")
    cats = []
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(md)
        block = md[h.end() : end].split("\n---", 1)[0]
        fields = {k.lower().replace("-", "_"): v for k, v in _FIELD.findall(block)}
        if "definition" not in fields:
            raise ValueError(f"{h.group(1)} has no **Definition:** line")
        cats.append(
            {
                "key": h.group(1),
                "label": h.group(2),
                "definition": fields["definition"],
                "include": fields.get("include", ""),
                "exclude": fields.get("exclude", ""),
            }
        )
    keys = [c["key"] for c in cats]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate RC keys")
    return cats


def build(md_path: Path = TAXONOMY_MD, out: Path = CATEGORIES_YAML) -> list[dict[str, str]]:
    md = md_path.read_text(encoding="utf-8")
    if not _STATUS.search(md):
        raise PermissionError(
            f"{md_path.name} is not marked '**Status: APPROVED' — taxonomy approval is a "
            "decision gate (PLAN §9 Day 2)"
        )
    cats = parse(md)
    header = "# Generated from taxonomy/taxonomy.md by `make taxonomy`. Do not edit by hand.\n"
    out.write_text(
        header + yaml.safe_dump({"categories": cats}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    log.info("wrote %s (%d categories)", out, len(cats))
    return cats


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    build()


if __name__ == "__main__":
    main()
