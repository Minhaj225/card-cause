# WALKTHROUGH — what each file does (for interviews)

Each entry: what it does · key design choice · a likely interview question with an answer.

## Day 1

### `src/rca/config.py`
Loads `config/settings.yaml` once and resolves project paths.
**Design:** nothing (paths, window, product labels, model, limits) is hard-coded in code.
**Q:** Why a YAML config instead of constants? **A:** The window and product filter are analytical decisions that change; keeping them in one reviewed file makes every run reproducible and every change visible in git.

### `src/rca/download.py`
Downloads the CFPB archive ZIPs, resumable via HTTP Range on a `.part` file, and logs bytes + SHA-256 in `data/raw/MANIFEST.csv`.
**Design:** a file only gets its final name once its size matches the server's Content-Length. The CDN returns 403 for unknown User-Agent strings, so the client uses Python's default rather than imitating a browser.
**Q:** How do you know your raw data hasn't changed? **A:** The manifest stores a SHA-256 per file; ingest records the hash it loaded, so a changed file is detected and reloaded.

### `src/rca/ingest.py`
Streams the CSV inside each ZIP with pyarrow (no extraction to disk) into `raw.complaints` (all products, all columns as text, plus `source_file`), then builds staging.
**Design:** idempotent: `raw.load_log` keeps the loaded file's hash, so reruns skip finished files; each file loads inside a transaction. A header guard stops the load if a file's columns differ from the approved schema.
**Q:** Why keep every product in raw when you only analyse credit cards? **A:** (D-19) The archive holds all complaints, and only some carry narratives. Keeping everything gives in-file denominators: narrative coverage and the "is the spike in all complaints?" artifact check.

### `src/rca/sql_runner.py`
Executes `.sql` files with parameters passed as DuckDB variables (`SET VARIABLE` + `getvariable`).
**Design:** SQL lives in files, and values are bound, never pasted into SQL text.
**Q:** Why not f-strings? **A:** Bound values avoid quoting bugs and injection, and the SQL file stays readable and testable on its own.

### `sql/staging/01_stg_complaints.sql`
Types, dedupes and filters raw rows into `stg.complaints` (credit card, stored window).
**Design:** one row per complaint_id (the latest export wins); empty strings become NULL; `has_narrative` marks the labelling pool; `is_full_month` excludes the partial month from trends.
**Q:** How did you handle duplicates across exports? **A:** A ROW_NUMBER over complaint_id ordered by export number. Profiling found 0 duplicates in this archive, and a test still covers the rule.

### `src/rca/profile.py` + `sql/profile/*.sql` + `notebooks/01_profiling.ipynb`
Runs the §7.4 checklist and writes `reports/metrics/profile.json`; the notebook only reads it and plots `reports/figures/01–05_*.png`.
**Design:** includes the D-02 edge checks (export spill-over; right-censoring of the last months).
**Q:** What was the most important thing profiling found? **A:** Narrative publication lag: credit-card volume stays flat after June 2026, but narrative coverage collapses in the last weeks before the 14 Aug 2026 cutoff. Counting narratives would have shown a fake drop, so the window moved to Jul 2024 – Jun 2026 (D-20) and volumes count all complaints (D-21). `sql/profile/12_raw_cc_monthly.sql` keeps the evidence for every month in raw.

### `tests/test_staging.py`
A synthetic ZIP runs through the real ingest and SQL (dedupe, window, product filter, flags, reload skip, header guard), plus invariants on the real DB when it exists.

## Day 2

### `src/rca/sampling.py`
Draws the 200-row gold sample (80 dev / 120 test) and then the 100-row reading pack from the remaining narrative rows (seed 42); writes `labels/gold_candidates.csv` and `docs/reading_pack.md`.
**Design:** sampling in Python with `random.Random(seed)` over IDs sorted first, so the draw doesn't depend on database row order; gold is drawn first and the reading pack excludes it.
**Q:** Why must the reading pack be disjoint from the gold set? **A:** The taxonomy is drafted from the reading pack. If those narratives were also gold rows, the categories would be tuned to the evaluation data, and the accuracy would be optimistic.

