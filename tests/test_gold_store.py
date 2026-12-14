"""Tests for the hand-label store behind the Streamlit app (D-11)."""

from __future__ import annotations

import pandas as pd
import pytest

from rca import gold_store as gs


@pytest.fixture
def candidates(tmp_path):
    path = tmp_path / "cand.csv"
    pd.DataFrame(
        {
            "complaint_id": range(1, 201),
            "split": ["dev"] * 80 + ["test"] * 120,
            "narrative": ["x"] * 200,
        }
    ).to_csv(path, index=False)
    return path


def test_queue_is_fixed_and_interleaved(candidates):
    a = gs.load_queue("primary", candidates)
    b = gs.load_queue("primary", candidates)
    assert list(a.complaint_id) == list(b.complaint_id)
    assert len(a) == 200
    assert set(a.split.head(20)) == {"dev", "test"}  # split not visible from the order


def test_relabel_queue_is_30_dev_rows(candidates):
    q = gs.load_queue("relabel", candidates)
    assert len(q) == 30 and set(q.split) == {"dev"}


def test_save_inserts_and_replaces(tmp_path):
    out = tmp_path / "gold.csv"
    gs.save_label(out, 5, "dev", "a", None, " note ", "primary")
    gs.save_label(out, 3, "test", "b", "a", "", "primary")
    df = gs.save_label(out, 5, "dev", "c", None, "", "primary")
    assert list(df.complaint_id) == [3, 5]
    saved = pd.read_csv(out)
    assert saved.loc[saved.complaint_id == 5, "root_cause"].item() == "c"
    assert list(saved.columns) == gs.LABEL_COLUMNS
    assert not out.with_suffix(".tmp").exists()


def test_save_validation(tmp_path):
    with pytest.raises(ValueError):
        gs.save_label(tmp_path / "g.csv", 1, "dev", "", None, "", "primary")
    with pytest.raises(ValueError):
        gs.save_label(tmp_path / "g.csv", 1, "dev", "a", "a", "", "primary")


def test_categories_required(tmp_path):
    with pytest.raises(FileNotFoundError):
        gs.load_categories(tmp_path / "none.yaml")
