-- mart.outcomes_root_cause: company response outcomes per root cause, weighted (D-31).
-- Per stream (D-33). Percentages are of the root cause's weighted complaints over all
-- full months.
CREATE OR REPLACE TABLE mart.outcomes_root_cause AS
SELECT
    stream,
    root_cause,
    sum(sample_weight)                                                        AS est_complaints,
    count(*)                                                                  AS n_labelled,
    sum(CASE WHEN timely_response THEN sample_weight ELSE 0 END)
        / sum(sample_weight)                                                  AS timely_pct,
    sum(CASE WHEN timely_response = false THEN sample_weight ELSE 0 END)      AS untimely_est,
    sum(CASE WHEN company_response = 'Closed with monetary relief'
             THEN sample_weight ELSE 0 END) / sum(sample_weight)              AS monetary_relief_pct,
    sum(CASE WHEN company_response = 'Closed with non-monetary relief'
             THEN sample_weight ELSE 0 END) / sum(sample_weight)              AS non_monetary_relief_pct,
    sum(CASE WHEN company_response = 'Closed with explanation'
             THEN sample_weight ELSE 0 END) / sum(sample_weight)              AS closed_with_explanation_pct
FROM core.labels_weighted
GROUP BY stream, root_cause
ORDER BY stream, est_complaints DESC;
