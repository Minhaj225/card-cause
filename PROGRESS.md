NEXT SESSION: Fedora

# PROGRESS.md

## Session 1 — Day 1 (2026-12-14, Fedora)

**Done**
- Scaffold: pyproject (Python 3.13.18 via uv, DuckDB 2.0.1), Makefile (setup/download/ingest/profile/test/lint), .gitignore (verified data/, db/*.duckdb, .env, .venv/ ignored before 1st commit), .env.example, config/settings.yaml, git init (main, no remote). README with stakeholder brief.
- Export #16 inspected, schema approved; D-19 raised and APPROVED; product filter = "Credit card".
- `make download`: exports 7–21, 708,147,155 bytes, SHA-256 in data/raw/MANIFEST.csv (exports 7–20 = 697,645,316 B, matches Session-0 Content-Length). CDN 403s custom User-Agent → default UA.
- `make ingest`: raw.complaints 11,710,067 rows (all products); stg.complaints 184,953 rows. Re-run skips all 15 files (idempotent).
- `make profile`: reports/metrics/profile.json, notebooks/01_profiling.ipynb, reports/figures/01–05.
- Tests: 11 passed (6 synthetic-fixture + 5 on the real DB). Ruff clean.
- docs/WALKTHROUGH.md (Day-1 modules), docs/data_dictionary.md (confirmed columns).

**Profiling summary (source: reports/metrics/profile.json)**
1. Exports split cleanly by date received: 0 rows outside each file's named months; 0 duplicate Complaint IDs across exports.
2. Archive = all complaints. Credit card in stg: 184,953 rows (181,356 in the 24 full months); 75,711 with a narrative.
3. **Right-censoring:** CC volume flat at the end (May–Jul 2026 = 1.00/0.94/1.02 × baseline median) but narratives fall (0.86/0.81/0.52 ×); weekly coverage in Jul 2026 32% → 26% → 12% → 7%; Aug 2026 0%. → D-20.
4. Export 21 covers all of Aug 2026 (to 31 Aug, 667,140 rows) with 1 narrative in total and 0 for credit card; the plan's "1–14 Aug" was wrong.
5. CC narrative coverage swings mid-window too (Feb 2026 0.27 vs 0.40–0.53 around it). → D-21 (volume from all complaints).
6. Product labels: only "Credit card" with 2 sub-products (General-purpose 168,450 rows; Store 20,902 rows, all months); legacy "Credit card or prepaid card" absent.
7. Narrative length (full months): p50 1,017, p90 2,616, p99 6,027, max 32,785 chars; ≈254/654/1,506 tokens at 4 chars/token (heuristic); 1,338 under 100 chars.
8. Companies: 706 total, 534 with narratives; top-10 share of narratives 0.685; 48 companies with ≥100 narratives, 18 with ≥1,000. Name variants: only 2 pairs (case/apostrophe).
9. Issues: 15 issues; largest is "Problem with a purchase shown on your statement" (21,667 narratives), and its monthly share rises through the window (fig 05); no issue appears or disappears abruptly.
10. Nulls in narrative rows: tags 0.81, company_public_response 0.54, others ≤0.005. Consent/disputed columns absent.

**Blocked**
- D-20 (narrative window end) and D-21 (volume basis) PROPOSED, waiting for Minhaj. GATE 1 sign-off waits on them.

**Next:** after D-20/D-21: (if C) add export 6 to settings, download, re-ingest, re-profile, re-test; then GATE 1 → Day 2.

**Files touched:** .gitignore, .env.example, .python-version, pyproject.toml, uv.lock, Makefile, README.md, config/settings.yaml, src/rca/{__init__,config,download,ingest,sql_runner,profile}.py, sql/staging/01_stg_complaints.sql, sql/profile/01–11*.sql, tests/test_staging.py, notebooks/01_profiling.ipynb, reports/metrics/profile.json, reports/figures/01–05*.png, docs/{WALKTHROUGH,data_dictionary}.md, DECISIONS.md, PROGRESS.md.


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
