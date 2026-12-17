-- D-31 weights: post-stratified by month x company group.
-- mart.weight_cells: one row per (month, company_group) cell of the full months
-- (stream = 'issuer' / 'bureau', D-33):
--   complaints   = all credit-card complaints in the cell (D-21 volume basis)
--   n_labelled   = 'ok' production labels in the cell
--   weight       = complaints / n_labelled (NULL when nothing in the cell is labelled)
-- core.labels_weighted: every labelled complaint with its context and its cell's weight.
-- The weights of a cell add up to the cell's complaints, so every weighted total
-- reconciles to stg; complaints in cells without any label are reported as unallocated.
CREATE OR REPLACE TABLE mart.weight_cells AS
WITH base AS (
    SELECT s.month, g.company_group, g.stream, s.complaint_id
    FROM stg.complaints AS s
    JOIN mart.company_group AS g USING (company)
    WHERE s.is_full_month
)
SELECT
    b.month,
    b.company_group,
    b.stream,
    count(*)                                           AS complaints,
    count(lf.complaint_id)                             AS n_labelled,
    count(*) / nullif(count(lf.complaint_id), 0)       AS weight
FROM base AS b
LEFT JOIN core.labels_final AS lf USING (complaint_id)
GROUP BY b.month, b.company_group, b.stream;

CREATE OR REPLACE TABLE core.labels_weighted AS
SELECT
    s.complaint_id,
    s.month,
    s.company,
    g.company_group,
    g.stream,
    s.issue,
    s.sub_issue,
    s.state,
    s.submitted_via,
    s.company_response,
    s.timely_response,
    lf.root_cause,
    lf.secondary_root_cause,
    lf.confidence,
    lf.evidence_found,
    w.weight AS sample_weight
FROM core.labels_final AS lf
JOIN stg.complaints AS s USING (complaint_id)
JOIN mart.company_group AS g USING (company)
JOIN mart.weight_cells AS w ON w.month = s.month AND w.company_group = g.company_group
WHERE s.is_full_month;
