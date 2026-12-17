-- star.*: the Power BI model (PLAN §8.3, D-12). Built from the marts, no LLM.
-- Display text comes from two registered inputs (config + taxonomy, see export_powerbi.py):
--   star_root_causes(root_cause_key, root_cause, short_label, definition, sort_order, colour)
--   star_company_names(company_group, company_short)
CREATE SCHEMA IF NOT EXISTS star;

-- One row per day from the first to the last full month (no gaps, so Power BI accepts it
-- as the date table). is_spike_month marks the D-13 spike month.
CREATE OR REPLACE TABLE star.dim_date AS
WITH bounds AS (
    SELECT min(month) AS d0, CAST(max(month) + INTERVAL 1 MONTH - INTERVAL 1 DAY AS DATE) AS d1
    FROM mart.weight_cells
),
days AS (
    SELECT CAST(unnest(generate_series(d0, d1, INTERVAL 1 DAY)) AS DATE) AS date FROM bounds
)
SELECT
    CAST(strftime(d.date, '%Y%m%d') AS INTEGER)      AS date_key,
    d.date,
    CAST(year(d.date) AS INTEGER)                    AS year,
    CAST(month(d.date) AS INTEGER)                   AS month_num,
    strftime(d.date, '%b')                           AS month_name,
    strftime(d.date, '%Y-%m')                        AS year_month,
    CAST(date_trunc('month', d.date) AS DATE)        AS month_start,
    m.month IS NOT NULL                              AS is_full_month,
    coalesce(m.is_spike, false)                      AS is_spike_month
FROM days AS d
LEFT JOIN mart.spike_months AS m ON m.month = CAST(date_trunc('month', d.date) AS DATE)
ORDER BY d.date;

-- D-33 streams.
CREATE OR REPLACE TABLE star.dim_stream AS
SELECT * FROM (VALUES
    (1, 'issuer', 'Card issuers'),
    (2, 'bureau', 'Credit bureaus')
) AS t (stream_key, stream, stream_label);

-- One row per company group (D-30 top 10 + 'All other', D-33 'Credit bureaus').
-- The stream is not repeated here: dim_stream is the only place to filter it.
CREATE OR REPLACE TABLE star.dim_company AS
WITH g AS (
    SELECT company_group, stream,
           CASE WHEN company_group IN ('All other', 'Credit bureaus') THEN NULL
                ELSE min(volume_rank) END AS volume_rank,
           count(*) AS companies_in_group
    FROM mart.company_group
    GROUP BY company_group, stream
)
SELECT
    CAST(row_number() OVER (
        ORDER BY CASE g.company_group WHEN 'All other' THEN 1 WHEN 'Credit bureaus' THEN 2
                 ELSE 0 END, g.volume_rank) AS INTEGER)   AS company_key,
    g.company_group,
    coalesce(n.company_short,
             CASE g.company_group WHEN 'All other' THEN 'All other issuers'
                  ELSE g.company_group END)               AS company_short,
    CASE WHEN g.stream = 'bureau' THEN 'Credit bureaus'
         WHEN g.company_group = 'All other' THEN 'All other issuers'
         ELSE 'Top issuers' END                           AS peer_group,
    CAST(g.volume_rank AS INTEGER)                        AS volume_rank,
    CAST(g.companies_in_group AS INTEGER)                 AS companies_in_group
FROM g
LEFT JOIN star_company_names AS n USING (company_group)
ORDER BY company_key;

CREATE OR REPLACE TABLE star.dim_root_cause AS
SELECT root_cause_key, root_cause, short_label, definition,
       CAST(sort_order AS INTEGER) AS sort_order, colour
FROM star_root_causes
ORDER BY sort_order;