### `src/rca/gold_store.py` + `src/rca/label_app.py`
Streamlit labelling tool (D-11) and its storage layer. One narrative at a time, with the same context the model gets; required primary, optional secondary, notes; every save rewrites the CSV atomically (temp file + rename).
**Design:** nothing pre-selected, model output never read, items in a fixed shuffled order so dev/test are interleaved; a `relabel` round labels 30 dev rows blind for intra-rater κ.
**Q:** How does the tool stop a labeller from being biased? **A:** It never shows model output and has no default choice, and the re-label round hides the first labels so κ would measure real consistency. In the end I labelled only 3 rows and Claude labelled 197 (D-24), so the re-label round wasn't used and the metrics are agreement between AI models, not a human benchmark.

### `taxonomy/taxonomy.md` + `src/rca/taxonomy.py`
The root-cause taxonomy (10 categories in v1.1: D-09, with 2 merged at GATE 2 by D-25). It is drafted from the reading-pack notes (D-23), and each category has a definition, include/exclude rules and reading-pack example IDs. `make taxonomy` turns the approved markdown into `taxonomy/categories.yaml` for the app and the prompt.
**Design:** the markdown is the single human-edited source. The YAML is generated from it, and the generator refuses to run unless the status line says APPROVED, so code enforces the approval gate.
**Q:** Why classify by root cause and not by the CFPB "issue" field? **A:** The issue is the consumer's choice of form category, such as "problem with a purchase". The stakeholder needs to know what failed inside the company (a dispute investigation, payment posting, a partner handoff), because that's what they can fund a fix for.

### `prompts/prompt_v1.txt` + `prompts/schema.json` + `src/rca/llm/prompt.py`
The versioned system prompt (rules and a `{categories}` slot), the response JSON schema, and code that renders both and checks each batched answer.
**Design:** the request sends only id, product, issue and the redacted narrative (never the company name or anything local). The schema enums are filled from the taxonomy at run time. `check_batch` reports missing, extra, duplicate and out-of-taxonomy ids so the runner can retry exactly those (D-17).
**Q:** What happens if the model returns 9 answers for a batch of 10? **A:** The 9 valid answers are kept. The missing id is reported and re-sent in a later batch, and nothing is guessed or filled in.

### `src/rca/llm/client.py`
One client with two adapters: Gemini (Interactions API) and Groq (OpenAI-compatible, strict JSON schema). It adds a 60-second RPM/TPM throttle, retries with backoff on 5xx and per-minute 429s, a hard stop (`QuotaExhausted`) on a daily-quota 429 or when its own 24-hour count would pass RPD/TPD, and one log row per request in `reports/metrics/llm_runs.csv`.
**Design:** model ids and limits come from settings.yaml. The HTTP transport is injectable, so tests run on recorded fake responses. The log holds tokens and latency, never prompt text or keys. There is no temperature for Gemini (D-22: 3.6+ ignores it), and reproducibility comes from caching each label once.
**Q:** How do you guarantee ₹0? **A:** Only free-tier keys with no billing linked. The code has no paid endpoint or paid fallback, and when the daily quota is used up the runner stops and resumes after the reset instead of switching to something that costs money.

### `src/rca/llm/smoke.py`
Sends one 5-row batch of reading-pack rows (never gold) to each provider and writes `reports/metrics/smoke_test.json`.
**Q:** What did the smoke test catch? **A:** Three things the docs didn't make clear. Gemini returns text under `steps[].content[]`, not `outputs`. Groq's Cloudflare front rejects Python's default User-Agent. Gemini latency under load ran to minutes, so the timeout moved to 300 s.

## Day 3 modules

