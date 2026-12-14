# Data dictionary — source columns (confirmed Day 1, 2026-12-14, exports 7–21)

Every export: one UTF-8 CSV per ZIP, comma-delimited, CRLF, quoted fields, no BOM, 16 columns.
The archive holds **all** complaints in each month (all products); the narrative is filled only for some (D-19).

| Source column | raw column | stg column | Notes |
|---|---|---|---|
| Date received | date_received | date_received (DATE), month | Exports split cleanly by this field |
| Product | product | product | D-01 filter: "Credit card" |
| Sub-product | sub_product | sub_product | "General-purpose credit card or charge card", "Store credit card" |
| Issue | issue | issue | Consumer-selected |
| Sub-issue | sub_issue | sub_issue | |
| Consumer complaint narrative | narrative | narrative, has_narrative, narrative_chars | PII redacted as XXXX; amounts as {$n} |
| Company public response | company_public_response | company_public_response | |
| Company | company | company_raw, company | company = upper-cased, whitespace-collapsed |
| State | state | state | |
| ZIP code | zip_code | zip_code | Often partly redacted (e.g. 342XX) |
| Tags | tags | tags | e.g. Older American, Servicemember |
| Submitted via | submitted_via | submitted_via | |
| Date sent to company | date_sent_to_company | date_sent_to_company (DATE) | |
| Company response to consumer | company_response | company_response | |
| Timely response? | timely_response | timely_response (BOOLEAN) | Yes/No |
| Complaint ID | complaint_id | complaint_id (BIGINT) | Unique across all exports |

**Not in the archive** (expected in PLAN §7.3): `Consumer consent provided?`, `Consumer disputed?`. `has_narrative` replaces the consent sanity check.
