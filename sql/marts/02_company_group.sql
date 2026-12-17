-- mart.company_group: D-30 benchmark scope + D-33 streams.
-- stream 'bureau': the nationwide credit bureaus (parameter bureau_companies). They are
-- not card issuers, so they form one group, 'Credit bureaus', reported as its own stream.
-- stream 'issuer': every other company. The top_n issuers by total credit-card complaints
-- in the full months (all complaints, D-21) keep their name; the rest are 'All other'.
-- Ties are broken by name so the list is stable. Parameters: top_n, bureau_companies.
CREATE SCHEMA IF NOT EXISTS mart;

CREATE OR REPLACE TABLE mart.company_group AS
WITH volume AS (
    SELECT company, count(*) AS complaints,
           coalesce(list_contains(getvariable('bureau_companies'), company), false)
               AS is_bureau
    FROM stg.complaints
    WHERE is_full_month
    GROUP BY company
),
ranked AS (
    SELECT *, row_number() OVER (PARTITION BY is_bureau ORDER BY complaints DESC, company)
              AS rnk
    FROM volume
)
SELECT
    company,
    complaints,
    CASE WHEN is_bureau THEN NULL ELSE rnk END AS volume_rank,
    CASE WHEN is_bureau THEN 'bureau' ELSE 'issuer' END AS stream,
    CASE WHEN is_bureau THEN 'Credit bureaus'
         WHEN rnk <= getvariable('top_n') THEN company
         ELSE 'All other' END AS company_group
FROM ranked;
