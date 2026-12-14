-- Credit-card volume and narrative coverage for every month in raw (all exports, incl. the
-- months outside the window). Evidence for D-20: narratives right-censored after Jun 2026.
SELECT
    CAST(date_trunc('month', CAST(date_received AS DATE)) AS DATE)  AS month,
    count(*)                                                        AS cc_rows,
    count(*) FILTER (WHERE trim(narrative) <> '')                   AS cc_narrative_rows,
    round(count(*) FILTER (WHERE trim(narrative) <> '') / count(*), 4) AS cc_narrative_coverage,
    month >= CAST(getvariable('window_start') AS DATE)
        AND month <= CAST(getvariable('window_end') AS DATE)        AS in_window
FROM raw.complaints
WHERE list_contains(getvariable('products'), trim(product))
GROUP BY ALL
ORDER BY month;
