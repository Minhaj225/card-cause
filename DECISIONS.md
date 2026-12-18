# DECISIONS.md — Decision register

Mirrors §4 of `PLAN.html`. Every entry is **PROPOSED** until Minhaj approves it explicitly (CLAUDE.md §2.1).
Status values: `PROPOSED` · `APPROVED` (recommended option chosen) · `CHANGED` (a different option chosen).

## Summary

| ID | Decision | Status | Choice | Date |
|---|---|---|---|---|
| D-01 | Product scope | **APPROVED** | Credit card only; handle "Credit card" and legacy "Credit card or prepaid card" labels; drop prepaid sub-products. Exact labels confirmed from data. | 2026-12-14 |
| D-02 | Date window | **APPROVED** | Aug 2024 – Jul 2026 (24 full months), exports 7–20; store 1–14 Aug 2026 (export 21) but exclude from trends. Conditional on Day-1 edge-month check. | 2026-12-14 |
| D-03 | Data source | **APPROVED** | CFPB FOIA narratives archive ZIPs (exports 7–20 + 21 stored) as sole narrative source; live CFPB API used only for structured-field totals in the §12.3 spike check. | 2026-12-14 |
| D-04 | Analytical store | **APPROVED** | DuckDB, single file `db/complaints.duckdb` (Python package, project-local); read CSVs directly from ZIPs, no extraction. | 2026-12-14 |
| D-05 | Tooling | **APPROVED** | uv + pyproject.toml + uv.lock; Python pinned to 3.13 (project-local .venv); Jupyter; Ruff; pytest; Makefile. | 2026-12-14 |
| D-06 | LLM provider and model (free tier only) | **CHANGED** | Gemini free tier as sole labeller; model switched to gemini-3.5-flash-lite (stable) after two days of 503s on gemini-3.8-flash; Groq openai/gpt-oss-120b stays fallback + gold-set second opinion. | 2026-12-15 |
| D-07 | Labelling scope (sized to the free quota) | **CHANGED → option B (20,000-row random sample)** | Stop the 'main' run at 20,000 ok rows (gemini-3.5-flash-lite, batch 40). Seeded random order → simple random sample; earlier failures retried first; month × company weights (D-31). GATE 3 = target reached (replaces ≥ 98% coverage). | 2026-12-16 |
| D-08 | Gold set design | **APPROVED** | 200 narratives, simple random (seed 42) from Jul 2024 – Jun 2026, 80 dev / 120 test; 30 dev rows blind re-label ≥2 days later; reading pack disjoint from gold. | 2026-12-14 |
| D-09 | Taxonomy shape | **APPROVED** | One required primary root cause + optional secondary; 10–12 categories incl. "Other / insufficient information"; categories drafted from Minhaj's reading notes. | 2026-12-14 |
| D-10 | Acceptance threshold | **APPROVED — met on test 2026-12-15 (v2)** | Test macro-F1 ≥ 0.70 and accuracy ≥ 0.75, as agreement with the reference labels (197 Claude, 3 Minhaj, D-24); else ≤ 2 dev revisions, then proceed and name weak classes. κ and Groq-vs-Gemini κ reported, not gating. | 2026-12-14 |
| D-11 | Labelling tool | **APPROVED** | Streamlit app: one narrative, taxonomy radio buttons, secondary, notes; saves CSV after every row; never shows model output. | 2026-12-14 |
| D-12 | Power BI environment and handoff | **APPROVED** | Free Power BI Desktop on Minhaj's Windows; Fedora exports Parquet star schema + model_spec/measures.dax/theme/BUILD_GUIDE/RECONCILE; Minhaj builds the .pbix; no Publish to web (paid). | 2026-12-17 |
| D-13 | Spike selection rule | **APPROVED** | Largest absolute MoM increase in total complaints among full months, ≥ 30% relative floor; else the largest increase within one root cause. | 2026-12-16 |
| D-14 | What gets committed | **APPROVED** | Commit code, SQL, prompts, taxonomy, gold set with narratives, docs/reading_pack.md, metrics JSON, figures, Parquet < 50 MB; never raw ZIPs or DuckDB. | 2026-12-14 |
| D-15 | Memo format | **APPROVED** | Markdown → PDF, one page; every number tagged with its source in an HTML comment. | 2026-12-17 |
| D-16 | Build OS | **APPROVED** | Fedora for everything except Power BI; Windows only for Day 5B and Day 6B; sync via GitHub repo (private until Day 7). | 2026-12-14 |
| D-17 | Batch size per LLM request | **CHANGED → batch 40 adopted** | Rule applied 2026-12-15 on dev (gemini-3.5-flash-lite, prompt v1): macro-F1 batch 40 0.659 vs batch 10 0.6643 (−0.0053 ≤ 0.03) → batch 40 for test + production. Shuffled, ID-tagged, exact ID set. | 2026-12-15 |
| D-19 | Raw/staging row scope | **APPROVED** | raw = all rows/products as-is + source_file; stg = credit-card rows with and without narrative + has_narrative; gold/labelling draw from has_narrative only. | 2026-12-14 |
| D-20 | Narrative window end | **CHANGED** | Window moved to Jul 2024 – Jun 2026 (24 full months) by adding export 6 (option C); Jul 2026 + export 21 kept in raw only. | 2026-12-14 |
| D-21 | Volume basis for trends | **APPROVED** | Volume = all credit-card complaints; root-cause mix from labelled narratives; weights post-stratified by month. | 2026-12-14 |
| D-22 | Temperature and thinking level (Gemini 3.6+ ignores temperature) | **APPROVED** | gemini-3.8-flash at default sampling, `thinking_level: low`; reproducibility from the label cache; dev split run twice to report run-to-run κ. | 2026-12-14 |
| D-23 | Who writes the reading-pack notes | **CHANGED** | At Minhaj's instruction Claude wrote the 100 notes (marked "Claude draft, D-23"); Minhaj reviews the notes and must approve the taxonomy; gold labels stay Minhaj's own. | 2026-12-14 |
| D-24 | Who labels the gold set | **CHANGED** | Option C: Claude labelled 197 gold rows and Minhaj's 3 earlier labels kept (`labeller` column). No human benchmark; README states it. | 2026-12-14 |
| D-25 | Merge categories with < 5 gold rows (RC-04: 3, RC-10: 2) | **APPROVED** | RC-10 → RC-02 "Merchant or partner dispute/refund mishandled"; RC-04 → RC-11 "Customer-service, communication or account-records failure"; taxonomy v1.1, 10 categories; keys RC-04/RC-10 retired. | 2026-12-14 |
| D-26 | Label cache key for repeat runs | **APPROVED** | Add `run_id` to core.labels; key (complaint_id, prompt_version, model, run_id); production run_id 'main'; dev experiments e.g. 'dev-b10', 'dev-b40-r1'; labels_final reads 'main' only. | 2026-12-14 |
| D-27 | Prompt v2 / taxonomy v1.2 after the v1 dev error analysis | **APPROVED (delegated)** | P1–P4 in prompt_v2, P5 + matching wording in taxonomy v1.2; both reference-label candidates kept unchanged; freeze rule pre-registered (see entry). | 2026-12-15 |
| D-28 | Evidence-match rule (hallucination indicator) | **APPROVED** | Keep the strict check; add a loose one (case-insensitive, " 's" → "'s", markdown `*` removed) as evidence_found_loose; report both, loose = README hallucination indicator. | 2026-12-16 |
| D-29 | Unattended resume after 503 bursts (production labelling) | **APPROVED** | Wrapper re-runs classify-all after a service stop: wait 20 min, at most 10 stops per day (≤ 30 failed attempts ≈ 6% of RPD 500), then stop for the day. | 2026-12-15 |
| D-30 | Company scope for benchmarking | **APPROVED** | Top 10 issuers by total complaint volume + "All other"; peer average = pooled share across all companies. | 2026-12-16 |
| D-31 | Weighting cell for the marts | **APPROVED** | Post-stratify by month × company group (top 10 + All other): weight = cell complaints ÷ cell ok labels; replaces month-only weights in D-21. | 2026-12-16 |
| D-32 | Scope of the 2% schema/missing-ID stop | **APPROVED** | Rate counted over the whole 'main' run in core.labels (≥ 200 items), not per invocation; §10.3 whole-batch reject unchanged. | 2026-12-16 |
| D-33 | Credit-bureau complaints filed under "Credit card" (spike RCA and marts) | **APPROVED** | Option B: Equifax, TransUnion, Experian reported as a separate "Credit bureaus" stream; issuer RCA (top-10 benchmark, spike selection + decomposition) runs without them; volume totals keep them, shown separately. | 2026-12-17 |
| D-34 | Template (near-duplicate) credit-repair narratives in the issuer stream | **APPROVED** | Option A: no change to labels or weights; the finding and README name template submissions as a caveat (near-duplicate and FCRA-marker shares in spike_rca.json). | 2026-12-17 |
| D-35 | MoM / YoY KPI-card definition (dashboard) | **APPROVED** | MoM card = latest selected month vs the month before; YoY card = last 12 months vs the previous 12; per-month MoM %/YoY % go blank unless one month is in context. | 2026-12-17 |
| D-36 | Dashboard headline wording | **APPROVED** | Measure-driven headline names the top root cause and the runner-up, with the stream and period. | 2026-12-17 |
| D-37 | The three ranked recommendations (memo, README, video) | **APPROVED** | 1) merchant-dispute process (RC-02); 2) second review before denying fraud claims (RC-01); 3) clearer fees, interest and promo terms (RC-06). | 2026-12-17 |
| D-18 | Project name | **APPROVED** | CardCause — "Root-Cause Analysis of CFPB Credit-Card Complaints"; repo and local folder `cardcause`. | 2026-12-14 |
| D-38 | Percentage precision in memo and README | **APPROVED** | Every percentage at one decimal place (as the dashboard cards); no whole-percent rounding; dispute growth always labelled: RC-02 estimate (+94.4%, labelled sample) vs exact CFPB sub-issue count (+84.7%). | 2026-12-18 |

