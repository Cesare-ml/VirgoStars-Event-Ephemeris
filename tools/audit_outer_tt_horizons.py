#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare preselected TT candidates against pinned Horizons barycenter samples."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_scans import TARGETS

HASHES = {'plan': '1ad6a4917485cf853b57abf9e72e9b60ace98ec37fd63252d8553df3915fba74',
          'uranus': '2dcaca6aeb35830db970079f3049f38eda8f00fd245c77d09e0c5248f859677b',
          'neptune': '9544252ebc1c801d64c0efd150ceee955051f41481262d18fbf5919147808af0'}


def reference(payload, target):
    text = payload.get('result', '')
    if (payload.get('error') or payload.get('signature', {}).get('source') != 'NASA/JPL Horizons API'
            or f'Target body name: {target}' not in text or '{source: DE441}' not in text
            or 'Center body name: Earth (399)' not in text or 'Center-site name: GEOCENTRIC' not in text
            or 'JDTT' not in text or 'ObsEcLon' not in text
            or text.count('$$SOE') != 1 or text.count('$$EOE') != 1):
        raise ValueError('unexpected Horizons target, source, scale or geometry')
    result = {}
    for row in csv.reader(io.StringIO(text.split('$$SOE')[1].split('$$EOE')[0])):
        if not row:
            continue
        if len(row) < 4:
            raise ValueError('short reference row')
        jd, lon = float(row[0]), float(row[3])
        if not math.isfinite(jd) or not math.isfinite(lon) or not 0 <= lon < 360:
            raise ValueError('invalid reference value')
        key = f'{jd:.8f}'
        if key in result:
            raise ValueError('duplicate reference epoch')
        result[key] = lon
    return result


def audit(plan, uranus, neptune):
    if (plan.get('kind') != 'UNREVIEWED_TT_SCAN_COMPARISON_AND_REFERENCE_PLAN'
            or plan.get('time_scale') != 'TT' or plan.get('reference_triage_arcsec') != 1.0
            or any(plan.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))
            or len(plan.get('reference_sample', [])) != 43):
        raise ValueError('unexpected reference plan')
    u = reference(uranus, 'Uranus Barycenter (7)')
    n = reference(neptune, 'Neptune Barycenter (8)')
    selected, samples = set(), []
    for item in plan['reference_sample']:
        jd, target = item['jd_tt'], item['target_degrees']
        if isinstance(jd, bool) or not isinstance(jd, (int, float)) or not math.isfinite(jd) or type(target) is not int or target not in TARGETS:
            raise ValueError('invalid planned sample')
        key = f'{jd:.8f}'
        if key in selected or key not in u or key not in n:
            raise ValueError('missing or duplicate planned epoch')
        selected.add(key)
        residual = ((u[key] - n[key] - target + 540) % 360 - 180) * 3600
        samples.append({'jd_tt': jd, 'target_degrees': target, 'horizons_residual_arcsec': residual})
    if set(u) != selected or set(n) != selected:
        raise ValueError('unplanned reference epochs')
    return {'kind': 'SELECTED_TT_HORIZONS_CHECK_NOT_EVENT_CERTIFICATION', 'input_sha256': HASHES,
            'sample_count': len(samples), 'triage_arcsec': 1.0,
            'max_absolute_residual_arcsec': max(abs(row['horizons_residual_arcsec']) for row in samples),
            'above_triage': sum(abs(row['horizons_residual_arcsec']) > 1.0 for row in samples),
            'samples': samples, 'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'Selected instants only; implementations share DE441; Swiss and Horizons of-date conventions can differ; no physical event-time uncertainty or completeness.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    payload = {name: json.loads(pinned(getattr(args, name), digest, 2 * 1024 * 1024)) for name, digest in HASHES.items()}
    raw = (json.dumps(audit(payload['plan'], payload['uranus'], payload['neptune']),
                      indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('reference report SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
