"""Provider-agnostic LLM client: Gemini and Groq adapters, throttling, retries, quota stop,
and token logging.

Design points (PLAN §2.2, D-06, D-22):
- Model ids and limits come from settings.yaml / .env, never from code.
- Free tiers only: there is no paid endpoint, no billing parameter and no paid fallback.
- A daily-quota 429 (or our own count reaching RPD/TPD) raises `QuotaExhausted`; the
  runner stops and resumes after the reset instead of retrying.
- Every request is logged to reports/metrics/llm_runs.csv with token counts and latency.
  The log never holds prompt text, narratives or keys.
- The HTTP transport is injectable so tests run on recorded fake responses.
"""

from __future__ import annotations

import csv
import json
import logging
import os
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from rca.config import ROOT, load_settings, project_path
from rca.llm.prompt import strip_keys

log = logging.getLogger(__name__)

# (status, headers, body_text)
Response = tuple[int, dict[str, str], str]
Transport = Callable[[str, dict[str, str], dict[str, Any], float], Response]

LOG_FIELDS = [
    "ts_utc", "provider", "model", "prompt_version", "purpose", "n_items", "status",
    "input_tokens", "output_tokens", "thought_tokens", "total_tokens", "latency_ms", "error",
]  # fmt: skip


class LLMError(Exception):
    """Non-retryable provider error (bad request, auth)."""


class QuotaExhausted(LLMError):
    """Daily free quota is used up: stop and resume after the provider's reset."""


class RateLimited(Exception):
    """Per-minute limit hit: wait and retry."""

    def __init__(self, msg: str, retry_after: float | None = None):
        super().__init__(msg)
        self.retry_after = retry_after


class Transient(Exception):
    """5xx or network error: retry with backoff."""


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    thought_tokens: int = 0
    total_tokens: int = 0


@dataclass
class Completion:
    text: str
    usage: Usage
    latency_ms: int


# ---------------------------------------------------------------- environment


def read_env_file(path: Path = ROOT / ".env") -> dict[str, str]:
    """KEY=VALUE pairs from .env (no shell expansion). Values are never logged."""
    out: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def api_key(env_name: str) -> str:
    key = os.environ.get(env_name) or read_env_file().get(env_name, "")
    if not key:
        raise LLMError(f"{env_name} is not set in .env")
    return key


# ---------------------------------------------------------------- transport


def urllib_transport(url: str, headers: dict[str, str], body: dict[str, Any], timeout: float):
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        # Generic client name: Groq's Cloudflare front rejects Python's default UA
        # (HTTP 403, error 1010). Not a browser imitation, and no personal details.
        headers={"Content-Type": "application/json", "User-Agent": "cardcause/0.1", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise Transient(f"network error: {type(e).__name__}") from e


# ---------------------------------------------------------------- adapters


def _error_message(body: str) -> tuple[str, str]:
    """(code, message) from an error body; tolerant of both providers' shapes."""
    try:
        err = json.loads(body).get("error", {})
    except (json.JSONDecodeError, AttributeError):
        return "", body[:300]
    if not isinstance(err, dict):
        return "", str(err)[:300]
    code = err.get("code", "")
    status = err.get("status", "")
    return str(status or code), str(err.get("message", ""))[:300]


def _retry_after(headers: dict[str, str]) -> float | None:
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                return float(v)
            except ValueError:
                return None
    return None


def classify_http_error(status: int, headers: dict[str, str], body: str) -> Exception:
    code, msg = _error_message(body)
    text = f"{code} {msg}".lower()
    if status == 429:
        daily = (
            "quota_exceeded" in text
            or "per day" in text
            or "perday" in text
            or "requests per day" in text
            or "(rpd)" in text
            or "(tpd)" in text
        )
        if daily:
            return QuotaExhausted(f"daily quota reached: {msg}")
        return RateLimited(f"rate limited: {msg}", _retry_after(headers))
    if status >= 500:
        return Transient(f"HTTP {status}: {msg}")
    return LLMError(f"HTTP {status} {code}: {msg}")


class GeminiAdapter:
    """Gemini Interactions API (docs checked 2026-12-14)."""

    name = "gemini"
    key_env = "GEMINI_API_KEY"
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"

    def __init__(self, cfg: dict[str, Any]):
        self.cfg = cfg

    def request(self, key: str, model: str, system: str, user: str, schema: dict):
        gen: dict[str, Any] = {"max_output_tokens": self.cfg["max_output_tokens"]}
        if self.cfg.get("thinking_level"):
            gen["thinking_level"] = self.cfg["thinking_level"]
        body = {
            "model": model,
            "system_instruction": system,
            "input": user,
            "response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": strip_keys(schema, {"additionalProperties"}),
            },
            "generation_config": gen,
        }
        headers = {"x-goog-api-key": key}
        if self.cfg.get("gemini_api_revision"):
            headers["Api-Revision"] = str(self.cfg["gemini_api_revision"])
        return self.url, headers, body

    @staticmethod
    def parse(data: dict[str, Any]) -> tuple[str, Usage]:
        # Observed 2026-12-14: steps[] holds {"type": "thought"} and
        # {"type": "model_output", "content": [{"type": "text", "text": ...}]}.
        texts = [
            part.get("text", "")
            for step in data.get("steps") or []
            if isinstance(step, dict) and step.get("type") == "model_output"
            for part in step.get("content") or []
            if isinstance(part, dict) and part.get("type") == "text"
        ]
        if not texts:  # "outputs" shape described in the docs
            texts = [
                o.get("text", "")
                for o in data.get("outputs") or []
                if isinstance(o, dict) and o.get("type") == "text"
            ]
        if not texts:  # generateContent-style fallback shape
            for c in data.get("candidates") or []:
                for p in (c.get("content") or {}).get("parts") or []:
                    if "text" in p and not p.get("thought"):
                        texts.append(p["text"])
        if not texts:
            raise LLMError(f"no text output in response (status={data.get('status')!r})")
        u = data.get("usage") or {}
        usage = Usage(
            input_tokens=int(u.get("total_input_tokens", 0) or 0),
            output_tokens=int(u.get("total_output_tokens", 0) or 0),
            thought_tokens=int(u.get("total_thought_tokens", 0) or 0),
            total_tokens=int(u.get("total_tokens", 0) or 0),
        )
        return "".join(texts), usage


