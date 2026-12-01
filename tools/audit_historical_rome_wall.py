#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit recorded numeric labels against hypothetical Rome clock transitions."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import zlib

from audit_compact_overlaps import MAX_FILE, RECORD, audit as verify_archive, parsed, pinned

PLAN_SHA = '2819f1c50556471a2367f47467c55d4550ea2ed37ec2ddcfef2030bc920f80ef'
START, END = 0, 1767225600  # 1970-01-01 to 2026-01-01, numeric labels only


def validate_plan(plan):
    if (plan.get('kind') != 'HYPOTHETICAL_ROME_WALL_TRANSITIONS_NOT_SOURCE_PROVENANCE'
            or plan.get('zone') != 'Europe/Rome' or plan.get('tzdb_version') != '2025b'
            or plan.get('start_utc_seconds') != START or plan.get('end_utc_seconds') != END
            or plan.get('probe_step_seconds') != 21600 or not isinstance(plan.get('windows'), list)
            or any(plan.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))):
        raise ValueError('invalid transition plan')
    previous = None
    for window in plan['windows']:
        t, before, after, lo, hi = (window.get(k) for k in ('transition_utc_seconds', 'offset_before_seconds',
                                    'offset_after_seconds', 'start_wall_seconds', 'end_wall_seconds'))
        if (any(type(x) is not int for x in (t, before, after, lo, hi)) or not START < t < END
                or not -86400 < before < 86400 or not -86400 < after < 86400 or before == after
                or (lo, hi) != (min(t+before, t+after), max(t+before, t+after))
                or window.get('kind') != ('gap' if after > before else 'fold')
                or (previous is not None and lo < previous)):
            raise ValueError('invalid transition window')
        previous = hi
    return plan['windows']


def classify(records, sources, origins, windows):
    starts = [w['start_wall_seconds'] * 1_000_000 for w in windows]
    counts = Counter()
    unique = defaultdict(set)
    examples = []
    considered = Counter()
    for t, src, row, occurrence, a, b, aspect in records:
        if not START * 1_000_000 <= t < END * 1_000_000:
            continue
        digest = sources[src]
        origin = origins[digest]
        considered[origin] += 1
        i = bisect_right(starts, t) - 1
        if i >= 0 and t < windows[i]['end_wall_seconds'] * 1_000_000:
            kind = windows[i]['kind']
            counts[(origin, kind)] += 1
            unique[(origin, kind)].add(digest)
            if len(examples) < 32:
                examples.append({'time_us_numeric_label': t, 'source_sha256': digest,
                                 'source_row': row, 'source_occurrence': occurrence, 'origin': origin, 'kind': kind})
    return {'considered_occurrences': dict(sorted(considered.items())),
            'counts': {f'{origin}:{kind}': counts[(origin,kind)] for origin in ('historical','recovered') for kind in ('gap','fold')},
            'source_counts': {f'{origin}:{kind}': len(unique[(origin,kind)]) for origin in ('historical','recovered') for kind in ('gap','fold')},
            'first_examples': examples}


def audit(archive, archive_sha, manifest, manifest_sha, plan):
    windows = validate_plan(plan)
    verification = verify_archive(archive, manifest, archive_sha, manifest_sha)
    source_manifest = parsed(pinned(manifest, manifest_sha, 16 * 1024 * 1024))
    origins = {x['sha256']: x['origin'] for x in source_manifest['sources']}
    data = pinned(archive, archive_sha, MAX_FILE)
    end = 12 + struct.unpack_from('<I', data, 8)[0]
    header = parsed(data[12:end])
    def records():
        offset = end
        for chunk in header['chunks']:
            size = chunk['compressed_len']
            raw = zlib.decompress(data[offset:offset+size], wbits=16+zlib.MAX_WBITS)
            offset += size
            yield from RECORD.iter_unpack(raw)
    result = classify(records(), header['sources'], origins, windows)
    by_digest = {x['sha256']: x for x in source_manifest['sources']}
    for sample in result['first_examples']:
        source = by_digest[sample['source_sha256']]
        raw = parsed(pinned(Path(source['path']), source['sha256'], 32 * 1024 * 1024))
        value = raw[sample['source_row']]['dateEffettive'][sample['source_occurrence']]
        expected = datetime.fromtimestamp(sample['time_us_numeric_label'] / 1_000_000, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        if value != expected:
            raise ValueError('sample does not match original source label')
    return {'kind':'HISTORICAL_WALL_LABELS_AGAINST_HYPOTHETICAL_ROME_TRANSITIONS',
            'archive_sha256':archive_sha, 'manifest_sha256':manifest_sha, 'transition_plan_sha256':PLAN_SHA,
            'range':'1970-01-01 through 2025-12-31 numeric Gregorian labels',
            'encoding':'assumed UTC/POSIX solely to order original offset-free labels; no time-zone conversion',
            'timezone_hypothesis':'Europe/Rome tzdb 2025b; not evidence of generator execution zone',
            'transition_window_count':len(windows), 'archive_occurrences_verified':verification['occurrences'],
            **result, 'accuracy_verified':False, 'coverage_certified':False, 'safe_to_import':False,
            'limitations':'Gap/fold counts are properties of a hypothetical timezone interpretation; they do not prove source timezone, TT/UT model, event correctness, or coverage.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('archive','manifest','plan','output'): p.add_argument('--'+arg, type=Path, required=True)
    p.add_argument('--sha256', required=True); p.add_argument('--manifest-sha256', required=True)
    args = p.parse_args()
    plan = parsed(pinned(args.plan, PLAN_SHA, 1024*1024))
    report = audit(args.archive, args.sha256, args.manifest, args.manifest_sha256, plan)
    raw = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f: f.write(raw)
    print('report SHA-256', hashlib.sha256(raw).hexdigest(), 'counts', report['counts'])


if __name__ == '__main__': main()
