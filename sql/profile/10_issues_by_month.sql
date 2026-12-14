-- Issue distribution per month (narrative rows), to spot form changes that create fake trends.
SELECT month, issue, count(*) AS rows_narrative
FROM stg.complaints
WHERE has_narrative
GROUP BY ALL
ORDER BY month, rows_narrative DESC;
