-- Raw company names that collapse to the same key after lower-casing and removing
-- non-alphanumerics: candidates for name cleaning.
WITH names AS (
    SELECT company_raw, count(*) AS n,
           regexp_replace(lower(company_raw), '[^a-z0-9]', '', 'g') AS name_key
    FROM stg.complaints
    GROUP BY company_raw
)
SELECT name_key, count(*) AS n_variants, list(company_raw ORDER BY n DESC) AS variants,
       sum(n) AS rows_all
FROM names
GROUP BY name_key
HAVING count(*) > 1
ORDER BY rows_all DESC;
