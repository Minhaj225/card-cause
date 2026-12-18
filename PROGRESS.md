NEXT SESSION: Fedora (build complete; optional follow-ups only)

# PROGRESS.md

## Session 12 — back on Fedora after Day 6B, D-38, Day 7 start (2026-12-18, Fedora)

**Day 6 part B done (Windows, session 11, commits abd6f92, b47f90c):** refresh done and RECONCILE "Query 2" re-run, all 9 rows match (142,308; 37,213; 32.3%; +1,544; RC-02; 16.23%; 98.83%; 271; 1.44); page 1 cards 142,308 / -3.5% / 37.6% / 99.0%. Spike marker present; leftover drill-through filter cleared. Final powerbi/cardcause.pbix; four annotated screenshots in docs/screenshots/01–04; video https://youtu.be/-p5VjaN2WKc (Unlisted). Details: powerbi/WINDOWS_NOTES.md.

**WINDOWS_NOTES fixes**
- **D-38 APPROVED** (2026-12-18): every memo percentage at one decimal place (`pct0` removed); the memo had 38% (source 0.3759) and +85% (source 0.8468), both rounded up. Dispute growth now labelled: "estimated 94.4% (labelled sample)" vs "+84.7%, exact count".
- `make memo` rebuilt: memo.pdf still 1 page. New test `test_percentages_use_one_decimal`.
- Left as is (Windows-only): dashboard page 2 title and screenshot 03 note say "+94%" (rounded down, no "estimate"); the README caption will give both labelled figures.
- DECISIONS.md: entry headings for D-12, D-22, D-24, D-25 now match the summary table.
- Tests 120 passed; `make lint` clean.

