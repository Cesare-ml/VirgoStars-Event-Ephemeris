#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): bounded local batch orchestration and staging.
"""Run explicitly selected local years; outputs remain unreviewed candidates."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from stage_legacy_aspects import stage

MAX_BYTES = 64 * 1024 * 1024
SOURCE_SHA = '333c2fa389d4edaf9c0f395a0f15cfc354e336494d08a44a1b757aa023fcaf03'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked_stage(year: int, scope: str, source: Path, manifest: dict, destination: Path) -> dict:
    if (not isinstance(manifest, dict) or manifest.get('kind') != 'LOCAL_UNREVIEWED_CANDIDATES' or manifest.get('year') != year
            or manifest.get('scope') != scope or manifest.get('source_sha256') != SOURCE_SHA
            or manifest.get('coverage_certified') is not False or manifest.get('accuracy_verified') is not False
            or manifest.get('safe_to_import') is not False):
        raise ValueError('unexpected local runner manifest')
    if source.is_symlink() or not source.is_file() or source.stat().st_size > MAX_BYTES:
        raise ValueError('unsafe or oversized source file')
    if manifest.get('source_output_bytes') != source.stat().st_size:
        raise ValueError('unexpected source file size')
    expected = manifest.get('source_output_sha256')
    if not isinstance(expected, str) or len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected):
        raise ValueError('invalid source digest')
    # The staging function hashes the bytes it actually parses, within the size cap.
    records, _ = stage(year, [(6, source, expected)])
    if scope == 'chiron' and any('Chiron' not in (row['elA'], row['elB']) for row in records):
        raise ValueError('non-Chiron record in Chiron-only run')
    data = (json.dumps(records, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n').encode('utf8')
    with destination.open('xb') as out:
        out.write(data)
    return {'year': year, 'status': 'unreviewed', 'record_count': len(records),
            'source_sha256': expected, 'candidate_sha256': sha256(data)}


def validate_output(output: Path, backend: Path, ephemeris: Path) -> Path:
    if not output.is_absolute() or not backend.is_absolute() or not ephemeris.is_absolute():
        raise ValueError('backend, ephemeris and output paths must be absolute')
    backend, ephemeris = backend.resolve(strict=True), ephemeris.resolve(strict=True)
    if not backend.is_dir() or not ephemeris.is_dir():
        raise ValueError('backend and ephemeris must be directories')
    parent = output.parent.resolve(strict=True)
    target = parent / output.name
    if target == parent or target.is_relative_to(backend) or target.is_relative_to(ephemeris):
        raise ValueError('output must be a new directory outside the input directories')
    return target


def run_batch(args: argparse.Namespace) -> dict:
    if not 676 <= args.first_year <= args.last_year <= 2200:
        raise ValueError('years must be ordered and within 676..2200')
    if args.scope not in ('all', 'chiron') or not 1 <= args.workers <= 8 or not 1 <= args.timeout_seconds <= 3600:
        raise ValueError('invalid scope, worker count or per-year timeout')
    node = shutil.which('node')
    if not node:
        raise ValueError('Node.js was not found')
    backend, ephemeris = args.backend.resolve(strict=True), args.ephemeris.resolve(strict=True)
    output = validate_output(args.output, args.backend, args.ephemeris)
    source = backend / 'routines' / 'calcolo-aspetti-per-db.js'
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 1024 * 1024 or sha256(source.read_bytes()) != SOURCE_SHA:
        raise ValueError('unsupported legacy calculator SHA-256')
    runner_bytes = Path(__file__).with_name('legacy_aspect_local_runner.cjs').read_bytes()
    # mkdir is exclusive; never silently overwrite a prior batch.
    output.mkdir()
    runs, staged, logs = output / 'runs', output / 'staged', output / 'logs'
    for directory in (runs, staged, logs):
        directory.mkdir()
    runner = output / 'runner.cjs'
    with runner.open('xb') as out:
        out.write(runner_bytes)

    def one(year: int) -> dict:
        label = f'{year:04d}'
        run_dir = runs / label
        command = [node, str(runner), '--backend', str(backend), '--ephemeris', str(ephemeris),
                   '--output', str(run_dir), '--year', label, '--scope', args.scope]
        try:
            with (logs / (label + '.stdout')).open('xb') as stdout, (logs / (label + '.stderr')).open('xb') as stderr:
                result = subprocess.run(command, stdout=stdout, stderr=stderr, timeout=args.timeout_seconds, check=False)
            if result.returncode != 0:
                return {'year': year, 'status': 'failed', 'reason': f'runner exit {result.returncode}'}
            manifest = json.loads((run_dir / 'local-run-manifest.json').read_text(encoding='utf8'))
            raw = run_dir / 'out' / 'y' / '6' / ('tabella_aspetti_' + label + '.json')
            return checked_stage(year, args.scope, raw, manifest, staged / (label + '.json'))
        except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as exc:
            return {'year': year, 'status': 'failed', 'reason': f'{type(exc).__name__}: {str(exc)[:400]}'}

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(one, year) for year in range(args.first_year, args.last_year + 1)]):
            result = future.result()
            results.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
    summary = {'kind': 'LOCAL_UNREVIEWED_BATCH', 'first_year': args.first_year,
               'last_year': args.last_year, 'scope': args.scope, 'runner_sha256': sha256(runner_bytes),
               'coverage_certified': False, 'accuracy_verified': False, 'safe_to_import': False,
               'limitations': 'Self-reported local run; dependencies, kernels, source times and completeness require review.',
               'results': sorted(results, key=lambda item: item['year'])}
    with (output / 'summary.json').open('x', encoding='utf8', newline='\n') as out:
        json.dump(summary, out, ensure_ascii=False, indent=2)
        out.write('\n')
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('backend', 'ephemeris', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--first-year', type=int, required=True)
    parser.add_argument('--last-year', type=int, required=True)
    parser.add_argument('--scope', choices=('all', 'chiron'), required=True)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--timeout-seconds', type=int, default=900)
    args = parser.parse_args()
    try:
        summary = run_batch(args)
    except (OSError, ValueError) as exc:
        print(f'local batch failed: {exc}', file=sys.stderr)
        return 1
    return 1 if any(item['status'] != 'unreviewed' for item in summary['results']) else 0


if __name__ == '__main__':
    raise SystemExit(main())
