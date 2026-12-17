-- Memo: exact issuer counts (every complaint, no labels): the total and the CFPB
-- dispute sub-issue, used to cross-check the growth of the estimated RC-02 counts.
WITH latest AS (
    SELECT max(month) - INTERVAL 11 MONTH AS l12m_start FROM mart.monthly_root_cause
),
c AS (
    SELECT
        s.month >= l.l12m_start AS is_last_12m,
        s.sub_issue = 'Credit card company isn''t resolving a dispute about a purchase on your statement'
            AS is_dispute
    FROM stg.complaints AS s
    JOIN mart.company_group AS g ON g.company = s.company
    CROSS JOIN latest AS l
    WHERE g.stream = 'issuer' AND s.is_full_month
)
SELECT
    count(*)                                                     AS complaints,
    count(*) FILTER (WHERE is_last_12m)
        / count(*) FILTER (WHERE NOT is_last_12m) - 1            AS yoy_l12m_pct,
    count(*) FILTER (WHERE is_dispute AND NOT is_last_12m)       AS dispute_prior_12m,
    count(*) FILTER (WHERE is_dispute AND is_last_12m)           AS dispute_last_12m,
    count(*) FILTER (WHERE is_dispute AND is_last_12m)
        / count(*) FILTER (WHERE is_dispute AND NOT is_last_12m) - 1 AS dispute_yoy_l12m_pct
FROM c;