### `sql/core/01_labels.sql` + `src/rca/classify.py`
The batch labelling runner and its cache, `core.labels`, keyed by (complaint_id, prompt_version, model, run_id) (D-26). It picks the rows, skips any that already have an `ok` label, and shuffles the rest with seed 42 into batches (D-17). Each batch goes through the LLM client. The answer is checked for the exact ID set, valid taxonomy keys and evidence, and each complaint gets one row with its status. Items that fail inside a batch (missing or invalid) are retried once as single requests. An unusable answer (not JSON, unknown or duplicate ids) means the whole batch is re-sent once.
**Design:** the shuffle depends only on the seed, so the two dev runs see identical batches and their κ measures model randomness alone. Batch-10 batches are slices of the batch-40 order. Runs over 50 rows refuse to start without `CONFIRM=yes` and print the quota estimate (rows ÷ batch → requests; measured tokens per complaint from llm_runs.csv → tokens). The test split needs `CONFIRM_TEST=yes` and is logged in test_runs.jsonl. A daily-quota stop keeps everything already written and exits 0. A batch that still fails after the client's attempts (3 since 2026-12-15: max_retries 2, because failed attempts count against RPD) (5xx, dropped connections) stops the whole run instead of spending the rest of the daily quota on an overloaded service. This was added after the first dev run on 2026-12-14.
**Q:** How do you detect hallucinated evidence? **A:** After normalising whitespace, the quote must appear verbatim in the narrative (case-sensitive; with "...", every piece must appear). The share of quotes not found is reported as a hallucination indicator.

### `src/rca/validate.py`
Metrics for one run against the gold reference labels: accuracy and macro-F1 with 95% bootstrap CIs (2,000 resamples), weighted F1, per-class P/R/F1, a confusion matrix (JSON + PNG), Cohen's κ, the evidence-not-found rate, run-vs-run agreement (`VS=`), and on test the issue→root-cause baseline learned on dev. On dev it also writes every disagreement to `reports/error_analysis/` for error analysis.
**Design:** metrics are written in numpy, with no scikit-learn, and are checked against a hand-computed toy example. Every output carries the D-24 note: the reference labels are Claude's (197) and Minhaj's (3), so the numbers are agreement, not human-benchmarked accuracy.
**Q:** Why macro-F1 as the headline and not accuracy? **A:** Accuracy is dominated by the big classes. Macro-F1 averages the classes equally, so a root cause the model never gets right pulls the score down even if it's rare, and rare causes can still be what a stakeholder needs to fix.

### `sql/core/02_labelling_frame.sql` + `make estimate-quota` / `make classify-all`
`core.labelling_frame` is the set production labelling covers. Under D-07 option C that is every credit-card narrative in a full month of the window (76,431 rows). `make estimate-quota` prints requests, tokens and days for what is still unlabelled, without calling the API. `make classify-all CONFIRM=yes` labels the frame under run_id `main`, and is re-run each day until done.
**Design:** the runner sends pending rows in a seeded random order. If labelling stops early (quota, overload), the rows done so far are a simple random sample of the frame, and the marts re-weight them by month (D-21). `classify-all` refuses unless `llm.frozen_prompt_version` matches the prompt, so production labels can't come from an unfrozen dev prompt. It stops on its own when schema / missing-ID errors exceed 2% of the items answered (judged from 200 items on).
**Q:** Did you label the whole frame? **A:** That was the first plan (D-07 option C). Repeated 503 overloads made it too slow on the free tier, so it changed to option B: stop at 20,000 ok rows of a seeded random order (20,063 labelled, 26.2% of the frame; marts_summary.json), with month × company weights (D-31) to scale the sample to all complaints.

### `prompts/prompt_v2.txt` + `prompts/CHANGELOG.md`
Prompt v2 changes only the rules block of v1, from the dev error analysis (reports/error_analysis/v1_dev_summary.md, D-27). The "insufficient information / out of scope" test now runs first, "hardship first" and "service failure is a last resort" are explicit, and a reversed provisional credit on a purchase the consumer made is a merchant dispute.
**Design:** changes are judged on dev only. The freeze rule was written down before v2's dev result was seen, and test is run once for the frozen version.
**Q:** Isn't tuning the prompt on dev overfitting? **A:** A little, which is why the dev split is never the reported score. The test split is scored once per frozen version, every look is logged in test_runs.jsonl, and only that test number is compared with the D-10 bar.

