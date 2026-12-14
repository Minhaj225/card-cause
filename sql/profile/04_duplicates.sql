-- Complaint IDs that appear more than once in raw, and whether across different exports.
SELECT
    count(*)                                              AS duplicated_ids,
    count(*) FILTER (WHERE n_files > 1)                   AS ids_in_multiple_exports,
    coalesce(sum(n_rows - 1), 0)                          AS extra_rows
FROM (
    SELECT complaint_id, count(*) AS n_rows, count(DISTINCT source_file) AS n_files
    FROM raw.complaints
    GROUP BY complaint_id
    HAVING count(*) > 1
);
