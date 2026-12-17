# Two-minute video script (PLAN §14.2)

Read at a normal pace (about 150 words a minute). Say the numbers as written. Sources are in HTML comments.

## 0:00–0:15 · The problem
**Show:** dashboard page 1, headline in view.

> A head of complaints at a card issuer sees volume move every month, but the regulator's issue field only says what the customer ticked on a form. I wanted to know what actually went wrong, and which three fixes to fund.

## 0:15–0:40 · Data and pipeline
**Show:** the README on GitHub, pipeline diagram.

> The data is the CFPB's public complaint database. In August 2026 the CFPB stopped publishing the customers' stories there, so I used its official archive. I loaded it into DuckDB, had an AI model label about twenty thousand stories by root cause on a free tier, and weighted them up to all complaints in SQL.
<!-- marts_summary.json: labelled_ok_rows = 20,063 -->

## 0:40–1:05 · Can the labels be trusted?
**Show:** `reports/figures/06_confusion_v2_test_test-b40.png`.

> There are ten root causes. On 120 held-out complaints, the labels matched the reference labels 78 percent of the time, with a macro-F1 of 0.75. Most of those reference labels came from a second AI model, not from people, so this is agreement, not accuracy. The "other" category is the weak spot.
<!-- validation_v2_test_test-b40.json: n_gold, accuracy 0.7833, macro_f1 0.7529, per_class.RC-12.f1 0.375; reference labels: D-24 -->

## 1:05–1:40 · Dashboard
**Show:** page 1 (headline, trend), then page 2 (growth title, table), then the January 2025 marker.

> Mishandled merchant disputes lead, at 16.2 percent of complaints about issuers, with fraud claims close behind. Disputes are also growing fastest: up 94 percent in a year, against 38 percent overall. A count with no AI labels agrees: the CFPB's own category for unresolved disputes rose 85 percent. The January 2025 spike was broad and lasted one month, so I wouldn't fund a fix for it.
<!-- memo_numbers.json: root_causes.RC-02.share, root_causes.RC-02.yoy_l12m_pct, exact_counts.yoy_l12m_pct, exact_counts.dispute_yoy_l12m_pct; spike_rca.json: artifact_checks.next_month_vs_before_pct -->

## 1:40–2:00 · Recommendations
**Show:** `reports/memo.pdf`, recommendations in view.

> So, three fixes, in order: rebuild the merchant-dispute process, add a second review before denying a fraud claim, and make fees and promotional terms clearer. Next, I'd have people label a test set, and add account counts so issuers can be compared fairly.
