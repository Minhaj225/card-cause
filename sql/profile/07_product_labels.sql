-- Card-related product / sub-product labels by month (raw, all exports), to catch label
-- changes across the window (e.g. the legacy "Credit card or prepaid card").
SELECT
    CAST(date_trunc('month', CAST(date_received AS DATE)) AS DATE)  AS month,
    trim(product)                                                   AS product,
    nullif(trim(sub_product), '')                                   AS sub_product,
    count(*)                                                        AS rows_all,
    count(*) FILTER (WHERE trim(narrative) <> '')                   AS rows_narrative
FROM raw.complaints
WHERE product ILIKE '%card%' OR sub_product ILIKE '%card%'
GROUP BY ALL
ORDER BY 1, 2, 3;
