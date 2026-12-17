# Power BI export: data dictionary

Files in `powerbi/exports/`, written by `make export-powerbi` (SQL in `sql/star/`). Row counts
and file sizes: `reports/metrics/powerbi_export.json`.

Scope: credit-card complaints received July 2024 – June 2026 (D-01, D-20). `fact_complaint` holds
only the labelled narratives. `sample_weight` scales them to all credit-card complaints (D-21, D-31).

## fact_complaint: one row per labelled complaint

| Column | Type | Meaning |
|---|---|---|
| complaint_id | whole number | CFPB complaint ID |
| date_key | whole number | Date received, as yyyymmdd → `dim_date` |
| company_key | whole number | Company group → `dim_company` |
| stream_key | whole number | Issuer or bureau stream → `dim_stream` |
| root_cause_key | text | LLM root-cause label, e.g. RC-02 → `dim_root_cause` |
| company_name | text | The company itself, for the drill-through table |
| issue | text | CFPB issue the consumer ticked |
| sub_issue | text | CFPB sub-issue; empty when the CFPB has none |
| company_response | text | How the company closed the complaint |
| timely_response | true/false | CFPB flag: the company responded on time |
| is_monetary_relief | true/false | company_response is "Closed with monetary relief" |
| sample_weight | decimal | Complaints this row stands for: the complaints of its month × company group ÷ the labelled rows there (D-31) |
| evidence_span | text | The narrative quote the LLM gave for its label |
| evidence_found | true/false | The quote appears word for word in the narrative (strict check, D-28). Show quotes only where true |

## dim_date: one row per day, no gaps

| Column | Type | Meaning |
|---|---|---|
| date_key | whole number | Key, yyyymmdd |
| date | date | Calendar date (mark the table as the date table on this column) |
| year | whole number | Year |
| month_num | whole number | 1–12, the sort column for month_name |
| month_name | text | Jan, Feb, … |
| year_month | text | 2025-01; sorts correctly as text |
| month_start | date | First day of the month; use this on axes and slicers |
| is_full_month | true/false | The month is complete in the data |
| is_spike_month | true/false | The D-13 issuer spike month (`mart.spike_months`) |

## dim_stream: card issuers or credit bureaus (D-33)

| Column | Type | Meaning |
|---|---|---|
| stream_key | whole number | Key |
| stream | text | issuer / bureau, used inside measures |
| stream_label | text | Card issuers / Credit bureaus, used in slicers and the headline |

## dim_company: one row per company group (D-30)

| Column | Type | Meaning |
|---|---|---|
| company_key | whole number | Key; also the display order |
| company_group | text | The name used in the marts |
| company_short | text | Display name |
| peer_group | text | Top issuers / All other issuers / Credit bureaus |
| volume_rank | whole number | Rank by total complaints among issuers; empty for pooled groups |
| companies_in_group | whole number | Companies pooled in the row |

## dim_root_cause: one row per taxonomy category (v1.2)

| Column | Type | Meaning |
|---|---|---|
| root_cause_key | text | Key, e.g. RC-02 |
| root_cause | text | Full category name |
| short_label | text | Name for axes and column headers |
| definition | text | Definition from taxonomy/categories.yaml |
| sort_order | whole number | Fixed display order |
| colour | text | Fixed hex colour for this category on every page |

## How to read the numbers

- **Volumes are exact by month and company group**, because the weights add up to the real counts.
  Days inside a month are not daily counts, so use months.
- **Anything split by root cause, issue or outcome is an estimate** from the labelled sample. This
  includes Timely Response % and Monetary Relief %. `Labelled Narratives` shows the rows behind it.
- **Bureau figures rest on few narratives**, so read their root-cause split with extra care (D-33).
- **Root causes are LLM labels.** They were validated against reference labels written mostly by
  Claude, not a human benchmark (D-24).