---

## Entries

### D-01 · Product scope — APPROVED
- **Recommended:** Credit card complaints only.
- **Alternatives:** Checking/savings; Debt collection; Mortgage.
- **Why / trade-off:** Matches the stakeholder brief, has rich narratives, and a manageable number of companies. CFPB product labels changed over time (older data has a combined "Credit card or prepaid card" label), so the filter must handle both labels and drop prepaid sub-products. Claude Code confirms the exact labels from the data.
- **Needed by:** Day 1
- **Outcome:** APPROVED by Minhaj, 2026-12-14. Credit-card complaints only; filter handles both the current and legacy combined label and drops prepaid sub-products; exact labels to be confirmed from the first ZIP and reported back before the filter is written. Rationale: matches the stakeholder brief and the CardCause name; rich narratives; manageable issuer set for benchmarking.

### D-02 · Date window — APPROVED
- **Recommended:** Aug 2024 – Jul 2026 (24 full months). Store 1–14 Aug 2026 but exclude it from trend metrics.
- **Alternatives:** 18 months (Feb 2025 – Jul 2026).
- **Why / trade-off:** 24 months gives 12 months of real YoY comparison. With 18 months, YoY only covers 6 months. The cost is more rows to label (see D-07).
- **Needed by:** Day 1
- **Outcome:** APPROVED by Minhaj, 2026-12-14, then superseded by D-20 the same day (window now Jul 2024 – Jun 2026). Original: window Aug 2024 – Jul 2026 (exports 7–20, 665.3 MB per server Content-Length on 2026-12-14); export 21 (1–14 Aug 2026) stored, excluded from trend metrics. Condition: Day-1 profiling checks date_received per source ZIP; if exports are split by publication date (edge spill-over or right-censoring of the last months), stop and raise a new decision (e.g. add export 6, or end the window earlier). Rationale: 12 months of real YoY comparison; labelling cost is bounded by D-07 anyway.

