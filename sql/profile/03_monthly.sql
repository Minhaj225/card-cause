-- Monthly volume and narrative coverage. Credit card from stg; all products from raw
-- (deduplicated on complaint_id) as the denominator for the publication-lag check.
WITH cc AS (
    SELECT month,
           count(*)                                   AS cc_rows,
           count(*) FILTER (WHERE has_narrative)      AS cc_narrative_rows,
           count(DISTINCT date_received)              AS days_with_data,
           min(date_received)                         AS first_day,
           max(date_received)                         AS last_day,
           bool_and(is_full_month)                    AS is_full_month
    FROM stg.complaints
    GROUP BY month
),
allp AS (
    SELECT month,
           count(*)                                   AS all_rows,
           count(*) FILTER (WHERE has_nar)            AS all_narrative_rows
    FROM (
        SELECT DISTINCT ON (complaint_id)
               CAST(date_trunc('month', CAST(date_received AS DATE)) AS DATE) AS month,
               trim(narrative) <> '' AS has_nar
        FROM raw.complaints
    )
    GROUP BY month
)
SELECT cc.*,
       round(cc_narrative_rows / cc_rows, 4)           AS cc_narrative_coverage,
       allp.all_rows,
       allp.all_narrative_rows,
       round(all_narrative_rows / all_rows, 4)         AS all_narrative_coverage
FROM cc LEFT JOIN allp USING (month)
ORDER BY month;