**Day 7 done (2026-12-18)**
- Clean-checkout check (agreed with Minhaj: no re-download, no re-labelling): fresh clone → `make setup test lint` OK (115 passed, 5 DB tests skipped). Symlinking the real DB into the clone was blocked, so the reproducibility check was run in the main repo: `make marts spike-rca export-powerbi memo` → memo.md and Parquet byte-identical; JSON differs only in a timestamp and two float last digits (restored to committed).
- README.md final (§15): every percentage script-checked against reports/metrics/*.json; screenshots, video, .pbix linked; dispute growth labelled estimate vs exact. Fixed two wrong claims while drafting: the prompt has no few-shot examples, and the issue×root-cause crosstab is a mart table, not on the dashboard.
- docs/RESUME_BULLETS.md (§16, source per number, no "hand-labelled"); docs/MOCK_INTERVIEW.md (20 questions, waiting for Minhaj's answers); WALKTHROUGH Day 7 entries.
- Pre-public scan: no keys, .env, ZIPs or DuckDB in git history; no home paths in tracked files. Commit author emails (two addresses) become public with the repo.

- Pushed 1fde859, 59e40a5 (with OK).
- docs/MOCK_INTERVIEW.md rewritten at Minhaj's request as an interview guide: 20 questions, each with what it tests, a 2½–3 min answer script (260–400 words), numbers with sources, follow-ups; cheat sheet at the end. Claims checked against the repo (report pages, prompt, measures, profile.json).
- **Found and fixed a wrong README finding:** "largest peer gap = Capital One fees, index 1.44" came from RECONCILE row 5, a January 2025 test cell. Full period, the largest gap is American Express rewards/benefits 17.7% vs 5.9%, index 3.01 (matches the page 3 title "3.0x"). New sql/memo/04_benchmark_gaps.sql → memo_numbers.json `benchmark_top_gaps`; memo.md unchanged.
- WALKTHROUGH: corrected two answers that no longer matched (labelling-tool bias answer vs D-24; "label the full population" vs D-07 B).
- docs/RESUME_BULLETS.md FINAL (3 bullets + optional 4th, source per number).

- Pushed 839890c (with OK). Commit-email exposure explained; Minhaj chose to leave the history as is (both author emails stay in commit metadata).
- **Repo made public** with Minhaj's OK, 2026-12-18: https://github.com/Minhaj225/card-cause. **Day 7 done; PLAN complete.**

**Optional follow-ups (not scheduled):** human labels for the 120 test rows (real accuracy, D-24 caveat); bootstrap CIs on mart shares; on Windows, the page 2 title "+94%" → "est. +94.4%" and the issue × root-cause crosstab as a chart; set Windows git user.email if a different address is wanted for future commits.

**Waiting on Minhaj:** practise with docs/MOCK_INTERVIEW.md.

**Files touched:** README.md, PROGRESS.md, docs/{WALKTHROUGH,RESUME_BULLETS,MOCK_INTERVIEW}.md, sql/memo/04_benchmark_gaps.sql, src/rca/memo.py, reports/metrics/memo_numbers.json.

**Files touched:** DECISIONS.md, PROGRESS.md, src/rca/memo.py, tests/test_memo.py, reports/memo.{template.md,md,pdf}.


## Session 10 — back on Fedora, WINDOWS_NOTES fixes (2026-12-17, Fedora)

**Done**
- `git pull` (9f99dc4, 119ac36). Read powerbi/WINDOWS_NOTES.md: all 5 reconciliation numbers match; headline is a measure and changes with the stream slicer.
- Checked here: report pages inside the .pbix equal the committed PBIP; `build_pbip.py` regenerates the committed model (29 measures), apart from Desktop's reordering and blank lines.
- BUILD_GUIDE: folder `C:\card-cause`, headline card 76 high and the positions below it, subtitle / straight-line note, PBIP shortcut.
- `build_pbip.py`: data path is now fixed to `C:\card-cause\powerbi\exports`. It was derived from the script's location, so a run on Fedora would have written the home folder into the model. Formatted; `make lint` / `make format` now cover powerbi/pbip.

- **GATE 5 APPROVED** and **D-15 APPROVED** (Markdown → PDF) by Minhaj, 2026-12-17. **Day 5 done.**

**Day 6 part A**
- Pushed 0f71b5d (with OK). Re-ran `make marts spike-rca export-powerbi`: same numbers, Parquet files unchanged.
- `make memo` (sql/memo/01–03, src/rca/memo.py): reports/memo.template.md + metrics → memo.md (each number has a source comment) → memo.pdf, 1 page. New metrics file memo_numbers.json.
- Trend finding (memo_numbers.json): RC-02 +94.4% in the last 12 months vs the 12 before; exact CFPB sub-issue count 11,541 → 21,314.
- spike_rca.py: tie-breaker in the top-3 issue lists, so re-runs give the same file.
- The memo says the reference labels are almost all AI-written (D-24); the plan's "hand-labelled" wording would be wrong.

- **D-37 APPROVED** with the memo text; pushed b9d8d56 (with OK).
- docs/VIDEO_SCRIPT.md, powerbi/WINDOWS_CHECKLIST.md (fixes, screenshot notes, video, push), README pipeline diagram. **Day 6 part A done.**

**Waiting on Minhaj:** Day 6 part B on Windows.

**To check at the next Windows session:** Desktop dropped some marker settings on save (page 1 spike marker, page 3 scatter size), so check that the orange Jan 2025 marker shows. The hidden drill-through page was saved with the test filter "Service / records failure"; clear it.

**Next (Fedora, after Windows):** `git pull`, read WINDOWS_NOTES.md, then Day 7 (README, clean-checkout run, mock interview, resume bullets, go public).

**Files touched:** README.md, DECISIONS.md, PROGRESS.md, Makefile, docs/{WALKTHROUGH,VIDEO_SCRIPT}.md, powerbi/{BUILD_GUIDE,WINDOWS_CHECKLIST}.md, powerbi/pbip/build_pbip.py, sql/memo/*.sql, src/rca/{memo,spike_rca}.py, tests/test_memo.py, reports/memo.{template.md,md,pdf}, reports/metrics/{memo_numbers,marts_summary,spike_rca}.json.

## Session 9 — Day 5 part B: Power BI build (2026-12-17, Windows)

- Report built as a PBIP project, saved as powerbi/cardcause.pbix, reconciled. Details: powerbi/WINDOWS_NOTES.md.

## Session 8 — Day 5 part A: Power BI handoff (2026-12-17, Fedora)

**Done**
- D-12, D-14, D-30, D-31, D-33, D-34 confirmed APPROVED. No classify run (D-07 B target reached).
- **D-35, D-36 APPROVED** (raised today): KPI cards = latest-month MoM and last-12-month YoY; the headline names the top root cause and the runner-up.
- `make export-powerbi` (sql/star/01–02, src/rca/export_powerbi.py): five Parquet files, 20,063 fact rows, largest 1.3 MB (powerbi_export.json `files`). The script recomputes the RECONCILE numbers from the Parquet files and fails if they differ from the marts; all match.
- powerbi/: model_spec.md, measures.dax, theme.json, BUILD_GUIDE.md, RECONCILE.md (generated), data_dictionary.md, WINDOWS_NOTES.md (blank form). README dashboard section, WALKTHROUGH entries, .gitattributes (Parquet / .pbix as binary).
- Left out of the PLAN §8.3 model: `dim_product` (one product) and `confidence` (empty in all rows; prompt v2 doesn't return it).
- Tests 114 passed; `make lint` clean.

**Not verified:** no DAX engine or Power BI on Fedora. The tests check names and brackets in measures.dax, not results; the first real run is BUILD_GUIDE step 4. The theme and menu names are also untested.

**Waiting on Minhaj:** Day 5 part B on Windows (GATE 5): build the .pbix, reconcile, push the .pbix and WINDOWS_NOTES.md.

**Next (Fedora, after Windows):** `git pull`, read powerbi/WINDOWS_NOTES.md, fix what it reports, then Day 6 part A (D-15 memo format needed first). Day 6 needs a second switch to Windows for screenshots and the video.

**Files touched:** .gitattributes, DECISIONS.md, PROGRESS.md, README.md, Makefile, config/settings.yaml, docs/WALKTHROUGH.md, sql/star/*.sql, src/rca/export_powerbi.py, tests/test_export_powerbi.py, powerbi/*, reports/metrics/powerbi_export.json.

## Session 7 — Day 3 finished (GATE 3) + Day 4 spike RCA on final labels (2026-12-17, Fedora)

**Done**
- Start (05:21 UTC): 19 flash-lite requests in the 24 h guard → 481 of RPD 500 free; core.labels main/v2 13,903 ok (69.5% of 20,000; 18.2% of 76,431). `make estimate-quota`: 6,097 rows, 153 requests, ~2.84 M tokens, 1 day. Minhaj: "yes".
- `make classify-daily` 05:22–07:59 UTC: **ended on `target`** after 6 service stops (all 503 bursts; labelling_runs.jsonl). **+6,160 ok rows → 20,063 ok, 0 other statuses** (63 over the target: the single-item retries of 40 schema_error + 23 missing_in_batch rows ran after the target was hit). Requests today 276: 223 ok, 53 Transient; 3,106,277 tokens (llm_runs.csv). All classify:main to date: 575 ok, 180 Transient. **GATE 3: target reached; coverage 0.2625 of the frame (marts_summary.json).**
- D-12 APPROVED (Power BI Desktop on Windows, Parquet handoff, no Publish to web).
- `make marts` + `make spike-rca` on final labels (provisional = false). Added §12.3 checks in spike_rca.py (`artifact_checks.extra`: exact per-company change, shingle-Jaccard near-duplicates, FCRA/1681 template marker, day clustering, top issue/sub-issue/channel, baseline); test added.
- Spike (spike_rca.json): Jan 2025 +2,376 (+35.5%). No cell ≥ 50%; 11 cells reach 70%, led by RC-11 × Equifax 11.9%, RC-11 × TransUnion 11.1%, RC-12 × Experian 9.3%. Exact counts: the 3 bureaus add 832 of 2,376; Capital One 382. Driver cell has 12 labelled narratives (not 15): 10 are paraphrases of two late-payment templates; near-duplicate share 0.5 vs baseline 0.0216 (prefix) / 0.0401 (Jaccard). All-complaints +35.5%, narratives +37.8%, no issue label added/dropped Dec→Jan, Feb −31.5%.
- **D-33 APPROVED (option B)** → `stream` column ('issuer' / 'bureau') in mart.company_group and every mart. Peer average, spike selection and decomposition use issuers only. settings `marts.bureau_companies`. Rebuilt: complaints_by_stream issuer 142,308 / bureau 37,213; weight cells 285 (marts_summary.json).
- Issuer spike (spike_rca.json): still Jan 2025, +1,544 (+32.3%). Broad: top cell RC-03 × All other 9.4%, 16 cells to reach 70%. Root causes: RC-03 22.3%, RC-08 16.0%, RC-11 14.0%. Exact counts: Capital One +382 (24.7% of the issuer Δ); bureau stream +832 shown separately. Feb 2025 is +1.0% vs Dec (a blip). The top cell is template-heavy (Jaccard 0.4 vs 0.0255 baseline) → **D-34 PROPOSED** (recommend A: caveat only).
- **GATE 4 APPROVED** by Minhaj (2026-12-17): finding accepted as drafted → reports/rca/spike_finding.md (sources in HTML comments). **D-34 APPROVED (A)**: template submissions are a caveat only. **Day 4 done.**
- Tests 102 passed; `make lint` clean. No test row sent; no gold change.

**Waiting on Minhaj:** nothing blocking. Before Day 5 part B: Windows with git, ~1 GB free, Power BI Desktop installed.

**Next (Fedora):** Day 5 part A (D-12 approved): `make export-powerbi` with the stream column, BUILD_GUIDE, measures, RECONCILE. Day 5 heads-up: starts on Fedora, then **switches to Windows** for the Power BI build — have git, ~1 GB free and Power BI Desktop ready.

**Files touched:** DECISIONS.md, PROGRESS.md, docs/WALKTHROUGH.md, config/settings.yaml, sql/marts/02–08_*.sql, src/rca/{marts,spike_rca}.py, tests/test_marts.py, reports/metrics/{llm_runs.csv,labelling_runs.jsonl,marts_summary.json,spike_rca.json}, reports/figures/{07,08}_*.png, reports/rca/driver_narratives.md.

## Session 6 — Day 3 production labelling day 2 + Day 4 marts (2026-12-16, Fedora)

**Done**
- Start (01:20 UTC): 324 flash-lite requests in the 24 h guard → 176 free of RPD 500; core.labels main/v2: 9,273 ok / 76,431 (12.1%). `make estimate-quota`: 67,158 rows, 1,679 requests, ~31.6 M tokens, 4 days. Minhaj: "yes".
- Run 1 (`make classify-daily`, 01:20–01:27 UTC): 1,080 ok, then stopped on the 2% guard. Batch 28 returned an unknown ID `1293093` twice (a 7-digit misspelling of an 8-digit ID) → whole batch rejected (40 schema_error) → 40/1,120 = 3.6% per invocation (labelling_runs.jsonl).
- **Decisions (Minhaj, 2026-12-16):** D-32 A (2% stop counted over the whole 'main' run); **D-07 CHANGED → option B, stop at 20,000 ok rows** (GATE 3 = target reached); D-13, D-28, D-30 (top 10 + All other), D-31 (month × company weights) APPROVED; 30-row blind re-label skipped (D-08 note).
- Built: D-32 + `llm.target_ok_rows` (failed rows retried first; `--estimate` counts only rows still needed) in classify.py; D-28 `evidence_found_loose` + `evidence_not_found_rate_loose` in validate.py (computed at read time, no new column in core.labels — no migration on a table being written).
- Run 2 (03:00–05:59 UTC): 8 service stops (503 bursts; Gemini fully down ~04:15–05:20 UTC), ended on **quota**. Day total: **4,630 ok rows added; core.labels main/v2: 13,903 ok + 40 api_error → 18.2% of the frame, 69.5% of the 20,000 target.** Requests today 176 (119 ok, 57 × 503; llm_runs.csv).
- **Day 4 (on partial labels, provisional):** `make marts` (sql/marts/01–08, src/rca/marts.py): labels_final, company_group, weight_cells + labels_weighted, monthly_root_cause, company_root_cause, outcomes_root_cause, issue_vs_root_cause, spike_months + spike_decomposition. marts_summary.json: 264 cells, 0 without labels, 179,521 full-month complaints, 0 unallocated. `make spike-rca` (src/rca/spike_rca.py): spike_rca.json, figures 07/08, reports/rca/driver_narratives.md.
- Provisional spike read (spike_rca.json, 13,903 labels): D-13 picks Jan 2025 (+2,376, +35.5%). No cell ≥ 50%; top cells to 70% are led by RC-11 at TransUnion (16.0% of Δ), RC-11 at Equifax (12.5%), RC-12 at Experian (11.8%). §12.3: narratives +37.8% vs all complaints +35.5%; no issue labels added/dropped; Feb 2025 −31.5% (one-month blip); driver-cell near-duplicate share 0.144 (153 narratives) → possible bulk/template submissions against credit bureaus — to examine at GATE 4.
- Tests: 100 passed (incl. test_marts.py: reconcile, shares = 1, Σ decomposition = total Δ, fallback rule, unallocated cell). `make lint` clean. No test row was sent; no gold change.

**Waiting on Minhaj:** nothing blocking. Optional: review of 13790237 / 18724333.

**Next (Fedora):** `make classify-daily` after the guard frees (rolling 24 h: the 176 requests sent today age out 01:20–05:59 UTC on 2026-12-17); ~6,097 rows / ~153 requests to the target. Then rebuild `make marts` + `make spike-rca` on final labels, read the 15 driver narratives, check the bureau / near-duplicate artifact, write the 3-sentence finding (GATE 3, then GATE 4). Day 5 heads-up: Day 5 starts on Fedora (Parquet export, BUILD_GUIDE) and then needs a **switch to Windows** for Power BI — have git, ~1 GB free and Power BI Desktop ready. D-12 is needed at the start of Day 5.

**Files touched:** DECISIONS.md, PROGRESS.md, Makefile, config/settings.yaml, docs/WALKTHROUGH.md, src/rca/{classify,classify_daily,validate,marts,spike_rca}.py, sql/marts/01–08_*.sql, tests/{test_classify,test_marts}.py, reports/metrics/{llm_runs.csv,labelling_runs.jsonl,marts_summary.json,spike_rca.json}, reports/figures/{07_monthly_complaints_spike,08_spike_waterfall}.png, reports/rca/driver_narratives.md.

## Session 5 — Day 3, part 2 (2026-12-15, Fedora)

**Done**
- Guard at 05:14 UTC: 16 gemini-3.8-flash requests in 24 h → 4 of 20 free. `llm.max_retries` 4 → 2 (failed attempts count against RPD).
- dev-b10 on gemini-3.8-flash at 08:01 UTC: 3 × HTTP 503 "high demand" → stopped (second day). D-06/D-07 re-opened.
- **D-06 CHANGED (Minhaj): gemini-3.5-flash-lite** (stable; thinking_level supported; temperature ignored, so D-22 unchanged). Limits from AI Studio: RPM 15, RPD 500, TPM 250,000. Smoke ok (3,232 tokens, 8,229 ms).
- Dev runs, all ok, 12 requests, no retries: dev-b10 80/80, dev-b40-r1 80/80, dev-b40-r2 80/80 (llm_runs.csv).
- Validation (agreement with the reference labels, D-24):
  - dev-b10: accuracy 0.6875 [0.5875, 0.7875], macro-F1 0.6643 [0.5331, 0.7581], κ 0.6507, evidence not found 0.0125 (validation_v1_dev_dev-b10.json).
  - dev-b40-r1: accuracy 0.7125 [0.6125, 0.8], macro-F1 0.659 [0.5574, 0.739], κ 0.6778, evidence not found 0.0375; run-to-run κ vs dev-b40-r2 0.8997 (agreement 0.9125); κ vs dev-b10 0.7311 (validation_v1_dev_dev-b40-r1.json).
  - Both runs are below the D-10 bars (macro-F1 0.70, accuracy 0.75) on dev → a v2 revision is due (D-10 allows 2).
- **D-17 applied: batch 40 adopted** (−0.0053 macro-F1 vs batch 10). settings.yaml batch_size 40. Caveat: RC-12 recall 0.0833 at batch 40 vs 0.3333 at batch 10.
- Error analysis (dev only): reports/error_analysis/v1_dev_summary.md. 23 dev-b40-r1 errors: prompt gap 10, taxonomy ambiguity 5, ambiguous narrative 6, reference-label error candidates 2. Prompt v2 proposals P1–P5 (P5 = taxonomy v1.2).
- D-07 re-sized for RPD 500 (A 3,000 rows / B 15,000 / C full population 1,911 requests ≈ 3.82 days; recommended C). PROPOSED.
- Makefile help: several runs go in one variable, `VS="dev-b40-r2 dev-b10"` (repeating VS= keeps only the last).
- Tests: 74 passed. Ruff clean. No test row was sent.

**Later the same session (Minhaj delegated: "choose the best recommended approaches until Day 4")**
- D-27 (delegated): prompt_v2 (P1–P4) and taxonomy v1.2 (P5 + matching wording; categories.yaml regenerated). Reference-label candidates 13790237 / 18724333 kept unchanged (gold changes are Minhaj's own call). Freeze rule pre-registered.
- D-07 → option C (full population, 76,431 narratives, batch 40, ~1,911 requests).
- v2 dev run `dev-b40`: one 503 burst (3 attempts), retried after 10 min → 80/80 ok. Dev macro-F1 0.7255 [0.6021, 0.8063], accuracy 0.7375 [0.6375, 0.8375], κ 0.7064, evidence not found 0.1 (validation_v2_dev_dev-b40.json) → v2 wins under the D-27 rule.
- Evidence check: most v2 "not found" quotes are case / possessive-spacing / markdown differences; 1 changes a fact. D-28 PROPOSED (add a loose match, report both).
- Built for production: sql/core/02_labelling_frame.sql, `classify all` (run_id main, frozen-prompt guard, 2% schema/missing-ID stop), `--estimate`, `make estimate-quota`, `make classify-all`. settings: prompt_version v2, frozen_prompt_version null.
- prompts/CHANGELOG.md, reports/what_didnt_work.md, WALKTHROUGH entries. Tests: 77 passed. Ruff clean.
- **v2 frozen** (Minhaj: "continue"). Test run test-b40: 120/120 ok in 3 requests. One validation look: accuracy 0.7833 [0.7083, 0.85], macro-F1 0.7529 [0.6334, 0.8309], κ 0.7522, evidence not found 0.025; issue baseline 0.45 / 0.2519 (validation_v2_test_test-b40.json, test_runs.jsonl). **D-10 met.** Weak class RC-12 (recall 0.2308).
- `make estimate-quota` (no API call): 76,431 rows → 1,911 requests, ~41.5 M tokens (543.4/item measured), 4 days at RPD 500; 21 requests used in the last 24 h.
- Minhaj said "yes" to both runs. Groq second opinion on test (run test-groq-b5, batch 5, 24 requests, 120/120 ok): Gemini-vs-Groq agreement 0.775, κ 0.7391 (second_opinion_v2_test.json, `make second-opinion`, src/rca/second_opinion.py). Not scored against gold.
- `make classify-all`: first start at 10:24 UTC hit 3 × 503 (stopped, 40 rows api_error). Lesson: two runs can't share the DuckDB file (the first Groq start lost the lock and sent nothing). Second start at 10:49 UTC: 2 batches ok (80 rows), then 3 × 503 → stopped. Same failure twice → stopped per §2.3; D-29 PROPOSED (unattended resume with a capped number of retries per day). Flash-Lite today: 20 ok / 11 × 503 in 3 bursts (llm_runs.csv).

- D-29 APPROVED: `make classify-daily` (src/rca/classify_daily.py, tests/test_classify_daily.py; settings llm.daily_resume). `classify.run_cli` now also returns why a run stopped. Tests: 80 passed.
- **Production day 1 (classify-daily, 10:49–14:57 UTC):** ended on the cap `max_service_stops` (10 service stops, every one a 503 "high demand" burst; labelling_runs.jsonl). core.labels run main / v2: 9,273 ok, 7 missing_in_batch, 386 api_error (retried next run) → coverage 9,273 / 76,431 = 12.1%. classify:main requests: 233 ok, 70 Transient (llm_runs.csv); 324 flash-lite requests in the last 24 h. Throughput is limited by Gemini overload, not by RPD. Tests 80 passed, `make lint` clean.
- Watch rule: if day 2 also stalls below ~20% coverage, bring D-06/D-07 back to Minhaj with options (no provider switch without his OK).

**Waiting on Minhaj:** (1) D-28; (3) optional review of 13790237 / 18724333.

**Next (Fedora):** `make classify-daily` once a day after 13:30 IST until coverage ≥ 98% (check labelling_runs.jsonl); GATE 3 review; Day 4 (D-13, marts) can start on partial labels.

**Files touched:** config/settings.yaml, DECISIONS.md, PROGRESS.md, Makefile, taxonomy/{taxonomy.md,categories.yaml}, prompts/{prompt_v2.txt,CHANGELOG.md}, sql/core/02_labelling_frame.sql, src/rca/{classify,classify_daily,second_opinion}.py, tests/{test_classify,test_classify_daily}.py, docs/WALKTHROUGH.md, reports/what_didnt_work.md, reports/metrics/{llm_runs.csv,smoke_test.json,validation_v1_dev_dev-b10.json,validation_v1_dev_dev-b40-r1.json,validation_v2_dev_dev-b40.json,validation_v2_test_test-b40.json,second_opinion_v2_test.json,test_runs.jsonl}, reports/figures/06_confusion_*.png, reports/error_analysis/{v1_dev_dev-b10.md,v1_dev_dev-b40-r1.md,v1_dev_summary.md,v2_dev_dev-b40.md}.

## Session 4 — Day 3, part 1 (2026-12-14, Fedora)

**Done**
- Decisions: D-07 APPROVED (option A: 3,000-row random sample, Gemini at batch 40 if D-17 passes); D-17 updated (batch 10 vs 40 on dev; adopt 40 only if dev macro-F1 ≤ 0.03 below batch 10); D-10 APPROVED (0.70 / 0.75, reworded as agreement with the reference labels, D-24); D-26 APPROVED (`run_id` in the label cache key).
- `sql/core/01_labels.sql` (core.labels), `src/rca/classify.py` (seeded batches, cache, ID-set check, whole-batch resend, single-item retry, TPM split, evidence check, >50-row and test-split guards, quota stop, and a stop when the service fails after 5 attempts), `src/rca/validate.py` (accuracy/macro-F1 with bootstrap CI, weighted F1, per-class, confusion PNG, κ, run-vs-run κ, issue baseline, dev error list, test_runs.jsonl). `make classify-gold`, `make validate`. settings: prompt_version v1, max_output_tokens 8192.
- Tests: 73 passed (classify + validate added, hand-computed F1/κ). Ruff clean.
- **Dev run `dev-b10` started, then stopped: Gemini overloaded.** 16 Gemini requests logged today (llm_runs.csv): 2 ok, 13 Transient (503 "high demand" / RemoteDisconnected), 1 LLMError; plus 1 request interrupted when I stopped the run (not logged). Batch 1 ok after 4 attempts (4,351 in / 806 out tokens, 125,842 ms). Batch 2 failed all 5 attempts. core.labels: 10 dev rows ok (10/10 evidence found), 10 api_error. Stopped by hand after the same failure twice (CLAUDE.md §2.3); the runner now stops on its own in that case.
- No dev metrics yet (10 rows is too few to validate). No test row was sent.

**Blocked:** Gemini free-tier capacity (503s), not our quota. The guard counts every attempt, so today's quota is spent.

**Next (Fedora, after 13:30 IST = Gemini reset at 08:00 UTC):** `make classify-gold SPLIT=dev BATCH=10 RUN=dev-b10 CONFIRM=yes` resumes (70 rows, 7 requests), then `BATCH=40 RUN=dev-b40-r1` and `RUN=dev-b40-r2` (2 requests each), then `make validate SPLIT=dev BATCH=40 RUN=dev-b40-r1 VS=dev-b40-r2 VS=dev-b10` and `make validate ... RUN=dev-b10`; apply the D-17 rule; error analysis on dev. If 503s persist on a second day, stop and re-open D-07/D-06 (options: other Gemini model, wait).

**AI Studio check (Minhaj, 2026-12-14):** 10 requests in the last hour, 19 in the last 24 h (this key is used only by this project). The last hour matches the dev run exactly (9 logged attempts + 1 interrupted), so **failed 503 / dropped attempts count against RPD**. Our log has 16 + 1 interrupted = 17, i.e. Google counted 2 more than we logged (unexplained). Fix: the client now logs an interrupted request as `Interrupted`, so the guard counts it. The guard keeps counting every attempt; a real daily 429 still stops cleanly. Retries per batch (max_retries 4 = 5 attempts) are expensive under RPD 20: consider lowering it next session if 503s continue.

**Files touched:** DECISIONS.md, PROGRESS.md, Makefile, config/settings.yaml, sql/core/01_labels.sql, src/rca/{classify,validate}.py, tests/{test_classify,test_validate}.py, docs/WALKTHROUGH.md, reports/metrics/llm_runs.csv.

## Session 3 — Day 2, part 2 (2026-12-14, Fedora)

**Done**
- D-22 APPROVED (gemini-3.8-flash, `thinking_level: low`, reproducibility from the cache, 2 dev runs for run-to-run κ). D-23 CHANGED: at Minhaj's request Claude wrote the 100 reading-pack notes (marked "Claude draft, D-23").
- `taxonomy/taxonomy.md` v0.1 DRAFT: 12 categories (RC-01 to RC-12) with definitions, include/exclude, tie-break rules, reading-pack example IDs. `make taxonomy` writes categories.yaml only once the status says APPROVED.
- `prompts/prompt_v1.txt` and `prompts/schema.json`; `src/rca/llm/{prompt,client,smoke}.py`: Gemini (Interactions API) and Groq adapters, RPM/TPM throttle, retries, daily-quota stop, token log `reports/metrics/llm_runs.csv`.
- Smoke test (`make smoke-test`, 5 reading-pack rows, no gold rows): both providers ok, all 5 ids back, schema valid (`reports/metrics/smoke_test.json`). Gemini 3,402 tokens, 83,443 ms; Groq 4,541 tokens, 3,675 ms. Fixes found by the smoke test: Gemini text is under `steps[]`; Groq needs a non-default User-Agent; timeout raised to 300 s.
- `make reading-pack` now refuses to overwrite a pack that has notes.
- Tests: 47 passed. Ruff clean.

**Risk to watch (Day 3):** Gemini was overloaded today. Before the success, it returned one 503, one 120 s timeout and three dropped connections at ~270 s (llm_runs.csv). If this persists, throughput, not quota, may limit D-07.

**Later the same session**
- Taxonomy v1.0 APPROVED (Minhaj delegated; draft accepted without edits) → `taxonomy/categories.yaml` (12 categories). The labelling app renders with them (headless check).
- Limits in settings.yaml: Groq gpt-oss-120b RPD 100, TPM 8,000 (x-ratelimit headers); Gemini 3.8 Flash RPM 5, TPM 250,000, RPD 20 (AI Studio, entered by Minhaj). TPD unknown for both.
- D-24 APPROVED: option A, Minhaj labels all 200 gold rows.
- **Finding for Day 3 (D-07):** Gemini RPD 20 × batch 10 = at most 200 complaints/day, so ~3,000 rows would need ~15 days. D-07 must be re-decided on Day 3 with measured tokens.

- D-24 CHANGED to option C at Minhaj's request: Claude labelled 197 gold rows (Minhaj's 3 kept; `labeller` column added to gold_store). README discloses that there's no human benchmark. Blind re-label dropped.
- GATE 2 class distribution (labels/gold_set.csv, total dev+test): RC-01 31, RC-02 28, RC-06 27, RC-12 25, RC-08 19, RC-05 18, RC-11 17, RC-03 12, RC-09 10, RC-07 8, RC-04 3, RC-10 2. 45 rows have a secondary label.

- D-25 APPROVED: taxonomy v1.1 (10 categories; RC-10 → RC-02, RC-04 → RC-11), categories.yaml regenerated, gold labels mapped (12 rows touched), prompt_v1 rule 2 updated. Final gold totals: RC-01 31, RC-02 30, RC-06 27, RC-12 25, RC-11 20, RC-08 19, RC-05 18, RC-03 12, RC-09 10, RC-07 8.
- **GATE 2 closed** (taxonomy approved, 200 gold rows, distribution reviewed, no category under 5).

**Next: Day 3** (Fedora). Decisions first: D-07 (sample size; Gemini RPD 20 caps throughput at ~200 rows/day), D-10 (acceptance bar), D-17 (batch-size check). First run: `classify-gold` on dev (8 requests) twice for D-22's run-to-run κ.

**Next:** after the taxonomy is approved and the labels are done: GATE 2 review (class distribution, merge any category with < 5 gold rows), then Day 3 (D-07, D-10, D-17).

**Files touched:** DECISIONS.md, PROGRESS.md, Makefile, config/settings.yaml, docs/{reading_pack,WALKTHROUGH}.md, taxonomy/taxonomy.md, prompts/{prompt_v1.txt,schema.json}, src/rca/{sampling,taxonomy}.py, src/rca/llm/{__init__,prompt,client,smoke}.py, tests/{test_llm_parsing,test_taxonomy}.py, reports/metrics/{smoke_test.json,llm_runs.csv}.

## Session 2 — Day 2, part 1 (2026-12-14, Fedora)

**Done**
- GATE 1 approved. D-06, D-08, D-09, D-11, D-14 APPROVED; D-17 CHANGED to batch size 10. settings.yaml updated (model gemini-3.8-flash, fallback groq openai/gpt-oss-120b, batch 10, gold 200 = 80/120).
- Provider docs checked 2026-12-14: Gemini stable Flash = gemini-3.8-flash / 3.6-flash; free-tier limits only in AI Studio; Groq's published table is Developer-plan limits, so free limits must come from the console. Gemini 3.6+ ignores temperature → D-22 PROPOSED.
- `make reading-pack` → docs/reading_pack.md (100 narratives); `make gold-sample` → labels/gold_candidates.csv (200: 80 dev / 120 test); 0 overlap.
- Streamlit labelling app (`make label-app`, `ROUND=relabel` for the blind re-label); headless AppTest run: no pre-selection, save + advance OK.
- Tests: 20 passed (sampling + gold store added). Ruff clean.

**Waiting on Minhaj (HUMAN)**
- Read docs/reading_pack.md and write a "why it happened" note under each narrative.
- Decide D-22.
- Create free API keys (AI Studio without billing; Groq free plan) → .env; read current free-tier limits for gemini-3.8-flash and openai/gpt-oss-120b.

**Next:** draft taxonomy from Minhaj's notes (Day 2 step 3) → approval → taxonomy/categories.yaml → Minhaj labels 200 rows. In parallel, once D-22 is decided: prompt_v1 + schema + LLM client with fake-response tests, then the smoke test (needs keys).

**Files touched:** DECISIONS.md, PROGRESS.md, config/settings.yaml, Makefile, pyproject.toml, uv.lock, src/rca/{sampling,gold_store,label_app}.py, tests/{test_sampling,test_gold_store}.py, docs/{reading_pack,WALKTHROUGH}.md, labels/gold_candidates.csv.

## Session 1 — Day 1 (2026-12-14, Fedora) — GATE 1 ready for review

**Done**
- Scaffold: pyproject (Python 3.13.18 via uv, DuckDB 2.0.1), Makefile (setup/download/ingest/profile/test/lint/format), .gitignore (data/, db/*.duckdb, .env, .venv/ checked as ignored before the 1st commit), .env.example, config/settings.yaml, git init (main, no remote). README with stakeholder brief.
- Decisions this session: schema + product filter "Credit card" APPROVED; D-19 APPROVED; D-20 CHANGED (window Jul 2024 – Jun 2026, export 6 added; supersedes D-02 window); D-21 APPROVED (volume = all CC complaints, mix from narratives).
- `make download`: exports 6–21 with SHA-256 in data/raw/MANIFEST.csv. CDN returns 403 for custom User-Agent strings → default UA.
- `make ingest`: raw.complaints 12,549,970 rows (all products, exports 6–21); stg.complaints 179,521 rows. Re-runs skip loaded files.
- `make profile`: reports/metrics/profile.json, notebooks/01_profiling.ipynb, reports/figures/01–05.
- Tests: 11 passed (6 synthetic-fixture, 5 on the real DB). Ruff clean.
- docs/WALKTHROUGH.md (Day-1 modules), docs/data_dictionary.md (confirmed columns).

**GATE 1 profiling summary (source: reports/metrics/profile.json)**
1. Exports split cleanly by date received: 0 rows outside the months in each file name (exports 6–21); 0 duplicate Complaint IDs.
2. stg (Jul 2024 – Jun 2026, 24 full months, every day present at both edges): 179,521 credit-card complaints, 76,431 with a narrative.
3. Narrative coverage per month ranges 0.2679 (Feb 2026) to 0.5326 (Nov 2025). Last 3 months vs the 12 before: volume 1.07/1.03/0.97 ×, narratives 1.06/0.89/0.84 ×. After the window: Jul 2026 0.2270, Aug 2026 0 (`raw_cc_monthly_all_exports`).
4. Export 21 covers all of Aug 2026 (to the 31st) with 0 credit-card narratives; kept in raw only.
5. Product labels: "Credit card" only, with 2 sub-products; legacy "Credit card or prepaid card" absent from exports 6–21. Out of scope: "Debt collection / Credit card debt" and "Prepaid card".
6. Narrative length: p50 1,006, p90 2,592, p99 5,957, max 32,785 chars (≈251/648/1,489 tokens at 4 chars/token, heuristic); 1,350 narratives under 100 chars.
7. Companies: 701 total, 537 with narratives; top-10 share of narratives 0.6856; 49 with ≥100 narratives, 18 with ≥1,000.
8. Name variants: only 1 case-only pair (First Technology FCU), handled by upper-casing in stg.
9. Issues: 15 issues present; largest "Problem with a purchase shown on your statement" (21,781 narratives) with a rising share (fig 05); no issue appears or disappears abruptly.
10. Nulls (narrative rows): tags and company_public_response are mostly empty; core fields complete. Consent/disputed columns are not in the archive.

**GATE 1: APPROVED by Minhaj, 2026-12-14.** Scope confirmed (benchmark the top companies + "Others").

**Next:** Day 2 (decisions D-06, D-08, D-09, D-11, D-14, D-17): reading pack, taxonomy from Minhaj's notes, gold sample, labelling app, prompt v1, LLM client.

**Files touched:** .gitignore, .env.example, .python-version, pyproject.toml, uv.lock, Makefile, README.md, config/settings.yaml, src/rca/{__init__,config,download,ingest,sql_runner,profile}.py, sql/staging/01_stg_complaints.sql, sql/profile/01–12*.sql, tests/test_staging.py, notebooks/01_profiling.ipynb, reports/metrics/profile.json, reports/figures/01–05*.png, docs/{WALKTHROUGH,data_dictionary}.md, DECISIONS.md, PROGRESS.md.

## Session 0 — Kickoff (2026-12-14, Fedora)

**Done**
- Read PLAN.html v1.2 end to end; reported summary, risks and questions.
- Created `CLAUDE.md` (§2 copied unchanged + pointers) and `DECISIONS.md` (all 18 entries).
- Decisions APPROVED: D-16 (build OS), D-18 (CardCause / `cardcause`), D-01 (credit card only), D-02 (Aug 2024 – Jul 2026, conditional on Day-1 edge-month check), D-03 (archive ZIPs + live API for the §12.3 check), D-04 (DuckDB), D-05 (uv, Python 3.13, Ruff, pytest, Jupyter, Makefile).
- Renamed project folder `card-cause` → `cardcause`.
- Environment: Fedora 44; Python 3.14.10 default (3.12, 3.13 present); uv 0.11.28, pip 26.2.1, git 2.56.1, make 4.4.1, curl 8.18.0, pandoc 3.7; **8.8 GB free on /home (94% used)**.
- Archive page re-checked (last modified 14 Sep 2026): 21 exports, names for 7–21 match §7.2. Sizes from HEAD Content-Length: exports 7–20 = 697,645,316 B (665.3 MB); export 21 = 10.0 MB; export 6 = 73.6 MB. Nothing downloaded.

**Answers from Minhaj (2026-12-14)**
- Windows: dual boot on this machine (Power BI handoff via GitHub per §1B).
- Disk: `/home` is fine for `data/` and `db/`.
- GitHub user: Minhaj225. `Minhaj225/cardcause` returned 404 on the public API on 2026-12-14 (name appears free). Repo creation and push still need explicit OK.

**Open / blocked**
- Day-1 risk: archive may be split by publication date → check date_received per ZIP before finalising window (D-02 condition).

**Next:** Day 1 — scaffold repo, git init, download export #16 only, inspect and report the schema for approval before ingest code.

**Files touched:** CLAUDE.md, DECISIONS.md, PROGRESS.md (new).
