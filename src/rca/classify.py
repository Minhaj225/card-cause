"""Batch LLM labelling runner (PLAN §10, D-17, D-22, D-26).

What it does, in order:
1. Picks the complaints to label: a gold split (`gold`) or core.labelling_frame (`all`,
   D-07 option C: every narrative in the window, run_id 'main').
2. Skips every complaint that already has an 'ok' row in core.labels for the same
   (prompt_version, model, run_id) — the cache. Failed rows are retried on the next run.
3. Shuffles the rest with the project seed and cuts them into batches of `batch_size`.
   The order depends only on the seed, so two runs of the same split see identical batches
   (that isolates model randomness for the D-22 run-to-run κ).
4. Sends each batch through LLMClient (throttle, retries, daily-quota stop, token log).
5. Checks the answer: ID set (missing / extra / duplicate), taxonomy enums, and whether the
   evidence quote really occurs in the narrative (hallucination indicator).
6. Writes one row per complaint to core.labels. Items that fail inside a batch are retried
   once as single-item requests at the end of the run.

Safety rails: runs over 50 rows refuse to start without --confirm (and print the quota
estimate); the test split refuses without --confirm-test and every test run is appended to
reports/metrics/test_runs.jsonl; a daily-quota stop saves progress and exits 0; the `all`
run stops when schema / missing-ID errors exceed 2% of the items answered so far in the
whole run (D-32: counted from core.labels, so one bad batch at the start of a day cannot end
it). With `llm.target_ok_rows` set (D-07 option B), the `all` run stops once that many rows
are 'ok': rows are drawn in seeded random order, so the labelled rows are a simple random
sample; rows that failed in an earlier run go first, so failures do not drop out of it.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import math
import random
import re
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from rca.config import ROOT, load_settings, project_path
from rca.gold_store import OUTPUTS, load_categories
from rca.llm.client import LLMClient, LLMError, QuotaExhausted
from rca.llm.prompt import build_schema, check_batch, system_text, user_text
from rca.sampling import CONTEXT_COLUMNS
from rca.sql_runner import run_sql_file

log = logging.getLogger(__name__)

LABELS_SQL = ROOT / "sql" / "core" / "01_labels.sql"
FRAME_SQL = ROOT / "sql" / "core" / "02_labelling_frame.sql"
MAX_ERROR_RATE = 0.02  # PLAN §9 Day 3: stop if schema / missing-ID errors exceed 2%
MIN_ITEMS_FOR_RATE = 200  # do not judge the rate on the first few batches
CONFIRM_ROWS = 50  # PLAN §2.2: runs over 50 rows need an estimate and a "go"
LABEL_COLUMNS = [
    "complaint_id", "prompt_version", "provider", "model", "run_id", "batch_id",
    "batch_size", "position_in_batch", "root_cause", "secondary_root_cause", "confidence",
    "evidence_span", "evidence_found", "rationale", "request_input_tokens",
    "request_output_tokens", "latency_ms", "status", "error", "raw_response", "created_at",
]  # fmt: skip


# ---------------------------------------------------------------- pure helpers

_ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…)\s*")
_QUOTES = " \"'“”‘’"


def _norm(s: str) -> str:
    return " ".join(s.split())


def evidence_found(evidence: str, narrative: str) -> bool:
    """True if the quote occurs verbatim in the narrative after normalising whitespace.

    Wrapping quotes are ignored, and a quote shortened with "..." passes only if every
    piece occurs. Case is NOT ignored: the prompt asks for a verbatim copy.
    """
    nar = _norm(narrative or "")
    parts = [_norm(p).strip(_QUOTES) for p in _ELLIPSIS.split(_norm(evidence or ""))]
    parts = [p for p in parts if p]
    return bool(parts) and all(p in nar for p in parts)


_POSSESSIVE = re.compile(r"\s+'s\b")


def _loosen(s: str) -> str:
    return _POSSESSIVE.sub("'s", (s or "").replace("*", "")).lower()


def evidence_found_loose(evidence: str, narrative: str) -> bool:
    """D-28 loose match, reported beside the strict one: the same check after lower-casing,
    joining CFPB's tokenised possessive (" 's" -> "'s") and removing markdown `*`, in both
    the quote and the narrative. A changed word or number still fails."""
    return evidence_found(_loosen(evidence), _loosen(narrative))


def make_batches(ids: list[int], size: int, seed: int) -> list[list[int]]:
    """Deterministic shuffle (sorted first, then seeded), then fixed-size chunks."""
    order = sorted(ids)
    random.Random(seed).shuffle(order)
    return [order[i : i + size] for i in range(0, len(order), size)]


def est_request_tokens(system: str, user: str, n_items: int, cfg: dict[str, Any]) -> int:
    """Rough request size for the throttle and the TPM split (chars / ratio + output)."""
    cpt = float(cfg.get("est_chars_per_token", 4.0))
    per_item = int(cfg.get("est_output_tokens_per_item", 100))
    return int((len(system) + len(user)) / cpt) + n_items * per_item


def split_to_fit(
    batch: list[int], size_of: Callable[[list[int]], int], limit: int | None
) -> list[list[int]]:
    """Halve a batch until each part's estimated tokens fit under the per-minute limit."""
    if limit is None or len(batch) == 1 or size_of(batch) <= limit:
        return [batch]
    mid = len(batch) // 2
    return split_to_fit(batch[:mid], size_of, limit) + split_to_fit(batch[mid:], size_of, limit)


