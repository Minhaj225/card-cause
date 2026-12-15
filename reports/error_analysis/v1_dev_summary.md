# Error analysis: prompt v1 on DEV (gemini-3.5-flash-lite)

Dev split only (80 rows). No test row was read. Reference labels: 197 by Claude, 3 by
Minhaj (D-24), so every figure here is **agreement with the reference labels**, not
accuracy against a human benchmark.

Source files: `reports/metrics/validation_v1_dev_dev-b10.json`,
`reports/metrics/validation_v1_dev_dev-b40-r1.json`, and the per-row lists
`v1_dev_dev-b10.md` (25 disagreements) and `v1_dev_dev-b40-r1.md` (23 disagreements).
16 rows are wrong in both runs.

Cause buckets were assigned by Claude, who also wrote the reference labels. That is a
conflict of interest, so the "reference-label error" bucket only lists **candidates**:
Minhaj decides whether any gold label changes (D-10, D-24). No gold label was changed.

## Errors of the adopted run (dev-b40-r1, batch 40) by cause

| Cause | n | Rows (reference → predicted) |
|---|---|---|
| Prompt gap | 10 | 10459732, 11108367, 11590466, 13433526 (RC-12 → RC-03: template identity-theft deletion requests); 16578492 (RC-12 → RC-09), 10461834 (RC-12 → RC-11), 11889834 (RC-12 → RC-11) (statute-citing or boilerplate letters); 12016833 (RC-12 → RC-02, prepaid/gift card, outside card servicing); 14227588 (RC-05 → RC-11, refund cheque lost: RC-11 chosen despite a specific failure); 13379175 (RC-09 → RC-05, payment plan refused) |
| Taxonomy ambiguity | 5 | 15473377 (RC-02 → RC-01: RC-01 definition lists "reversing a provisional credit"); 14391826 (RC-03 → RC-06: RC-06 includes a hard pull the screen said "may" happen); 13276578 (RC-06 → RC-05: residual interest after payoff sits between the two); 11972579 (RC-09 → RC-06: changed payment-plan terms fit both); 10381843 (RC-12 → RC-11: privacy / data sharing has no home) |
| Ambiguous narrative | 6 | 18633572 (RC-05 → RC-11), 11999733 (RC-08 → RC-03), 16197993 (RC-09 → RC-05), 10338906 (RC-11 → RC-05), 21612369 (RC-12 → RC-06), 16758935 (RC-12 → RC-11) |
| Reference-label error (candidates, Minhaj decides) | 2 | 13790237 (ref RC-05 +RC-02, predicted RC-02: a scam chargeback being clawed back fits RC-02's include list); 18724333 (ref RC-09 +RC-11, predicted RC-11: "systems cannot find the account it reports" fits RC-11's account-records definition) |
| **Total** | **23** | |

## What stands out

1. **RC-12 (Other / insufficient information) is the weak class.** In dev-b40-r1 the
   model gave RC-12 to 1 of the 12 rows the reference labels RC-12 (recall 0.0833); in
   dev-b10 it gave RC-12 to 4 of 12 (recall 0.3333) (validation JSONs, `per_class`).
   11 of the 23 dev-b40-r1 errors have reference RC-12.
2. **Prompt v1 contradicts itself.** Rule 2 sends credit-report complaints to
   "identity theft first"; rule 3 and RC-03's exclude list send templated claims with no
   account facts to RC-12. The model follows rule 2: 4 identical-style
   "information was heisted, remove these accounts" texts went to RC-03.
3. **RC-11 used as a catch-all.** It absorbs boilerplate letters (3 rows) and cases where a
   specific earlier failure exists (refund cheque lost, payment declined).
4. **Three dev narratives are word-for-word identical** (11108367, 11590466, 13433526).
   They count three times in dev metrics. Worth a note in the README (template campaigns),
   not a change to the gold set without Minhaj's decision.
5. Batch 40 vs 10: 16 errors are shared. Batch 40 got right 9 rows that batch 10 got wrong
   (5 with reference RC-11) and got wrong 7 rows that batch 10 got right (3 with reference
   RC-12). Macro-F1 differs by 0.0053 (D-17 passes).

## Proposed prompt v2 changes (for Minhaj's approval; nothing written yet)

| # | Change | Targets (dev-b40-r1 rows) |
|---|---|---|
| P1 | Replace rule 2 with an explicit order: first apply rule 3 (no account-specific company action described → RC-12), only then route credit-report complaints to their stated cause. Add the test "What did the company do or fail to do? If the narrative never says, use RC-12." | 10459732, 11108367, 11590466, 13433526, 16578492, 10461834, 11889834 (7) |
| P2 | Name out-of-scope topics for RC-12: prepaid or gift cards, privacy / data-sharing preferences, credit-bureau-only disputes, legal theories (UCC, "secured party", arbitration demands). | 12016833, 10381843, 16758935 (3) |
| P3 | Make RC-11 a last resort in a rule, not just in its definition: "If a payment, refund, dispute, hardship or account decision failed, that is the root cause; RC-11 may then be secondary." | 14227588, 18633572 (2) |
| P4 | Hardship precedence: "If the consumer asked for a payment plan or hardship help, or an agreed plan's terms changed, use RC-09 before RC-05/RC-06." | 13379175, 11972579, 16197993 (3) |
| P5 (taxonomy v1.2, needs approval) | RC-01 definition: "reversing a provisional credit" applies only when the consumer did not authorise the charge; add to RC-02 include: "provisional credit reversed on a purchase the consumer made". | 15473377 (1) |

The 6 ambiguous-narrative rows are not targeted. Expected effect is not estimated here: v2
must be measured on dev (D-10 allows up to 2 dev revisions), and test is run once only after
Minhaj approves freezing a version.
