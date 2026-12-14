-- Daily counts in the first, last full, and stored partial months (partial-month check).
SELECT date_received, month, is_full_month,
       count(*) AS rows_all, count(*) FILTER (WHERE has_narrative) AS rows_narrative
FROM stg.complaints
WHERE month IN (
    (SELECT min(month) FROM stg.complaints),
    (SELECT max(month) FROM stg.complaints WHERE is_full_month),
    (SELECT max(month) FROM stg.complaints)
)
GROUP BY ALL
ORDER BY date_received;
