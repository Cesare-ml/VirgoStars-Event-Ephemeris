-- Common Public Attribution License Version 1.0 (CPAL-1.0).
-- Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
-- See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
-- Source-shape diagnostics only. See README.md for the read-only transaction.
WITH source_rows AS (
    SELECT elemento_celeste::text AS body, dataora AS instant, segno
    FROM public.ingresso_segni
), instants AS (
    SELECT body, instant, count(*) AS copies,
           lead(instant) OVER (PARTITION BY body ORDER BY instant) AS next_instant
    FROM source_rows
    WHERE isfinite(instant)
    GROUP BY body, instant
), totals AS (
    SELECT body, count(*) AS records,
           count(*) FILTER (WHERE instant IS NULL OR NOT isfinite(instant)) AS invalid_time,
           min(instant) FILTER (WHERE isfinite(instant)) AS earliest,
           max(instant) FILTER (WHERE isfinite(instant)) AS latest,
           max(next_instant - instant) FILTER (WHERE next_instant IS NOT NULL) AS largest_gap,
           count(DISTINCT instant) FILTER (WHERE copies > 1) AS duplicate_keys,
           count(*) FILTER (WHERE segno IS NULL) AS null_signs,
           count(*) FILTER (WHERE segno NOT BETWEEN 0 AND 11) AS invalid_signs
    FROM source_rows LEFT JOIN instants USING (body, instant)
    GROUP BY body
), report AS (
    SELECT body, metric, value, detail
    FROM totals
    CROSS JOIN LATERAL (VALUES
        ('rows', records::text, 'timestamp without time zone, UTC assumption unverified'),
        ('invalid_timestamp', invalid_time::text, NULL),
        ('minimum', to_char(earliest, 'YYYY-MM-DD"T"HH24:MI:SS.US AD'), 'stored wall time'),
        ('maximum', to_char(latest, 'YYYY-MM-DD"T"HH24:MI:SS.US AD'), 'stored wall time'),
        ('largest_gap_seconds', extract(epoch FROM largest_gap)::text, 'distinct finite instants'),
        ('duplicate_keys', duplicate_keys::text, NULL),
        ('null_signs', null_signs::text, NULL),
        ('invalid_signs', invalid_signs::text, 'outside 0..11')
    ) AS metrics(metric, value, detail)
    UNION ALL
    SELECT body, 'duplicate_rows', copies::text, to_char(instant, 'YYYY-MM-DD"T"HH24:MI:SS.US AD')
    FROM instants WHERE copies > 1
    UNION ALL
    SELECT body, metric, value, segno::text
    FROM (
        SELECT body, segno, count(*) AS records,
               min(instant) FILTER (WHERE isfinite(instant)) AS earliest,
               max(instant) FILTER (WHERE isfinite(instant)) AS latest
        FROM source_rows
        GROUP BY body, segno
    ) AS per_sign
    CROSS JOIN LATERAL (VALUES
        ('sign_rows', records::text),
        ('sign_minimum', to_char(earliest, 'YYYY-MM-DD"T"HH24:MI:SS.US AD')),
        ('sign_maximum', to_char(latest, 'YYYY-MM-DD"T"HH24:MI:SS.US AD'))
    ) AS signs(metric, value)
)
SELECT body, metric, value, detail
FROM report
ORDER BY body COLLATE "C" NULLS FIRST, metric COLLATE "C", detail COLLATE "C" NULLS FIRST;
