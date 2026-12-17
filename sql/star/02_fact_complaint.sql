-- star.fact_complaint: one row per labelled complaint in the full months. sample_weight
-- (D-31) makes sums equal all credit-card complaints of each month x company group.
-- Weights hold per month, so days inside a month are not estimates of daily volume.
CREATE OR REPLACE TABLE star.fact_complaint AS
SELECT
    w.complaint_id,
    CAST(strftime(s.date_received, '%Y%m%d') AS INTEGER)        AS date_key,
    c.company_key,
    st.stream_key,
    w.root_cause                                                AS root_cause_key,
    w.company                                                   AS company_name,
    w.issue,
    w.sub_issue,
    w.company_response,
    w.timely_response,
    coalesce(w.company_response = 'Closed with monetary relief', false) AS is_monetary_relief,
    w.sample_weight,
    lf.evidence_span,
    w.evidence_found
FROM core.labels_weighted AS w
JOIN stg.complaints AS s USING (complaint_id)
JOIN core.labels_final AS lf USING (complaint_id)
JOIN star.dim_company AS c ON c.company_group = w.company_group
JOIN star.dim_stream AS st ON st.stream = w.stream
ORDER BY w.complaint_id;
