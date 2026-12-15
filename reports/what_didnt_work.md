# What didn't work

Running notes for the README's "limitations / what I'd do differently". Each number cites
its source file.

## gemini-3.8-flash on the free tier (2026-12-14 and 2026-12-15)
- 2 of 19 logged attempts succeeded over two days; the rest were HTTP 503 "high demand",
  dropped connections or timeouts (reports/metrics/llm_runs.csv).
- AI Studio counts failed attempts against the 20-request daily limit, so the overload also
  burned the quota. Fixes: the guard counts every attempt (including interrupted ones),
  max_retries went from 4 to 2, and the runner stops after one batch fails all attempts.
- Resolution: D-06 changed to gemini-3.5-flash-lite (RPD 500), which labelled 240 dev rows in
  12 requests with no retry (llm_runs.csv). It also returned one 503 burst on 2026-12-15;
  a retry 10 minutes later worked.

## Prompt v1: contradictory rules
- Rule 2 ("credit-report complaints → identity theft first") beat rule 3 ("templates →
  Other"). Template "these accounts are fraudulent, remove them" texts went to RC-03, and
  RC-12 recall was 0.0833 at batch 40 (validation_v1_dev_dev-b40-r1.json). Fixed in v2 by
  ordering the rules.

## Evidence check is stricter than "hallucination"
- v2's evidence-not-found rate is 0.1 on dev (validation_v2_dev_dev-b40.json). Reading the
  8 rows: most quotes are verbatim apart from letter case, "Chase's" vs the narrative's
  "Chase 's", or dropped markdown; one (12016833) changes a fact ("4 times" vs "3 times").
  The rate therefore over-states fabrication. A looser match is proposed as D-28.

## Three identical template narratives in dev
- 11108367, 11590466 and 13433526 are word-for-word the same, so one template counts three
  times in dev metrics (reports/error_analysis/v1_dev_summary.md).
