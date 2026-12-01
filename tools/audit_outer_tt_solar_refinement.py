#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline audit of the post-hoc Horizons sign bracket in the solar case."""
import argparse
import json
import hashlib
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json
from audit_outer_tt_horizons import reference
from audit_outer_tt_scans import HASHES as SCAN_HASHES, validate

HASHES = {'daily': SCAN_HASHES['daily'],
          'coarse_uranus': '2cb638614675a9f5f5693cdf802e661a78de8a38b658717a99d32474ebcbc8c4',
          'coarse_neptune': 'b22282c3452fab78856b8178a14e9d92775cfe0ec99e704a6ed9e8140a491646',
          'fine_uranus': '525060e1ad9e48e47922516c1fba0d21f4e32d224e4b601e21b1525a137fabe1',
          'fine_neptune': 'c662335e89165a8503f2ef038939bdcab0e82c330ffc61ea0de09e4e5710bb19'}


def bracket(epochs, uranus, neptune):
    u = reference(uranus, 'Uranus Barycenter (7)')
    n = reference(neptune, 'Neptune Barycenter (8)')
    keys = [f'{jd:.8f}' for jd in epochs]
    if len(set(keys)) != len(keys) or set(u) != set(keys) or set(n) != set(keys):
        raise ValueError('missing or duplicate planned epoch')
    rows = [{'jd_tt': float(key), 'residual_arcsec': ((u[key] - n[key] - 120 + 540) % 360 - 180) * 3600}
            for key in keys]
    if any(row['residual_arcsec'] == 0 for row in rows):
        raise ValueError('exact zero needs separate handling')
    crossings = [(a, b) for a, b in zip(rows, rows[1:])
                 if a['residual_arcsec'] * b['residual_arcsec'] < 0
                 and abs(a['residual_arcsec'] - b['residual_arcsec']) < 180 * 3600]
    if len(crossings) != 1:
        raise ValueError('expected one sampled sign change')
    return rows, crossings[0]


def audit(data):
    candidate = validate(data['daily'], 1)[261]
    if candidate['target_degrees'] != 120 or not candidate['start_jd_tt'] < 2033492.45911026 < candidate['end_jd_tt']:
        raise ValueError('unexpected candidate')
    coarse_epochs = [float(f'{2033492.41744359 + i * 100 / 86400:.8f}') for i in range(37)]
    coarse, (lo, hi) = bracket(coarse_epochs, data['coarse_uranus'], data['coarse_neptune'])
    fine_epochs = [float(f"{lo['jd_tt'] + (hi['jd_tt'] - lo['jd_tt']) * i / 20:.8f}") for i in range(21)]
    fine, (lo, hi) = bracket(fine_epochs, data['fine_uranus'], data['fine_neptune'])
    return {'kind': 'UNREVIEWED_HORIZONS_SOLAR_CASE_SIGN_BRACKETS', 'time_scale': 'TT',
            'target_degrees': 120, 'center': 'Earth geocenter',
            'targets': 'DE441 Uranus and Neptune system barycenters',
            'frame': 'apparent IAU76/80 ecliptic of date', 'input_sha256': HASHES,
            'coarse_samples': coarse, 'fine_samples': fine, 'horizons_bracket': [lo, hi],
            'swiss_bracket_jd_tt': [candidate['start_jd_tt'], candidate['end_jd_tt']],
            'swiss_minus_horizons_minutes_range': [(candidate['start_jd_tt'] - hi['jd_tt']) * 1440,
                                                   (candidate['end_jd_tt'] - lo['jd_tt']) * 1440],
            'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'Post-hoc sampled sign brackets inside the apparent solar disk; shared DE441; no physical uncertainty or completeness.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = {name: strict_json(pinned(getattr(args, name), digest, 2 * 1024 * 1024))
            for name, digest in HASHES.items()}
    raw = (json.dumps(audit(data), sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as output:
        output.write(raw)
    print('SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
