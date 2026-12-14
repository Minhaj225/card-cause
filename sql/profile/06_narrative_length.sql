-- Narrative length distribution (narrative rows, full months). est_tokens uses the
-- rough 4-characters-per-token heuristic; real token counts are measured on Day 3.
SELECT
    count(*)                                                    AS n,
    quantile_disc(narrative_chars, 0.50)                        AS chars_p50,
    quantile_disc(narrative_chars, 0.90)                        AS chars_p90,
    quantile_disc(narrative_chars, 0.99)                        AS chars_p99,
    max(narrative_chars)                                        AS chars_max,
    min(narrative_chars)                                        AS chars_min,
    round(avg(narrative_chars), 1)                              AS chars_mean,
    quantile_disc(narrative_chars, 0.50) // 4                   AS est_tokens_p50,
    quantile_disc(narrative_chars, 0.90) // 4                   AS est_tokens_p90,
    quantile_disc(narrative_chars, 0.99) // 4                   AS est_tokens_p99,
    max(narrative_chars) // 4                                   AS est_tokens_max,
    count(*) FILTER (WHERE narrative_chars < 100)               AS n_under_100_chars
FROM stg.complaints
WHERE has_narrative AND is_full_month;
