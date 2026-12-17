-- Memo: issuer root causes, last 12 full months vs the 12 before (same definition as the
-- D-35 YoY card), with the share, outcome and label-count columns the memo quotes.
WITH latest AS (
    SELECT max(month) - INTERVAL 11 MONTH AS l12m_start FROM mart.monthly_root_cause
),
trend AS (
    SELECT
        root_cause,
        sum(est_complaints) FILTER (WHERE month < l12m_start)  AS est_prior_12m,
        sum(est_complaints) FILTER (WHERE month >= l12m_start) AS est_last_12m
    FROM mart.monthly_root_cause, latest
    WHERE stream = 'issuer'
    GROUP BY root_cause
),
untimely AS (
    SELECT root_cause, count(*) FILTER (WHERE timely_response = false) AS untimely_labelled
    FROM core.labels_weighted
    WHERE stream = 'issuer'
    GROUP BY root_cause
)
SELECT
    o.root_cause,
    o.est_complaints,
    o.est_complaints / sum(o.est_complaints) OVER () AS share,
    o.n_labelled,
    t.est_prior_12m,
    t.est_last_12m,
    t.est_last_12m / t.est_prior_12m - 1             AS yoy_l12m_pct,
    o.timely_pct,
    o.untimely_est,
    u.untimely_labelled,
    o.monetary_relief_pct
FROM mart.outcomes_root_cause AS o
JOIN trend AS t USING (root_cause)
JOIN untimely AS u USING (root_cause)
WHERE o.stream = 'issuer'
ORDER BY o.est_complaints DESC, o.root_cause;