class GroqAdapter:
    """Groq OpenAI-compatible chat completions with strict JSON-schema output."""

    name = "groq"
    key_env = "GROQ_API_KEY"
    url = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, cfg: dict[str, Any]):
        self.cfg = cfg

    def request(self, key: str, model: str, system: str, user: str, schema: dict):
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0,
            "max_completion_tokens": self.cfg["max_output_tokens"],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "root_cause_batch", "strict": True, "schema": schema},
            },
        }
        return self.url, {"Authorization": f"Bearer {key}"}, body

    @staticmethod
    def parse(data: dict[str, Any]) -> tuple[str, Usage]:
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError("no message content in response") from e
        u = data.get("usage") or {}
        details = u.get("completion_tokens_details") or {}
        usage = Usage(
            input_tokens=int(u.get("prompt_tokens", 0) or 0),
            output_tokens=int(u.get("completion_tokens", 0) or 0),
            thought_tokens=int(details.get("reasoning_tokens", 0) or 0),
            total_tokens=int(u.get("total_tokens", 0) or 0),
        )
        return text or "", usage


ADAPTERS = {"gemini": GeminiAdapter, "groq": GroqAdapter}


# ---------------------------------------------------------------- throttle


@dataclass
class Throttle:
    """Sliding 60-second window for RPM and TPM. None = no limit configured."""

    rpm: int | None
    tpm: int | None
    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep
    _events: deque = field(default_factory=deque)  # (t, tokens)

    def _prune(self, now: float) -> None:
        while self._events and now - self._events[0][0] >= 60:
            self._events.popleft()

    def wait(self, est_tokens: int) -> float:
        """Block until one request of ~est_tokens fits; returns seconds waited."""
        waited = 0.0
        while True:
            now = self.clock()
            self._prune(now)
            n, tok = len(self._events), sum(t for _, t in self._events)
            over_r = self.rpm is not None and n + 1 > self.rpm
            over_t = self.tpm is not None and self._events and tok + est_tokens > self.tpm
            if not (over_r or over_t):
                return waited
            delay = max(0.05, 60 - (now - self._events[0][0]))
            self.sleep(delay)
            waited += delay

    def record(self, tokens: int) -> None:
        self._events.append((self.clock(), tokens))


# ---------------------------------------------------------------- client