### `src/rca/second_opinion.py` (`make second-opinion`)
Compares the primary labels (gemini-3.5-flash-lite, frozen prompt v2) with Groq gpt-oss-120b's labels for the same 120 test rows and writes `reports/metrics/second_opinion_v2_test.json` (agreement and Cohen's κ).
**Design:** it compares the two models with each other only and never scores Groq against the gold labels, so it isn't a second look at test metrics. Groq ran at batch 5 because its free tier allows 8,000 tokens per minute.
**Q:** Why add a second model if the gold labels already score the first? **A:** The gold labels come mostly from Claude, who also wrote the taxonomy, so agreement with them may be inflated. A different model family that independently reaches similar labels is a robustness check that doesn't depend on that reference.

### `src/rca/classify_daily.py` (`make classify-daily`)
Runs production labelling for one day without supervision (D-29). When Gemini is overloaded and a batch fails all its attempts, the runner stops; this wrapper waits 20 minutes and starts it again, up to 10 times a day. A daily-quota stop, a finished frame or the 2% error stop end the day at once. Each stop is written to `reports/metrics/labelling_runs.jsonl`.
**Design:** the cap makes the cost of overload predictable. At most 10 × 3 failed attempts (30 requests) of the 500 a day can go on 503s. The database connection is closed while it waits, so other read-only work can use the file.
**Q:** Why not just retry each batch more times? **A:** Every failed attempt counts against the daily request limit, and 503s come in bursts of a few minutes. Waiting between runs gets past a burst for far less quota than hammering the API inside it.

### Session 6 changes to `src/rca/classify.py` (D-07 option B, D-28, D-32)
- **20,000-row target (D-07 B):** `llm.target_ok_rows` stops the `main` run once that many rows are `ok`. Rows that failed in an earlier run go first, then fresh rows in seeded random order. `--estimate` counts only the rows still needed.
- **2% stop over the whole run (D-32):** the error rate is read from `core.labels` for the whole `main` run (latest attempt wins), not from one invocation's counter.
- **Loose evidence match (D-28):** `evidence_found_loose` repeats the strict check after lower-casing, joining CFPB's `" 's"` and removing markdown `*`. `validate.py` reports both rates.
**Q:** If you stop at 20,000 rows, why retry the failed rows first? **A:** The sample is "the rows that were drawn", and a failed row was drawn. If failures were dropped, any row type that fails more often (for example, very long narratives) would be under-represented. Retrying them first keeps the labelled set a simple random sample of the frame.

## Day 4 modules

### `sql/marts/*.sql` + `src/rca/marts.py` (`make marts`)
Builds the marts from `stg.complaints` and the cached labels, without any LLM call: `core.labels_final` (run `main`, frozen prompt, `ok`), `mart.company_group` (D-30: top 10 + All other), `mart.weight_cells` + `core.labels_weighted` (D-31 weights), `mart.monthly_root_cause`, `mart.company_root_cause`, `mart.outcomes_root_cause`, `mart.issue_vs_root_cause`, `mart.spike_months` + `mart.spike_decomposition` (D-13, §12.2). It writes `reports/metrics/marts_summary.json`, marked provisional until the 20,000-row target is reached.
**Design:** each complaint is weighted by its month × company cell's complaints ÷ labelled rows. Every weighted total therefore equals the real complaint count of its month and company. That is why the spike's root-cause contributions add up exactly to the change in all complaints, not narratives only. A cell with no labels is reported as `unallocated`, never silently dropped.
**Q:** Why weight by company as well as month? **A:** Narrative coverage differs by issuer (about 47–54% among the top 20). With month-only weights, an issuer whose customers write narratives more often would look bigger than it is. The company × month cells correct for that, and the reconcile tests prove it.

