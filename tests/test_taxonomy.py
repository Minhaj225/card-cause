from __future__ import annotations

import pytest
import yaml

from rca.taxonomy import TAXONOMY_MD, build, parse

MD = """# T
**Status: {status}**

## RC-01 · First
**Definition:** one.
**Include:** a.
**Exclude:** b.

## RC-02 · Other / insufficient information
**Definition:** two.

---
## Changelog
"""


def test_parse_blocks():
    cats = parse(MD.format(status="DRAFT"))
    assert [c["key"] for c in cats] == ["RC-01", "RC-02"]
    assert cats[0] == {
        "key": "RC-01",
        "label": "First",
        "definition": "one.",
        "include": "a.",
        "exclude": "b.",
    }


def test_build_refuses_unapproved(tmp_path):
    md = tmp_path / "t.md"
    md.write_text(MD.format(status="DRAFT (v0.1)"))
    with pytest.raises(PermissionError):
        build(md, tmp_path / "c.yaml")
    assert not (tmp_path / "c.yaml").exists()


def test_build_approved_writes_yaml(tmp_path):
    md = tmp_path / "t.md"
    md.write_text(MD.format(status="APPROVED by Minhaj"))
    build(md, tmp_path / "c.yaml")
    cats = yaml.safe_load((tmp_path / "c.yaml").read_text())["categories"]
    assert len(cats) == 2


def test_repo_taxonomy_parses():
    cats = parse(TAXONOMY_MD.read_text(encoding="utf-8"))
    assert 10 <= len(cats) <= 12
    assert cats[-1]["label"].startswith("Other")
