---
geometry: "a4paper, margin=1.7cm"
fontsize: 10pt
colorlinks: true
header-includes:
  - \pagestyle{empty}
---

**TO:** Head of Complaints, [credit-card issuer]  **FROM:** Minhaj  **DATE:** 17 December 2026

**RE:** Where credit-card complaints come from, and three fixes to fund next quarter

**Bottom line.** Mishandled merchant disputes and refunds are the largest root cause of complaints about card issuers (16.2%<!-- memo_numbers.json: root_causes.RC-02.share -->) and the fastest growing, up an estimated 94.4%<!-- memo_numbers.json: root_causes.RC-02.yoy_l12m_pct --> in a year (labelled sample) when all issuer complaints rose 37.6%<!-- memo_numbers.json: exact_counts.yoy_l12m_pct -->. The sharpest monthly spike, January 2025 (+32.3%<!-- spike_rca.json: spike.mom_pct -->), was a broad one-month surge and not one issuer's failure, so fund the steady growth in disputes, not the spike.

### What we found

- **Root-cause mix:** merchant dispute or refund mishandled 16.2%<!-- memo_numbers.json: root_causes.RC-02.share -->; unauthorized-charge or fraud claim mishandled 15.7%<!-- memo_numbers.json: root_causes.RC-01.share -->; customer-service, communication or records failure 11.5%<!-- memo_numbers.json: root_causes.RC-11.share -->. The first two are nearly tied.
- **Trend (last 12 months vs the 12 before):** dispute complaints grew at 10<!-- memo_numbers.json: dispute_growth.named_issuers_growing --> of the 10<!-- memo_numbers.json: dispute_growth.named_issuers --> largest issuers. Exact counts agree: the CFPB sub-issue for unresolved purchase disputes went from 11,541<!-- memo_numbers.json: exact_counts.dispute_prior_12m --> to 21,314<!-- memo_numbers.json: exact_counts.dispute_last_12m --> (+84.7%<!-- memo_numbers.json: exact_counts.dispute_yoy_l12m_pct -->, exact count).
- **Spike:** January 2025 added 1,544<!-- spike_rca.json: spike.mom_delta --> complaints. No single root cause at one company explains more than 9.4%<!-- spike_rca.json: drivers.0.share_of_total_delta --> of the rise, and part of it was repeated credit-repair letters.
- **Outcomes:** issuers answer nearly everything on time, so timeliness separates root causes only slightly. Merchant disputes have the most late responses, an estimated 271<!-- memo_numbers.json: root_causes.RC-02.untimely_est --> over 24 months (from 34<!-- memo_numbers.json: root_causes.RC-02.untimely_labelled --> late cases in the sample).

### Recommendations (ranked)

1. **Rebuild the merchant-dispute process:** one owner per case, a checklist of the evidence needed, and a written reason that answers the customer's evidence before a dispute is closed or a credit reversed. *Evidence:* 16.2%<!-- memo_numbers.json: root_causes.RC-02.share --> of complaints, +94.4%<!-- memo_numbers.json: root_causes.RC-02.yoy_l12m_pct --> in a year (estimate), most late responses. *Success metric:* dispute complaints per 1,000 disputes filed.
2. **Add a second review before denying a fraud claim,** with a specialist checking the customer's evidence. *Evidence:* 15.7%<!-- memo_numbers.json: root_causes.RC-01.share --> of complaints, +54.3%<!-- memo_numbers.json: root_causes.RC-01.yoy_l12m_pct --> in a year; 27.4%<!-- memo_numbers.json: root_causes.RC-01.monetary_relief_pct --> of these complaints ended with the issuer paying money back. *Success metric:* share of denied claims later reversed.
3. **Show fees, interest and promotional terms at the point of decision:** the payment needed to clear a promotional balance, and notice before a new fee. *Evidence:* 11.4%<!-- memo_numbers.json: root_causes.RC-06.share --> of complaints, +29.4%<!-- memo_numbers.json: root_causes.RC-06.yoy_l12m_pct --> in a year; 26.2%<!-- memo_numbers.json: root_causes.RC-06.monetary_relief_pct --> ended with money paid back. *Success metric:* fee and interest complaints per 10,000 accounts. Customer-service failures are slightly more common, but that category is broader and its labels are less reliable (F1 0.67<!-- validation_v2_test_test-b40.json: per_class.RC-11.f1 --> vs 0.81<!-- validation_v2_test_test-b40.json: per_class.RC-06.f1 -->).

### How we know

Volumes are exact counts of 142,308<!-- memo_numbers.json: exact_counts.complaints --> CFPB credit-card complaints about issuers, July 2024 to June 2026. Root-cause figures are weighted estimates from 20,063<!-- marts_summary.json: labelled_ok_rows --> narratives (issuers and credit bureaus) labelled by an AI model. On 120<!-- validation_v2_test_test-b40.json: n_gold --> test complaints its labels agreed with reference labels at macro-F1 0.75<!-- validation_v2_test_test-b40.json: macro_f1 --> (95% CI 0.63<!-- validation_v2_test_test-b40.json: macro_f1_ci95.0 -->–0.83<!-- validation_v2_test_test-b40.json: macro_f1_ci95.1 -->). Those reference labels were almost all written by a second AI model, not by people, so this measures agreement, not accuracy.

### Limits

Complaints are one-sided and unverified. There are no customer or account counts, so volumes don't rank issuers by quality. Only customers who agreed to publish their story have a narrative. US only. The fixes are my reading of the complaint patterns; their effect has not been tested. Complaints about the three credit bureaus are excluded.
