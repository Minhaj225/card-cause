"""Validation metrics for one labelling run against the gold reference labels (PLAN §11).

D-24/D-10: the gold labels are 197 by Claude and 3 by Minhaj, so every number here is
AGREEMENT WITH THE REFERENCE LABELS, not accuracy against a human benchmark. The JSON
output says so in its `reference` field.

Output: reports/metrics/validation_<version>_<split>_<run>.json (the only source for these
numbers in the README), a confusion-matrix PNG, and for the dev split an error list for
error analysis. Test-split validation needs --confirm-test and is appended to
reports/metrics/test_runs.jsonl, so the number of looks at test is visible.

Metrics are implemented directly (numpy) rather than via scikit-learn, so each formula is
visible and covered by a hand-computed test.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from rca.classify import append_test_run, evidence_found_loose
from rca.config import ROOT, load_settings, project_path
from rca.gold_store import CANDIDATES, OUTPUTS, load_categories

log = logging.getLogger(__name__)

REFERENCE_NOTE = (
    "Gold labels: 197 by Claude, 3 by Minhaj (D-24). Metrics measure agreement with these "
    "reference labels, not accuracy against a human benchmark."
)
N_BOOT = 2000


# ---------------------------------------------------------------- metrics (pure)


def confusion(y_true: Sequence[str], y_pred: Sequence[str], labels: list[str]) -> np.ndarray:
    """Counts; rows = reference label, columns = predicted label."""
    idx = {k: i for i, k in enumerate(labels)}
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    for t, p in zip(y_true, y_pred, strict=True):
        cm[idx[t], idx[p]] += 1
    return cm


def class_labels(y_true: Sequence[str], y_pred: Sequence[str], order: list[str]) -> list[str]:
    """Classes that occur in the reference or the predictions, in taxonomy order.

    A class absent from both has undefined F1, so (as in scikit-learn's default) it is left
    out of the macro average.
    """
    present = set(y_true) | set(y_pred)
    return [k for k in order if k in present] + sorted(present - set(order))


def per_class(cm: np.ndarray, labels: list[str]) -> dict[str, dict[str, float]]:
    out = {}
    for i, k in enumerate(labels):
        tp = cm[i, i]
        pred, sup = cm[:, i].sum(), cm[i, :].sum()
        p = tp / pred if pred else 0.0
        r = tp / sup if sup else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        out[k] = {"precision": p, "recall": r, "f1": f, "support": int(sup), "predicted": int(pred)}
    return out


def accuracy(y_true: Sequence[str], y_pred: Sequence[str]) -> float:
    return float(np.mean([t == p for t, p in zip(y_true, y_pred, strict=True)]))


def macro_f1(y_true: Sequence[str], y_pred: Sequence[str], order: list[str]) -> float:
    labels = class_labels(y_true, y_pred, order)
    pc = per_class(confusion(y_true, y_pred, labels), labels)
    return float(np.mean([v["f1"] for v in pc.values()]))


def weighted_f1(y_true: Sequence[str], y_pred: Sequence[str], order: list[str]) -> float:
    labels = class_labels(y_true, y_pred, order)
    pc = per_class(confusion(y_true, y_pred, labels), labels)
    n = sum(v["support"] for v in pc.values())
    return float(sum(v["f1"] * v["support"] for v in pc.values()) / n)


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """κ = (p_o − p_e) / (1 − p_e); p_e from the two raters' marginal distributions."""
    labels = sorted(set(a) | set(b))
    cm = confusion(a, b, labels)
    n = cm.sum()
    po = np.trace(cm) / n
    pe = float((cm.sum(axis=1) * cm.sum(axis=0)).sum()) / n**2
    return float((po - pe) / (1 - pe)) if pe < 1 else 1.0


def bootstrap_ci(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    stat: Callable[[list[str], list[str]], float],
    n_boot: int = N_BOOT,
    seed: int = 42,
) -> tuple[float, float]:
    """95% percentile interval from resampling complaints with replacement."""
    rng = np.random.default_rng(seed)
    t, p = np.asarray(y_true), np.asarray(y_pred)
    vals = []
    for _ in range(n_boot):
        i = rng.integers(0, len(t), len(t))
        vals.append(stat(list(t[i]), list(p[i])))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def issue_baseline(train: pd.DataFrame, test: pd.DataFrame) -> list[str]:
    """Trivial baseline (§11): CFPB issue → most common reference root cause on dev."""
    overall = train.root_cause.value_counts().idxmax()
    mode = train.groupby("issue").root_cause.agg(lambda s: s.value_counts().idxmax())
    return [mode.get(i, overall) for i in test.issue]


# ---------------------------------------------------------------- data


def load_gold(split: str) -> pd.DataFrame:
    g = pd.read_csv(OUTPUTS["primary"])
    ctx = pd.read_csv(CANDIDATES)[["complaint_id", "issue", "narrative"]]
    g = g.merge(ctx, on="complaint_id", how="left")
    return g if split == "all" else g[g.split == split].reset_index(drop=True)


def load_run(con: duckdb.DuckDBPyConnection, version: str, model: str, run_id: str) -> pd.DataFrame:
    return con.execute(
        "SELECT * FROM core.labels WHERE prompt_version = ? AND model = ? AND run_id = ?",
        [version, model, run_id],
    ).df()


def usage_stats(run: pd.DataFrame) -> dict[str, Any]:
    """Requests, tokens and latency per request, from the label cache (one row per batch)."""
    b = run.dropna(subset=["request_input_tokens"]).drop_duplicates("batch_id")
    if b.empty:
        return {}
    tok = b.request_input_tokens + b.request_output_tokens
    return {
        "requests_with_answer": int(len(b)),
        "input_tokens": int(b.request_input_tokens.sum()),
        "output_tokens": int(b.request_output_tokens.sum()),
        "tokens_per_request_mean": float(tok.mean()),
        "tokens_per_complaint": float(tok.sum() / max(1, (run.status == "ok").sum())),
        "latency_ms_p50": float(b.latency_ms.median()),
        "latency_ms_p95": float(b.latency_ms.quantile(0.95)),
    }


# ---------------------------------------------------------------- report


def evaluate(
    gold: pd.DataFrame, run: pd.DataFrame, order: list[str], dev: pd.DataFrame | None = None
) -> dict[str, Any]:
    ok = run[run.status == "ok"][["complaint_id", "root_cause", "secondary_root_cause",
                                  "evidence_span", "evidence_found"]]  # fmt: skip
    m = gold.merge(ok, on="complaint_id", how="left", suffixes=("_gold", "_pred"))
    have = m.root_cause_pred.notna()
    y_t, y_p = list(m.root_cause_gold[have]), list(m.root_cause_pred[have])
    labels = class_labels(y_t, y_p, order)
    cm = confusion(y_t, y_p, labels)

    def mf1(t: list[str], p: list[str]) -> float:
        return macro_f1(t, p, order)

    acc, f1 = accuracy(y_t, y_p), mf1(y_t, y_p)
    out: dict[str, Any] = {
        "reference": REFERENCE_NOTE,
        "n_gold": int(len(m)),
        "n_labelled_ok": int(have.sum()),
        "coverage": float(have.mean()),
        "status_counts": {k: int(v) for k, v in run.status.value_counts().items()},
        "accuracy": acc,
        "accuracy_ci95": bootstrap_ci(y_t, y_p, accuracy),
        "macro_f1": f1,
        "macro_f1_ci95": bootstrap_ci(y_t, y_p, mf1),
        "weighted_f1": weighted_f1(y_t, y_p, order),
        "cohen_kappa": cohen_kappa(y_t, y_p),
        "per_class": per_class(cm, labels),
        "confusion": {"labels": labels, "counts": cm.tolist()},
        "evidence_not_found_rate": float(1 - m.evidence_found[have].astype(bool).mean()),
        # D-28: loose match (case, " 's", markdown); the README's hallucination indicator
        "evidence_not_found_rate_loose": float(
            1
            - pd.Series(
                [
                    evidence_found_loose(e, n)
                    for e, n in zip(m.evidence_span[have], m.narrative[have], strict=True)
                ],
                dtype=bool,
            ).mean()
        ),
        "secondary_match_rate": float(
            (m.root_cause_pred[have] == m.secondary_root_cause_gold[have]).mean()
        ),
    }
    if dev is not None:  # baseline learned on dev, scored on this (test) split
        base = issue_baseline(dev, m[have])
        out["baseline_issue_mode"] = {
            "accuracy": accuracy(y_t, base),
            "macro_f1": mf1(y_t, base),
        }
    return out


def run_agreement(a: pd.DataFrame, b: pd.DataFrame) -> dict[str, Any]:
    """Run-to-run agreement (D-22) or batch-size agreement (D-17) on common ok rows."""
    x = a[a.status == "ok"].merge(b[b.status == "ok"], on="complaint_id", suffixes=("_a", "_b"))
    if x.empty:
        return {"n": 0}
    return {
        "n": int(len(x)),
        "agreement": accuracy(list(x.root_cause_a), list(x.root_cause_b)),
        "cohen_kappa": cohen_kappa(list(x.root_cause_a), list(x.root_cause_b)),
    }


def plot_confusion(cm: np.ndarray, labels: list[str], title: str, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = cm.sum(axis=1, keepdims=True)
    norm = np.divide(cm, rows, out=np.zeros_like(cm, dtype=float), where=rows > 0)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j]:
                ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                        color="white" if norm[i, j] > 0.5 else "black", fontsize=9)  # fmt: skip
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Predicted (LLM)")
    ax.set_ylabel("Reference label (D-24: Claude 197 / Minhaj 3)")
    ax.set_title(title + "\ncounts; shading = row share", fontsize=10)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_errors(gold: pd.DataFrame, run: pd.DataFrame, path: Path, title: str) -> int:
    """Markdown list of every disagreement (dev only) for error analysis."""
    ok = run[run.status == "ok"]
    m = gold.merge(ok, on="complaint_id", suffixes=("_gold", "_pred"))
    err = m[m.root_cause_gold != m.root_cause_pred].sort_values(
        ["root_cause_gold", "root_cause_pred"]
    )
    lines = [f"# {title}", "", REFERENCE_NOTE, "", f"{len(err)} disagreements of {len(m)}.", ""]
    for r in err.itertuples():
        exc = " ".join(str(r.narrative).split())
        exc = exc[:700] + (" …" if len(exc) > 700 else "")
        lines += [
            f"## {r.complaint_id} — reference {r.root_cause_gold}"
            f"{' (+' + r.secondary_root_cause_gold + ')' if isinstance(r.secondary_root_cause_gold, str) else ''}"  # noqa: E501
            f" · predicted {r.root_cause_pred}"
            f"{' (+' + r.secondary_root_cause_pred + ')' if isinstance(r.secondary_root_cause_pred, str) else ''}",  # noqa: E501
            "",
            f"- Issue: {r.issue}",
            f"- Reference note: {r.labeller_notes if isinstance(r.labeller_notes, str) else ''}",
            f"- Evidence ({'found' if r.evidence_found else 'NOT found'}): {r.evidence_span}",
            f"- Narrative: {exc}",
            "- Cause: _(taxonomy ambiguity / prompt gap / ambiguous narrative / "
            "reference-label error)_",
            "",
        ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return len(err)


def _round(x: Any) -> Any:
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [_round(v) for v in x]
    return x


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    s = load_settings()
    llm = s["llm"]
    ap = argparse.ArgumentParser(description="Validate a labelling run against the gold set")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--prompt", default=llm.get("prompt_version") or "v1")
    ap.add_argument("--batch-size", type=int, default=int(llm["batch_size"]))
    ap.add_argument("--run-id", default=None, help="default: <split>-b<batch>")
    ap.add_argument("--model", default=llm["model"])
    ap.add_argument("--vs", action="append", default=[], help="other run_id(s) to compare")
    ap.add_argument("--confirm-test", action="store_true")
    a = ap.parse_args(argv)
    if a.split == "test" and not a.confirm_test:
        log.error("test split refused: look at test once per frozen prompt version")
        return 2
    run_id = a.run_id or f"{a.split}-b{a.batch_size}"
    order = [c["key"] for c in load_categories()]

    with duckdb.connect(str(project_path("db")), read_only=True) as con:
        run = load_run(con, a.prompt, a.model, run_id)
        others = {v: load_run(con, a.prompt, a.model, v) for v in a.vs}
    gold = load_gold(a.split)
    run = run[run.complaint_id.isin(gold.complaint_id)]
    if run.empty:
        log.error("no labels for %s / %s / %s on %s", a.prompt, a.model, run_id, a.split)
        return 1

    res = evaluate(gold, run, order, load_gold("dev") if a.split == "test" else None)
    res = {
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "prompt_version": a.prompt, "model": a.model, "run_id": run_id, "split": a.split,
        "batch_size": int(run.batch_size.max()),
    } | res | {"usage": usage_stats(run)}  # fmt: skip
    if others:
        res["vs_runs"] = {k: run_agreement(run, v) for k, v in others.items()}
    res = _round(res)

    tag = f"{a.prompt}_{a.split}_{run_id}"
    out = project_path("metrics_dir") / f"validation_{tag}.json"
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    plot_confusion(
        np.array(res["confusion"]["counts"]), res["confusion"]["labels"],
        f"{a.prompt} · {a.split} · {run_id} (n={res['n_labelled_ok']})",
        project_path("figures_dir") / f"06_confusion_{tag}.png",
    )  # fmt: skip
    if a.split == "dev":
        n = write_errors(gold, run, ROOT / "reports" / "error_analysis" / f"{tag}.md",
                         f"Dev disagreements: {tag}")  # fmt: skip
        log.info("%d dev disagreements listed", n)
    else:
        append_test_run({
            "ts_utc": res["generated_utc"], "event": "validate", "prompt_version": a.prompt,
            "model": a.model, "run_id": run_id, "accuracy": res["accuracy"],
            "macro_f1": res["macro_f1"], "cohen_kappa": res["cohen_kappa"],
            "n": res["n_labelled_ok"],
        })  # fmt: skip
    log.info("wrote %s: accuracy %s, macro-F1 %s, κ %s, coverage %s", out.name,
             res["accuracy"], res["macro_f1"], res["cohen_kappa"], res["coverage"])  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
