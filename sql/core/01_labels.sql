-- core.labels: the LLM label cache (PLAN §8.2, D-26). One row per complaint per
-- (prompt_version, model, run_id). Rows are never recomputed silently: a row with
-- status 'ok' is skipped by the runner; other statuses are retried on the next run.
-- run_id 'main' = production labels; gold-split experiments use ids like 'dev-b10'.
CREATE SCHEMA IF NOT EXISTS core;

CREATE TABLE IF NOT EXISTS core.labels (
    complaint_id          BIGINT    NOT NULL,
    prompt_version        TEXT      NOT NULL,
    provider              TEXT      NOT NULL,
    model                 TEXT      NOT NULL,
    run_id                TEXT      NOT NULL,
    batch_id              TEXT,
    batch_size            INTEGER,
    position_in_batch     INTEGER,
    root_cause            TEXT,
    secondary_root_cause  TEXT,
    confidence            TEXT,      -- not in prompt_v1's schema (NULL)
    evidence_span         TEXT,
    evidence_found        BOOLEAN,
    rationale             TEXT,      -- not in prompt_v1's schema (NULL)
    request_input_tokens  INTEGER,   -- per request, repeated on each row of the batch
    request_output_tokens INTEGER,
    latency_ms            INTEGER,
    status                TEXT      NOT NULL,  -- ok | schema_error | missing_in_batch | api_error | blocked
    error                 TEXT,
    raw_response          JSON,      -- this item's object from the model's answer
    created_at            TIMESTAMP NOT NULL,
    PRIMARY KEY (complaint_id, prompt_version, model, run_id)
);
