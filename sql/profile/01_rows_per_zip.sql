-- Rows per source ZIP (raw, all products) with date_received spread. D-02 edge check.
SELECT
    l.export_no,
    r.source_file,
    count(*)                                                           AS rows_all,
    count(*) FILTER (WHERE trim(r.product) = 'Credit card')            AS rows_cc,
    count(*) FILTER (WHERE trim(r.product) = 'Credit card'
                       AND trim(r.narrative) <> '')                    AS rows_cc_narrative,
    count(*) FILTER (WHERE trim(r.narrative) <> '')                    AS rows_narrative_all,
    min(CAST(r.date_received AS DATE))                                 AS min_date_received,
    max(CAST(r.date_received AS DATE))                                 AS max_date_received
FROM raw.complaints AS r
JOIN raw.load_log AS l USING (source_file)
GROUP BY ALL
ORDER BY l.export_no;
