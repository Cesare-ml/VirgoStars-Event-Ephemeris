#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Authenticate and integrate historical and recovered recorded aspect files.

Requires the source-tree Rust-backed Python binding, never downloads data and
does not certify completeness, physical accuracy or historical UTC.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import re

from virgostars_events import LegacyAspectArchive, LegacyAspectCollection
from verify_recovered_collection import (MAX_I64, MIN_I64, pairs_without_duplicates,
                                         year_start_us)

MAX_MANIFEST_BYTES = 16 * 1024 * 1024


def read_pinned(path, digest):
    if not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None:
        raise ValueError('manifest SHA-256 must be lowercase hexadecimal')
    with path.open('rb') as stream:
        raw = stream.read(MAX_MANIFEST_BYTES + 1)
    if len(raw) > MAX_MANIFEST_BYTES or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('manifest size or SHA-256 mismatch')
    return json.loads(raw, object_pairs_hook=pairs_without_duplicates,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('non-finite JSON')))


def prepare(history, history_hash, directory, recovered, recovered_hash):
    historic = read_pinned(history, history_hash)
    recovered_data = read_pinned(recovered, recovered_hash)
    if (historic.get('kind') != 'RECORDED_SOURCE_INVENTORY_NOT_VALIDATION'
            or historic.get('source_window_inclusive_years') != [0, 2200]
            or historic.get('years_with_invalid_rows') != []
            or not isinstance(historic.get('files'), list)):
        raise ValueError('invalid historical inventory')
    if (recovered_data.get('kind') != 'LOCAL_UNREVIEWED_ASPECT_COLLECTION_NOT_COVERAGE'
            or recovered_data.get('coverage_certified') is not False
            or recovered_data.get('accuracy_verified') is not False
            or recovered_data.get('safe_to_import') is not False
            or not isinstance(recovered_data.get('sources'), list)
            or recovered_data.get('source_count') != len(recovered_data['sources'])):
        raise ValueError('invalid recovered collection manifest')
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError('historical source directory must be absolute and exist')
    sources = []
    historic_years = set()
    for row in historic['files']:
        year = row.get('year')
        if type(year) is not int or not 0 <= year <= 2200 or year in historic_years:
            raise ValueError('invalid or duplicate historical year')
        historic_years.add(year)
        sources.append({'origin': 'historical', 'year_label': year,
                        'path': str(directory / f'tabella_aspetti_{year:04}.json'),
                        'sha256': row.get('sha256'), 'expected_count': row.get('counts', {}).get('exact_timestamps')})
    if (set(historic.get('missing_source_years', [])) != set(range(2201)) - historic_years
            or sum(x['expected_count'] for x in sources if type(x['expected_count']) is int)
            != historic.get('totals', {}).get('exact_timestamps')):
        raise ValueError('historical inventory year or count mismatch')
    for row in recovered_data['sources']:
        sources.append({'origin':'recovered', 'year_label':row.get('year'), 'path':row.get('path'),
                        'sha256':row.get('sha256'), 'expected_count':row.get('expected_count')})
    if sum(x['expected_count'] for x in sources[len(historic_years):] if type(x['expected_count']) is int) != recovered_data.get('source_occurrences'):
        raise ValueError('recovered count mismatch')
    seen = set()
    if not 1 <= len(sources) <= 4096:
        raise ValueError('collection requires 1 to 4096 sources')
    for source in sources:
        year_start_us(source['year_label'])
        if (source['year_label'] > 2200 or not isinstance(source['path'], str) or not Path(source['path']).is_absolute()
                or not isinstance(source['sha256'], str) or re.fullmatch(r'[0-9a-f]{64}', source['sha256']) is None
                or type(source['expected_count']) is not int or not 0 <= source['expected_count'] <= 10000):
            raise ValueError('invalid source descriptor')
        if source['sha256'] in seen:
            raise ValueError('duplicate source digest')
        seen.add(source['sha256'])
    return sources


def verify(sources, first_year=0, last_year=2200, progress=False):
    if not 0 <= first_year <= last_year <= 9998:
        raise ValueError('invalid query year range')
    boundaries = [year_start_us(y) for y in range(first_year, last_year + 2)]
    # Explicit bins before and after the requested interval preserve spillovers.
    expected = [0] * (len(boundaries) + 1)
    cross_year = {'historical':0, 'recovered':0}
    per_source = []
    for index, source in enumerate(sources):
        label_start = year_start_us(source['year_label'])
        label_end = year_start_us(source['year_label'] + 1)
        with LegacyAspectArchive.open(source['path'], expected_sha256=source['sha256'], assume_utc_posix=True) as reader:
            events = reader.between(MIN_I64, MAX_I64)['events']
            if len(events) != source['expected_count']:
                raise ValueError(f"source count mismatch: {source['path']}")
            for event in events:
                instant = event['timestamp_us']
                expected[bisect_right(boundaries, instant)] += 1
                if not label_start <= instant < label_end:
                    cross_year[source['origin']] += 1
        per_source.append(source)
        if progress and (index + 1) % 100 == 0:
            print(f'Authenticated {index + 1}/{len(sources)} source files', flush=True)
    intervals = [(MIN_I64, boundaries[0], 'before')]
    intervals.extend((boundaries[i], boundaries[i + 1], first_year + i) for i in range(len(boundaries) - 1))
    intervals.append((boundaries[-1], MAX_I64, 'after'))
    summaries = []
    with LegacyAspectCollection.open([(x['path'], x['sha256']) for x in sources], assume_utc_posix=True) as collection:
        for index, (start, end, label) in enumerate(intervals):
            events = collection.between(start, end)['events']
            occurrences = sum(len(event['sources']) for event in events)
            if occurrences != expected[index]:
                raise ValueError(f'collection occurrence mismatch for interval {label}')
            summaries.append({'interval':label, 'source_occurrences':occurrences,
                              'exact_grouped_records':len(events)})
            if progress and (index + 1) % 100 == 0:
                print(f'Validated {index + 1}/{len(intervals)} query intervals', flush=True)
    return {'kind':'LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE',
            'time_interpretation':'assumed_utc_posix', 'requested_years':[first_year,last_year],
            'coverage_certified':False, 'accuracy_verified':False, 'safe_to_import':False,
            'source_count':len(sources), 'source_occurrences':sum(expected),
            'exact_grouped_records':sum(row['exact_grouped_records'] for row in summaries),
            'source_occurrences_outside_labeled_year':cross_year,
            'sources':per_source, 'interval_summary':summaries,
            'limitations':'Observed hashes and recorded occurrence parity do not establish scientific accuracy, provenance, complete event detection or historical time scale.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--historical-inventory', type=Path, required=True)
    parser.add_argument('--historical-sha256', required=True)
    parser.add_argument('--historical-directory', type=Path, required=True)
    parser.add_argument('--recovered-manifest', type=Path, required=True)
    parser.add_argument('--recovered-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sources = prepare(args.historical_inventory, args.historical_sha256, args.historical_directory,
                      args.recovered_manifest, args.recovered_sha256)
    result = verify(sources, progress=True)
    result['historical_inventory_sha256'] = args.historical_sha256
    result['recovered_manifest_sha256'] = args.recovered_sha256
    raw = (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8')
    with args.output.open('xb') as out:
        out.write(raw)
    print(f"Verified {result['source_count']} sources; {result['source_occurrences']} occurrences, "
          f"{result['exact_grouped_records']} exact groups; SHA-256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == '__main__':
    main()
