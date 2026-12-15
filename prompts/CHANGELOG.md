# Prompt changelog

Every number cites the file it comes from. All metrics are agreement with the reference
labels (197 by Claude, 3 by Minhaj, D-24), not accuracy against a human benchmark.

## v2 — 2026-12-15 (D-27) — freeze candidate; not yet run on test
- **Why:** v1 dev error analysis (reports/error_analysis/v1_dev_summary.md): 23 of 80 dev rows
  disagreed at batch 40; 11 of them had reference RC-12; v1 rule 2 ("identity theft first")
  contradicted rule 3 (templates → RC-12).
- **Changes (rules block only; categories render from taxonomy v1.2):**
  1. The "what did the company do or fail to do?" test runs first; templates, bare
     fraudulent-account deletion requests, legal theories and out-of-scope topics (prepaid /
     gift cards, privacy, bureau-only disputes) → Other / insufficient information.
  2. Hardship first (payment-plan requests or changed plan terms → RC-09 before RC-05/RC-06).
  3. Credit-report complaints go to their stated cause only after rule 1.
  4. A reversed provisional credit on a purchase the consumer made → merchant dispute.
  5. Service/communication/records is a last resort; it may be secondary.
- **Dev result (gemini-3.5-flash-lite, batch 40, run dev-b40):** macro-F1 0.7255
  (95% CI 0.6021–0.8063), accuracy 0.7375 (95% CI 0.6375–0.8375), κ 0.7064, evidence not
  found 0.1 (validation_v2_dev_dev-b40.json). v1 at batch 40: macro-F1 0.659, accuracy 0.7125,
  κ 0.6778, evidence not found 0.0375 (validation_v1_dev_dev-b40-r1.json).
- **Freeze rule (D-27, written before the result):** v2's dev macro-F1 is higher than v1's,
  so v2 is the version to freeze. Freezing and the single test run wait for Minhaj's OK.

## v1 — 2026-12-14
- First prompt: category list from taxonomy v1.0/v1.1, four rules, JSON schema with id,
  root_cause, secondary_root_cause, evidence. Dev results at batch 10 and 40 are in
  validation_v1_dev_dev-b10.json and validation_v1_dev_dev-b40-r1.json.
