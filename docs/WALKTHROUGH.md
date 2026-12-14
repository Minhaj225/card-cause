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
**Q:** How do you stop yourself from biasing the gold labels? **A:** I labelled before seeing any model output, the tool has no default choice, and the re-label round hides my first labels so the κ measures real consistency.