### src/rca/spike_rca.py — extra §12.3 checks (Session 7)
- **What:** `company_checks` adds (1) the spike change per company group on *all* complaints (exact counts, no weights), with the next month; (2) per driver cell: labelled n, two near-duplicate measures (normalised 200-char prefix; 5-word-shingle Jaccard ≥ 0.6, which catches paraphrased templates), the share citing the FCRA / 15 U.S.C. 1681, day clustering, and the top issue / sub-issue / channel; (3) the same text measures for other companies in the spike month as a baseline. Output: `spike_rca.json` → `artifact_checks.extra`.
- **Key design choice:** compare every template measure with a baseline. "0.5 near-duplicates" means little alone; next to 0.04 for other companies it shows bulk/template submissions.
- **Interview Q:** *How did you rule out a data artifact?* — I checked that the rise shows in all complaints, not only narratives, that no issue labels changed, and whether it persisted. I also measured near-duplicate text in the driver cell against a baseline. The bureau cells were mostly paraphrased credit-repair templates, so I flagged them as a likely template artifact (handling: D-33).

### D-33 streams in the marts (sql/marts/02–08, Session 7)
- **What:** `mart.company_group` gets a `stream` column. The three nationwide credit bureaus (`marts.bureau_companies` in settings.yaml) form one group, 'Credit bureaus', in the 'bureau' stream. Every other company is an 'issuer', and the top 10 issuers are ranked among issuers only. Weights, monthly, company, outcome and issue marts all carry `stream`. The company benchmark's peer average and the spike selection and decomposition use issuers only. Volume totals still include the bureaus (`marts_summary.json` → `complaints_by_stream`).
- **Key design choice:** a column, not a filter. The bureau rows stay in every mart, so the weighted totals still reconcile to stg and the dashboard can show the bureau stream as its own line.
- **Interview Q:** *Why take the credit bureaus out of the spike analysis?* — They aren't card issuers. Only about 10% of their complaints have a narrative, so each bureau cell was estimated from about 25 labels, and their narratives were mostly paraphrased credit-repair templates. Leaving them in made the "driver" of the spike a template artifact and not an issuer failure.

## Day 5 modules

### `sql/star/*.sql` + `src/rca/export_powerbi.py` (`make export-powerbi`)
Builds the star schema from the marts (`fact_complaint` plus date, company group, root cause and stream dimensions), writes one Parquet file per table to `powerbi/exports/`, and generates `powerbi/RECONCILE.md`. No LLM call.
**Design:** after writing the files, the script opens them in a separate in-memory database and recomputes the reconciliation numbers from them alone. If any differs from the marts, the export fails. So if a number is off in Power BI, the cause is a relationship, a measure or a filter, not the data. `RECONCILE.md` is generated so its numbers can't go stale.
**Q:** Why export 20,063 labelled rows when there are 179,521 complaints (powerbi_export.json, marts_summary.json)? **A:** Only labelled rows have a root cause. Each carries `sample_weight`, so sums by month and company group equal the real complaint counts, and one fact table serves both volume and mix. Splits by root cause or outcome are estimates from the sample.

### `powerbi/measures.dax`, `model_spec.md`, `BUILD_GUIDE.md`, `theme.json`
The measures as one DAX query that Power BI adds to the model in a single step, the model settings, the click-by-click guide, and the theme.
**Design:** the stream is its own dimension with a single-select slicer (default: Card issuers). `Issuer Complaints` and `Bureau Complaints` ignore that slicer, so the trend shows both lines. The headline and the number-bearing chart titles are measures, so they change with the filters. Power BI doesn't run on Fedora, so the tests check only that every column and measure name in the DAX and the docs exists; the DAX itself is first run on Windows.
**Q:** Why do MoM % and YoY % go blank when several months are selected? **A:** Over 24 months a plain YoY formula compares 24 months with the 12 that have a prior year, which gives a large, meaningless number. The KPI cards use separate measures: the latest month against the one before, and the last 12 months against the previous 12 (D-35).
**Q:** Why does the headline name two root causes? **A:** Their shares are close and both are sample estimates, so naming only the first would oversell the gap (D-36).

