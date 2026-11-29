#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): compare local pre/post boundary-search observations.
"""Compare recorded aspect candidates; no event, accuracy or coverage certification."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from audit_horizons_legacy_aspect_samples import pinned
from audit_legacy_aspect_years import ASPECTS, timestamp_key


def aspect_events(rows: object, year: int, body: str | None) -> set[tuple[str, str, str, str]]:
    if not isinstance(rows, list) or not 0 <= year <= 9999:
        raise ValueError('expected an array and year from 0 to 9999')
    result = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('row must be an object')
        kind, a, b, dates = row.get('aspetto'), row.get('elA'), row.get('elB'), row.get('dateEffettive')
        if not isinstance(kind, str) or not isinstance(a, str) or not isinstance(b, str) or not isinstance(dates, list):
            raise ValueError('invalid candidate row')
        if kind not in ASPECTS or (body is not None and body not in (a, b)):
            continue
        if a == b:
            raise ValueError('duplicate body')
        first, second = sorted((a, b))
        for value in dates:
            t = timestamp_key(value)
            if t is None:
                raise ValueError('invalid event timestamp')
            if t[0] == year:
                identity = (first, second, kind, value)
                if identity in result:
                    raise ValueError('duplicate event identity')
                result.add(identity)
    return result


def chiron_events(rows: object, year: int) -> set[tuple[str, str, str, str]]:
    return aspect_events(rows, year, 'Chiron')


def report(before: set, after: set, year: int, body: str | None = 'Chiron') -> dict:
    return {'kind': 'CANDIDATE_SET_COMPARISON_NOT_COVERAGE_VALIDATION', 'year': year,
            'body_scope': body if body is not None else 'all',
            'before_count': len(before), 'after_count': len(after), 'exact_common': len(before & after),
            'only_after': [list(row) for row in sorted(after - before)],
            'only_before': [list(row) for row in sorted(before - after)],
            'limitations': 'Exact identities only; no near-event matching, independent accuracy or coverage certification.'}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--year', type=int, required=True)
    for arg in ('before', 'after', 'output'):
        p.add_argument('--' + arg, type=Path, required=True)
    p.add_argument('--before-sha256', required=True)
    p.add_argument('--after-sha256', required=True)
    p.add_argument('--all-bodies', action='store_true', help='compare all selected pairs, not only Chiron')
    args = p.parse_args()
    if any(re.fullmatch('[0-9a-f]{64}', digest) is None for digest in (args.before_sha256, args.after_sha256)):
        raise ValueError('expected lowercase SHA-256 strings')
    body = None if args.all_bodies else 'Chiron'
    before = aspect_events(json.loads(pinned(args.before, args.before_sha256)), args.year, body)
    after = aspect_events(json.loads(pinned(args.after, args.after_sha256)), args.year, body)
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report(before, after, args.year, body), out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
