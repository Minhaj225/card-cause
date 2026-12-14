-- stg.complaints: typed credit-card complaints in the stored window (PLAN §8.2, D-01, D-02, D-19).
-- Parameters (set by rca.sql_runner): products, exclude_sub_products, window_start,
-- window_end, stored_until.
--
-- * One row per complaint_id. If an ID appears in more than one export, the row from the
--   highest export number (the most recent publication) is kept.
-- * Rows with and without a narrative are kept; has_narrative marks the labelling pool.
-- * is_full_month = the month is inside the trend window (Aug 2024 – Jul 2026). Rows from
--   1–14 Aug 2026 are stored with is_full_month = false and excluded from trends.

CREATE SCHEMA IF NOT EXISTS stg;

CREATE OR REPLACE TABLE stg.complaints AS
WITH ranked AS (
    SELECT
        r.*,
        l.export_no,
        row_number() OVER (
            PARTITION BY r.complaint_id ORDER BY l.export_no DESC
        ) AS rn
    FROM raw.complaints AS r
    JOIN raw.load_log AS l USING (source_file)
),
typed AS (
    SELECT
        CAST(complaint_id AS BIGINT)                      AS complaint_id,
        CAST(date_received AS DATE)                       AS date_received,
        nullif(trim(product), '')                         AS product,
        nullif(trim(sub_product), '')                     AS sub_product,
        nullif(trim(issue), '')                           AS issue,
        nullif(trim(sub_issue), '')                       AS sub_issue,
        nullif(trim(narrative), '')                       AS narrative,
        nullif(trim(company), '')                         AS company_raw,
        nullif(trim(state), '')                           AS state,
        nullif(trim(zip_code), '')                        AS zip_code,
        nullif(trim(tags), '')                            AS tags,
        nullif(trim(submitted_via), '')                   AS submitted_via,
        nullif(trim(company_public_response), '')         AS company_public_response,
        nullif(trim(company_response), '')                AS company_response,
        CASE trim(timely_response) WHEN 'Yes' THEN true WHEN 'No' THEN false END
                                                          AS timely_response,
        TRY_CAST(nullif(trim(date_sent_to_company), '') AS DATE)
                                                          AS date_sent_to_company,
        source_file,
        export_no
    FROM ranked
    WHERE rn = 1
)
SELECT
    complaint_id,
    date_received,
    CAST(date_trunc('month', date_received) AS DATE)      AS month,
    product,
    sub_product,
    issue,
    sub_issue,
    narrative,
    narrative IS NOT NULL                                 AS has_narrative,
    coalesce(length(narrative), 0)                        AS narrative_chars,
    company_raw,
    -- Light normalisation only; variant merging is decided after profiling.
    upper(regexp_replace(company_raw, '\s+', ' ', 'g'))   AS company,
    state,
    zip_code,
    tags,
    submitted_via,
    company_public_response,
    company_response,
    timely_response,
    date_sent_to_company,
    date_received <= CAST(getvariable('window_end') AS DATE) AS is_full_month,
    source_file,
    export_no
FROM typed
WHERE list_contains(getvariable('products'), product)
  AND NOT coalesce(list_contains(getvariable('exclude_sub_products'), sub_product), false)
  AND date_received BETWEEN CAST(getvariable('window_start') AS DATE)
                        AND CAST(getvariable('stored_until') AS DATE);
