-- Memo: RC-02 estimated growth per issuer group, last 12 full months vs the 12 before.
WITH latest AS (
    SELECT max(month) - INTERVAL 11 MONTH AS l12m_start FROM mart.monthly_root_cause
)
SELECT
    company_group,
    sum(est_complaints) FILTER (WHERE month < l12m_start)  AS est_prior_12m,
    sum(est_complaints) FILTER (WHERE month >= l12m_start) AS est_last_12m,
    est_last_12m / est_prior_12m - 1                       AS yoy_l12m_pct
FROM mart.company_root_cause, latest
WHERE stream = 'issuer' AND root_cause = 'RC-02'
GROUP BY company_group
ORDER BY est_last_12m DESC, company_group;
