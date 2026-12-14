NEXT SESSION: Fedora

# PROGRESS.md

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
