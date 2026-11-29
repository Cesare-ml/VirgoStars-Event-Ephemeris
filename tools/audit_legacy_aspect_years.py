#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): inventory independently supplied legacy aspect files.
"""Inventory local yearly aspect files; never certify completeness or astronomy."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

ASPECTS = frozenset(('congiunzione', 'sestile', 'quadrato', 'trigono', 'opposizione'))
STAMP = re.compile(r'^(-?[0-9]{4})-([0-9]{2})-([0-9]{2}) ([0-9]{2}):([0-9]{2}):([0-9]{2})$')
MAX_BYTES = 64 * 1024 * 1024


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key}')
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise ValueError(f'Non-finite JSON value: {value}')


def timestamp_key(value: object) -> tuple[int, int, int, int, int, int] | None:
    if not isinstance(value, str) or (match := STAMP.fullmatch(value)) is None:
        return None
    if match.group(1) == '-0000':
        return None
    year, month, day, hour, minute, second = map(int, match.groups())
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if not (1 <= month <= 12 and 1 <= day <= days[month - 1] and hour < 24 and minute < 60 and second < 60):
        return None
    return year, month, day, hour, minute, second


def timestamp_ok(value: object) -> bool:
    return timestamp_key(value) is not None


def year_ranges(years: set[int]) -> list[list[int]]:
    result: list[list[int]] = []
    for year in sorted(years):
        if result and year == result[-1][1] + 1:
            result[-1][1] = year
        else:
            result.append([year, year])
    return result


def audit(directory: Path, start: int, end: int) -> dict:
    if not 0 <= start <= end <= 9999 or not directory.is_dir():
        raise ValueError('Expected an existing directory and years between 0 and 9999')
    present, missing, invalid = [], [], []
    body_years: dict[str, set[int]] = defaultdict(set)
    pair_years: dict[str, set[int]] = defaultdict(set)
    aspect_totals: Counter[str] = Counter()
    totals: Counter[str] = Counter()
    previous_events: set[tuple[str, str, str, str]] = set()
    for year in range(start, end + 1):
        path = directory / f'tabella_aspetti_{year:04d}.json'
        if not path.exists():
            missing.append(year)
            previous_events = set()
            continue
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
            raise ValueError(f'Unsafe or oversized input: {path.name}')
        raw = path.read_bytes()
        rows = json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
        if not isinstance(rows, list):
            raise ValueError(f'Expected a JSON array: {path.name}')
        counts: Counter[str] = Counter()
        seen: set[tuple[str, str, str, str]] = set()
        for row in rows:
            if not isinstance(row, dict):
                counts['invalid_rows'] += 1
                continue
            kind, a, b = row.get('aspetto'), row.get('elA'), row.get('elB')
            dates = row.get('dateEffettive')
            entry, exit_ = row.get('dataIngresso'), row.get('dataUscita')
            if (not isinstance(kind, str) or not isinstance(a, str) or not a or
                    not isinstance(b, str) or not b or a == b or not isinstance(dates, list) or
                    not timestamp_ok(entry) or not timestamp_ok(exit_) or timestamp_key(entry) > timestamp_key(exit_) or
                    any(not timestamp_ok(date) for date in dates)):
                counts['invalid_rows'] += 1
                continue
            if kind not in ASPECTS:
                counts['other_aspect_rows'] += 1
                continue
            counts['selected_rows'] += 1
            counts['rows_without_exact'] += not dates
            aspect_totals[kind] += len(dates)
            body_years[a].add(year)
            body_years[b].add(year)
            pair = ' | '.join(sorted((a, b))) + ' | ' + kind
            if dates:
                pair_years[pair].add(year)
            for date in dates:
                counts['exact_timestamps'] += 1
                counts['outside_entry_exit'] += not (timestamp_key(entry) <= timestamp_key(date) <= timestamp_key(exit_))
                counts['outside_file_year'] += not date.startswith(f'{year:04d}-')
                key = (*sorted((a, b)), kind, date)
                counts['duplicates_in_file'] += key in seen
                counts['duplicates_previous_file'] += key in previous_events
                seen.add(key)
        if counts['invalid_rows']:
            invalid.append(year)
        totals.update(counts)
        present.append({'year': year, 'sha256': hashlib.sha256(raw).hexdigest(),
                        'bytes': len(raw), 'rows': len(rows), 'counts': dict(counts)})
        previous_events = seen
    return {'kind': 'RECORDED_SOURCE_INVENTORY_NOT_VALIDATION',
            'calendar': 'proleptic Gregorian astronomical year numbering',
            'timestamp_policy': 'legacy timestamps lack explicit offset; UTC is unverified',
            'source_window_inclusive_years': [start, end], 'selected_aspects': sorted(ASPECTS),
            'missing_source_years': missing, 'years_with_invalid_rows': invalid,
            'totals': dict(totals), 'exact_timestamp_counts_by_aspect': dict(aspect_totals),
            'body_recorded_year_ranges': {k: year_ranges(v) for k, v in sorted(body_years.items())},
            'pair_aspect_recorded_year_ranges': {k: year_ranges(v) for k, v in sorted(pair_years.items())},
            'files': present,
            'limitations': 'Source-file presence and count do not prove coverage, identity, accuracy or independence.'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--start-year', type=int, required=True)
    parser.add_argument('--end-year', type=int, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.directory, args.start_year, args.end_year)
    with args.output.open('x', encoding='utf-8', newline='\n') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write('\n')


if __name__ == '__main__':
    main()
