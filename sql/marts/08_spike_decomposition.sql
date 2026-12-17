-- D-13 spike selection and the §12.2 decomposition.
-- Parameter: spike_min_pct (D-13 relative floor, 0.30).
-- Issuer stream only (D-33): credit-bureau complaints are reported separately.
--
-- mart.spike_months: every full month with its total complaints (all credit-card
-- complaints against issuers, D-21/D-33), MoM change, whether it clears the floor, and is_spike.
-- Rule (D-13): the largest absolute MoM increase among months with MoM % >= floor.
-- If no month qualifies, the month of the largest single-root-cause MoM increase.
--
-- mart.spike_decomposition: for the spike month m vs m-1, one row per
--   level 'total'              : complaints(m) - complaints(m-1)
--   level 'root_cause'         : est(r, m) - est(r, m-1)          (Σ = total Δ)
--   level 'root_cause_company' : est(r, c, m) - est(r, c, m-1)    (Σ = total Δ)
-- with share_of_total_delta, rank within the level and the cumulative share (for the
-- §12.2 driver rule: one cell >= 50% of Δ, else the top cells that reach 70%).
CREATE OR REPLACE TABLE mart.spike_months AS
WITH totals AS (
    SELECT month, sum(complaints) AS complaints
    FROM mart.weight_cells
    WHERE stream = 'issuer'
    GROUP BY month
),
chg AS (
    SELECT
        month,
        complaints,
        complaints - lag(complaints) OVER (ORDER BY month)                   AS mom_delta,
        (complaints - lag(complaints) OVER (ORDER BY month))
            / lag(complaints) OVER (ORDER BY month)                          AS mom_pct
    FROM totals
),
flag AS (
    SELECT *, coalesce(mom_pct >= getvariable('spike_min_pct') AND mom_delta > 0, false)
              AS qualifies
    FROM chg
),
by_total AS (
    SELECT month FROM flag WHERE qualifies ORDER BY mom_delta DESC, month LIMIT 1
),
by_root_cause AS (
    SELECT month FROM mart.monthly_root_cause
    WHERE mom_delta IS NOT NULL AND stream = 'issuer'
    ORDER BY mom_delta DESC, month LIMIT 1
),
chosen AS (
    SELECT month, 'total MoM increase >= floor' AS rule FROM by_total
    UNION ALL
    SELECT month, 'fallback: largest root-cause MoM increase' AS rule FROM by_root_cause
    WHERE NOT EXISTS (SELECT 1 FROM by_total)
)
SELECT f.*, c.month IS NOT NULL AS is_spike, c.rule AS spike_rule
FROM flag AS f
LEFT JOIN chosen AS c USING (month)
ORDER BY f.month;

CREATE OR REPLACE TABLE mart.spike_decomposition AS
WITH m AS (
    SELECT month AS m1, CAST(month - INTERVAL 1 MONTH AS DATE) AS m0
    FROM mart.spike_months WHERE is_spike
),
total AS (
    SELECT 'total' AS level, NULL::TEXT AS root_cause, NULL::TEXT AS company_group,
           max(CASE WHEN s.month = m.m0 THEN s.complaints END) AS before,
           max(CASE WHEN s.month = m.m1 THEN s.complaints END) AS after
    FROM mart.spike_months AS s, m
    GROUP BY ALL
),
rc AS (
    SELECT 'root_cause' AS level, r.root_cause, NULL::TEXT AS company_group,
           sum(CASE WHEN r.month = m.m0 THEN r.est_complaints ELSE 0 END) AS before,
           sum(CASE WHEN r.month = m.m1 THEN r.est_complaints ELSE 0 END) AS after
    FROM mart.monthly_root_cause AS r, m
    WHERE r.month IN (m.m0, m.m1) AND r.stream = 'issuer'
    GROUP BY r.root_cause
),
rcc AS (
    SELECT 'root_cause_company' AS level, c.root_cause, c.company_group,
           sum(CASE WHEN c.month = m.m0 THEN c.est_complaints ELSE 0 END) AS before,
           sum(CASE WHEN c.month = m.m1 THEN c.est_complaints ELSE 0 END) AS after
    FROM mart.company_root_cause AS c, m
    WHERE c.month IN (m.m0, m.m1) AND c.stream = 'issuer'
    GROUP BY c.root_cause, c.company_group
),
allrows AS (
    SELECT * FROM total UNION ALL SELECT * FROM rc UNION ALL SELECT * FROM rcc
),
d AS (
    SELECT a.*, a.after - a.before AS delta,
           (a.after - a.before) / (SELECT after - before FROM total) AS share_of_total_delta
    FROM allrows AS a
)
SELECT
    (SELECT m1 FROM m) AS spike_month,
    level,
    root_cause,
    company_group,
    before,
    after,
    delta,
    share_of_total_delta,
    row_number() OVER (PARTITION BY level ORDER BY delta DESC)                AS rank_in_level,
    sum(share_of_total_delta) OVER (
        PARTITION BY level ORDER BY delta DESC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)                     AS cum_share
FROM d
ORDER BY level, rank_in_level;
