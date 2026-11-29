#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Validate and assemble a local collection of unreviewed candidate files.

The installed Rust-backed Python binding is required. This is an offline
integrity and integration check; it does not certify astronomy or coverage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from virgostars_events import LegacyAspectArchive, LegacyAspectCollection

MAX_INVENTORY_BYTES = 4 * 1024 * 1024
MIN_I64 = -(1 << 63)
MAX_I64 = (1 << 63) - 1


def pairs_without_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key')
        obj[key] = value
    return obj


def year_start_us(year):
    if type(year) is not int or not 0 <= year <= 9999:
        raise ValueError('year must be an integer from 0 to 9999')
    def days(y):
        return 365 * y + (y + 3) // 4 - (y + 99) // 100 + (y + 399) // 400
    return (days(year) - days(1970)) * 86_400_000_000


def prepare(inventory_path, inventory_hash, extras):
    if not re.fullmatch(r'[0-9a-f]{64}', inventory_hash):
        raise ValueError('inventory SHA-256 must be lowercase hexadecimal')
    with inventory_path.open('rb') as stream:
        raw = stream.read(MAX_INVENTORY_BYTES + 1)
    if len(raw) > MAX_INVENTORY_BYTES or hashlib.sha256(raw).hexdigest() != inventory_hash:
        raise ValueError('inventory size or SHA-256 mismatch')
    data = json.loads(raw, object_pairs_hook=pairs_without_duplicates,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('non-finite JSON')))
    if (data.get('kind') != 'LOCAL_UNREVIEWED_CANDIDATE_FILE_INVENTORY_NOT_COVERAGE'
            or data.get('coverage_certified') is not False or data.get('accuracy_verified') is not False
            or data.get('safe_to_import') is not False or not isinstance(data.get('files'), list)
            or type(data.get('years')) is not int or data['years'] != len(data['files'])):
        raise ValueError('invalid or misleading inventory metadata')
    sources = []
    for row in data['files']:
        if not isinstance(row, dict) or row.get('status') != 'unreviewed':
            raise ValueError('inventory file must be explicitly unreviewed')
        sources.append({'year': row.get('year'), 'path': row.get('path'),
                        'sha256': row.get('candidate_sha256'), 'expected_count': row.get('record_count'),
                        'source_sha256_observed': row.get('source_sha256_observed'),
                        'manifest_sha256_observed': row.get('manifest_sha256_observed')})
    if type(data.get('record_count')) is not int or sum(
            x['expected_count'] for x in sources if type(x['expected_count']) is int) != data['record_count']:
        raise ValueError('inventory record count mismatch')
    for year, path, digest, count in extras:
        sources.append({'year': int(year), 'path': path, 'sha256': digest, 'expected_count': int(count),
                        'source_sha256_observed': None, 'manifest_sha256_observed': None})
    if not 1 <= len(sources) <= 4096:
        raise ValueError('collection requires 1 to 4096 sources')
    digests = set()
    for source in sources:
        year_start_us(source['year'])
        if (not isinstance(source['path'], str) or not Path(source['path']).is_absolute()
                or not isinstance(source['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', source['sha256'])
                or type(source['expected_count']) is not int or not 0 <= source['expected_count'] <= 10000):
            raise ValueError('invalid source descriptor')
        if source['sha256'] in digests:
            raise ValueError('duplicate source digest')
        digests.add(source['sha256'])
    return sources


def verify(sources, inventory_hash):
    expected_by_year = {}
    for source in sources:
        start = year_start_us(source['year'])
        end = year_start_us(source['year'] + 1) if source['year'] < 9999 else 253402300800000000
        with LegacyAspectArchive.open(source['path'], expected_sha256=source['sha256'], assume_utc_posix=True) as archive:
            events = archive.between(MIN_I64, MAX_I64)['events']
            if len(events) != source['expected_count'] or any(not start <= event['timestamp_us'] < end for event in events):
                raise ValueError(f"source count or annual boundaries differ for {source['year']}")
        expected_by_year[source['year']] = expected_by_year.get(source['year'], 0) + len(events)
    summaries = []
    with LegacyAspectCollection.open([(x['path'], x['sha256']) for x in sources], assume_utc_posix=True) as collection:
        for year, expected in sorted(expected_by_year.items()):
            start = year_start_us(year)
            end = year_start_us(year + 1) if year < 9999 else 253402300800000000
            result = collection.between(start, end)
            events = result['events']
            occurrences = sum(len(event['sources']) for event in events)
            if occurrences != expected:
                raise ValueError(f'collection occurrence parity failed for {year}')
            summaries.append({'year': year, 'source_occurrences': occurrences,
                              'exact_grouped_records': len(events)})
    return {'kind': 'LOCAL_UNREVIEWED_ASPECT_COLLECTION_NOT_COVERAGE',
            'inventory_sha256': inventory_hash, 'time_interpretation': 'assumed_utc_posix',
            'coverage_certified': False, 'accuracy_verified': False, 'safe_to_import': False,
            'source_count': len(sources), 'source_occurrences': sum(x['source_occurrences'] for x in summaries),
            'exact_grouped_records': sum(x['exact_grouped_records'] for x in summaries),
            'sources': sources, 'annual_summary': summaries,
            'limitations': 'Local paths and observed hashes identify bytes, not provenance, complete event detection or scientific accuracy.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', required=True, type=Path)
    parser.add_argument('--inventory-sha256', required=True)
    parser.add_argument('--extra', action='append', nargs=4, default=[], metavar=('YEAR', 'PATH', 'SHA256', 'COUNT'))
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    sources = prepare(args.inventory, args.inventory_sha256, args.extra)
    report = verify(sources, args.inventory_sha256)
    raw = (json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8')
    with args.output.open('xb') as out:
        out.write(raw)
    print(f"Verified {report['source_count']} sources, {report['source_occurrences']} source occurrences, "
          f"{report['exact_grouped_records']} exact grouped records; report SHA-256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == '__main__':
    main()
