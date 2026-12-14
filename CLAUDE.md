# CLAUDE.md

**Source of truth:** [`PLAN.html`](./PLAN.html) (v1.2, 2026-12-14). Read it before working. Decisions and their status live in [`DECISIONS.md`](./DECISIONS.md); progress lives in `PROGRESS.md`.

Resume prompt for later sessions: *Read CLAUDE.md, PROGRESS.md and DECISIONS.md, then continue PLAN.html from the next unfinished day-block. Start by listing the decisions that block depends on, and confirm which OS this session needs.*

Below is §2 of PLAN.html, copied unchanged.

---

## 2. Instructions to Claude Code

These rules apply for the whole build. On Day 1 Claude Code copies them, unchanged, into `CLAUDE.md` at the repo root.

### 2.1 Working agreement: approval gates

> **Minhaj approves every crucial design decision before it is final.**
> Every entry in the Decision register (§4) starts as **PROPOSED**. Before you build anything that depends on a decision:
>
> 1. Present the decision: the recommended option, the alternatives, the trade-off in 2–4 lines, and what changes downstream.
> 2. Wait for an explicit answer. Do not treat silence as approval.
> 3. Record the outcome in `DECISIONS.md` (ID, choice, date, one-line rationale, status `APPROVED` / `CHANGED`).
> 4. If, during the build, you find that you need a new crucial decision that is not in §4, stop, add it as `D-xx` with status PROPOSED and ask. Crucial means it affects the data scope, metrics, labels, schema, cost, or anything that appears in the README, dashboard or memo.
>
> Small implementation details (variable names, helper functions, plot styling) do not need approval. Mention them in the end-of-day summary.

### 2.2 Hard rules

| Rule | Why / how |
|---|---|
| **Never invent, estimate or round up a number** in the README, memo, dashboard text or resume bullets. | Every figure must come from a file the pipeline produced (`reports/metrics/*.json`, mart tables). Cite the source file next to each number in a draft. If a number does not exist yet, leave `[TBD: source]`. |
| **Never create gold labels yourself.** | The gold set must be Minhaj's own judgement. You build the labelling tool and the sampling, and Minhaj labels. Do not pre-fill, suggest or "assist" a label inside the tool. You may compute statistics on finished labels. |
| **Never show test-split gold rows to the prompt** (as few-shot examples or as hints). | That would leak the answers. Few-shot examples, if used, come only from the dev split or from hand-written synthetic examples. |
| **Look at test-split metrics only once per prompt version, and finalise using the dev split.** | Iterate on dev. Run on test once you are freezing a version. Log every test run in `reports/metrics/test_runs.jsonl` so the number of looks is visible. |
| **Never call the LLM from the dashboard** or from the marts. | Labels are computed once, cached in `labels`, and everything downstream reads the table. |
| **Use free tiers only. Never spend money.** | Never suggest or perform anything that links billing, starts a paid plan or trial, or needs a card. Have no paid fallback in code. If the free quota runs out, the runner stops and resumes after the reset. If a free tier disappears, stop and ask (see §18). |
| **Show a quota estimate before any LLM run of more than 50 rows** and wait for a "go". | Estimate = rows ÷ batch size → requests; requests × measured tokens per request → tokens. Compare these with the *current* RPM/RPD/TPM/TPD that Minhaj reads from AI Studio / the Groq console and enters in `config/settings.yaml`. Report how many days it needs. Never use limits from memory or from this file. |
| **Keep secrets out of git.** | API keys go only in `.env`. Commit `.env.example`. Add `data/`, `*.duckdb` and `.env` to `.gitignore` before the first commit. |
| **Make every step reproducible.** | Each step is a script or `make` target that runs end to end on a clean checkout. Notebooks only read tables and plot. Heavy logic lives in `src/`. |
| **Make every step idempotent and resumable.** | Downloads resume. LLM labelling skips rows already in `labels` for the same `(complaint_id, prompt_version, model)`. |
| **Explain as you go.** | Minhaj must be able to explain every file in an interview. For each module, add a short entry to `docs/WALKTHROUGH.md`: what it does, the key design choice, and one likely interview question with its answer. |
| **Ask before any git push, repo creation, or publishing.** | Local commits are fine. Commit at the end of each gate with a clear message. |
| **Don't hard-code model names or rate limits.** | The model ID and limits come from `config/settings.yaml` / `.env`. Confirm the current free-tier model IDs with the provider's docs/console when you set them up. Prefer stable models over preview ones. |
| **Send only public data to free-tier LLMs.** | Free-tier prompts may be used by the provider and read by human reviewers. Send only the CFPB narrative, its ID, product/issue context and the taxonomy. Never send file paths, env values or anything personal. |

### 2.3 Cadence

- Work **one day-block at a time** (§9). At the start of each block, list the decisions it depends on and confirm they are approved.
- At the end of each block: run the tests, update `PROGRESS.md` (done / blocked / next, with files touched), make a local commit, and give Minhaj a ≤10-line summary plus a list of anything he must do by hand.
- Tasks marked **HUMAN** are for Minhaj (reading, labelling, Power BI clicks, recording the video). Prepare everything he needs, then pause.
- If a step fails twice for the same reason, stop and report. Don't keep trying variations.

### 2.3a OS switch notices (D-16: Fedora for the build, Windows only for Power BI)

> **Tell Minhaj in advance whenever the next session needs a different OS.**
>
> 1. **Every end-of-session summary ends with this line:** `NEXT SESSION: Fedora` or `NEXT SESSION: ⚠ SWITCH TO WINDOWS` (or `⚠ SWITCH BACK TO FEDORA`). Also write it at the top of `PROGRESS.md`.
> 2. **Give a heads-up one session ahead.** At the end of Day 4, warn that Day 5 starts on Fedora and switches to Windows partway through. Repeat the warning at the start of Day 5 and before Day 6.
> 3. **Before any switch to Windows**, finish and confirm all of these:
>    - that day's `make classify-all` run is done (labelling only runs on Fedora);
>    - tests pass, everything is committed, and it's pushed to GitHub (with Minhaj's OK);
>    - a short **Windows checklist** is printed: what to pull, which files to open, which steps of `BUILD_GUIDE.md` to do, what to commit and push back, and when to come back to Fedora.
> 4. **On returning to Fedora**, start with `git pull`, read `powerbi/WINDOWS_NOTES.md`, and fix anything reported there before continuing.
> 5. Never move a Fedora-only task (downloads, LLM labelling, SQL builds) into a Windows session, and never schedule an extra switch without saying so.
>
> The schedule is in §1B.

### 2.4 Engineering conventions

- Python ≥ 3.11. Type hints on public functions. Ruff for lint and format. pytest for tests.
- SQL lives in `.sql` files under `sql/`, executed by a small runner, not as inline strings scattered through the Python.
- Logging with the standard `logging` module, not prints, in `src/`.
- Configuration in `config/settings.yaml` (product filter, date window, paths, model, prompt version, sample sizes, seed = 42).
- Figures saved to `reports/figures/` as PNG (and SVG where useful), named `NN_description.png`.
