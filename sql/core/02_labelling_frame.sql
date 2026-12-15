-- core.labelling_frame: the complaints production labelling covers (D-07 option C, D-21).
-- Full population: every credit-card complaint with a narrative in a full month of the
-- trend window. Volumes come from all complaints (D-21); this frame only feeds the
-- root-cause mix. The runner labels the frame in a seeded random order, so the rows
-- labelled at any stopping point are a simple random sample of the frame; marts weight
-- them by month (rows in frame ÷ rows labelled 'ok' in that month).
CREATE SCHEMA IF NOT EXISTS core;

CREATE OR REPLACE TABLE core.labelling_frame AS
SELECT complaint_id, month
FROM stg.complaints
WHERE has_narrative AND is_full_month;
