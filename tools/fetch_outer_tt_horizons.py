#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Explicit development-only JPL request for the fixed 660 TT midpoints."""
import argparse
import time
import urllib.parse
import urllib.request
from pathlib import Path

from audit_outer_tt_full_horizons import CHUNK_SIZE, MAX_BYTES, load_scans, plan, strict_json
from audit_outer_tt_horizons import reference

ENDPOINT = 'https://ssd.jpl.nasa.gov/api/horizons.api'


def request_url(body, samples):
    commands = {'uranus': '7', 'neptune': '8'}
    if body not in commands or not 1 <= len(samples) <= CHUNK_SIZE:
        raise ValueError('invalid target or batch')
    params = {'format': 'json', 'COMMAND': f"'{commands[body]}'", 'MAKE_EPHEM': "'YES'",
              'EPHEM_TYPE': "'OBSERVER'", 'CENTER': "'500@399'", 'QUANTITIES': "'31'",
              'CSV_FORMAT': "'YES'", 'TIME_TYPE': "'TT'", 'TLIST_TYPE': "'JD'",
              'CAL_FORMAT': "'JD'", 'ANG_FORMAT': "'DEG'", 'APPARENT': "'AIRLESS'",
              'TLIST': ' '.join(f"'{s['jd_tt']:.8f}'" for s in samples)}
    return ENDPOINT + '?' + urllib.parse.urlencode(params)


def validate(raw, body, samples):
    if len(raw) > MAX_BYTES:
        raise ValueError('reference response too large')
    target = {'uranus': 'Uranus Barycenter (7)', 'neptune': 'Neptune Barycenter (8)'}[body]
    values = reference(strict_json(raw), target)
    if set(values) != {f"{s['jd_tt']:.8f}" for s in samples}:
        raise ValueError('response epochs do not match request')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--daily', type=Path, required=True)
    parser.add_argument('--halfday', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True, help='existing directory; responses must not already exist')
    args = parser.parse_args()
    samples = plan(load_scans(args.daily, args.halfday))['samples']
    if not args.output_dir.is_dir():
        raise ValueError('output directory must exist')
    requests = []
    for i in range(0, len(samples), CHUNK_SIZE):
        batch = samples[i:i + CHUNK_SIZE]
        for body in ('uranus', 'neptune'):
            target = args.output_dir / f'{body}-{i // CHUNK_SIZE:02}.json'
            if target.exists():
                raise ValueError(f'refusing to overwrite {target}')
            requests.append((body, batch, target))
    # JPL fair-use policy requires a single outstanding request. No retries:
    # failures leave earlier files intact and must be investigated explicitly.
    for body, batch, target in requests:
        with urllib.request.urlopen(request_url(body, batch), timeout=60) as response:
            raw = response.read(MAX_BYTES + 1)
        validate(raw, body, batch)
        with target.open('xb') as output:
            output.write(raw)
        print('received', target.name, flush=True)
        time.sleep(1)


if __name__ == '__main__':
    main()
