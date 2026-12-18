# CardCause — Root-Cause Analysis of CFPB Credit-Card Complaints

## Headline finding

Mishandled merchant disputes and refunds are the largest root cause of complaints about US
credit-card issuers, at an estimated **16.2%** of complaints, and the fastest growing: up an
**estimated 94.4%** in the last 12 months vs the 12 before (labelled sample). In the same period
all issuer complaints rose **37.6%** (exact count). The exact CFPB count for the matching sub-issue
rose **84.7%**. **Recommendation:** rebuild the merchant-dispute process first. Fund that steady
growth, not the January 2025 spike, which was a broad one-month surge.

<sub>Sources: `reports/metrics/memo_numbers.json` → `root_causes.RC-02.share`,
`root_causes.RC-02.yoy_l12m_pct`, `exact_counts.yoy_l12m_pct`, `exact_counts.dispute_yoy_l12m_pct`.
All percentages in this README are shown to one decimal place and not rounded further (D-38).</sub>

**Deliverables:** [one-page decision memo (PDF)](reports/memo.pdf) ·
[Power BI report (.pbix)](powerbi/cardcause.pbix) ·
[video walkthrough](https://youtu.be/-p5VjaN2WKc) ·
[decision register](DECISIONS.md) · [file-by-file walkthrough](docs/WALKTHROUGH.md)

## Business problem and stakeholder

**Stakeholder:** Head of Complaints at a US credit-card issuer (hypothetical).

> "Our complaint volume moves month to month, but the CFPB's issue field only tells us what
> the consumer ticked on a form, not why the problem happened. I need to know which root
> causes (operational failures on our side) drive complaints, which of them are growing,
> how we compare with peer issuers, and which root causes are tied to untimely responses.
> Give me three fixes I can fund next quarter, ranked, each backed by a number."

**Decision this informs:** which three operational fixes to fund next quarter, ranked by
the complaint volume, growth and timeliness risk each root cause carries.

## Data

| | Value | Source |
|---|---|---|
| Source | CFPB Consumer Complaint Database **Narratives Archive** (FOIA Electronic Reading Room) | D-03 |
| Window | July 2024 – June 2026, 24 full months | D-20, `profile.json` `overall.full_months` |
| Product | "Credit card" (general-purpose and store cards) | D-01 |
| Rows read (all products) | 12,549,970 | `profile.json` `overall.raw_rows` |
| Credit-card complaints in window | 179,521 | `marts_summary.json` `complaints_full_months` |
| … about card issuers / about the three credit bureaus | 142,308 / 37,213 | `marts_summary.json` `complaints_by_stream` |
| … with a published narrative | 76,431 | `marts_summary.json` `frame_rows` |
| Narratives labelled by the AI model | 20,063 (26.2% of narratives, a seeded random sample) | `marts_summary.json` `labelled_ok_rows`, `label_coverage` |

**Why the archive:** on 14 August 2026 the CFPB stopped publishing complaint narratives in
the live database, so the archive is now the official source of the text. Narratives for
the last weeks before that cutoff were mostly never published, so the window ends in June 2026
(D-20, `reports/figures/02_narrative_coverage.png`).

**Volumes vs mix:** volumes count *all* credit-card complaints (exact). Root-cause shares are
estimates from the labelled narratives, weighted by month × company group so the sample
represents all complaints (D-21, D-31). Equifax, TransUnion and Experian file a large block of
complaints under "Credit card". They are kept as a separate "Credit bureaus" stream, and the
issuer analysis runs without them (D-33).

**Limitations:** complaints are one-sided and unverified. There are no customer or account
counts, so volume doesn't rank issuers by quality. Only consumers who consented to publication
have a narrative. US only. Some narratives are near-identical credit-repair templates (D-34).

## Method

```mermaid
flowchart LR
  A[CFPB narratives archive] --> B[DuckDB: raw and staging]
  B --> C[AI labels: 10 root causes]
  B --> D[SQL marts: weighted to all complaints]
  C --> D
  C --> E[Validation on held-out labels]
  D --> F[Spike analysis]
  D --> G[Power BI report]
  D --> H[One-page memo]
  F --> H
```

**Pipeline.** Resumable downloads with SHA-256 manifest → DuckDB `raw` (all products) →
`stg` (credit card, typed, de-duplicated) → `core.labels` (cached LLM labels) → `mart.*`
(weighted volumes, shares, trends, timeliness, benchmark, spike decomposition) → Parquet star
schema → Power BI. All SQL lives in `sql/`, and every step is a `make` target.

**Taxonomy (10 root causes, `taxonomy/taxonomy.md` v1.2).** Each category has a definition,
include/exclude rules and a tie-break rule. Categories with fewer than 5 reference rows were
merged (D-25).

| Key | Root cause |
|---|---|
| RC-01 | Unauthorized-charge or fraud claim mishandled |
| RC-02 | Merchant or partner dispute/refund mishandled |
| RC-03 | Identity theft or account opened without consent |
| RC-05 | Payment not processed, posted or allocated correctly |
| RC-06 | Fee, interest or term not as disclosed or agreed |
| RC-07 | Rewards, offers or card benefits not honoured |
| RC-08 | Account decision without adequate notice or reason |
| RC-09 | Hardship, collections or payment-plan handling |
| RC-11 | Customer-service, communication or account-records failure |
| RC-12 | Other / insufficient information |

**Prompt design (`prompts/prompt_v2.txt`, `prompts/schema.json`).** System prompt = role,
full taxonomy and ordered rules. There are no few-shot examples, so no reference label can
leak into the prompt. Each request
carries a shuffled, ID-tagged batch of 40 narratives. The response must follow a JSON schema
and return exactly the same IDs, plus a verbatim evidence quote for each label. The CFPB issue
is passed as context, with an instruction not to copy it. The model is `gemini-3.5-flash-lite`
at default sampling: this model ignores temperature, so reproducibility comes from the label
cache (D-22).

**Validation.** There is a 200-row reference set (80 dev / 120 test, seeded random sample, D-08).
**Important (D-24):** 197 of the 200 reference labels were written by Claude (an AI assistant)
and 3 by the author. The metrics below therefore measure *agreement between two AI models*,
not accuracy against a human benchmark. The prompt was tuned on dev only. Test was run once on
the frozen prompt (`reports/metrics/test_runs.jsonl`).

| Test split (n = 120), prompt v2 | Value | Source |
|---|---|---|
| Accuracy | 0.7833 (95% CI 0.7083–0.85) | `validation_v2_test_test-b40.json` |
| Macro-F1 | 0.7529 (95% CI 0.6334–0.8309) | same |
| Cohen's κ | 0.7522 | same |
| Baseline "root cause = most common for the CFPB issue" | accuracy 0.45, macro-F1 0.2519 | same, `baseline_issue_mode` |
| Evidence quote not found verbatim | 0.025 | same, `evidence_not_found_rate` |
| Second model (Groq `openai/gpt-oss-120b`) vs Gemini | agreement 0.775, κ 0.7391 | `second_opinion_v2_test.json` |
| Run-to-run, same prompt twice on dev | agreement 0.9125, κ 0.8997 | `validation_v1_dev_dev-b40-r1.json` `vs_runs` |

Acceptance bar (D-10, test macro-F1 ≥ 0.70 and accuracy ≥ 0.75): met. Per-class test F1 ranges
from 0.9 (RC-02) to 0.375 (RC-12, "Other", the weakest class). Confusion matrix:
`reports/figures/06_confusion_v2_test_test-b40.png`. There is **no intra-rater (human
consistency) κ**: the planned blind re-label was dropped along with human labelling (D-24, D-08 note).

**Batch-size effect (D-17).** On dev with prompt v1, batch 40 scored macro-F1 0.659 vs 0.6643 at
batch 10 (`validation_v1_dev_*.json`). The drop of 0.0053 is within the pre-set 0.03 tolerance,
so batch 40 was used, which is 4× fewer requests.

**Free-tier usage (`reports/metrics/llm_runs.csv`).** The production run (`classify:main`) used
575 successful requests and 9,615,726 tokens over 15–17 December 2026. It also hit 180 failed
attempts (HTTP 503 overload), which an unattended wrapper retried within a daily cap (D-29).
All LLM work in the project took 821 requests and 9,978,222 tokens. Cost: ₹0, free tiers
only, and no billing account is linked anywhere. **Data-use note:** free-tier prompts may be
used by the provider. Only the public CFPB narrative, its ID, the product/issue context and the
taxonomy were sent.

## Analysis

All figures below are about card issuers (bureaus excluded), July 2024 – June 2026.

**Root-cause mix** (`memo_numbers.json` `root_causes.*.share`): merchant dispute/refund 16.2%,
unauthorized-charge/fraud claim 15.7%, customer-service/records failure 11.5%, payment
processing 11.4%, fees/interest/terms 11.4%.

**Trends** (last 12 months vs the 12 before, `memo_numbers.json`): all issuer complaints
+37.6% (exact count). Estimated by root cause: merchant disputes +94.4%, fraud claims +54.3%,
customer service +53.1%, fees/interest/terms +29.4%. Dispute complaints are estimated to have
grown at 10 of the 10 largest issuers (`dispute_growth`). The exact CFPB sub-issue count for
unresolved purchase disputes went from 11,541 to 21,314 (+84.7%, exact count). These two
growth figures measure different things and both point the same way.

**Spike RCA** (`spike_rca.json`, `reports/rca/spike_finding.md`): the largest month-on-month
rise was January 2025, with 6,330 complaints, +1,544 (+32.3%). February fell back to 4,836.
The rise was broad:
- The largest root cause, identity theft (RC-03), explains 22.3% of it.
- No single root cause at one company explains more than 9.4% of it.
- By company, "All other" issuers explain 30.9% and Capital One 24.7% (exact counts).

The narrative-only and all-complaint rises match (33.7% vs 32.3%), and no issue labels were
added or dropped, so it is not a data artifact.

**Company benchmark** (`memo_numbers.json` `benchmark_top_gaps`, all 24 months): the largest
gap against peers is rewards and card benefits at American Express. That root cause is 17.7% of
its complaints vs 5.9% for all issuers together, an index of 3.01. Next: rewards at JPMorgan Chase
(index 2.77), then fees, interest and terms at Bread Financial (2.50) and Synchrony (2.33). Peer
share = pooled share across all issuers (D-30). Because there are no account counts, the index
compares each issuer's mix of complaints, not service quality per customer.

**Timeliness:** issuers respond on time to nearly everything. Merchant disputes have the most
late responses, an estimated 271 over 24 months, with 98.8% timely (`memo_numbers.json`
`root_causes.RC-02`).

**Issue vs root cause:** the CFPB issue a consumer picks is a weak guide to the root cause.
The issue-based baseline reaches only 0.45 accuracy against the reference labels (above).
The full weighted crosstab is the mart table `mart.issue_vs_root_cause`
(`sql/marts/07_issue_vs_root_cause.sql`). It is not charted in the report.

## Dashboard

Power BI Desktop (free) on a Parquet star schema: `fact_complaint` with date, company group,
root cause and stream dimensions (`powerbi/model_spec.md`, D-12). It has **29 DAX measures**
(`powerbi/pbip/cardcause.SemanticModel/definition/tables/_Measures.tmdl`), including
Complaints (weighted), MoM % and YoY % (per month, latest month, last 12 months), Root Cause
Share %, Peer Share %, Share Index vs Peers, Timely Response %, Untimely Complaints, Monetary
Relief %, Top Root Cause, and a measure-driven headline sentence. Every headline number was
reconciled against the SQL marts (`powerbi/RECONCILE.md`, `powerbi/WINDOWS_NOTES.md`).

Files: [`powerbi/cardcause.pbix`](powerbi/cardcause.pbix) and the
[video walkthrough](https://youtu.be/-p5VjaN2WKc). Publish-to-web needs a paid licence, so the
report is shared as the file, screenshots and video.

![Executive summary](docs/screenshots/01_executive_summary.png)
*Executive summary: 142,308 issuer complaints, latest month −3.5% MoM, last 12 months +37.6% YoY.*

![January 2025 spike](docs/screenshots/02_spike.png)
*The January 2025 spike (+32.3%) was a broad one-month surge.*

![Root-cause drilldown](docs/screenshots/03_drilldown.png)
*Root-cause share by month. Merchant disputes are up an estimated 94.4% (labelled sample;
the page title shows it as +94%), against +37.6% for all issuer complaints (exact). The exact
CFPB dispute sub-issue count rose 84.7%.*

![Company benchmark](docs/screenshots/04_benchmark.png)
*Company benchmark: each issuer's root-cause share vs the peer average.*

## Recommendations

Ranked (D-37). The full reasoning is in the [memo](reports/memo.pdf).

1. **Rebuild the merchant-dispute process:** one owner per case, an evidence checklist, and a
   written reason before a dispute is closed or a credit reversed. *Evidence:* 16.2% of
   complaints, an estimated +94.4% in a year, the most late responses.
2. **Add a second review before denying a fraud claim.** *Evidence:* 15.7% of complaints, an
   estimated +54.3% in a year; 27.4% of these ended with the issuer paying money back.
3. **Show fees, interest and promotional terms at the point of decision.** *Evidence:* 11.4%
   of complaints, an estimated +29.4% in a year; 26.2% ended with money paid back.
   Customer-service failures are slightly more common, but that category is broader and its
   labels less reliable (test F1 0.67 vs 0.81).

<sub>Sources: `memo_numbers.json` `root_causes.RC-02/RC-01/RC-06` (`share`, `yoy_l12m_pct`,
`monetary_relief_pct`); `validation_v2_test_test-b40.json` `per_class`.</sub>

## What didn't work

Full notes: [`reports/what_didnt_work.md`](reports/what_didnt_work.md) and
[`reports/error_analysis/`](reports/error_analysis/).

- **No human gold set.** Labelling 200 rows by hand took too long, so an AI labelled them
  (D-24). That is the biggest caveat in the project: the metrics show agreement, not accuracy.
- **First model choice failed.** `gemini-3.8-flash` succeeded on 2 of 19 attempts over two days
  (HTTP 503), and failed attempts still used up the 20-request daily quota. Switched to
  `gemini-3.5-flash-lite` (D-06).
- **Prompt v1 had contradicting rules.** Credit-repair templates went to "identity theft", and
  RC-12 recall on dev was 0.0833. Prompt v2 re-ordered the rules: dev macro-F1 went from 0.659
  to 0.7255 (`validation_v2_dev_dev-b40.json`, D-27). RC-12 is still the weakest class.
- **Two categories were too rare to validate** (3 and 2 reference rows), so they were merged
  into their neighbours (D-25).
- **Labelling the full frame did not fit the free quota** (76,431 narratives). A 20,000-row
  seeded random sample with post-stratified weights replaced it (D-07, D-31).
- **The strict evidence check over-stated hallucination.** Most "missing" quotes differed only
  in case or punctuation, so a looser match is reported next to the strict one (D-28).
- **Gold labels were not corrected.** Two reference labels flagged as possibly wrong in error
  analysis were left unchanged, because changing them would move the reference towards the model (D-27).

## Reproduce

```bash
make setup          # uv sync (Python 3.13, uv.lock), .env from .env.example, folders
make download       # archive ZIPs + data/raw/MANIFEST.csv; resumable
make ingest         # ZIPs → DuckDB raw + stg (no extraction to disk)
make profile        # profile.json + figures 01–05
make test lint
```

**LLM keys (free tiers, no card):** create a Google AI Studio key and a Groq key, put them in
`.env` (`GEMINI_API_KEY`, `GROQ_API_KEY`), and enter the current free-tier limits you see in the
consoles into `config/settings.yaml` (`limits`). Never link billing.

**Labelling:** `make estimate-quota` shows requests, tokens and days before anything runs.
`make classify-all CONFIRM=yes` (or `make classify-daily` for unattended runs) labels the frame.
Labels are cached per `(complaint_id, prompt_version, model, run_id)`. After a quota reset, run
the same command again: finished rows are skipped. Validation uses `make classify-gold` and
`make validate` (see `make help`).

**Analysis:** `make marts spike-rca export-powerbi memo` rebuilds every mart, metric file,
Parquet export and the memo from the cached labels. No LLM is called.

**What a clean checkout reproduces without the data:** `make setup test lint` (DB tests skip).
The DuckDB file (3.9 GB) and the ZIPs are not committed (D-14). A full rebuild of the labels would
need the downloads plus the labelling run again (the original
production run spanned 15–17 December 2026, `llm_runs.csv`). Checked on 2026-12-18: re-running
the analysis targets from the cached labels reproduced `reports/memo.md` and the Parquet
exports byte-for-byte. The JSON metrics differed only in a timestamp and in the last digit of
two floats.

**Folder map**

| Folder | Contents |
|---|---|
| `src/rca/` | Python modules (download, ingest, profile, sampling, labelling app, LLM client, classify, validate, marts, spike RCA, Power BI export, memo) |
| `sql/` | All SQL: `staging/`, `profile/`, `core/`, `marts/`, `star/`, `memo/` |
| `prompts/`, `taxonomy/` | Versioned prompts, JSON schema, taxonomy |
| `labels/` | 200-row reference set with narratives (public CFPB text) |
| `reports/` | `metrics/*.json` (every number's source), `figures/`, `rca/`, `error_analysis/`, memo |
| `powerbi/` | `.pbix`, PBIP project, Parquet exports, DAX, build guide, reconciliation |
| `docs/` | Walkthrough, reading pack, data dictionary, screenshots, video script |
| `tests/` | pytest suite |

Cost: ₹0. Free tiers only; no billing account is linked anywhere.

---

*Independent portfolio analysis of public CFPB data. Not affiliated with or endorsed by
the CFPB or any company named. The stakeholder is hypothetical. Complaint narratives are
consumers' unverified accounts.*
