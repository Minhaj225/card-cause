---
geometry: "a4paper, margin=1.7cm"
fontsize: 10pt
colorlinks: true
header-includes:
  - \pagestyle{empty}
---

**TO:** Head of Complaints, [credit-card issuer]  **FROM:** Minhaj  **DATE:** 17 December 2026

**RE:** Where credit-card complaints come from, and three fixes to fund next quarter

**Bottom line.** Mishandled merchant disputes and refunds are the largest root cause of complaints about card issuers ({{memo.root_causes.RC-02.share|pct1}}) and the fastest growing, up an estimated {{memo.root_causes.RC-02.yoy_l12m_pct|pct1}} in a year (labelled sample) when all issuer complaints rose {{memo.exact_counts.yoy_l12m_pct|pct1}}. The sharpest monthly spike, January 2025 (+{{spike.spike.mom_pct|pct1}}), was a broad one-month surge and not one issuer's failure, so fund the steady growth in disputes, not the spike.

### What we found

- **Root-cause mix:** merchant dispute or refund mishandled {{memo.root_causes.RC-02.share|pct1}}; unauthorized-charge or fraud claim mishandled {{memo.root_causes.RC-01.share|pct1}}; customer-service, communication or records failure {{memo.root_causes.RC-11.share|pct1}}. The first two are nearly tied.
- **Trend (last 12 months vs the 12 before):** dispute complaints grew at {{memo.dispute_growth.named_issuers_growing|int}} of the {{memo.dispute_growth.named_issuers|int}} largest issuers. Exact counts agree: the CFPB sub-issue for unresolved purchase disputes went from {{memo.exact_counts.dispute_prior_12m|int}} to {{memo.exact_counts.dispute_last_12m|int}} (+{{memo.exact_counts.dispute_yoy_l12m_pct|pct1}}, exact count).
- **Spike:** January 2025 added {{spike.spike.mom_delta|int}} complaints. No single root cause at one company explains more than {{spike.drivers.0.share_of_total_delta|pct1}} of the rise, and part of it was repeated credit-repair letters.
- **Outcomes:** issuers answer nearly everything on time, so timeliness separates root causes only slightly. Merchant disputes have the most late responses, an estimated {{memo.root_causes.RC-02.untimely_est|int}} over 24 months (from {{memo.root_causes.RC-02.untimely_labelled|int}} late cases in the sample).

### Recommendations (ranked)

1. **Rebuild the merchant-dispute process:** one owner per case, a checklist of the evidence needed, and a written reason that answers the customer's evidence before a dispute is closed or a credit reversed. *Evidence:* {{memo.root_causes.RC-02.share|pct1}} of complaints, +{{memo.root_causes.RC-02.yoy_l12m_pct|pct1}} in a year (estimate), most late responses. *Success metric:* dispute complaints per 1,000 disputes filed.
2. **Add a second review before denying a fraud claim,** with a specialist checking the customer's evidence. *Evidence:* {{memo.root_causes.RC-01.share|pct1}} of complaints, +{{memo.root_causes.RC-01.yoy_l12m_pct|pct1}} in a year; {{memo.root_causes.RC-01.monetary_relief_pct|pct1}} of these complaints ended with the issuer paying money back. *Success metric:* share of denied claims later reversed.
3. **Show fees, interest and promotional terms at the point of decision:** the payment needed to clear a promotional balance, and notice before a new fee. *Evidence:* {{memo.root_causes.RC-06.share|pct1}} of complaints, +{{memo.root_causes.RC-06.yoy_l12m_pct|pct1}} in a year; {{memo.root_causes.RC-06.monetary_relief_pct|pct1}} ended with money paid back. *Success metric:* fee and interest complaints per 10,000 accounts. Customer-service failures are slightly more common, but that category is broader and its labels are less reliable (F1 {{test.per_class.RC-11.f1|dec2}} vs {{test.per_class.RC-06.f1|dec2}}).

### How we know

Volumes are exact counts of {{memo.exact_counts.complaints|int}} CFPB credit-card complaints about issuers, July 2024 to June 2026. Root-cause figures are weighted estimates from {{marts.labelled_ok_rows|int}} narratives (issuers and credit bureaus) labelled by an AI model. On {{test.n_gold|int}} test complaints its labels agreed with reference labels at macro-F1 {{test.macro_f1|dec2}} (95% CI {{test.macro_f1_ci95.0|dec2}}–{{test.macro_f1_ci95.1|dec2}}). Those reference labels were almost all written by a second AI model, not by people, so this measures agreement, not accuracy.

### Limits

Complaints are one-sided and unverified. There are no customer or account counts, so volumes don't rank issuers by quality. Only customers who agreed to publish their story have a narrative. US only. The fixes are my reading of the complaint patterns; their effect has not been tested. Complaints about the three credit bureaus are excluded.
