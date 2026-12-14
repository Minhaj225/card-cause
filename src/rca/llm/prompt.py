"""Build the labelling prompt and check the model's batched answer.

The prompt carries only public data (§2.2): complaint id, the consumer's product/issue
choice, the redacted CFPB narrative and the taxonomy. No company name, file path or env
value is ever put in a request.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from rca.config import ROOT

PROMPTS_DIR = ROOT / "prompts"
NONE_KEY = "NONE"


def load_template(version: str, prompts_dir: Path = PROMPTS_DIR) -> str:
    return (prompts_dir / f"prompt_{version}.txt").read_text(encoding="utf-8")


def render_categories(categories: list[dict[str, str]]) -> str:
    lines = []
    for c in categories:
        line = f"- {c['key']} · {c['label']}: {c['definition']}"
        if c.get("include"):
            line += f" Include: {c['include']}"
        if c.get("exclude"):
            line += f" Exclude: {c['exclude']}"
        lines.append(line)
    return "\n".join(lines)


def system_text(version: str, categories: list[dict[str, str]]) -> str:
    return load_template(version).replace("{categories}", render_categories(categories))


def user_text(rows: list[dict[str, Any]]) -> str:
    """JSON array of complaints. Only the whitelisted public fields are sent."""
    items = [
        {
            "id": str(r["complaint_id"]),
            "product": r.get("sub_product") or "Credit card",
            "issue": " — ".join(x for x in (r.get("issue"), r.get("sub_issue")) if x),
            "narrative": r["narrative"],
        }
        for r in rows
    ]
    return json.dumps(items, ensure_ascii=False)


def build_schema(categories: list[dict[str, str]], prompts_dir: Path = PROMPTS_DIR) -> dict:
    schema = json.loads((prompts_dir / "schema.json").read_text(encoding="utf-8"))
    schema.pop("$comment", None)
    keys = [c["key"] for c in categories]
    props = schema["properties"]["results"]["items"]["properties"]
    props["root_cause"]["enum"] = keys
    props["secondary_root_cause"]["enum"] = keys + [NONE_KEY]
    return schema


def strip_keys(schema: Any, drop: set[str]) -> Any:
    """Copy of a JSON schema without the given keywords (for providers that reject them)."""
    if isinstance(schema, dict):
        return {k: strip_keys(v, drop) for k, v in schema.items() if k not in drop}
    if isinstance(schema, list):
        return [strip_keys(v, drop) for v in schema]
    return copy.deepcopy(schema)


@dataclass
class BatchCheck:
    """Outcome of checking one batched answer against the ids that were sent."""

    labels: dict[str, dict[str, str]] = field(default_factory=dict)  # id -> result
    missing: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    invalid: dict[str, str] = field(default_factory=dict)  # id -> reason

    @property
    def ok(self) -> bool:
        return not (self.missing or self.extra or self.invalid)


def check_batch(raw: str, sent_ids: list[str], keys: list[str]) -> BatchCheck:
    """Parse the model's JSON and keep only results that are well-formed.

    Raises ValueError if the text is not the expected JSON object at all; otherwise the
    caller decides what to do with missing/extra/invalid ids (D-17: retry those ids).
    """
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"response is not JSON: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise ValueError("response has no 'results' list")

    sent = [str(i) for i in sent_ids]
    out = BatchCheck()
    seen: set[str] = set()
    for item in data["results"]:
        rid = str(item.get("id", "")) if isinstance(item, dict) else ""
        if rid not in sent:
            out.extra.append(rid)
            continue
        if rid in seen:
            out.invalid[rid] = "duplicate id"
            out.labels.pop(rid, None)
            continue
        seen.add(rid)
        rc, sec = item.get("root_cause"), item.get("secondary_root_cause", NONE_KEY)
        if rc not in keys:
            out.invalid[rid] = f"root_cause not in taxonomy: {rc!r}"
        elif sec not in keys + [NONE_KEY]:
            out.invalid[rid] = f"secondary_root_cause not in taxonomy: {sec!r}"
        elif sec == rc:
            out.invalid[rid] = "secondary equals primary"
        else:
            out.labels[rid] = {
                "root_cause": rc,
                "secondary_root_cause": None if sec == NONE_KEY else sec,
                "evidence": str(item.get("evidence", "")),
            }
    out.missing = [i for i in sent if i not in seen]
    return out
