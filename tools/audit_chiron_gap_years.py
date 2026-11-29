#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): audit local Chiron-only candidate samples.
"""Compare two selected Chiron/Sun samples; do not certify year coverage."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec
from audit_legacy_aspect_years import ASPECTS, timestamp_ok

HASHES = {
    '0700': 'f6d2561eedbc83293aaf4f4ecde3b5ed1d2dfbfe2dc8416abddc478076e5f721',
    '1627': '04c31d08bf8925ad345e451399cd1779f456d04f08889fed339a4b224a3b5ebb',
    '1849': '1bb232387f45239717dce14e78a7318b2cdb985fefe4c8c35d32df309ce1a49e',
}
SUN_SHA = 'a8506f1d6d777588c52568268c7f74872293671fa4fe767aa80432d3e45f57e6'
CHIRON_SHA = '878c94bb26df00d5b9535d8a866778ed9c7316859764e3741aff06b0b6ad4b35'
SAMPLES = (('1627', '1627-03-19 20:00:42', '1627-Mar-19 20:00:42.000'),
           ('1849', '1849-11-23 09:26:16', '1849-Nov-23 09:26:16.000'))


def identities(rows: object, year: str) -> set[tuple[str, str, str, str]]:
    if not isinstance(rows, list):
        raise ValueError('source must be a list')
    found = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('source row must be an object')
        a, b, kind, times = row.get('elA'), row.get('elB'), row.get('aspetto'), row.get('dateEffettive')
        if (not isinstance(a, str) or not isinstance(b, str) or a == b or 'Chiron' not in (a, b)
                or kind not in ASPECTS or not isinstance(times, list) or len(times) != 1
                or not timestamp_ok(times[0]) or not times[0].startswith(year + '-')):
            raise ValueError('unexpected Chiron-only candidate')
        first, second = sorted((a, b))
        key = (first, second, kind, times[0])
        if key in found:
            raise ValueError('duplicate candidate')
        found.add(key)
    return found


def compare(sources: dict, sun: dict, chiron: dict) -> list[dict]:
    samples = []
    for year, timestamp, label in SAMPLES:
        if ('Chiron', 'Sun', 'congiunzione', timestamp) not in sources[year]:
            raise ValueError('selected conjunction not present in candidate file')
        samples.append({'year': year, 'numeric_time': timestamp,
                        'chiron_minus_sun_arcsec': signed_residual_arcsec(chiron[label], sun[label])})
    return samples


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('year-0700', 'year-1627', 'year-1849', 'horizons-sun', 'horizons-chiron', 'output'):
        p.add_argument('--' + arg, type=Path, required=True)
    args = p.parse_args()
    paths = {'0700': args.year_0700, '1627': args.year_1627, '1849': args.year_1849}
    sources = {year: identities(json.loads(pinned(paths[year], digest)), year)
               for year, digest in HASHES.items()}
    sun = horizons_rows(pinned(args.horizons_sun, SUN_SHA))
    chiron = horizons_rows(pinned(args.horizons_chiron, CHIRON_SHA))
    report = {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
              'candidate_counts': {year: len(rows) for year, rows in sources.items()},
              'reference_samples': compare(sources, sun, chiron),
              'limitations': 'No independent Chiron reference for 0700, no predeclared tolerance or coverage certification.'}
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
