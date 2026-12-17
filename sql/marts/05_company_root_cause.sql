-- mart.company_root_cause: company group x root cause x month (D-30, D-31, D-33).
--   share_in_company = the root cause's share of the company's allocated complaints
--   peer_share       = the pooled share across all companies of the same stream that
--                      month (issuers are benchmarked against issuers only, D-33)
--   index_vs_peer    = share_in_company / peer_share (1.0 = same as peers)
CREATE OR REPLACE TABLE mart.company_root_cause AS
WITH est AS (
    SELECT month, company_group, root_cause,
           sum(sample_weight) AS est_complaints, count(*) AS n_labelled
    FROM core.labels_weighted
    GROUP BY ALL
),
rc AS (SELECT DISTINCT root_cause FROM core.labels_weighted),
cells AS (SELECT * FROM mart.weight_cells WHERE weight IS NOT NULL),
grid AS (
    SELECT c.month, c.company_group, c.stream, c.complaints AS company_complaints,
           rc.root_cause
    FROM cells AS c CROSS JOIN rc
),
joined AS (
    SELECT g.*, coalesce(e.est_complaints, 0) AS est_complaints,
           coalesce(e.n_labelled, 0) AS n_labelled
    FROM grid AS g
    LEFT JOIN est AS e USING (month, company_group, root_cause)
),
peer AS (
    SELECT month, stream, root_cause,
           sum(est_complaints) / sum(sum(est_complaints)) OVER (PARTITION BY month, stream)
               AS peer_share
    FROM joined
    GROUP BY month, stream, root_cause
)
SELECT
    j.month,
    j.stream,
    j.company_group,
    j.root_cause,
    j.est_complaints,
    j.n_labelled,
    j.company_complaints,
    j.est_complaints / j.company_complaints                  AS share_in_company,
    p.peer_share,
    (j.est_complaints / j.company_complaints) / nullif(p.peer_share, 0) AS index_vs_peer
FROM joined AS j
JOIN peer AS p USING (month, stream, root_cause)
ORDER BY j.month, j.company_group, j.root_cause;
