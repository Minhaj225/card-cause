-- Company volume and narrative coverage (full months), largest first.
SELECT
    company,
    count(*)                                         AS rows_all,
    count(*) FILTER (WHERE has_narrative)            AS rows_narrative,
    round(count(*) FILTER (WHERE has_narrative) / count(*), 4) AS narrative_coverage,
    count(DISTINCT month) FILTER (WHERE has_narrative) AS months_with_narrative
FROM stg.complaints
WHERE is_full_month
GROUP BY company
ORDER BY rows_narrative DESC, company;
