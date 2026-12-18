# Resume bullets (PLAN §16), filled from pipeline output

Every number is followed by its source. Percentages are shown to one decimal place (D-38).
The §16 template says "hand-labelled gold set". That wording is **not allowed** here (D-24):
197 of 200 reference labels were written by Claude, so the bullets say "agreement with an
AI-written reference set".

---

**CardCause: Root-Cause Analysis of CFPB Credit-Card Complaints** | Python, SQL (DuckDB), LLM API, Power BI (DAX) | 12/2026

- Built an LLM-assisted classification pipeline that labelled 20,063 CFPB credit-card complaint
  narratives into a 10-category root-cause taxonomy. On 120 held-out test complaints the labels
  reached macro-F1 0.7529 and accuracy 0.7833 against an AI-written reference set, vs 0.2519 /
  0.45 for an issue-field baseline.
- Modelled 179,521 complaints in SQL marts and a Power BI star schema with 29 DAX measures
  (MoM %, YoY %, root-cause share, peer index, timely-response rate). Showed that a 32.3%
  month-over-month spike in January 2025 was a broad surge: no root cause at one company
  explained more than 9.4% of it.
- Wrote a one-page decision memo with 3 ranked fixes for an issuer's complaints team, led by
  merchant-dispute handling: 16.2% of issuer complaints, up an estimated 94.4% in a year, with
  the most late responses.
- *(optional)* Sourced narratives from the CFPB FOIA archive after their removal from the live
  database. Labelled 20,063 complaints at zero cost on free-tier LLM APIs with 40-item batched,
  cached, resumable, quota-aware requests (575 successful requests, 9,615,726 tokens).

---

## Sources

| Number | Source |
|---|---|
| 20,063 labelled | `reports/metrics/marts_summary.json` `labelled_ok_rows` |
| 10 categories | `taxonomy/categories.yaml` (10 keys) |
| 120 test, macro-F1 0.7529, accuracy 0.7833 | `reports/metrics/validation_v2_test_test-b40.json` `n_gold`, `macro_f1`, `accuracy` |
| Baseline 0.2519 / 0.45 | same file, `baseline_issue_mode` |
| 179,521 complaints | `marts_summary.json` `complaints_full_months` |
| 29 DAX measures | `powerbi/pbip/cardcause.SemanticModel/definition/tables/_Measures.tmdl` (29 `measure` lines) |
| 32.3%, January 2025 | `reports/metrics/spike_rca.json` `spike.mom_pct`, `spike.month` |
| 9.4% | `spike_rca.json` `drivers[0].share_of_total_delta` |
| 3 fixes | D-37 |
| 16.2%, 94.4% (estimate) | `reports/metrics/memo_numbers.json` `root_causes.RC-02.share`, `.yoy_l12m_pct` |
| most late responses | `memo_numbers.json` `root_causes.*.untimely_est` (RC-02 highest, 271) |
| batch 40 | D-17; `config/settings.yaml` |
| 575 requests, 9,615,726 tokens | `reports/metrics/llm_runs.csv`, rows `purpose = classify:main`, `status = ok` |

**Interview caveat to say aloud:** the metrics measure agreement between two AI models, not
accuracy against a human benchmark. A Groq second model agreed with Gemini on 0.775 of test
rows (κ 0.7391, `second_opinion_v2_test.json`).
