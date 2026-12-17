# CardCause — Root-Cause Analysis of CFPB Credit-Card Complaints

> **Status:** work in progress (Day 1 of 7). Findings, metrics and the dashboard will be
> added as the pipeline produces them. Every number in this README will trace to a file
> under `reports/metrics/` or a mart table.

## Headline finding

[TBD: source — written once the analysis is complete]

## Business problem and stakeholder

**Stakeholder:** Head of Complaints at a US credit-card issuer (hypothetical).

> "Our complaint volume moves month to month, but the CFPB's issue field only tells us what
> the consumer ticked on a form, not why the problem happened. I need to know which root
> causes (operational failures on our side) drive complaints, which of them are growing,
> how we compare with peer issuers, and which root causes are tied to untimely responses.
> Give me three fixes I can fund next quarter, ranked, each backed by a number."

**Decision this informs:** which three operational fixes to fund next quarter, ranked by
the complaint volume and timeliness risk each root cause carries.

**What gets built**

| Deliverable | Description |
|---|---|
| Data pipeline | CFPB complaint records with narratives → DuckDB raw/staging → profiling |
| Root-cause taxonomy | 10–12 categories with definitions, inclusion/exclusion rules and examples |
| Gold set | 200 narratives (80 dev / 120 test) labelled by Claude, an AI assistant, using the approved taxonomy (D-24); 3 of them were labelled by the author. Accuracy therefore measures agreement between the classifier and Claude's labels, not a human benchmark. |
| LLM classifier | Temperature-0, JSON-schema-constrained prompt; versioned; cached; ₹0 on free tiers |
| Validation | Accuracy, macro-F1, per-class P/R, confusion matrix, Cohen's κ, bootstrap CI |
| SQL marts | Volume/share by root cause × company × month; outcomes and timeliness; spike decomposition |
| RCA notebook | Largest month-on-month spike decomposed to its driver |
| Power BI report | Star schema, DAX measures, three pages |
| Decision memo | One page, three prioritised recommendations, each tied to a number |

## Data

Source: the CFPB **Consumer Complaint Database Narratives Archive** (FOIA Electronic
Reading Room). On 14 August 2026 the CFPB stopped publishing complaint narratives in the
live database; the archive is now the official source of the narrative text.
Scope: credit-card complaints received July 2024 – June 2026 (24 full months). The archive
holds every complaint, but only some carry a narrative. Narratives for complaints received in
the last weeks before the 14 Aug 2026 cutoff were mostly never published (publication lag), so
the window ends in June 2026 (see `DECISIONS.md` D-20 and `reports/figures/02_narrative_coverage.png`).
Complaint volumes count all credit-card complaints; root-cause shares come from the narratives (D-21).
[TBD: row counts and coverage, from `reports/metrics/profile.json`]

## Dashboard

Power BI Desktop (free) on a star schema exported as Parquet: `fact_complaint` with date, company
group, root cause and stream dimensions (`powerbi/model_spec.md`). Three pages: executive summary,
root-cause drilldown, company benchmark.

Main DAX measures (all in `powerbi/measures.dax`): Complaints (weighted), MoM % and YoY % (per month,
latest month, last 12 months), Root Cause Share %, Peer Share %, Share Index vs Peers, Timely
Response %, Untimely Complaints, Monetary Relief %, Top Root Cause, and the Headline sentence.
[TBD: screenshots, Day 6]

## Method · Analysis · Recommendations · What didn't work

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

[TBD — filled in as each stage is completed]

## Reproduce

```bash
make setup      # uv sync, .env from .env.example, folders
make download   # archive ZIPs + data/raw/MANIFEST.csv
make test
```

Cost: ₹0. Free tiers only; no billing account is linked anywhere.

---

*Independent portfolio analysis of public CFPB data. Not affiliated with or endorsed by
the CFPB or any company named. The stakeholder is hypothetical.*
