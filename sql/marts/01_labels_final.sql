-- core.labels_final: the production labels the marts read (D-26: run_id 'main' only).
-- One row per complaint: the frozen prompt, the production model, status 'ok'.
-- Parameters: label_prompt_version, label_model, label_run_id.
CREATE SCHEMA IF NOT EXISTS core;

CREATE OR REPLACE TABLE core.labels_final AS
SELECT
    l.complaint_id,
    l.root_cause,
    nullif(l.secondary_root_cause, 'NONE') AS secondary_root_cause,
    l.confidence,
    l.evidence_span,
    l.evidence_found
FROM core.labels AS l
JOIN core.labelling_frame AS f USING (complaint_id)
WHERE l.status = 'ok'
  AND l.prompt_version = getvariable('label_prompt_version')
  AND l.model = getvariable('label_model')
  AND l.run_id = getvariable('label_run_id');
