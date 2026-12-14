"""Metrics on a hand-computed toy example (PLAN §17)."""

from __future__ import annotations

import pandas as pd
import pytest

from rca.validate import (
    accuracy,
    bootstrap_ci,
    class_labels,
    cohen_kappa,
    confusion,
    issue_baseline,
    macro_f1,
    main,
    per_class,
    run_agreement,
    weighted_f1,
)

ORDER = ["A", "B", "C"]
# reference vs predicted, 6 items
T = ["A", "A", "A", "B", "B", "C"]
P = ["A", "A", "B", "B", "C", "C"]


def test_confusion_and_per_class():
    cm = confusion(T, P, ORDER)
    assert cm.tolist() == [[2, 1, 0], [0, 1, 1], [0, 0, 1]]
    pc = per_class(cm, ORDER)
    # A: P=2/2, R=2/3 → F1=0.8 ; B: P=1/2, R=1/2 → 0.5 ; C: P=1/2, R=1 → 2/3
    assert pc["A"]["precision"] == 1 and pc["A"]["recall"] == pytest.approx(2 / 3)
    assert pc["A"]["f1"] == pytest.approx(0.8)
    assert pc["B"]["f1"] == pytest.approx(0.5)
    assert pc["C"]["f1"] == pytest.approx(2 / 3)


def test_headline_metrics():
    assert accuracy(T, P) == pytest.approx(4 / 6)
    assert macro_f1(T, P, ORDER) == pytest.approx((0.8 + 0.5 + 2 / 3) / 3)
    assert weighted_f1(T, P, ORDER) == pytest.approx((0.8 * 3 + 0.5 * 2 + 2 / 3) / 6)


def test_kappa_hand_computed():
    # p_o = 4/6; marginals ref (3,2,1), pred (2,2,2): p_e = (6+4+2)/36 = 1/3
    # κ = (2/3 − 1/3) / (1 − 1/3) = 0.5
    assert cohen_kappa(T, P) == pytest.approx(0.5)
    assert cohen_kappa(T, T) == 1.0


def test_absent_class_left_out_of_macro():
    assert class_labels(["A", "B"], ["A", "B"], ORDER) == ["A", "B"]
    assert macro_f1(["A", "B"], ["A", "B"], ORDER) == 1.0


def test_bootstrap_ci_deterministic_and_brackets():
    lo, hi = bootstrap_ci(T * 10, P * 10, accuracy, n_boot=500)
    assert (lo, hi) == bootstrap_ci(T * 10, P * 10, accuracy, n_boot=500)
    assert lo < 4 / 6 < hi


def test_issue_baseline():
    dev = pd.DataFrame({"issue": ["x", "x", "x", "y"], "root_cause": ["A", "A", "B", "C"]})
    test = pd.DataFrame({"issue": ["x", "y", "z"]})
    assert issue_baseline(dev, test) == ["A", "C", "A"]


def test_run_agreement():
    a = pd.DataFrame({"complaint_id": [1, 2, 3], "status": "ok", "root_cause": ["A", "B", "C"]})
    b = pd.DataFrame({"complaint_id": [1, 2, 3], "status": ["ok", "ok", "api_error"],
                      "root_cause": ["A", "C", "C"]})  # fmt: skip
    r = run_agreement(a, b)
    assert r["n"] == 2 and r["agreement"] == 0.5


def test_test_split_refused_without_flag():
    assert main(["--split", "test"]) == 2
