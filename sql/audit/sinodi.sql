-- Common Public Attribution License Version 1.0 (CPAL-1.0).
-- Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
-- See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
-- Source-shape diagnostics only. See README.md for the read-only transaction.
WITH source_rows AS (
    SELECT id, elemento::text AS body, dataora AS instant, dataora_extra AS extras
    FROM public.sinodi
), anchors AS (
    SELECT body, instant, count(*) AS copies,
           lead(instant) OVER (PARTITION BY body ORDER BY instant) AS next_anchor
    FROM source_rows
    WHERE isfinite(instant)
    GROUP BY body, instant
), cycles AS (
    SELECT id, body, instant, extras, next_anchor, copies
    FROM source_rows LEFT JOIN anchors USING (body, instant)
), phases AS (
    SELECT body, instant, next_anchor, phase,
           max(phase) FILTER (WHERE isfinite(phase)) OVER (
               PARTITION BY id ORDER BY ord
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) AS earlier_max
    FROM cycles CROSS JOIN LATERAL unnest(extras) WITH ORDINALITY AS item(phase, ord)
), phase_counts AS (
    SELECT body,
           count(*) FILTER (WHERE phase IS NULL OR NOT isfinite(phase)) AS invalid_phase,
           count(*) FILTER (WHERE isfinite(phase) AND phase <= instant) AS early_phase,
           count(*) FILTER (WHERE isfinite(phase) AND phase <= earlier_max) AS unordered_phase,
           count(*) FILTER (WHERE isfinite(phase) AND phase >= next_anchor) AS late_phase
    FROM phases
    GROUP BY body
), totals AS (
    SELECT body, count(*) AS records,
           count(*) FILTER (WHERE instant IS NULL OR NOT isfinite(instant)) AS invalid_time,
           min(instant) FILTER (WHERE isfinite(instant)) AS earliest,
           max(instant) FILTER (WHERE isfinite(instant)) AS latest,
           max(next_anchor - instant) FILTER (WHERE next_anchor IS NOT NULL) AS largest_gap,
           count(DISTINCT instant) FILTER (WHERE copies > 1) AS duplicate_keys,
           count(*) FILTER (WHERE extras IS NULL) AS null_arrays,
           count(*) FILTER (WHERE cardinality(extras) = 0) AS empty_arrays,
           count(*) FILTER (WHERE cardinality(extras) > 0) AS nonempty_arrays,
           count(*) FILTER (WHERE array_ndims(extras) > 1) AS multidimensional_arrays
    FROM cycles
    GROUP BY body
), report AS (
    SELECT body, metric, value, detail
    FROM totals LEFT JOIN phase_counts USING (body)
    CROSS JOIN LATERAL (VALUES
        ('rows', records::text, 'timestamptz, rendered in UTC'),
        ('invalid_timestamp', invalid_time::text, NULL),
        ('minimum', to_char(earliest AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US AD'), 'UTC'),
        ('maximum', to_char(latest AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US AD'), 'UTC'),
        ('largest_gap_seconds', extract(epoch FROM largest_gap)::text, 'distinct finite anchors'),
        ('duplicate_keys', duplicate_keys::text, NULL),
        ('null_arrays', null_arrays::text, NULL),
        ('empty_arrays', empty_arrays::text, NULL),
        ('nonempty_arrays', nonempty_arrays::text, NULL),
        ('multidimensional_arrays', multidimensional_arrays::text, NULL),
        ('invalid_phases', coalesce(invalid_phase, 0)::text, 'NULL or nonfinite'),
        ('at_or_before_anchor', coalesce(early_phase, 0)::text, NULL),
        ('nonincreasing_phases', coalesce(unordered_phase, 0)::text, 'at or before any earlier finite element'),
        ('at_or_after_next_anchor', coalesce(late_phase, 0)::text, 'next distinct recorded anchor')
    ) AS metrics(metric, value, detail)
    UNION ALL
    SELECT body, 'phase_cardinality', count(*)::text, cardinality(extras)::text
    FROM source_rows WHERE extras IS NOT NULL
    GROUP BY body, cardinality(extras)
    UNION ALL
    SELECT body, 'duplicate_rows', copies::text,
           to_char(instant AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US AD')
    FROM anchors WHERE copies > 1
)
SELECT body, metric, value, detail
FROM report
ORDER BY body COLLATE "C" NULLS FIRST, metric COLLATE "C", detail COLLATE "C" NULLS FIRST;
