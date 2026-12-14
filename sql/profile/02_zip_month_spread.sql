-- Rows per (source ZIP, month received). Shows whether any export spills into another
-- export's months (archive split by publication date rather than by date received).
SELECT
    l.export_no,
    CAST(date_trunc('month', CAST(r.date_received AS DATE)) AS DATE)   AS month,
    count(*)                                                           AS rows_all,
    count(*) FILTER (WHERE trim(r.product) = 'Credit card')            AS rows_cc
FROM raw.complaints AS r
JOIN raw.load_log AS l USING (source_file)
GROUP BY ALL
ORDER BY 1, 2;