### D-03 · Data source — APPROVED
- **Recommended:** CFPB FOIA narratives archive ZIPs (exports 7–20 for the recommended window).
- **Alternatives:** Third-party mirrors (e.g. Kaggle snapshots). Not recommended: unclear provenance and date coverage.
- **Why / trade-off:** Official, public-domain, and the only official source of narratives now (§1). The format inside the ZIPs must be confirmed first.
- **Needed by:** Day 1
- **Outcome:** APPROVED by Minhaj, 2026-12-14. Sole narrative source: official CFPB FOIA archive ZIPs from files.consumerfinance.gov (exports 7–20; 21 stored, excluded from trends). Smallest ZIP (#16) inspected first and schema confirmed with Minhaj before ingest code. Addition: live CFPB complaint API (free, no key) used once on Day 4 for structured-field monthly totals only, for the §12.3 'spike present in all complaints' artifact check. Rationale: official, public-domain provenance; API cross-check makes the spike finding defensible.

### D-04 · Analytical store — APPROVED
- **Recommended:** DuckDB (single file `db/complaints.duckdb`).
- **Alternatives:** PostgreSQL in Docker.
- **Why / trade-off:** Nothing to set up, reads CSV/ZIP/Parquet directly, fast window functions, and exports Parquet for Power BI. Postgres shows ops skill but adds setup with no analytical benefit here. The SQL stays mostly portable either way.
- **Needed by:** Day 1
- **Outcome:** APPROVED by Minhaj, 2026-12-14. DuckDB as a project-local Python dependency (no system install), single file `db/complaints.duckdb` (gitignored). Read source CSVs directly from the ZIPs to avoid extracting to disk (8.8 GB free on /home). Rationale: zero setup, fast window functions, native Parquet export for Power BI; SQL stays mostly portable.

### D-05 · Tooling — APPROVED
- **Recommended:** uv + pyproject.toml; Jupyter; Ruff; pytest; Makefile.
- **Alternatives:** venv + pip + requirements.txt.
- **Why / trade-off:** Fast, lock-file based reproducibility. A plain venv also works if uv is unavailable.
- **Needed by:** Day 1
- **Outcome:** APPROVED by Minhaj, 2026-12-14. uv (0.11.28 present) with pyproject.toml + uv.lock; `.python-version` = 3.13 (system /usr/bin/python3.13, no download); project-local `.venv/` (gitignored), nothing system-wide; Ruff + pytest configured in pyproject.toml; Jupyter for read-and-plot notebooks; Makefile targets run via `uv run`. If a dependency lacks 3.13 support, stop and ask. Rationale: lock-file reproducibility, fast installs; 3.13 avoids wheel lag on 3.14.

### D-06 · LLM provider and model (free tier only) — CHANGED (2026-12-15)
- **Recommended:** Gemini API free tier, a stable Flash (or Flash-Lite) model, with JSON-schema structured output, as the single labeller for all final labels. Groq free plan (e.g. openai/gpt-oss-120b) as a fallback and as a second opinion on the gold set. Both sit behind one provider-agnostic client.
- **Alternatives:** Groq as primary (tight token limits); local model through Ollama on Fedora (no quotas, but slow on a laptop CPU and usually less accurate); Gemini Flash-Lite vs Flash (higher limits vs better accuracy, which the dev split decides).
- **Why / trade-off:** Gemini's free tier is likely to allow the most complaints per day. Groq's 200K tokens/day is enough for gold-set runs. Free-tier data may be used by the provider, which is fine for public CFPB text. Confirm model IDs and read the limits in AI Studio / the Groq console on the day.
- **Needed by:** Day 2
- **Outcome:** APPROVED by Minhaj, 2026-12-14. Gemini free tier as sole labeller for final labels; start gemini-3.8-flash (stable), compare gemini-3.5-flash-lite on dev only if quota is tight; Groq openai/gpt-oss-120b as fallback + gold-set second opinion; one provider-agnostic client.

- **Re-opened 2026-12-15 (Day 3, second day of Gemini 503s, CLAUDE.md §2.3).** Evidence, all from `reports/metrics/llm_runs.csv`: gemini-3.8-flash has returned 2 `ok` out of 19 logged attempts over two days (2026-12-14: 16 attempts, 2 ok; 2026-12-15 08:01 UTC: 3 attempts, all `HTTP 503 ... high demand`). Every failed attempt counts against RPD 20 (AI Studio, 2026-12-14), so the overload also consumes the quota. Dev-b10 still has 70 of 80 dev rows unlabelled; no dev metrics exist. The options and the recommendation are in the D-07 entry below (one combined choice). Not switched: waiting for Minhaj.
- **Outcome 2026-12-15:** CHANGED by Minhaj: switch the labeller to **gemini-3.5-flash-lite** (option B with this model). AI Studio docs, read 2026-12-15: model code `gemini-3.5-flash-lite`, stable; thinking_level supported (minimal/low/medium/high, default minimal); structured outputs supported; free tier available; temperature ignored (as on 3.6+), so D-22 (`thinking_level: low`, reproducibility from the cache) carries over unchanged. Interactions API support not stated in the docs → checked by a 5-row smoke test. Free-tier limits must be read by Minhaj in AI Studio (settings.yaml null until then). Groq stays fallback and second opinion. The 10 dev-b10 labels from 3.8-flash stay in core.labels under their own model key and are not mixed with the new model's runs.

### D-07 · Labelling scope (sized to the free quota) — CHANGED (2026-12-15, option C)
- **Recommended:** On Day 3, measure tokens per batched request and read the current daily limits. Then label a simple random sample with one sampling fraction f, sized to fit in ≤ 4 days of free quota (expected a few thousand rows; never less than ~3,000 without asking). Weight counts by 1/f. If the full population fits in 4 days, label everything.
- **Alternatives:** Stratified-by-month sample; spread a full-population run over 1–2 weeks; local Ollama for the bulk.
- **Why / trade-off:** A uniform fraction keeps shares unbiased and makes volume scaling simple. At monthly grain, a few thousand rows give stable shares for the main root causes, while very small companies will be noisy (benchmark only the top-N companies). The 4-day cap keeps the 7-day plan realistic.
- **Needed by:** Day 3
- **Re-proposed Day 3 (2026-12-14) with measured inputs:** Gemini free tier RPD 20, TPM 250,000 (settings.yaml). Smoke request (5 rows): 3,066 input / 336 output tokens (llm_runs.csv), 4.45 chars/token. Estimated batch-10 request ≈ 5,500 in / 700 out, so RPD, not TPM, binds: batch 10 → ≤ 200 rows/day → ≤ 800 rows in 4 days (below the ~3,000 floor). Population: 76,431 narratives in the window (stg.complaints).
- **Outcome:** APPROVED by Minhaj, 2026-12-14: option A. Label a 3,000-row simple random sample (one fraction f = 3,000/76,431, weight 1/f) with gemini-3.8-flash at batch 40 (~75 requests ≈ 4 days), provided the D-17 dev comparison accepts batch 40; max_output_tokens raised to 8,192. If batch 40 is rejected, D-07 is re-opened (options B/C/D: 800 rows, 15-day run, other model). Rejected alternatives: (B) 800 rows at batch 10, (C) 3,000 rows over ~15 days, (D) another Gemini model with a higher RPD.

- **Re-opened 2026-12-15 together with D-06** (Gemini 503s on a second day; see D-06). Options:
  - **A. Keep gemini-3.8-flash and wait.** Retry dev-b10 once the guard has room (11 free from ~12:27 UTC, 20 from 14:31 UTC today), max_retries 2. Nothing changes downstream. Risk: every 503 spends RPD, and production (~75 requests at batch 40) is exposed to the same overload for ~4+ days.
  - **B. Another Gemini model** (e.g. gemini-3.6-flash, the other stable Flash noted on 2026-12-14). Separate per-model quota; Minhaj reads its free-tier RPM/RPD/TPM in AI Studio first. Keeps Gemini as labeller; its capacity is unknown until tried, and its dev metrics replace 3.8's.
  - **C. Groq openai/gpt-oss-120b as primary labeller, Gemini as second opinion** on the gold set only (as capacity allows). Groq smoke request: ok in 3,675 ms (smoke_test.json). Measured limits: RPD 100, TPM 8,000 (settings.yaml); TPD unknown and must be read from the Groq console before sizing. TPM 8,000 caps a request at about batch 10 (Groq smoke: 4,541 tokens for 5 rows incl. reasoning), so batch 40 and the D-17 comparison become moot. 3,000 rows = 300 requests = 3 days at RPD 100, only if TPD allows it. Downstream: D-22 (Groq runs at temperature 0, reasoning tokens instead of thinking_level), D-17 (moot), README/method text, the independent κ check becomes Gemini-vs-Groq the other way round.
  - **D. Shrink the sample** (800 rows at batch 10, the old option B). Does not solve the overload; can be combined with A or B.
- **Re-sized 2026-12-15 for gemini-3.5-flash-lite** (limits from AI Studio, Minhaj: RPM 15, RPD 500, TPM 250,000, TPD not shown). Batch 40 adopted (D-17). Measured on dev-b40-r1: 474.96 tokens per complaint, ~19,000 tokens per request, p50 latency 9,188 ms (validation_v1_dev_dev-b40-r1.json). Population 76,431 narratives.
  - **A. 3,000-row random sample (as approved):** 75 requests ≈ 0.15 days of RPD; ~1.4 M tokens.
  - **B. 15,000-row random sample:** 375 requests ≈ 0.75 days; ~7.1 M tokens. Smaller sampling error, monthly shares from ~625 rows/month.
  - **C. Full population (no sampling):** 1,911 requests ≈ 3.82 days at RPD 500 (no headroom for retries, the test run or v2 dev runs, so in practice 4–5 days); ~36.3 M tokens; TPD unknown, so the runner may stop earlier on a daily-token 429 and resume. No weights needed; company-level views stop being noisy.
  - **Recommended:** C. The original D-07 rule says to label everything if it fits in ~4 days; it does, just. The run is unattended and resumable. Fallback if it overruns: stop at any point; the runner already processes pending rows in a seeded random order (`make_batches`, re-shuffled on resume), so the rows done at any stopping point are a simple random sample and the D-07 option A weighting applies.
  - Not started either way until prompt v2 is frozen and tested (D-10).
- **Outcome 2026-12-15:** option C APPROVED by Minhaj by delegation ("choose the best recommended approaches until Day 4").
- **Status 2026-12-15:** D-06 changed to gemini-3.5-flash-lite (option B). D-07 (3,000 rows, batch 40 if D-17 passes) is re-sized once Minhaj enters that model's RPD/TPM; until then this entry stays PROPOSED.
- **Recommended (Claude, 2026-12-15, superseded by Minhaj's choice of B):** C, provided the Groq console's TPD allows ≥ 300 batch-10 requests within ~4 days; if it doesn't, B. Reason: two days of 503s on 3.8-flash with failures charged to RPD make any Gemini-3.8 plan unpredictable; Groq is the only already-approved provider with a measured success, and D-06 already names it as the fallback.

### D-08 · Gold set design — APPROVED
- **Note 2026-12-16:** the 30-row blind re-label (Day 4 HUMAN task, intra-rater κ) is skipped, confirmed by Minhaj ("Approve all", Session 6), as D-24 option C already dropped it. The README states that no intra-rater κ exists.
- **Recommended:** 200 rows, simple random sample from the window (seed 42), split 80 dev / 120 test. Plus 30 dev rows re-labelled blind 2+ days later to measure intra-rater κ.
- **Alternatives:** 150 rows; stratified by CFPB issue to cover rare classes (biases headline accuracy).
- **Why / trade-off:** A random sample keeps accuracy honest for the real class mix. The dev/test split stops the prompt from being overfitted to the reported metric. The re-label shows how consistent the human labels are, which is the ceiling for the model.
- **Needed by:** Day 2
- **Outcome:** APPROVED by Minhaj, 2026-12-14. 200 narratives, simple random (seed 42) from Jul 2024 – Jun 2026, 80 dev / 120 test; 30 dev rows blind re-label ≥2 days later; reading pack disjoint from gold.

### D-09 · Taxonomy shape — APPROVED
- **Recommended:** One primary root cause (required) + optional secondary. 10–12 categories including "Other / insufficient information".
- **Alternatives:** Multi-label; hierarchical (parent/child).
- **Why / trade-off:** Single-label keeps metrics, shares and DAX simple. The secondary label keeps nuance without complicating the main analysis.
- **Needed by:** Day 2
- **Outcome:** APPROVED by Minhaj, 2026-12-14. One required primary root cause + optional secondary; 10–12 categories incl. "Other / insufficient information"; categories drafted from Minhaj's reading notes.

### D-10 · Acceptance threshold — APPROVED
- **Recommended:** Proceed if test macro-F1 ≥ 0.70 and accuracy ≥ 0.75. Otherwise allow up to 2 revision rounds on dev, then proceed and report the result honestly with the weak classes named.
- **Alternatives:** Higher bar (0.80); no fixed bar.
- **Why / trade-off:** A pre-registered bar stops you moving the goalposts. The threshold numbers are a judgement call for Minhaj.
- **Needed by:** Day 3
- **Outcome:** APPROVED by Minhaj, 2026-12-14, reworded for D-24: proceed if test macro-F1 ≥ 0.70 and accuracy ≥ 0.75, both measured as **agreement with the reference labels (197 by Claude, 3 by Minhaj)**; otherwise up to 2 prompt revisions on dev, then proceed and name the weak classes. Consequences: every report says "agreement with Claude's reference labels", never "accuracy vs human labels"; agreement may be inflated because the same labeller wrote the taxonomy; Cohen's κ and Groq-vs-Gemini κ on test are reported as the independent check but don't gate; per-class scores are noisy (test RC-07: 4, RC-09: 5 rows). Error-analysis bucket "human labelling error" → "reference-label error"; only Minhaj may decide a gold label is wrong, never to match the model. prompt_v1 has no `confidence` field, so "accuracy by confidence" is unavailable unless v2 adds it.

### D-11 · Labelling tool — APPROVED
- **Recommended:** Small Streamlit app: shows one narrative, taxonomy radio buttons, secondary, notes; saves to CSV after every row; hides all model output.
- **Alternatives:** CLI prompt loop; label in a spreadsheet.
- **Why / trade-off:** Faster and less error-prone than a spreadsheet, and makes a good screenshot. A CLI works if Streamlit is undesirable.
- **Needed by:** Day 2
- **Outcome:** APPROVED by Minhaj, 2026-12-14. Streamlit app: one narrative, taxonomy radio buttons, secondary, notes; saves CSV after every row; never shows model output.

### D-12 · Power BI environment and handoff — APPROVED (2026-12-17)
- **Recommended:** Free Power BI Desktop on Minhaj's Windows OS. Claude Code (on Fedora) exports the star schema as Parquet files and writes measures.dax, a model spec and a click-by-click build guide. Minhaj builds the .pbix. No Publish to web (it needs a paid Pro/PPU licence): ship the .pbix, screenshots and video instead.
- **Alternatives:** Tableau Public (free and publishes publicly, but Power BI matches the target JDs better).
- **Why / trade-off:** Power BI Desktop is Windows-only, and Claude Code cannot click through its UI. Parquet keeps types and avoids an ODBC driver for DuckDB.
- **Needed by:** Day 5
- **Outcome:** APPROVED by Minhaj, 2026-12-17, as recommended. Rationale: Power BI matches the target JDs; Parquet keeps types with no ODBC driver; the public face is the .pbix, screenshots and video (Publish to web needs a paid licence).

### D-13 · Spike selection rule — APPROVED (2026-12-16)
- **Recommended:** Among full months, the largest absolute MoM increase in total complaints, with ≥ 30% relative increase as a sanity floor. If none qualifies, use the largest increase within a single root cause.
- **Alternatives:** Largest relative increase; z-score against a rolling baseline.
- **Why / trade-off:** Absolute change is what a complaints team must staff for. Relative change rewards tiny bases.
- **Needed by:** Day 4
- **Presented 2026-12-16 with profile.json `monthly` (all credit-card complaints, full months):** the rule picks Jan 2025 (+2,376, +35.5%), the only month ≥ 30% and also the largest relative rise. Caveats for §12.3: Feb 2025 falls −2,860 (−31.5%), a one-month blip; Jan 2026 also rises (+1,657, +21.1%), a possible January seasonal pattern. Alternatives offered: largest relative rise; rolling z-score; YoY-adjusted.
- **Outcome:** APPROVED by Minhaj, 2026-12-16, as recommended. Rationale: absolute change is what a complaints team staffs for; the seasonality and blip caveats go into the artifact checks and the finding.

### D-14 · What gets committed — APPROVED
- **Recommended:** Commit code, SQL, prompts, taxonomy, gold set (with narratives), metrics JSON, figures and Parquet exports if < 50 MB. Never commit raw ZIPs or the DuckDB file.
- **Alternatives:** Exclude narratives from the gold-set file (IDs only).
- **Why / trade-off:** Narratives are public-domain per CFPB, and keeping them lets reviewers reproduce the validation. Keep the repo small.
- **Needed by:** Day 2
- **Outcome:** APPROVED by Minhaj, 2026-12-14. Commit code, SQL, prompts, taxonomy, gold set with narratives, docs/reading_pack.md, metrics JSON, figures, Parquet < 50 MB; never raw ZIPs or DuckDB.

### D-15 · Memo format — APPROVED (2026-12-17)
- **Recommended:** Markdown → PDF (pandoc or a simple HTML-to-PDF step), one page.
- **Alternatives:** Word/Docs.
- **Why / trade-off:** Version-controlled and reproducible alongside the analysis.
- **Needed by:** Day 6
- **Outcome:** APPROVED by Minhaj, 2026-12-17, as recommended. Rationale: version-controlled and reproducible alongside the analysis.

### D-16 · Build OS — APPROVED
- **Choice:** Fedora for everything except Power BI; Windows only for Day 5B and Day 6B. Sync through a GitHub repo (private until Day 7). Claude Code announces every switch in advance (§2.3a).
- **Alternatives:** Everything on Windows (no switching, but no native make or POSIX shell).
- **Why / trade-off:** See §1B. Power BI Desktop is Windows-only, and everything else is easier on Linux.
- **Needed by:** Day 1
- **Outcome:** APPROVED by Minhaj, 2026-12-14 (recorded in PLAN.html §1B). Rationale: native Python/make/POSIX tooling for the build; Windows only where Power BI Desktop requires it.

### D-17 · Batch size per LLM request — CHANGED
- **Recommended:** 15 complaints per request, shuffled, each tagged with its complaint_id. The response must be a JSON array with exactly the same IDs. Use the same batch size for validation and production.
- **Alternatives:** 10 (safer accuracy, more requests); 20 (fewer requests, more risk of mixing items up); 1 (most accurate, burns quota).
- **Why / trade-off:** This trades quota against per-item accuracy. Settle it on the dev split with one batch-1 vs batch-15 comparison. Keep each request under the per-minute token limit of whichever provider is in use.
- **Needed by:** Day 2–3
- **Outcome:** CHANGED by Minhaj, 2026-12-14. 10 complaints per request (not 15), shuffled, ID-tagged, response must return exactly the same IDs; batch-1 vs batch-10 compared on dev (Day 3).
- **Day 3 update (APPROVED by Minhaj, 2026-12-14):** the batch-1 comparison would cost 80 Gemini requests (4 days of RPD 20), so it is replaced by **batch 10 vs batch 40 on dev**. Pre-registered rule: adopt batch 40 for test and production only if its dev macro-F1 is at most 0.03 below batch 10's; otherwise stay at 10 (and re-open D-07). Risk noted: longer requests are more exposed to the ~270 s connection drops seen on 2026-12-14.
- **Result 2026-12-15 (rule applied as written):** gemini-3.5-flash-lite, prompt v1, dev 80 rows. Batch 10 (`dev-b10`): macro-F1 0.6643 (95% CI 0.5331–0.7581), accuracy 0.6875 (validation_v1_dev_dev-b10.json). Batch 40 (`dev-b40-r1`): macro-F1 0.659 (95% CI 0.5574–0.739), accuracy 0.7125 (validation_v1_dev_dev-b40-r1.json). Difference −0.0053, within the 0.03 margin → **batch 40 adopted** for test and production; D-07 is not re-opened on this ground. Caveat recorded: RC-12 recall fell from 0.3333 (batch 10) to 0.0833 (batch 40); the prompt v2 work targets RC-12 and the next dev run is checked at batch 40. settings.yaml batch_size → 40.

### D-18 · Project name — APPROVED
- **Recommended:** CardCause, subtitled "Root-Cause Analysis of CFPB Credit-Card Complaints". Repo: cardcause.
- **Alternatives:** ComplaintLens (works for any product); RootSignal (focuses on the method).
- **Why / trade-off:** "Card" + "Cause" names the domain and the method in one memorable word. The subtitle keeps it searchable and clear to recruiters. Check that the GitHub repo name is free before creating it.
- **Needed by:** Day 1 (before repo creation)
- **Outcome:** APPROVED by Minhaj, 2026-12-14. Name CardCause, subtitle "Root-Cause Analysis of CFPB Credit-Card Complaints", repo `cardcause`; local folder renamed `card-cause` → `cardcause`. Rationale: names domain + method in one word; fits D-01 if it stays credit-card only. GitHub name availability to be checked before repo creation.

### D-19 · Raw/staging row scope — APPROVED (raised Day 1, 2026-12-14)
- **Finding:** Export #16 holds *every* complaint received in March 2026 (all products), not only rows with narratives: 614,945 rows, of which 21,640 have a narrative. Credit card: 8,325 rows, 3,362 with a narrative. The columns `Consumer consent provided?` and `Consumer disputed?` are not in the file.
- **Recommended:** `raw.complaints` = every row and column as-is + `source_file` (all products). `stg.complaints` = credit-card rows (D-01), **with and without** narratives, carrying `has_narrative`. The gold set, reading pack and labelling frame draw only from `has_narrative = true`. The all-complaints monthly totals for the §12.3 artifact check then come from the archive itself, and the live API (D-03 addition) becomes an optional cross-check.
- **Alternatives:** (a) raw holds credit-card rows only (smaller DB, loses in-file totals for other products); (b) stg holds narrative rows only (simpler, but loses the narrative-coverage denominator and the in-file spike check).
- **Downstream:** README Data/Limitations section (narrative subset vs all complaints); `has_narrative` replaces the consent-field sanity check from §7.3.
- **Outcome:** APPROVED by Minhaj, 2026-12-14, together with the export #16 schema (16 columns, comma CSV, UTF-8) and the D-01 product filter = Product "Credit card" (sub-products "General-purpose credit card or charge card" and "Store credit card"); legacy combined label to be handled if found in other exports. Rationale: keeps in-file denominators for narrative coverage and the §12.3 artifact check.

### D-20 · Narrative window end — CHANGED (supersedes the D-02 window) (raised Day 1, 2026-12-14; D-02 condition triggered)
- **Finding (reports/metrics/profile.json):** exports split cleanly by date received (0 rows outside each file's named months; 0 duplicate IDs). But credit-card narratives are right-censored at the end: volume is flat (May–Jul 2026 at 1.00 / 0.94 / 1.02 × the May 2025–Apr 2026 median) while narrative counts fall (0.86 / 0.81 / 0.52 ×). Weekly coverage drops through July 2026 (32% → 26% → 12% → 7%) to 0% in August. Export 21 holds all of August (to 31 Aug, 667,140 rows) but only 1 narrative in total, 0 for credit card.
- **Recommended (C):** shift the window one month earlier to **Jul 2024 – Jun 2026** (24 full months, 12-month YoY intact) by adding export 6, after checking that its file name/coverage includes July 2024. July 2026 and export 21 are kept in raw for volume context only.
- **Alternatives:** (A) keep Aug 2024 start and end narratives at Jun 2026 (23 months, YoY on 11 months, no extra download); (B) keep Jul 2026 and up-weight its narratives to the month's total volume (risk: narratives published later may differ systematically, e.g. slower company responses, biasing July's root-cause mix).
- **Downstream:** settings.yaml window, `make download` adds export 6, is_full_month, README Data/Limitations (publication-lag note).
- **Outcome:** CHANGED by Minhaj, 2026-12-14: option C. Window Jul 2024 – Jun 2026; export 6 added (coverage of July 2024 verified before use). Jul 2026 and export 21 stay in raw for volume context only. Rationale: keeps 24 full months and a 12-month YoY while avoiding the censored narrative months.

### D-21 · Volume basis for trends — APPROVED (raised Day 1, 2026-12-14)
- **Finding:** narrative coverage of credit-card complaints varies month to month even away from the edges (e.g. Feb 2026 0.27 vs 0.40–0.53 in neighbouring months; profile.json `monthly`). Counting narratives would show coverage changes as complaint trends.
- **Recommended:** total and per-company **volume** = all credit-card complaints (structured fields, D-19 keeps them in stg); root-cause **mix** = shares estimated from the labelled narrative subset; estimated root-cause volume = month total × share. Labelling-frame weights post-stratified by month (rows in month ÷ labelled in month), replacing the single 1/f weight in D-07.
- **Alternatives:** narrative counts × 1/f (as in the plan), simpler but bakes coverage swings into the trends.
- **Downstream:** D-07 weighting, mart definitions, D-13 spike rule (spike measured on all complaints), §12.3 artifact check becomes in-file.
- **Outcome:** APPROVED by Minhaj, 2026-12-14. Rationale: narrative coverage varies by month, so counting narratives would turn coverage swings into fake trends.

### D-22 · Temperature and thinking level — APPROVED (raised Day 2, 2026-12-14)
- **Finding (Gemini docs, 2026-12-14):** "Gemini 4 and Gemini 3.6+ models ignore custom values for temperature, top_p, and top_k", so the plan's temperature-0 cannot be set on gemini-3.8-flash. Thinking is on by default (medium for 3.8-flash; settable low/medium/high via `thinking_level`), and thinking tokens count against the free quota.
- **Recommended:** keep gemini-3.8-flash at default sampling and set `thinking_level: low` to save quota. Get reproducibility from the cache (each label computed once, never silently recomputed). Measure run-to-run agreement once: run the dev split twice and report κ between the runs. Compare thinking low vs medium on dev only if accuracy misses the D-10 bar. The README says "single cached run, measured run-to-run κ" instead of "temperature 0".
- **Alternatives:** (B) an older model that still honours temperature (e.g. gemini-2.5-flash-lite; weaker, and temperature support needs confirming); (C) Groq gpt-oss-120b as primary at temperature 0 (tight token limits; conflicts with D-06).
- **Downstream:** settings.yaml (`thinking_level`, drop `temperature`), quota estimate (thinking tokens), README Method, one extra dev run on Day 3.
- **Outcome:** APPROVED by Minhaj, 2026-12-14, as recommended. Rationale: temperature can't be set on the chosen model; the cache gives reproducible downstream numbers and the second dev run measures how stable the labels are.

### D-23 · Who writes the reading-pack notes — CHANGED (Day 2, 2026-12-14)
- **Plan (§9 Day 2):** Minhaj reads the 100 reading-pack narratives and writes the notes; Claude drafts the taxonomy from those notes only.
- **Change:** Minhaj asked Claude to fill in `docs/reading_pack.md` itself. Each note is marked "Claude draft, D-23" so authorship stays visible.
- **Safeguards kept:** the reading pack is disjoint from the gold set (no gold row was read or labelled); the taxonomy is still a decision gate that Minhaj edits and approves; the 200 gold labels stay Minhaj's own judgement (§2.2).
- **Trade-off:** faster, but the taxonomy reflects Claude's reading first. Minhaj should skim the notes before approving and be ready to explain the categories in an interview.
- **Outcome:** CHANGED at Minhaj's instruction, 2026-12-14.

### D-24 · Who labels the gold set — CHANGED to option C (raised Day 2, 2026-12-14)
- **Context:** Minhaj asked Claude to do the HUMAN tasks, including the 200 gold labels. §2.2 says "Never create gold labels yourself", because the gold set is the human benchmark that every accuracy figure is measured against.
- **Recommended (A):** Minhaj labels all 200 (about 2–3 h in `make label-app`). The README and resume can then honestly say "validated against 200 hand-labelled complaints".
- **Alternatives:**
  - (B) Minhaj labels only the 120 test rows (about 1.5 h) and Claude labels the 80 dev rows, marked `labeller=claude`. Dev is used only to tune the prompt. Every reported metric stays on human labels. The blind re-label moves to 30 test rows.
  - (C) Claude labels all 200. Then no human benchmark exists. Accuracy would only mean "Gemini agrees with Claude", the README must say exactly that, and "hand-labelled" claims are dropped from the README, memo and resume.
  - (D) A smaller human gold set of 150 (D-08 allows 150–200; about 1.5–2 h), labelled by Minhaj.
- **Downstream:** labels/gold_set.csv provenance column; README Method and Validation text; resume bullets; D-10 interpretation.
- **Outcome:** APPROVED by Minhaj, 2026-12-14: option A. Later the same day CHANGED to option C at Minhaj's instruction ("It is taking too much time, you label all 200"), after he had labelled 3 rows.
- **What was done:** Claude read each of the 197 remaining narratives in full and labelled them with the approved taxonomy v1.0. Claude didn't look at any model output, and the dev/test split was hidden while labelling. Every row has a `labeller` column (claude / minhaj) and a note on close calls.
- **Consequences, which must be kept:** (1) Validation metrics measure Gemini-vs-Claude agreement, not accuracy against a human. Every README, memo, dashboard and resume statement says so, and "hand-labelled" claims are not allowed. (2) The blind re-label (intra-rater κ) is dropped: Claude has already seen these rows, so a re-label wouldn't be blind. (3) The taxonomy, the reading-pack notes and the gold labels all come from the same labeller, which may make agreement look higher than a human gold set would. The Groq second-opinion run on the gold set (D-06) is the independent check that remains.
- **§2.2 rule "Never create gold labels yourself":** overridden by Minhaj for this project. The exception is recorded here.

### D-25 · Merge categories with fewer than 5 gold rows — APPROVED (GATE 2, 2026-12-14)
- **Finding (labels/gold_set.csv):** RC-04 (credit-reporting error) has 3 rows (2 dev, 1 test), and RC-10 (partner/third-party handoff) has 2 (0 dev, 2 test). Every other category has 8 or more.
- **Recommended:** merge RC-10 into RC-02, renamed "Merchant or partner dispute/refund mishandled" (both RC-10 rows are refunds stuck between the parties in the payment chain). Merge RC-04 into RC-11, renamed "Customer-service, communication or account-records failure" (the RC-04 rows are records not corrected). Result: 10 categories, still within D-09's 10–12.
- **Alternatives:** (B) keep both and report their per-class scores as "too few rows to evaluate", while still counting them in macro-F1; (C) merge RC-04 into RC-12 instead.
- **Downstream:** taxonomy.md v1.1 + categories.yaml, relabel the 5 affected gold rows by mapping, prompt_v1 category list.
- **Outcome:** APPROVED by Minhaj, 2026-12-14, as recommended. Applied by mapping, not by re-reading: 5 primary and 7 secondary labels mapped (12 rows, noted "[D-25 mapped]"); 4 secondaries cleared because they became equal to the primary. prompt_v1 rule 2 now points at the merged RC-11. New gold totals: RC-01 31, RC-02 30, RC-06 27, RC-12 25, RC-11 20, RC-08 19, RC-05 18, RC-03 12, RC-09 10, RC-07 8.

### D-26 · Label cache key for repeat runs — APPROVED (raised Day 3, 2026-12-14)
- **Finding:** PLAN §8.2 keys core.labels on (complaint_id, prompt_version, model). The D-22 second dev run and the D-17 batch comparison use the same prompt and model, so the cache would skip them.
- **Recommended:** add a `run_id` column; key (complaint_id, prompt_version, model, run_id). Production labelling uses run_id `main`; gold-split experiments use descriptive ids (`dev-b10`, `dev-b40-r1`, `dev-b40-r2`). `labels_final` reads run_id `main` only. Every run is kept, nothing is recomputed silently.
- **Alternative:** keep core.labels as planned and store experiment runs in a separate core.label_runs table.
- **Outcome:** APPROVED by Minhaj, 2026-12-14, as recommended.

### D-27 · Prompt v2 and taxonomy v1.2 (dev error analysis of v1) — APPROVED by delegation (2026-12-15)
- **Source:** reports/error_analysis/v1_dev_summary.md (23 dev-b40-r1 errors; P1–P5).
- **Outcome:** Minhaj delegated the Day-3 choices ("choose the best recommended approaches until Day 4"). Applied as recommended: P1–P4 → `prompts/prompt_v2.txt` (rules reordered: RC-12 template/scope test first; hardship first; RC-11 last resort; reversed provisional credit on an authorised purchase → merchant dispute). P5 and the matching wording → taxonomy v1.2 (no category added or removed).
- **Reference-label candidates 13790237 and 18724333: kept unchanged.** D-10/D-24 reserve a gold-label change for Minhaj's own judgement, and a delegated "choose the recommended" is not that; changing them would also move labels towards the model. They stay listed for Minhaj to review.
- **Freeze rule (pre-registered before v2's dev result is seen):** run v2 on dev at batch 40 (run_id `dev-b40`). Freeze v2 if its dev macro-F1 is higher than v1's at batch 40 (0.659, validation_v1_dev_dev-b40-r1.json). Otherwise write v3 from v2's dev errors (the last revision D-10 allows) and freeze whichever of v2/v3 has the higher dev macro-F1. The frozen version runs on test once (logged in test_runs.jsonl); D-10's bars are judged on that test run only.
- **Result 2026-12-15:** v2 dev (batch 40, run `dev-b40`): macro-F1 0.7255 (95% CI 0.6021–0.8063), accuracy 0.7375, κ 0.7064 (validation_v2_dev_dev-b40.json) > v1's 0.659 → by the rule, **v2 is the version to freeze**. The freeze itself and the single test run were held back: Minhaj reserved "approve freezing a prompt version" in the session brief, so they wait for Minhaj's explicit OK. `frozen_prompt_version` stays null; `make classify-all` refuses until it is set.
- **Frozen 2026-12-15:** Minhaj gave the OK ("continue"); `frozen_prompt_version: v2`. Test, one look (logged in test_runs.jsonl): accuracy 0.7833 (95% CI 0.7083–0.85), macro-F1 0.7529 (95% CI 0.6334–0.8309), κ 0.7522, evidence not found 0.025; CFPB-issue baseline accuracy 0.45, macro-F1 0.2519 (validation_v2_test_test-b40.json). **D-10 bar met** (≥ 0.75 / ≥ 0.70). Weak class: RC-12 recall 0.2308 (3 of 13 test rows), named in the README. Second opinion (D-06): Groq openai/gpt-oss-120b with prompt v2 at batch 5 (24 requests, 120/120 ok) agrees with Gemini on 0.775 of test rows, κ 0.7391 (second_opinion_v2_test.json); not scored against gold.
- **Caveat:** prompt v1's cached labels were made with taxonomy v1.1 categories; re-rendering prompt v1 now would show v1.2 text. v1 is not re-run.

### D-28 · Evidence-match rule — APPROVED (2026-12-16)
- **Finding:** v2's dev evidence-not-found rate is 0.1 (validation_v2_dev_dev-b40.json; v1 batch 40: 0.0375). Of the 8 rows, most quotes differ from the narrative only by letter case, CFPB's tokenised possessive ("Chase 's"), or dropped markdown; one (12016833) alters a number. The strict check therefore over-states fabrication.
- **Recommended:** keep the strict check and add a loose one (case-insensitive, " 's" → "'s", markdown `*` removed). Report both rates; the README calls the loose miss rate the hallucination indicator and gives the strict one for transparency. No labels change.
- **Alternative:** keep the strict check only and explain the gap in words.
- **Downstream:** validate.py, the evidence_found column (a second column, evidence_found_loose), README Validation text.
- **Outcome:** APPROVED by Minhaj, 2026-12-16, as recommended.

### D-29 · Unattended resume after 503 bursts — APPROVED (2026-12-15)
- **Finding (llm_runs.csv):** gemini-3.5-flash-lite on 2026-12-15: 20 requests ok, 11 HTTP 503 "high demand", in three short bursts (08:21, 10:24, 10:50 UTC). Production (`make classify-all`) stopped twice on a burst: 80 of 76,431 rows labelled so far, 40 `api_error` (retried next run). Requests succeed again within minutes (the v2 dev run worked 10 min after a burst). The runner's stop-on-first-failed-batch rule (Session 4) protects the quota but makes a 1,911-request, multi-day run depend on someone re-starting it by hand.
- **Recommended:** a small wrapper (`make classify-daily`) that re-runs `classify-all` after a service stop, waiting 20 min between tries, and gives up for the day after 10 stops (at most 30 failed attempts ≈ 6% of RPD 500). A daily-quota stop or the 2% error stop ends the day at once. Every stop is logged. No change to retries per batch (max_retries 2).
- **Alternatives:** (B) keep manual re-runs (one try per session; the run may take far more than 4 days); (C) wait longer (60 min) with fewer stops; (D) run only at off-peak hours (no evidence yet which hours are quiet).
- **Downstream:** labelling finishes in ~4–5 days instead of depending on sessions; quota cost of failed attempts is capped. Days 4–5 work on partial labels in the meantime (PLAN).
- **Outcome:** APPROVED by Minhaj, 2026-12-15, as recommended. Built as `make classify-daily` (src/rca/classify_daily.py; settings llm.daily_resume: wait 20 min, max 10 service stops/day); stops logged in reports/metrics/labelling_runs.jsonl.
- **Follow-up 2026-12-16 (D-07 option B):** with the 20,000-row target, a day ending on the target is logged as `target`.

### D-07 · Re-opened 2026-12-16 — CHANGED to option B
- **Finding:** after two production days coverage was 10,353 / 76,431 = 13.5% (core.labels; day 1 ended on 10 service stops, day 2's first run on the 2% stop, see D-32). At the pace seen so far, the remaining ~66,000 rows need roughly 8–60 more days, not the planned 4–5.
- **Options presented:** (A) keep the full population, GATE 3 moves out; (B) stop at a fixed random-sample target (e.g. 20,000 ok rows), D-07's built-in fallback; (C) a second model/provider for the rest (not recommended: §10.3 forbids mixing models mid-run).
- **Outcome:** CHANGED by Minhaj, 2026-12-16: **option B, target 20,000 ok rows** (~26% of the frame). Built: `llm.target_ok_rows: 20000`; the `all` run stops once 20,000 rows are ok, retries earlier failed rows first (so failures do not drop out of the sample), and `--estimate` counts only the rows still needed. GATE 3 becomes "target reached" instead of "≥ 98% coverage". Weights per D-31. D-06 unchanged (gemini-3.5-flash-lite).

### D-30 · Company scope for benchmarking — APPROVED (2026-12-16)
- **Recommended:** top 10 issuers by total complaint volume (all credit-card complaints, D-21), everyone else pooled as "All other"; the index compares a company's root-cause share with the pooled share across all companies.
- **Alternatives:** top 20; every company above a minimum number of labelled rows per month.
- **Why / trade-off:** top 10 hold 68.56% of narratives out of 537 companies with a narrative (profile.json `companies`); readable dashboard, large company-month cells; small issuers would be noise.
- **Downstream:** mart.company_root_cause, D-31 cells, dashboard benchmark page, memo.
- **Outcome:** APPROVED by Minhaj, 2026-12-16, as recommended.

### D-31 · Weighting cell for the marts — APPROVED (2026-12-16)
- **Recommended:** post-stratify by month × company group (D-30's top 10 + All other): weight = cell's total credit-card complaints ÷ cell's ok labels. Each company's estimated volume then equals its real complaint count (the Day 4 reconcile tests). Rows with api_error / missing status are excluded; the weights cover them.
- **Alternative:** month-only weights (D-21's wording); simpler, but company totals drift because narrative coverage varies by company (≈ 0.47–0.54 in the top 20, profile.json).
- **Outcome:** APPROVED by Minhaj, 2026-12-16, as recommended. Refines D-21's weighting; D-21's volume/mix split is unchanged.

### D-32 · Scope of the 2% schema/missing-ID stop — APPROVED (2026-12-16)
- **Finding:** day 2's first run (01:20–01:27 UTC) stopped on `error_rate` after 1,080 ok rows: batch 28 came back twice with an unknown ID `1293093` (a 7-digit misspelling of an 8-digit ID in the batch), so §10.3 rejected the whole batch (40 schema_error). The rate was counted per invocation: 40 / 1,120 = 3.6% > 2%. Across the whole 'main' run, schema + missing errors were 47 rows (labelling_runs.jsonl, core.labels).
- **Options:** (A) count the rate over the whole 'main' run in core.labels (≥ 200 items); (B) keep the per-run rate and accept 39 rows when exactly one ID is unknown (departs from §10.3); (C) no change.
- **Outcome:** APPROVED by Minhaj, 2026-12-16: option A. Built in `Runner.error_rate_exceeded` (status counts from core.labels, latest attempt wins); test `test_error_rate_counts_the_whole_run_not_one_invocation`.

### D-33 · Credit-bureau complaints filed under "Credit card" — APPROVED (raised 2026-12-17, GATE 4)
- **Finding (spike_rca.json, final labels 20,063):** in the Jan 2025 spike (+2,376, +35.5%) the three nationwide bureaus add 330 + 295 + 207 = 832 complaints (exact counts, `artifact_checks.extra.company_all_complaints`). Their credit-card complaints are mostly credit-report disputes, about 10% carry a narrative, so each bureau cell is weighted from ~25 labelled rows. Driver cell RC-11 × Equifax (12 labelled narratives): prefix near-duplicate share 0.5, shingle-Jaccard 0.5, vs 0.0216 / 0.0401 for other companies in the same month; 10 of the 12 narratives are paraphrases of two late-payment templates. Bureau volume also swings across the window (stg monthly counts), so it affects trends, not only the spike.
- **Options:** A. Keep scope; the finding names the bureau stream as template-heavy and adds an issuer-only view. B. Report the three bureaus as a separate stream and run the issuer RCA (company benchmark, spike decomposition) without them; volume totals keep them, shown separately. C. Keep scope and move to the next spike (§18 fallback).
- **Recommended:** B.
- **Outcome:** APPROVED by Minhaj, 2026-12-17 (option B). Rationale: the bureaus are not card issuers, their cells rest on ~25 labelled narratives a month and are template-heavy, and their volume swings across the window; separating them keeps the issuer RCA about issuer failures.

### D-34 · Template credit-repair narratives in the issuer stream — APPROVED (raised 2026-12-17, GATE 4)
- **Finding (spike_rca.json after D-33):** the issuer spike's top cell, RC-03 × All other (Jan 2025), has a shingle-Jaccard near-duplicate share of 0.4 and an FCRA/1681 marker share of 0.46, against 0.0255 / 0.1173 for other issuer cells that month. Most of the 15 sampled narratives (reports/rca/driver_narratives.md) are one "I am disputing the collection account with [X]… does not belong to me" letter.
- **Options:** A. No change. The finding and the README name template submissions as a caveat. B. Add an `is_template` flag (near-duplicate cluster over all labelled narratives) to core.labels_weighted, and report the template share per root cause / month in the marts and dashboard. Exclude nothing. C. Exclude template narratives from the issuer RCA (changes the weights and every estimate).
- **Recommended:** A for GATE 4. B is a possible Day 6 extra if time allows.
- **Outcome:** APPROVED by Minhaj, 2026-12-17 (option A). Rationale: the template share is measured and disclosed; excluding or re-weighting would change every estimate for a caveat that does not alter the finding.

### D-35 · MoM / YoY KPI-card definition — APPROVED (raised 2026-12-17, Day 5)
- **Finding:** the §13.2 `MoM %` / `YoY %` formulas are right only when one month is in context. With all 24 months selected, YoY compares 24 months with the 12 that have a prior year.
- **Options:** A. MoM = latest selected month vs the month before; YoY = last 12 months vs the previous 12; per-month versions blank unless one month is in context. B. Latest month for both. C. §13.2 unchanged.
- **Recommended:** A (B rests YoY on one month; C misleads).
- **Outcome:** APPROVED by Minhaj, 2026-12-17 (option A). Values for issuers: powerbi_export.json `latest_mom_pct`, `yoy_l12m_pct`.

### D-36 · Dashboard headline wording — APPROVED (raised 2026-12-17, Day 5)
- **Finding:** the top two issuer root causes are close (powerbi_export.json `top_share` 0.1623, `second_share` 0.1570), both sample-based estimates.
- **Options:** A. Name the top root cause and the runner-up. B. Top one only (§13.2 sentence).
- **Recommended:** A.
- **Outcome:** APPROVED by Minhaj, 2026-12-17 (option A).

### D-37 · The three ranked recommendations — APPROVED (raised 2026-12-17, Day 6)
- **Recommended:** 1) merchant-dispute process (RC-02), 2) second review before denying fraud claims (RC-01), 3) clearer fees, interest and promo terms (RC-06). Evidence in memo_numbers.json.
- **Alternatives:** third fix = RC-11 customer service / records: slightly larger share, faster growth and more estimated late responses than RC-06, but a broad category with less reliable labels (test F1 0.67 vs 0.81); or third fix = RC-05 payment processing (about the same share as RC-06, slower growth).
- **Why / trade-off:** RC-02 and RC-01 lead on share and volume growth. By volume and late responses alone RC-11 would be third; RC-06 is a narrower problem with a concrete fix.
- **Needed by:** Day 6 (memo final, video script, README)
- **Outcome:** APPROVED by Minhaj, 2026-12-17, as recommended, with the memo text. Rationale: RC-02 and RC-01 lead on volume and growth; RC-06 is a narrower problem with a concrete fix and more reliable labels than RC-11.

### D-38 · Percentage precision in memo and README — APPROVED (raised 2026-12-18, after Day 6B)
- **Finding (powerbi/WINDOWS_NOTES.md, Day 6B):** the memo's `pct0` format rounded 0.3759 to 38% (dashboard card: 37.6%) and 0.8468 to +85%, both rounded up, against the §2.2 rule. Other whole percents (94%, 54%, 29%, 27%, 26%) were rounded down and mismatched the one-decimal style elsewhere.
- **Recommended:** one decimal place for every percentage (`pct0` removed from src/rca/memo.py); label the two dispute growth figures wherever they appear: "estimated +94.4% (labelled sample)" for RC-02 vs "+84.7%, exact count" for the CFPB sub-issue. README and resume bullets follow the same rule.
- **Alternatives:** whole percents truncated instead of rounded (still differ from the dashboard).
- **Why / trade-off:** matches the dashboard and the source to the shown precision; costs a few characters, memo still one page.
- **Known exception:** the dashboard page 2 title and screenshot 03 note show "+94%" (rounded down, Windows-only to change). Left as is; the README caption gives both figures with their labels.
- **Outcome:** APPROVED by Minhaj, 2026-12-18, as recommended.
