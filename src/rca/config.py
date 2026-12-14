"""Load config/settings.yaml and resolve project paths.

Every module reads settings through `load_settings()` so that nothing (paths, window,
product labels, model, limits) is hard-coded in the code.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
SETTINGS_PATH = ROOT / "config" / "settings.yaml"


@lru_cache(maxsize=1)
def load_settings(path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Return the parsed settings.yaml as a dict."""
    with open(path or SETTINGS_PATH, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def project_path(key: str) -> Path:
    """Absolute path for an entry under `paths:` in settings.yaml."""
    return ROOT / load_settings()["paths"][key]


def export_files() -> dict[int, str]:
    """Archive export number -> ZIP file name, from settings.yaml."""
    return {int(k): v for k, v in load_settings()["source"]["exports"].items()}
