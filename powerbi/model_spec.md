# Power BI model spec (PLAN §8.3, §13.1; D-12, D-30, D-31, D-33)

Import mode, five Parquet files from `powerbi/exports/`, plus an empty table `_Measures` that holds
the measures. Columns are described in `data_dictionary.md`.

## Relationships

| From (one) | To (many) | Cardinality | Cross-filter | Active |
|---|---|---|---|---|
| dim_date[date_key] | fact_complaint[date_key] | 1 : * | Single | Yes |
| dim_company[company_key] | fact_complaint[company_key] | 1 : * | Single | Yes |
| dim_root_cause[root_cause_key] | fact_complaint[root_cause_key] | 1 : * | Single | Yes |
| dim_stream[stream_key] | fact_complaint[stream_key] | 1 : * | Single | Yes |

There are exactly four. The dimensions are not related to each other.

## Table settings

| Setting | Value |
|---|---|
| Date table | dim_date, marked on `date` |
| Auto date/time | Off |
| Sort by column | dim_date[month_name] by month_num; dim_root_cause[short_label] and [root_cause] by sort_order; dim_company[company_short] by company_key; dim_stream[stream_label] by stream_key |
| Hidden in report view | every `*_key` column in all tables, dim_date[month_num], dim_date[is_full_month], dim_root_cause[sort_order], fact_complaint[sample_weight] |
| Don't summarize | fact_complaint[complaint_id], dim_date[year], dim_company[volume_rank] |

## Design choices

- **The weight lives in the fact table.** Every measure sums `sample_weight`, so any slice adds up
  to real complaint counts by month and company group. Never use a plain count as a volume.
- **The stream is its own dimension.** A single-select slicer (default: Card issuers) sets the view.
  `Issuer Complaints` and `Bureau Complaints` ignore that slicer, so the trend always shows both.
- **Peer share stays inside the stream.** `Peer Share %` removes the company filter only, so issuers
  are compared with issuers.
- **The spike month comes from the data** (`is_spike_month`), not from a typed date.
- **Differences from PLAN §8.3:** no `dim_product` (the scope is one product, D-01); no `confidence`
  (prompt v2 doesn't return it); `is_full_month` only in `dim_date`; `dim_stream` added (D-33).
- **Differences from PLAN §13.2:** MoM/YoY guards and the two KPI-card measures (D-35); the headline
  names the runner-up (D-36); extra measures for the two trend lines, the spike note and the titles.