# ---------------------------------------------------------------- quota estimate


def measured_tokens_per_item(log_path: Path, provider: str, model: str) -> float | None:
    """Mean total tokens per complaint over successful requests in llm_runs.csv."""
    if not log_path.exists():
        return None
    per_item = []
    with open(log_path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["provider"] == provider and r["model"] == model and r["status"] == "ok":
                n, tok = int(r["n_items"] or 0), int(r["total_tokens"] or 0)
                if n and tok:
                    per_item.append(tok / n)
    return sum(per_item) / len(per_item) if per_item else None


def quota_estimate(
    n_rows: int, batch_size: int, tokens_per_item: float | None, limits: dict[str, Any]
) -> dict[str, Any]:
    """rows ÷ batch → requests; requests × measured tokens → tokens; days at RPD/TPD."""
    requests = math.ceil(n_rows / batch_size) if n_rows else 0
    tokens = round(n_rows * tokens_per_item) if tokens_per_item else None
    days = []
    if limits.get("rpd"):
        days.append(requests / limits["rpd"])
    if limits.get("tpd") and tokens:
        days.append(tokens / limits["tpd"])
    return {
        "rows": n_rows,
        "batch_size": batch_size,
        "requests": requests,
        "tokens_per_item_measured": round(tokens_per_item, 1) if tokens_per_item else None,
        "tokens_est": tokens,
        "limits": limits,
        "days_of_quota": math.ceil(max(days)) if days else None,
        "note": "excludes retries; RPD counts every attempt",
    }


# ---------------------------------------------------------------- runner


class ServiceDown(Exception):
    """A request failed after all client retries (5xx / dropped connections). The runner
    stops instead of spending the rest of the daily quota on an overloaded service; the
    failed rows stay as api_error and are picked up by the next run."""


@dataclass
class RunSpec:
    prompt_version: str
    run_id: str
    batch_size: int
    provider: str
    model: str


@dataclass
class RunSummary:
    pending: int = 0
    requests: int = 0
    statuses: Counter = field(default_factory=Counter)
    # "" finished | "quota" | "api_error" (service down) | "error_rate" | "target" (D-07 B)
    stopped: str = ""


class Runner:
    def __init__(
        self,
        con: duckdb.DuckDBPyConnection,
        spec: RunSpec,
        client: LLMClient,
        categories: list[dict[str, str]],
        cfg: dict[str, Any],
        seed: int,
        now: Callable[[], datetime] = lambda: datetime.now(UTC).replace(tzinfo=None),
        max_error_rate: float | None = None,
        target_ok: int | None = None,
    ):
        self.con, self.spec, self.client, self.cfg, self.seed, self.now = (
            con, spec, client, cfg, seed, now,
        )  # fmt: skip
        self.keys = [c["key"] for c in categories]
        self.system = system_text(spec.prompt_version, categories)
        self.schema = build_schema(categories)
        self.tpm = (cfg.get("limits") or {}).get(spec.provider, {}).get("tpm")
        self.summary = RunSummary()
        self.max_error_rate = max_error_rate
        self.target_ok = target_ok
        run_sql_file(con, LABELS_SQL)

    def status_counts(self) -> Counter:
        """Current status of every row of this run in core.labels (latest attempt wins)."""
        s = self.spec
        rows = self.con.execute(
            "SELECT status, count(*) FROM core.labels WHERE prompt_version = ? AND model = ? "
            "AND run_id = ? GROUP BY status",
            [s.prompt_version, s.model, s.run_id],
        ).fetchall()
        return Counter(dict(rows))

    def error_rate_exceeded(self) -> bool:
        """Schema / missing-ID errors as a share of items answered (api_error excluded),
        over the whole run in core.labels, not this invocation only (D-32)."""
        if self.max_error_rate is None:
            return False
        st = self.status_counts()
        errs = st["schema_error"] + st["missing_in_batch"]
        items = errs + st["ok"]
        return items >= MIN_ITEMS_FOR_RATE and errs / items > self.max_error_rate

    def target_reached(self) -> bool:
        return self.target_ok is not None and self.status_counts()["ok"] >= self.target_ok

    def failed_ids(self) -> set[int]:
        """Rows of this run whose latest attempt is not 'ok' (retried first, D-07 B)."""
        s = self.spec
        rows = self.con.execute(
            "SELECT complaint_id FROM core.labels WHERE status <> 'ok' AND prompt_version = ? "
            "AND model = ? AND run_id = ?",
            [s.prompt_version, s.model, s.run_id],
        ).fetchall()
        return {r[0] for r in rows}

    # -- cache
    def done_ids(self) -> set[int]:
        s = self.spec
        rows = self.con.execute(
            "SELECT complaint_id FROM core.labels WHERE status = 'ok' AND prompt_version = ? "
            "AND model = ? AND run_id = ?",
            [s.prompt_version, s.model, s.run_id],
        ).fetchall()
        return {r[0] for r in rows}

    def _write(self, recs: list[dict[str, Any]]) -> None:
        if not recs:
            return
        df = pd.DataFrame(recs, columns=LABEL_COLUMNS)
        self.con.register("_new_labels", df)
        try:
            self.con.execute("INSERT OR REPLACE INTO core.labels SELECT * FROM _new_labels")
        finally:
            self.con.unregister("_new_labels")
        self.summary.statuses.update(r["status"] for r in recs)

    def _rec(self, cid: int, batch_id: str, n: int, pos: int, status: str, **kw: Any) -> dict:
        s = self.spec
        base = dict.fromkeys(LABEL_COLUMNS)
        base |= {
            "complaint_id": cid, "prompt_version": s.prompt_version, "provider": s.provider,
            "model": s.model, "run_id": s.run_id, "batch_id": batch_id, "batch_size": n,
            "position_in_batch": pos, "status": status, "created_at": self.now(),
        }  # fmt: skip
        return base | kw

    # -- one request (plus one whole-batch resend for unusable answers)
    def run_batch(self, ids: list[int], rows: dict[int, dict], batch_id: str) -> list[int]:
        """Label one batch. Returns the ids that still need a single-item retry."""
        sent = [str(i) for i in ids]
        user = user_text([rows[i] for i in ids])
        est = est_request_tokens(self.system, user, len(ids), self.cfg)
        meta = {
            "prompt_version": self.spec.prompt_version,
            "purpose": f"classify:{self.spec.run_id}",
            "n_items": len(ids),
        }
        chk = comp = None
        problem = ""
        for _attempt in range(2):
            try:
                comp = self.client.complete(self.system, user, self.schema, est, **meta)
            except QuotaExhausted:
                raise
            except LLMError as e:
                self.summary.requests += 1
                recs = [
                    self._rec(c, batch_id, len(ids), p, "api_error", error=str(e)[:300])
                    for p, c in enumerate(ids)
                ]
                self._write(recs)
                raise ServiceDown(str(e)) from e
            self.summary.requests += 1
            try:
                chk = check_batch(comp.text, sent, self.keys)
            except ValueError as e:
                chk, problem = None, str(e)
                continue
            if chk.extra or "duplicate id" in chk.invalid.values():
                problem = f"unknown ids {chk.extra[:3]} or duplicates; whole batch rejected"
                chk = None
                continue
            break

        usage = {
            "request_input_tokens": comp.usage.input_tokens if comp else None,
            "request_output_tokens": comp.usage.output_tokens if comp else None,
            "latency_ms": comp.latency_ms if comp else None,
        }
        if chk is None:  # unusable twice: every item goes to the single-item retry
            recs = [
                self._rec(c, batch_id, len(ids), p, "schema_error", error=problem[:300], **usage)
                for p, c in enumerate(ids)
            ]
            self._write(recs)
            return list(ids)

        raw_items = {
            str(it.get("id")): it for it in json.loads(comp.text)["results"] if isinstance(it, dict)
        }
        recs, retry = [], []
        for pos, cid in enumerate(ids):
            sid = str(cid)
            if sid in chk.labels:
                lab = chk.labels[sid]
                recs.append(
                    self._rec(
                        cid,
                        batch_id,
                        len(ids),
                        pos,
                        "ok",
                        root_cause=lab["root_cause"],
                        secondary_root_cause=lab["secondary_root_cause"],
                        evidence_span=lab["evidence"],
                        evidence_found=evidence_found(lab["evidence"], rows[cid]["narrative"]),
                        raw_response=json.dumps(raw_items.get(sid), ensure_ascii=False),
                        **usage,
                    )  # fmt: skip
                )
            else:
                status = "missing_in_batch" if sid in chk.missing else "schema_error"
                err = chk.invalid.get(sid, "id missing from the answer")
                raw = raw_items.get(sid)
                recs.append(
                    self._rec(
                        cid,
                        batch_id,
                        len(ids),
                        pos,
                        status,
                        error=err,
                        raw_response=json.dumps(raw, ensure_ascii=False) if raw else None,
                        **usage,
                    )  # fmt: skip
                )
                retry.append(cid)
        self._write(recs)
        return retry

    def run(self, rows: pd.DataFrame) -> RunSummary:
        by_id = {int(r["complaint_id"]): r for r in rows.to_dict("records")}
        pending = sorted(set(by_id) - self.done_ids())
        self.summary.pending = len(pending)
        if not pending:
            log.info("nothing to do: all %d rows cached for %s", len(by_id), self.spec)
            return self.summary
        if self.target_reached():
            self.summary.stopped = "target"
            log.info("target of %d ok rows already reached: nothing to do", self.target_ok)
            return self.summary

        def size_of(b: list[int]) -> int:
            return est_request_tokens(
                self.system, user_text([by_id[i] for i in b]), len(b), self.cfg
            )

        groups = [pending]
        if self.target_ok is not None:  # earlier failures first, then fresh rows (D-07 B)
            failed = self.failed_ids()
            groups = [[i for i in pending if i in failed], [i for i in pending if i not in failed]]
        batches = [
            part
            for g in groups
            for b in make_batches(g, self.spec.batch_size, self.seed)
            for part in split_to_fit(b, size_of, self.tpm)
        ]
        stamp = self.now().strftime("%Y%m%dT%H%M%S")
        retry: list[int] = []
        try:
            for n, b in enumerate(batches, 1):
                log.info("batch %d/%d (%d items)", n, len(batches), len(b))
                retry += self.run_batch(b, by_id, f"{self.spec.run_id}-{stamp}-{n:03d}")
                if self.error_rate_exceeded():
                    self.summary.stopped = "error_rate"
                    log.error("schema / missing-ID errors above %.0f%%: stopping, report it",
                              100 * self.max_error_rate)  # fmt: skip
                    return self.summary
                if self.target_reached():
                    self.summary.stopped = "target"
                    log.info("target of %d ok rows reached", self.target_ok)
                    break
            for n, cid in enumerate(retry, 1):
                log.info("single-item retry %d/%d (id %s)", n, len(retry), cid)
                self.run_batch([cid], by_id, f"{self.spec.run_id}-{stamp}-r{n:03d}")
        except ServiceDown as e:
            self.summary.stopped = "api_error"
            log.warning("stopping: %s. Progress is saved; re-run later to resume.", e)
        except QuotaExhausted as e:
            self.summary.stopped = "quota"
            log.warning("%s. Progress is saved in core.labels: resume after reset.", e)
        return self.summary


# ---------------------------------------------------------------- inputs


def gold_ids(split: str, gold_path: Path = OUTPUTS["primary"]) -> list[int]:
    g = pd.read_csv(gold_path)
    if split not in ("dev", "test"):
        raise ValueError(f"split must be dev or test, not {split!r}")
    return sorted(int(i) for i in g.loc[g.split == split, "complaint_id"])


def fetch_rows(con: duckdb.DuckDBPyConnection, ids: list[int]) -> pd.DataFrame:
    df = con.execute(
        f"SELECT {', '.join(CONTEXT_COLUMNS)} FROM stg.complaints "
        "WHERE list_contains(?, complaint_id)",
        [ids],
    ).df()
    missing = set(ids) - set(df.complaint_id)
    if missing:
        raise RuntimeError(f"{len(missing)} ids not found in stg.complaints")
    return df.astype(object).where(df.notna(), None)  # NaN -> None for the prompt builder


def append_test_run(record: dict[str, Any]) -> None:
    path = project_path("metrics_dir") / "test_runs.jsonl"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- CLI


def frame_ids(con: duckdb.DuckDBPyConnection) -> list[int]:
    """(Re)build core.labelling_frame from stg and return its ids (D-07 option C)."""
    run_sql_file(con, FRAME_SQL)
    return [r[0] for r in con.execute("SELECT complaint_id FROM core.labelling_frame").fetchall()]


def main(argv: list[str] | None = None) -> int:
    return run_cli(argv)[0]


def run_cli(argv: list[str] | None = None) -> tuple[int, str]:
    """The CLI. Returns (exit code, why the run stopped: "" | quota | api_error | error_rate |
    target)."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    s = load_settings()
    llm = s["llm"]
    ap = argparse.ArgumentParser(description="Label complaints with the LLM (cached)")
    ap.add_argument("target", choices=["gold", "all"], help="gold split, or the labelling frame")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--prompt", default=llm.get("prompt_version") or "v1")
    ap.add_argument("--batch-size", type=int, default=int(llm["batch_size"]))
    ap.add_argument("--run-id", default=None, help="default: <split>-b<batch>, or 'main' for all")
    ap.add_argument("--provider", default=llm["provider"])
    ap.add_argument("--confirm", action="store_true", help="go for runs over 50 rows")
    ap.add_argument("--confirm-test", action="store_true", help="allow the test split")
    ap.add_argument("--estimate", action="store_true", help="print the quota estimate and exit")
    a = ap.parse_args(argv)

    if a.target == "gold" and a.split == "test" and not a.confirm_test:
        log.error("test split refused: run on test only once a prompt version is frozen")
        return 2, ""
    if a.target == "all" and a.prompt != llm.get("frozen_prompt_version"):
        log.error("`all` labels production rows: prompt %s is not the frozen version (%s)",
                  a.prompt, llm.get("frozen_prompt_version"))  # fmt: skip
        return 2, ""
    model = llm["model"] if a.provider == llm["provider"] else llm["fallback_model"]
    default_run = "main" if a.target == "all" else f"{a.split}-b{a.batch_size}"
    spec = RunSpec(a.prompt, a.run_id or default_run, a.batch_size, a.provider, model)
    limits = (llm.get("limits") or {}).get(a.provider) or {}
    target_ok = llm.get("target_ok_rows") if a.target == "all" else None

    with duckdb.connect(str(project_path("db"))) as con:
        client = LLMClient(a.provider, model)
        runner = Runner(
            con, spec, client, load_categories(), llm, int(s["project"]["seed"]),
            max_error_rate=MAX_ERROR_RATE if a.target == "all" else None,
            target_ok=target_ok,
        )  # fmt: skip
        ids = frame_ids(con) if a.target == "all" else gold_ids(a.split)
        done = len(set(ids) & runner.done_ids())
        pending = len(ids) - done
        if target_ok is not None:  # D-07 B: only the rows still needed to reach the target
            pending = min(pending, max(0, target_ok - done))
        est = quota_estimate(
            pending, a.batch_size,
            measured_tokens_per_item(client.log_path, a.provider, model), limits,
        )  # fmt: skip
        used = client.used_last_24h()
        log.info("quota estimate: %s; used in last 24 h: %d requests", est, used[0])
        if a.estimate:
            print(json.dumps({"target": a.target, "run_id": spec.run_id, "frame_rows": len(ids),
                              "ok_rows": done, "target_ok_rows": target_ok,
                              "used_last_24h_requests": used[0], **est}, indent=2))  # fmt: skip
            return 0, ""
        if pending > CONFIRM_ROWS:
            if not limits.get("rpd") and not limits.get("tpd"):
                log.error("no daily limits in settings.yaml: runs over 50 rows are refused")
                return 2, ""
            if not a.confirm:
                log.error("%d rows > %d: show the estimate and re-run with CONFIRM=yes",
                          pending, CONFIRM_ROWS)  # fmt: skip
                return 2, ""
        summary = runner.run(fetch_rows(con, ids))

    log.info("run %s: %s", spec.run_id, summary)
    if a.target == "gold" and a.split == "test":
        append_test_run({
            "ts_utc": datetime.now(UTC).isoformat(timespec="seconds"), "event": "classify",
            "prompt_version": spec.prompt_version, "model": model, "run_id": spec.run_id,
            "batch_size": spec.batch_size, "statuses": dict(summary.statuses),
        })  # fmt: skip
    if summary.stopped == "api_error":
        print("Provider kept failing (5xx / dropped connections). Progress saved: re-run later.")
    if summary.stopped == "target":
        print(f"Target of {target_ok} ok rows reached (D-07 option B): labelling is done.")
    if summary.stopped == "quota":
        print("Daily free quota reached. Progress saved: resume after reset.")
    if summary.stopped == "error_rate":
        print("Schema / missing-ID errors above 2%: stopped. Report before re-running.")
        return 1, summary.stopped
    return 0, summary.stopped


if __name__ == "__main__":
    sys.exit(main())
