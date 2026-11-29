#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): compare local 1700 candidates and Horizons sample.
"""Offline diagnostic only: nearest recorded times are not one-to-one matches."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec
from audit_legacy_aspect_years import ASPECTS

OLD_SHA = '465e349bf7a0cf4c6dd2a08d7aefbd3774ed894d147621a3a2e2eb39a6f6e876'
NEW_SHA = '291962cbaec1cb768ccb06321b188c84c9f14dffc34e52b754883026d7c23929'
SUN_SHA = '6b866810f9a631aabfac2eda8b95894ff8541289b9d45e4a52a15310c2cf3302'
CHIRON_SHA = '1e516cbec2f138bf61764673184c57a1f9ad8587825f65f172b66b7db553414e'


def nearest_bucket(seconds: float) -> str:
    if seconds == 0:
        return 'exact'
    if seconds <= 1:
        return 'up_to_1_second'
    if seconds <= 60:
        return 'over_1_up_to_60_seconds'
    if seconds <= 3600:
        return 'over_60_up_to_3600_seconds'
    return 'over_3600_seconds_or_missing'


def events(rows: list[dict]) -> set[tuple[str, str, str, str]]:
    found = set()
    for row in rows:
        if row['aspetto'] not in ASPECTS:
            continue
        a, b = sorted((row['elA'], row['elB']))
        for time in row['dateEffettive']:
            if time.startswith('1700-'):
                datetime.fromisoformat(time)
                key = (a, b, row['aspetto'], time)
                if key in found:
                    raise ValueError('duplicate exact identity in source')
                found.add(key)
    return found


def compare(old: set, new: set) -> dict:
    groups: dict[tuple[str, str, str], list[datetime]] = defaultdict(list)
    for a, b, kind, time in new:
        groups[(a, b, kind)].append(datetime.fromisoformat(time))
    for times in groups.values():
        times.sort()
    counts: Counter[str] = Counter()
    for a, b, kind, time in old:
        target = datetime.fromisoformat(time)
        options = groups[(a, b, kind)]
        i = bisect_left(options, target)
        nearest = min((abs((value - target).total_seconds())
                       for value in options[max(0, i - 1):i + 1]), default=float('inf'))
        counts[nearest_bucket(nearest)] += 1
    return dict(sorted(counts.items()))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('old-source', 'new-candidates', 'horizons-sun', 'horizons-chiron', 'output'):
        p.add_argument('--' + arg, type=Path, required=True)
    args = p.parse_args()
    old = events(json.loads(pinned(args.old_source, OLD_SHA)))
    new = events(json.loads(pinned(args.new_candidates, NEW_SHA)))
    sample = ('Chiron', 'Sun', 'congiunzione', '1700-09-30 15:46:56')
    if sample not in new:
        raise ValueError('selected Chiron conjunction not found')
    label = '1700-Sep-30 15:46:56.000'
    sun = horizons_rows(pinned(args.horizons_sun, SUN_SHA))[label]
    chiron = horizons_rows(pinned(args.horizons_chiron, CHIRON_SHA))[label]
    report = {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
              'old_count': len(old), 'new_count': len(new),
              'new_chiron_count': sum('Chiron' in (a, b) for a, b, _, _ in new),
              'nearest_new_for_each_old': compare(old, new),
              'chiron_sun_residual_arcsec': signed_residual_arcsec(chiron, sun),
              'limitations': 'Nearest counts are not one-to-one matches or evidence of accuracy or completeness.'}
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
