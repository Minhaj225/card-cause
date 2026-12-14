"""Storage for hand labels (D-08, D-11). Used by the Streamlit app; no UI code here.

- Candidates: labels/gold_candidates.csv (from `make gold-sample`).
- Primary labels: labels/gold_set.csv. Re-label round: labels/relabel_30.csv (30 dev rows,
  labelled blind; the app never shows the primary labels in that mode).
- Every save rewrites the whole CSV through a temp file + rename, so a crash never leaves a
  half-written file. Saving a complaint again replaces its earlier label.
- Categories come from taxonomy/categories.yaml (written once Minhaj approves the taxonomy).
"""

from __future__ import annotations

import os
import random
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from rca.config import ROOT

LABEL_COLUMNS = [
    "complaint_id",
    "split",
    "root_cause",
    "secondary_root_cause",
    "labeller_notes",
    "labelled_at",
    "label_round",
    "labeller",  # D-24: who made the label (minhaj via the app, or claude)
]
CANDIDATES = ROOT / "labels" / "gold_candidates.csv"
CATEGORIES = ROOT / "taxonomy" / "categories.yaml"
OUTPUTS = {
    "primary": ROOT / "labels" / "gold_set.csv",
    "relabel": ROOT / "labels" / "relabel_30.csv",
}


def load_categories(path: Path = CATEGORIES) -> list[dict[str, str]]:
    """Approved taxonomy categories: list of {key, label, definition}."""
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: the taxonomy must be approved first (D-09)")
    cats = yaml.safe_load(path.read_text(encoding="utf-8"))["categories"]
    keys = [c["key"] for c in cats]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate category keys in taxonomy")
    return cats


def load_queue(round_: str, candidates: Path = CANDIDATES, seed: int = 42, n_relabel: int = 30):
    """Rows to label, in a fixed shuffled order (so dev/test are interleaved and the
    split is not visible). The relabel round uses `n_relabel` random dev rows."""
    df = pd.read_csv(candidates)
    if round_ == "relabel":
        dev_ids = sorted(df.loc[df.split == "dev", "complaint_id"])
        pick = set(random.Random(seed).sample(dev_ids, n_relabel))
        df = df[df.complaint_id.isin(pick)]
    order = sorted(df.complaint_id)
    random.Random(seed + 1).shuffle(order)
    return df.set_index("complaint_id").loc[order].reset_index()


def load_labels(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=LABEL_COLUMNS)
    df = pd.read_csv(path, dtype={"secondary_root_cause": "string", "labeller_notes": "string"})
    if "labeller" not in df.columns:  # files written before D-24 came only from the app
        df["labeller"] = "minhaj"
    return df


def save_label(
    path: Path,
    complaint_id: int,
    split: str,
    root_cause: str,
    secondary: str | None,
    notes: str,
    round_: str,
    labeller: str = "minhaj",
) -> pd.DataFrame:
    """Insert or replace one label and write the CSV atomically. Returns the new table."""
    if not root_cause:
        raise ValueError("root_cause is required")
    if secondary == root_cause:
        raise ValueError("secondary root cause must differ from the primary")
    df = load_labels(path)
    df = df[df.complaint_id != complaint_id]
    row = {
        "complaint_id": complaint_id,
        "split": split,
        "root_cause": root_cause,
        "secondary_root_cause": secondary or "",
        "labeller_notes": (notes or "").strip(),
        "labelled_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "label_round": round_,
        "labeller": labeller,
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True).sort_values("complaint_id")
    tmp = path.with_suffix(".tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    df[LABEL_COLUMNS].to_csv(tmp, index=False)
    os.replace(tmp, path)
    return df
