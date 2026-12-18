-- Memo/README: largest root-cause share gaps vs peers, issuers, all full months (D-30).
-- share = company's weighted complaints in the root cause / its weighted complaints;
-- peer share = pooled share across all issuer company groups; index = share / peer share.
-- Same definition as the Power BI page 3 matrix and its title. Named issuers only in the ranking.
WITH c AS (
    SELECT company_group, root_cause, sum(est_complaints) AS n
    FROM mart.company_root_cause
    WHERE stream = 'issuer'
    GROUP BY company_group, root_cause
),
company AS (SELECT company_group, sum(n) AS company_total FROM c GROUP BY company_group),
peer AS (
    SELECT root_cause, sum(n) / (SELECT sum(n) FROM c) AS peer_share
    FROM c GROUP BY root_cause
)
SELECT
    c.company_group,
    c.root_cause,
    c.n / company.company_total             AS share_in_company,
    peer.peer_share,
    c.n / company.company_total / peer.peer_share AS index_vs_peer
FROM c
JOIN company USING (company_group)
JOIN peer USING (root_cause)
WHERE c.company_group <> 'All other'
ORDER BY index_vs_peer DESC, c.company_group, c.root_cause
LIMIT 5;
