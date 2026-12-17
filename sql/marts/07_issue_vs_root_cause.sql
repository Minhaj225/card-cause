-- mart.issue_vs_root_cause: CFPB issue x LLM root cause, weighted (D-31), all full
-- months. share_of_issue shows how one CFPB issue splits across root causes, i.e.
-- what the root-cause view adds to the form's own categories. Per stream (D-33).
CREATE OR REPLACE TABLE mart.issue_vs_root_cause AS
SELECT
    stream,
    issue,
    root_cause,
    sum(sample_weight)                                                          AS est_complaints,
    count(*)                                                                    AS n_labelled,
    sum(sample_weight) / sum(sum(sample_weight)) OVER (PARTITION BY stream, issue) AS share_of_issue,
    sum(sample_weight) / sum(sum(sample_weight)) OVER (PARTITION BY stream, root_cause) AS share_of_root_cause
FROM core.labels_weighted
GROUP BY stream, issue, root_cause
ORDER BY stream, issue, est_complaints DESC;
