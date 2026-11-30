#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Inventory observed aspect occurrences; absence is not an astronomical gap."""
import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import struct
import zlib

from audit_compact_overlaps import KINDS, MAX_FILE, RECORD, audit as verify_archive, parsed, pinned

YEAR_START, YEAR_END = 0, 2200
SAMPLE_YEARS = (0, 900, 2000)
SAMPLE_PARTNERS = ('Sun', 'Mars', 'Jupiter', 'Saturn', 'Neptune', 'Pluto')
DAY_US = 86_400_000_000


def days_before_year(year):
    # Number of proleptic Gregorian days since 0000-01-01; astronomical year 0 is leap.
    return 365 * year + (year + 3) // 4 - (year + 99) // 100 + (year + 399) // 400


def year_bounds(start=YEAR_START, end=YEAR_END):
    return [(days_before_year(y) - days_before_year(1970)) * DAY_US for y in range(start, end + 2)]


def absent_ranges(bits, start, end):
    intervals, begin = [], None
    for year in range(start, end + 1):
        present = bool(bits & (1 << (year - start)))
        if not present and begin is None:
            begin = year
        if present and begin is not None:
            intervals.append([begin, year - 1])
            begin = None
    if begin is not None:
        intervals.append([begin, end])
    return intervals


def scan_records(header, records, start=YEAR_START, end=YEAR_END):
    bodies = header['bodies']
    bounds = year_bounds(start, end)
    keys = {(a, b, aspect): [0, 0] for a in range(len(bodies))
            for b in range(a + 1, len(bodies)) for aspect in range(len(KINDS))}
    selected, before, after = {}, 0, 0
    for t, src, row, occurrence, a, b, aspect in records:
        if t < bounds[0]:
            before += 1
            continue
        if t >= bounds[-1]:
            after += 1
            continue
        year = start + bisect_right(bounds, t) - 1
        key = (a, b, aspect)
        item = keys[key]
        item[0] += 1
        item[1] |= 1 << (year - start)
        pair = (bodies[a], bodies[b])
        if year in SAMPLE_YEARS and 'Moon' in pair:
            partner = pair[1] if pair[0] == 'Moon' else pair[0]
            sample_key = (year, partner, KINDS[aspect])
            if partner in SAMPLE_PARTNERS and sample_key not in selected:
                selected[sample_key] = {'year': year, 'partner': partner, 'aspect': KINDS[aspect],
                                        'time_us_assumed_ut': t, 'source_sha256': header['sources'][src],
                                        'source_row': row, 'source_occurrence': occurrence}
    results = []
    for (a, b, aspect), (count, bits) in sorted(keys.items()):
        missing = absent_ranges(bits, start, end)
        results.append({'body_a': bodies[a], 'body_b': bodies[b], 'aspect': KINDS[aspect],
                        'occurrences': count, 'years_with_records': bits.bit_count(),
                        'years_without_records': end - start + 1 - bits.bit_count(),
                        'no_record_year_ranges': missing})
    return {'pairs_aspects': results, 'before_range': before, 'after_range': after,
            'sample_plan': [selected[key] for key in sorted(selected)]}


def scan_archive(path, digest, manifest, manifest_digest):
    verified = verify_archive(path, manifest, digest, manifest_digest)
    data = pinned(path, digest, MAX_FILE)
    size = struct.unpack_from('<I', data, 8)[0]
    end = 12 + size
    header = parsed(data[12:end])
    def records():
        offset = end
        for chunk in header['chunks']:
            length = chunk['compressed_len']
            raw = zlib.decompress(data[offset:offset + length], wbits=16 + zlib.MAX_WBITS)
            offset += length
            yield from RECORD.iter_unpack(raw)
    result = scan_records(header, records())
    expected = len(SAMPLE_YEARS) * len(SAMPLE_PARTNERS) * len(KINDS)
    return {'kind': 'OBSERVED_OCCURRENCE_MATRIX_NOT_SCIENTIFIC_COVERAGE',
            'archive_sha256': digest, 'manifest_sha256': manifest_digest,
            'verification': {'source_occurrences': verified['occurrences'], 'chunks': verified['chunks']},
            'start_year': YEAR_START, 'end_year': YEAR_END,
            'year_numbering': 'astronomical proleptic Gregorian',
            'time_interpretation': 'assumed_utc_posix_not_verified',
            'sample_plan_expected': expected, 'sample_plan_complete': len(result['sample_plan']) == expected,
            'coverage_certified': False, 'accuracy_verified': False, 'safe_to_import': False, **result}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('archive', 'manifest', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--sha256', required=True)
    p.add_argument('--manifest-sha256', required=True)
    args = p.parse_args()
    result = scan_archive(args.archive, args.sha256, args.manifest, args.manifest_sha256)
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('report SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
