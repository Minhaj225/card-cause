-- Null rate per stg column (empty strings were converted to NULL in staging).
UNPIVOT (
    SELECT
        count(*)                                  AS total_rows,
        1 - count(date_received) / count(*)       AS date_received,
        1 - count(product) / count(*)             AS product,
        1 - count(sub_product) / count(*)         AS sub_product,
        1 - count(issue) / count(*)               AS issue,
        1 - count(sub_issue) / count(*)           AS sub_issue,
        1 - count(narrative) / count(*)           AS narrative,
        1 - count(company_raw) / count(*)         AS company_raw,
        1 - count(state) / count(*)               AS state,
        1 - count(zip_code) / count(*)            AS zip_code,
        1 - count(tags) / count(*)                AS tags,
        1 - count(submitted_via) / count(*)       AS submitted_via,
        1 - count(company_public_response) / count(*) AS company_public_response,
        1 - count(company_response) / count(*)    AS company_response,
        1 - count(timely_response) / count(*)     AS timely_response,
        1 - count(date_sent_to_company) / count(*) AS date_sent_to_company
    FROM stg.complaints
    WHERE has_narrative = getvariable('narrative_only') OR NOT getvariable('narrative_only')
) ON COLUMNS(* EXCLUDE (total_rows)) INTO NAME column_name VALUE null_rate;