### `powerbi/pbip/` + `build_pbip.py` (Day 5B, Windows)
The report as a Power BI Project: the model in TMDL text files (`cardcause.SemanticModel/definition/`) and each page and visual as JSON (`cardcause.Report/definition/pages/`). `build_pbip.py` writes both from the BUILD_GUIDE tables and parses the measures from `measures.dax`. Desktop opens `cardcause.pbip`, Refresh loads the Parquet files, and *Save as* gives `powerbi/cardcause.pbix`.
**Design:** a script and not clicks. Every relationship, format, hidden field and visual setting is written down and can be reviewed in a diff, and a rebuild gives the same report. `measures.dax` stays the single source, and on Windows "Update model with changes" showed 0 differences. The data cache and the per-machine settings are git-ignored.
**Q:** Why commit the PBIP when the .pbix is already there? **A:** The .pbix is a zip with a binary model, so git can't show what changed inside it. The PBIP is plain text, so a changed measure or chart shows up line by line in review, and the report can be rebuilt from the repo.

### `src/rca/memo.py`, `sql/memo/`, `reports/memo.template.md` (Day 6)
`make memo` computes the few figures no other file holds (12-month growth per root cause, exact dispute counts), writes `memo_numbers.json`, fills the template and renders a one-page PDF with pandoc and xelatex.
**Design:** no result number is typed by hand. Each placeholder names a metrics file and key, and the filled memo keeps that source in an HTML comment. Tests fail if the memo and the metrics differ, or if "largest, fastest growing, most late responses" stops being true.
**Q:** Root-cause counts are estimates from AI labels, so how do you know dispute complaints really grew? **A:** A count that uses no labels agrees: the CFPB sub-issue for unresolved purchase disputes went from 11,541 to 21,314 (memo_numbers.json: exact_counts), and the estimate rose at all ten of the largest issuers.

## Day 7

### D-38 change to `src/rca/memo.py` + `reports/memo.template.md`
Every memo percentage is shown to one decimal place; the whole-percent format was removed, and a test keeps it out.
**Design:** the two dispute growth figures are always labelled, "estimated +94.4% (labelled sample)" for RC-02 vs "+84.7%, exact count" for the CFPB sub-issue.
**Q:** Why do the two dispute growth numbers differ? **A:** 94.4% is a weighted estimate of complaints the model labelled as merchant-dispute root cause; 84.7% is an exact count of one CFPB sub-issue the consumer picked. They measure different things, and both show disputes growing much faster than all complaints (+37.6%).

### `README.md`, `docs/RESUME_BULLETS.md`, `docs/MOCK_INTERVIEW.md`
Final README (PLAN §15), resume bullets (§16) with a source for every number, and 20 interview questions.
**Design:** every percentage in the README was checked by script against the metrics JSON files; the "hand-labelled" wording from the plan's template is replaced, per D-24.
**Q:** How can a reader check a number in your README? **A:** Each section names the metrics file and key it comes from; all files are in `reports/metrics/` and are rebuilt by `make marts spike-rca export-powerbi memo`.

### `sql/memo/04_benchmark_gaps.sql` (Day 7)
Top 5 root-cause share gaps vs peers over all 24 months, written to `memo_numbers.json` → `benchmark_top_gaps`, so the README's benchmark finding has a source file.
**Design:** same definition as the Power BI page 3 matrix (pooled peer share inside the issuer stream); "All other" is in the peer share but not in the ranking.
**Q:** What's the difference between this and the 1.44 in RECONCILE.md? **A:** RECONCILE row 5 is one fixed test cell (Capital One, fees, January 2025) used to check the DAX measure. The largest gap over the full period is American Express rewards at 3.01× the peer share.
