-- mart.company_group: D-30 benchmark scope. The top_n companies by total credit-card
-- complaints in the full months of the window (all complaints, D-21) keep their name;
-- every other company is 'All other'. Ties are broken by name so the list is stable.
-- Parameter: top_n.
CREATE SCHEMA IF NOT EXISTS mart;

CREATE OR REPLACE TABLE mart.company_group AS
WITH volume AS (
    SELECT company, count(*) AS complaints
    FROM stg.complaints
    WHERE is_full_month
    GROUP BY company
),
ranked AS (
    SELECT company, complaints, row_number() OVER (ORDER BY complaints DESC, company) AS rnk
    FROM volume
)
SELECT
    company,
    complaints,
    rnk AS volume_rank,
    CASE WHEN rnk <= getvariable('top_n') THEN company ELSE 'All other' END AS company_group
FROM ranked;
