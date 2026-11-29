#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): bounded multi-year residual diagnostics.
"""Audit a pinned local Chiron batch; results do not certify accuracy or coverage."""
from __future__ import annotations

import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import sys

from audit_aspect_residuals import MAX_RECORDS, THRESHOLDS, audit, load_candidates, reject_constant, unique_object

MAX_SUMMARY_BYTES = 8 * 1024 * 1024


def load_batch(path: Path, expected: str) -> list[dict]:
    if re.fullmatch(r'[0-9a-f]{64}', expected) is None:
        raise ValueError('expected batch SHA-256 must be lowercase hexadecimal')
    with path.open('rb') as source:
        data = source.read(MAX_SUMMARY_BYTES + 1)
    if len(data) > MAX_SUMMARY_BYTES or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('batch summary exceeds limit or SHA-256 does not match')
    summary = json.loads(data, object_pairs_hook=unique_object, parse_constant=reject_constant)
    if (not isinstance(summary, dict) or summary.get('kind') != 'LOCAL_UNREVIEWED_BATCH'
            or summary.get('scope') != 'chiron' or summary.get('coverage_certified') is not False
            or summary.get('accuracy_verified') is not False or summary.get('safe_to_import') is not False):
        raise ValueError('unexpected batch metadata')
    first, last, rows = summary.get('first_year'), summary.get('last_year'), summary.get('results')
    if (type(first) is not int or type(last) is not int or not 676 <= first <= last <= 2200
            or not isinstance(rows, list) or len(rows) != last - first + 1):
        raise ValueError('invalid batch year range')
    by_year = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('invalid batch row')
        year, count, digest = row.get('year'), row.get('record_count'), row.get('candidate_sha256')
        if (type(year) is not int or not first <= year <= last or year in by_year
                or row.get('status') != 'unreviewed' or type(count) is not int or not 1 <= count <= MAX_RECORDS
                or not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None):
            raise ValueError('failed, duplicate or malformed batch year')
        by_year[year] = {'year': year, 'count': count, 'digest': digest}
    if set(by_year) != set(range(first, last + 1)):
        raise ValueError('batch years are incomplete')
    return [by_year[year] for year in sorted(by_year)]


def run_batch(summary: Path, expected: str, provider: Path, output: Path, workers: int,
              timeout: int, year_timeout: int) -> dict:
    if not summary.is_absolute() or not provider.is_absolute() or not output.is_absolute():
        raise ValueError('summary, provider and output paths must be absolute')
    if not 1 <= workers <= 8 or not 1 <= timeout <= 120 or not 1 <= year_timeout <= 3600:
        raise ValueError('invalid worker count or timeout')
    source = summary.resolve(strict=True)
    provider = provider.resolve(strict=True)
    if not source.is_file() or not provider.is_file():
        raise ValueError('summary and provider must be files')
    rows = load_batch(source, expected)
    root = source.parent
    staged = root / 'staged'
    if staged.is_symlink() or not staged.is_dir():
        raise ValueError('staged directory is absent or symbolic')
    for row in rows:
        candidate = staged / f"{row['year']:04}.json"
        if candidate.is_symlink() or not candidate.is_file():
            raise ValueError('staged candidate is absent or symbolic')
    parent = output.parent.resolve(strict=True)
    destination = parent / output.name
    if destination == parent or destination.is_relative_to(root) or destination.is_relative_to(provider.parent):
        raise ValueError('output must be a new directory outside input directories')
    destination.mkdir()

    def one(row: dict) -> dict:
        year, digest = row['year'], row['digest']
        try:
            records = load_candidates(staged / f'{year:04}.json', digest, f'{year:04}')
            if len(records) != row['count']:
                raise ValueError('candidate count differs from batch summary')

            async def bounded():
                return await asyncio.wait_for(audit(records, provider, timeout), year_timeout)

            result = asyncio.run(bounded())
            if result['record_count'] != row['count'] or result['accuracy_verified'] is not False:
                raise ValueError('unexpected diagnostic result')
            result['candidate_sha256'] = digest
            result['candidate_year'] = f'{year:04}'
            raw = (json.dumps(result, indent=2, allow_nan=False) + '\n').encode('utf8')
            with (destination / f'{year:04}.json').open('xb') as report:
                report.write(raw)
            metadata = json.dumps(result['provider_metadata_self_reported'], sort_keys=True,
                                  separators=(',', ':'), allow_nan=False).encode('utf8')
            return {'year': year, 'status': 'unreviewed', 'record_count': result['record_count'],
                    'candidate_sha256': digest, 'report_sha256': hashlib.sha256(raw).hexdigest(),
                    'absolute_arcsec_above': result['absolute_arcsec_above'],
                    'max_absolute_residual_arcsec': result['largest_absolute_residual_arcsec'],
                    'provider_source_digest_self_reported': result['provider_metadata_self_reported']['source_digest'],
                    'provider_metadata_sha256_self_reported': hashlib.sha256(metadata).hexdigest(),
                    'provider_file_sha256_observed': result['provider_file_sha256_observed']}
        except (OSError, ValueError, KeyError, TypeError, asyncio.TimeoutError, OverflowError) as error:
            return {'year': year, 'status': 'failed', 'reason': f'{type(error).__name__}: {error}'[:500]}

    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in as_completed([pool.submit(one, row) for row in rows]):
            result = future.result()
            results.append(result)
            print(json.dumps({'year': result['year'], 'status': result['status']}), flush=True)
    results.sort(key=lambda item: item['year'])
    success = [item for item in results if item['status'] == 'unreviewed']
    sources = sorted({item['provider_source_digest_self_reported'] for item in success})
    metadata = sorted({item['provider_metadata_sha256_self_reported'] for item in success})
    providers = sorted({item['provider_file_sha256_observed'] for item in success})
    consistent = bool(success) and len(metadata) == len(providers) == 1
    report = {'kind': 'LOCAL_SAME_PROVIDER_RESIDUAL_BATCH_NOT_SCIENTIFIC_VALIDATION',
              'input_batch_summary_sha256': expected, 'results': results,
              'record_count': sum(item['record_count'] for item in success),
              'absolute_arcsec_above': {str(t): sum(item['absolute_arcsec_above'][str(t)] for item in success)
                                        for t in THRESHOLDS},
              'largest_absolute_residual_arcsec': max((item['max_absolute_residual_arcsec'] for item in success), default=None),
              'provider_identity_consistent_self_reported': consistent,
              'provider_source_digests_self_reported': sources, 'provider_metadata_hashes_self_reported': metadata,
              'provider_file_hashes_observed': providers,
              'coverage_certified': False, 'accuracy_verified': False, 'safe_to_import': False,
              'limitations': 'Descriptive same-provider residuals; input metadata, source time scale, ephemerides and completeness are unverified.'}
    with (destination / 'summary.json').open('x', encoding='utf8', newline='\n') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
    return report


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--batch-summary', type=Path, required=True)
    p.add_argument('--sha256', required=True)
    p.add_argument('--provider', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--workers', type=int, default=2)
    p.add_argument('--timeout-seconds', type=int, default=30)
    p.add_argument('--year-timeout-seconds', type=int, default=300)
    args = p.parse_args()
    report = run_batch(args.batch_summary, args.sha256, args.provider, args.output, args.workers,
                       args.timeout_seconds, args.year_timeout_seconds)
    if any(row['status'] != 'unreviewed' for row in report['results']) or not report['provider_identity_consistent_self_reported']:
        sys.exit(1)


if __name__ == '__main__':
    main()
