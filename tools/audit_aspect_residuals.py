#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): same-provider angular residual diagnostics.
"""Measure candidate angular residuals; never certify accuracy or coverage."""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil

from audit_chiron_gap_years import identities

MAX_BYTES = 64 * 1024 * 1024
MAX_RECORDS = 50_000
ANGLES = {'congiunzione': 0, 'sestile': 60, 'quadrato': 90, 'trigono': 120, 'opposizione': 180}
THRESHOLDS = (1, 10, 60, 600)
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def reject_constant(value: str):
    raise ValueError(f'non-finite JSON value: {value}')


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def load_candidates(path: Path, expected: str, year: str) -> list[tuple[str, str, str, str]]:
    if re.fullmatch(r'[0-9a-f]{64}', expected) is None:
        raise ValueError('expected SHA-256 must be lowercase hexadecimal')
    if re.fullmatch(r'\d{4}', year) is None or int(year) == 0:
        raise ValueError('provider diagnostic supports years 0001 through 9999 only')
    with path.open('rb') as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('candidate exceeds size limit or SHA-256 does not match')
    rows = json.loads(data, object_pairs_hook=unique_object, parse_constant=reject_constant)
    found = identities(rows, year)
    if not found or len(found) > MAX_RECORDS:
        raise ValueError('candidate count must be between 1 and 50000')
    return sorted(found, key=lambda event: (event[3], event[0], event[1], event[2]))


def timestamp_us(text: str) -> str:
    value = datetime.strptime(text, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
    delta = value - EPOCH
    return str((delta.days * 86400 + delta.seconds) * 1_000_000)


def residual_arcsec(a: float, b: float, aspect: str) -> float:
    if (isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float))
            or not isinstance(b, (int, float)) or not math.isfinite(a) or not math.isfinite(b)
            or not 0 <= a < 360 or not 0 <= b < 360 or aspect not in ANGLES):
        raise ValueError('invalid longitude or aspect')
    separation = abs((a - b + 180) % 360 - 180)
    return (separation - ANGLES[aspect]) * 3600


async def audit(records: list[tuple[str, str, str, str]], provider: Path, timeout: int) -> dict:
    if not provider.is_absolute() or not provider.is_file() or not 1 <= timeout <= 120:
        raise ValueError('provider must be an absolute file and timeout must be 1..120 seconds')
    node = shutil.which('node')
    if not node:
        raise ValueError('Node.js is required')
    provider_hash = hashlib.sha256(provider.read_bytes()).hexdigest()
    environment = os.environ.copy()
    environment['TZ'] = 'UTC'
    child = await asyncio.create_subprocess_exec(node, str(provider), env=environment, stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, limit=65536)

    async def read():
        line = await asyncio.wait_for(child.stdout.readline(), timeout)
        if not line:
            raise ValueError('provider closed without a response')
        return json.loads(line, object_pairs_hook=unique_object, parse_constant=reject_constant)

    try:
        info = await read()
        if (not isinstance(info, dict) or info.get('protocol') != 'virgostars.longitude.v2'
                or info.get('frame') != 'geocentric-tropical-ecliptic-degrees'
                or info.get('input_time_scale') != 'utc-posix-microseconds'
                or not isinstance(info.get('provider'), str) or not info['provider']
                or not isinstance(info.get('version'), str) or not info['version']
                or not isinstance(info.get('source_digest'), str)
                or re.fullmatch(r'[0-9a-f]{64}', info['source_digest']) is None):
            raise ValueError('unexpected provider metadata')

        async def sample(body: str, instant: str) -> float:
            request = {'body': body, 'utc_microseconds': instant}
            child.stdin.write((json.dumps(request, separators=(',', ':')) + '\n').encode())
            await asyncio.wait_for(child.stdin.drain(), timeout)
            reply = await read()
            if not isinstance(reply, dict) or reply.get('body') != body or reply.get('utc_microseconds') != instant:
                raise ValueError('provider response does not match request')
            value = reply.get('longitude_degrees')
            residual_arcsec(value, 0, 'congiunzione')
            return value

        results = []
        counts = {str(n): 0 for n in THRESHOLDS}
        for a, b, aspect, instant in records:
            time_us = timestamp_us(instant)
            value = residual_arcsec(await sample(a, time_us), await sample(b, time_us), aspect)
            for n in THRESHOLDS:
                counts[str(n)] += abs(value) > n
            results.append({'body_a': a, 'body_b': b, 'aspect': aspect,
                            'numeric_time': instant, 'residual_arcsec': value})
        child.stdin.close()
        if await asyncio.wait_for(child.wait(), timeout) != 0:
            raise ValueError('provider failed after the last response')
        results.sort(key=lambda row: (-abs(row['residual_arcsec']), row['numeric_time'], row['body_a'], row['body_b'], row['aspect']))
        return {'kind': 'SAME_PROVIDER_RESIDUALS_NOT_SCIENTIFIC_VALIDATION',
                'provider_metadata_self_reported': info, 'provider_file_sha256_observed': provider_hash,
                'record_count': len(records), 'absolute_arcsec_above': counts,
                'largest_absolute_residual_arcsec': abs(results[0]['residual_arcsec']),
                'worst_25': results[:25], 'coverage_certified': False, 'accuracy_verified': False,
                'safe_to_import': False,
                'limitations': 'Same-provider diagnostic; UT/POSIX assumption, provider identity, ephemerides, completeness and physical accuracy are not verified.'}
    finally:
        if child.returncode is None:
            child.kill()
            await child.wait()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--sha256', required=True)
    p.add_argument('--year', required=True)
    p.add_argument('--provider', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--timeout-seconds', type=int, default=30)
    args = p.parse_args()
    records = load_candidates(args.candidate, args.sha256, args.year)
    report = asyncio.run(audit(records, args.provider, args.timeout_seconds))
    report['candidate_sha256'] = args.sha256
    report['candidate_year'] = args.year
    with args.output.open('x', encoding='utf8', newline='\n') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main()