class LLMClient:
    def __init__(
        self,
        provider: str,
        model: str,
        cfg: dict[str, Any] | None = None,
        transport: Transport = urllib_transport,
        log_path: Path | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now_utc: Callable[[], datetime] = lambda: datetime.now(UTC),
        key: str | None = None,
    ):
        if provider not in ADAPTERS:
            raise LLMError(f"unknown provider {provider!r}")
        self.cfg = cfg if cfg is not None else load_settings()["llm"]
        self.provider, self.model = provider, model
        self.adapter = ADAPTERS[provider](self.cfg)
        self.transport = transport
        self.log_path = log_path or project_path("metrics_dir") / "llm_runs.csv"
        limits = (self.cfg.get("limits") or {}).get(provider) or {}
        self.limits = {k: limits.get(k) for k in ("rpm", "rpd", "tpm", "tpd")}
        self.throttle = Throttle(self.limits["rpm"], self.limits["tpm"], clock, sleep)
        self.sleep, self.now_utc = sleep, now_utc
        self._key = key

    # -- daily quota guard (rolling 24 h from our own log: conservative, never overshoots)
    def used_last_24h(self) -> tuple[int, int]:
        if not self.log_path.exists():
            return 0, 0
        since = self.now_utc() - timedelta(hours=24)
        req = tok = 0
        with open(self.log_path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["provider"] != self.provider or r["model"] != self.model:
                    continue
                if datetime.fromisoformat(r["ts_utc"]) < since:
                    continue
                req += 1
                tok += int(r["total_tokens"] or 0)
        return req, tok

    def _check_daily(self, est_tokens: int) -> None:
        rpd, tpd = self.limits["rpd"], self.limits["tpd"]
        if rpd is None and tpd is None:
            return
        req, tok = self.used_last_24h()
        if rpd is not None and req + 1 > rpd:
            raise QuotaExhausted(f"own count: {req} requests in 24 h reaches RPD {rpd}")
        if tpd is not None and tok + est_tokens > tpd:
            raise QuotaExhausted(f"own count: {tok} tokens in 24 h; TPD {tpd}")

    def _log(self, meta: dict[str, Any], status: str, usage: Usage, ms: int, err: str = ""):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        new = not self.log_path.exists()
        with open(self.log_path, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=LOG_FIELDS)
            if new:
                w.writeheader()
            w.writerow(
                {
                    "ts_utc": self.now_utc().isoformat(timespec="seconds"),
                    "provider": self.provider,
                    "model": self.model,
                    "prompt_version": meta.get("prompt_version", ""),
                    "purpose": meta.get("purpose", ""),
                    "n_items": meta.get("n_items", ""),
                    "status": status,
                    "input_tokens": usage.input_tokens,
                    "output_tokens": usage.output_tokens,
                    "thought_tokens": usage.thought_tokens,
                    "total_tokens": usage.total_tokens,
                    "latency_ms": ms,
                    "error": err[:200],
                }
            )

    def complete(
        self, system: str, user: str, schema: dict, est_tokens: int = 0, **meta: Any
    ) -> Completion:
        """One structured request with retries. Raises QuotaExhausted / LLMError to stop."""
        key = self._key or api_key(self.adapter.key_env)
        url, headers, body = self.adapter.request(key, self.model, system, user, schema)
        max_retries = int(self.cfg.get("max_retries", 4))
        timeout = float(self.cfg.get("timeout_s", 120))
        for attempt in range(max_retries + 1):
            self._check_daily(est_tokens)
            self.throttle.wait(est_tokens)
            t0 = time.monotonic()
            try:
                status, rh, text = self.transport(url, headers, body, timeout)
                ms = int((time.monotonic() - t0) * 1000)
                if status != 200:
                    raise classify_http_error(status, rh, text)
                out, usage = self.adapter.parse(json.loads(text))
                self.throttle.record(usage.total_tokens or est_tokens)
                self._log(meta, "ok", usage, ms)
                return Completion(out, usage, ms)
            except (RateLimited, Transient) as e:
                ms = int((time.monotonic() - t0) * 1000)
                self.throttle.record(est_tokens)
                self._log(meta, type(e).__name__, Usage(), ms, str(e))
                if attempt == max_retries:
                    raise LLMError(f"gave up after {attempt + 1} attempts: {e}") from e
                wait = getattr(e, "retry_after", None) or min(60.0, 2.0 * 2**attempt)
                log.warning("%s; retry %d in %.1fs", e, attempt + 1, wait)
                self.sleep(wait)
            except (LLMError, json.JSONDecodeError) as e:
                ms = int((time.monotonic() - t0) * 1000)
                self._log(meta, type(e).__name__, Usage(), ms, str(e))
                if isinstance(e, LLMError):
                    raise
                raise LLMError(f"response is not JSON: {e}") from e
            except KeyboardInterrupt:
                # The request may already count at the provider (AI Studio counted an
                # interrupted request on 2026-12-14), so it must count in our daily guard too.
                ms = int((time.monotonic() - t0) * 1000)
                self._log(meta, "Interrupted", Usage(), ms, "stopped by user mid-request")
                raise
        raise AssertionError("unreachable")
