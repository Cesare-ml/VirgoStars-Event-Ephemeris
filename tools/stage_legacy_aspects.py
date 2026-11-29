#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): stage existing legacy aspect records with provenance.
"""Create unverified local candidates from pinned source files; never overwrite."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from audit_legacy_aspect_years import ASPECTS, MAX_BYTES, reject_constant, timestamp_key, timestamp_ok, unique_object


def stage(year: int, sources: list[tuple[int, Path, str]]) -> tuple[list[dict], dict]:
    if not 0 <= year <= 9999 or not sources:
        raise ValueError('year must be 0..9999 and at least one source is required')
    labels = [label for label, _, _ in sources]
    if any(label < 1 or label > 180 for label in labels):
        raise ValueError('orb labels must be integers from 1 to 180')
    if len({digest for _, _, digest in sources}) != len(sources):
        raise ValueError('the same source digest cannot be supplied twice')
    combined: dict[tuple[str, str, str, str], dict] = {}
    summaries = []
    # Deterministic source preference only: it does not imply greater accuracy.
    for label, path, digest in sorted(sources, key=lambda item: (-item[0], item[2])):
        if re.fullmatch(r'[0-9a-f]{64}', digest) is None:
            raise ValueError('expected SHA-256 must be 64 lowercase hex digits')
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
            raise ValueError(f'unsafe or oversized input: {path.name}')
        with path.open('rb') as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError(f'oversized input: {path.name}')
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'source SHA-256 mismatch: {path.name}')
        rows = json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
        if not isinstance(rows, list):
            raise ValueError('source must contain an array')
        counts: Counter[str] = Counter()
        seen: set[tuple[str, str, str, str]] = set()
        for row_number, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError('source row must be an object')
            kind = row.get('aspetto')
            if kind not in ASPECTS:
                if kind in ('semisestile', 'quinconce'):
                    continue
                raise ValueError('unexpected aspect type')
            a, b = row.get('elA'), row.get('elB')
            start, end, exact = row.get('dataIngresso'), row.get('dataUscita'), row.get('dateEffettive')
            if (not isinstance(a, str) or not isinstance(b, str) or not a or not b or a == b
                    or a.strip() != a or b.strip() != b or any(ord(c) < 32 or ord(c) == 127 for c in a + b)
                    or not timestamp_ok(start) or not timestamp_ok(end) or timestamp_key(start) > timestamp_key(end)
                    or not isinstance(exact, list) or any(not timestamp_ok(t) for t in exact)):
                raise ValueError(f'invalid selected row in {path.name}: {row_number}')
            if not exact:
                counts['rows_without_exact'] += 1
            first, second = sorted((a, b))
            for occurrence, time in enumerate(exact):
                if not timestamp_key(start) <= timestamp_key(time) <= timestamp_key(end):
                    raise ValueError(f'exact time outside source window: {path.name} row {row_number}')
                if not time.startswith(f'{year:04d}-'):
                    counts['outside_requested_year'] += 1
                    continue
                key = (time, first, second, kind)
                if key in seen:
                    raise ValueError(f'duplicate exact event within {path.name}')
                seen.add(key)
                origin = {'orb_label_degrees': label, 'source_sha256': digest,
                          'source_row': row_number, 'source_occurrence': occurrence}
                counts['recorded_occurrences'] += 1
                if key in combined:
                    combined[key]['staging_sources'].append(origin)
                    counts['also_in_previous_source'] += 1
                else:
                    combined[key] = {'aspetto': kind, 'elA': first, 'elB': second,
                                     'dataIngresso': start, 'dataUscita': end,
                                     'dateEffettive': [time], 'staging_status': 'unreviewed',
                                     'staging_sources': [origin]}
        summaries.append({'orb_label_degrees': label, 'sha256': digest, 'bytes': len(raw),
                          'rows': len(rows), 'counts': dict(counts)})
    records = [combined[key] for key in sorted(combined, key=lambda key: (timestamp_key(key[0]), *key[1:]))]
    summary = {'kind': 'LOCAL_UNREVIEWED_RECORDED_CANDIDATES', 'year': year,
               'calendar': 'proleptic Gregorian astronomical year numbering',
               'time_interpretation': 'source timestamps have no verified UTC offset or time scale',
               'coverage_certified': False, 'astronomical_accuracy_verified': False,
               'safe_to_import': False, 'record_count': len(records), 'sources': summaries,
               'limitations': 'Exact-string duplicates only; near duplicates and source completeness require review.'}
    return records, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--year', required=True, type=int)
    parser.add_argument('--source', required=True, action='append', nargs=3,
                        metavar=('ORB_LABEL', 'FILE', 'TRUSTED_SHA256'))
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    sources = [(int(label), Path(path), digest) for label, path, digest in args.source]
    records, summary = stage(args.year, sources)
    data = (json.dumps(records, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n').encode('utf8')
    # An existing candidate is never overwritten, even if its bytes match.
    with args.output.open('xb') as out:
        out.write(data)
    summary['candidate_sha256'] = hashlib.sha256(data).hexdigest()
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
