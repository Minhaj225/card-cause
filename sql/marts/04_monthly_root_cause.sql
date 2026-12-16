-- mart.monthly_root_cause: month x root cause (PLAN §9 Day 4). Full months only.
--   est_complaints = weighted count (D-31); share = of the month's allocated complaints
--   month_complaints = all credit-card complaints that month (stg)
--   mom_* / yoy_* = change vs the previous month / the same month a year earlier
--   n_labelled = sample rows behind the estimate (for noise checks)
CREATE OR REPLACE TABLE mart.monthly_root_cause AS
WITH months AS (
    SELECT month, sum(complaints) AS month_complaints,
           sum(CASE WHEN weight IS NULL THEN complaints ELSE 0 END) AS month_unallocated
    FROM mart.weight_cells
    GROUP BY month
),
rc AS (SELECT DISTINCT root_cause FROM core.labels_weighted),
grid AS (SELECT m.*, rc.root_cause FROM months AS m CROSS JOIN rc),
est AS (
    SELECT month, root_cause, sum(sample_weight) AS est_complaints, count(*) AS n_labelled
    FROM core.labels_weighted
    GROUP BY month, root_cause
),
joined AS (
    SELECT
        g.month,
        g.root_cause,
        coalesce(e.est_complaints, 0) AS est_complaints,
        coalesce(e.n_labelled, 0)     AS n_labelled,
        g.month_complaints,
        g.month_unallocated
    FROM grid AS g
    LEFT JOIN est AS e USING (month, root_cause)
)
SELECT
    month,
    root_cause,
    est_complaints,
    est_complaints / nullif(month_complaints - month_unallocated, 0)     AS share,
    n_labelled,
    month_complaints,
    month_unallocated,
    est_complaints - lag(est_complaints) OVER w                         AS mom_delta,
    (est_complaints - lag(est_complaints) OVER w)
        / nullif(lag(est_complaints) OVER w, 0)                         AS mom_pct,
    est_complaints - lag(est_complaints, 12) OVER w                     AS yoy_delta,
    (est_complaints - lag(est_complaints, 12) OVER w)
        / nullif(lag(est_complaints, 12) OVER w, 0)                     AS yoy_pct
FROM joined
WINDOW w AS (PARTITION BY root_cause ORDER BY month)
ORDER BY month, root_cause;
