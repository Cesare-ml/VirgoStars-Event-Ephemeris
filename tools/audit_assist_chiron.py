#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit pinned local Chiron diagnostics; this does not certify a trajectory."""
import argparse
import hashlib
import json
import math
from pathlib import Path

HASHES = {
    'modern_e9': '7391e4e9f6a44db9dfb9506ef14b5e11949a8947a96276fa8457c838b422b60e',
    'modern_e11': 'ba7978f315f71ce8f577c732bd6730e2944ffc24688164321e8a53cd1cbc9a76',
    'ancient_e9': '1ccca07a44d1a2ebdba6a18ddee84fd98fec3a2f1a716a1a1035ada393eb6ea4',
    'checkpoint_e9': '9c7556ae022448bc75efd0b48f3140ec45edf0fcaa49d4a3917ab46f996ce71b',
    'miriade_0000': 'b2de7bf520f8cbfb4bc2d31ab735a082c075a1ec3ec62c01e1dc33509d4927a4',
    'miriade_0674': '824c86e8b7d9c704a726cc3e1ba1ad1cc65e6cf887887758913072260e982a59',
    'miriade_1700': '176599d0f03f56f5407ba4339b49e3e1e98254deb062fe96fe1612090e6d3f3a',
}
EPOCHS = {'0000': 1721059.5, '0674': 1967233.5, '1700': 2341972.5}
MPC = '44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1'


def finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('expected finite number')
    return value


def one_epoch(report, epoch, key):
    rows = [row for row in report['epochs'] if row[key] == epoch]
    if len(rows) != 1:
        raise ValueError('missing or duplicate epoch')
    return rows[0]


def miriade_longitude(payload, epoch):
    eph = payload['ephemeris']
    if (payload['sso']['num'] != 2060 or payload['sso']['name'] != 'VirgoStarsMpcControl'
            or payload['coosys'] != {'epoch': 'J2000', 'equinox': 'J2000', 'system': 'ec_ICRF'}
            or eph['time_scale'] != 'TT' or eph['planetary_theory'] != 'DE431'
            or eph['coordinates'] != 'rectangular' or eph['reference_frame'] != {
                'type': 'astrometric J2000', 'plane': 'ecliptic', 'center': 'heliocenter'}
            or payload['unit']['px'] != 'au' or payload['unit']['py'] != 'au'
            or len(payload['data']) != 1 or payload['data'][0]['Date'] != epoch):
        raise ValueError('unexpected Miriade metadata')
    x, y = (finite_number(payload['data'][0][key]) for key in ('px', 'py'))
    if x == 0 and y == 0:
        raise ValueError('undefined longitude')
    return math.degrees(math.atan2(y, x)) % 360


def angular_difference(left, right):
    return (finite_number(left) - finite_number(right) + 180) % 360 - 180


def audit(inputs):
    docs = {name: json.loads(raw) for name, raw in inputs.items()}
    for name, epsilon in (('modern_e9', 1e-9), ('modern_e11', 1e-11),
                          ('ancient_e9', 1e-9), ('checkpoint_e9', 1e-9)):
        report = docs[name]
        if (report['mpc_sha256'] != MPC or report['epsilon'] != epsilon
                or report['coverage_certified'] is not False or report['accuracy_verified'] is not False):
            raise ValueError('unexpected integration report metadata')
    modern = []
    for epoch in (2461200.5, 2451544.5, 2341972.5):
        left = one_epoch(docs['modern_e9'], epoch, 'jd_tdb')
        right = one_epoch(docs['modern_e11'], epoch, 'jd_tdb')
        vectors = [[finite_number(v) for v in row['position_au']] for row in (left, right)]
        if any(len(v) != 3 for v in vectors):
            raise ValueError('expected 3D state')
        modern.append({'jd_tdb': epoch, 'assist_vs_jpl_au': finite_number(left['jpl_difference_au']),
                       'epsilon_position_difference_au': math.dist(*vectors)})
    historic = []
    for label, epoch in EPOCHS.items():
        a = one_epoch(docs['ancient_e9'], epoch, 'jd_tt')
        b = one_epoch(docs['checkpoint_e9'], epoch, 'jd_tt')
        lon = finite_number(a['sun_ecliptic_j2000_longitude_deg'])
        checkpoint = finite_number(b['sun_ecliptic_j2000_longitude_deg'])
        miriade = miriade_longitude(docs['miriade_' + label], epoch)
        historic.append({'year': label, 'jd_tt': epoch, 'assist_geometric_longitude_deg': lon,
                         'miriade_astrometric_longitude_deg': miriade,
                         'assist_minus_miriade_deg': angular_difference(lon, miriade),
                         'checkpoint_minus_direct_deg': angular_difference(checkpoint, lon)})
    return {'kind': 'DIAGNOSTIC_NOT_HISTORICAL_OR_EVENT_VALIDATION', 'input_sha256': HASHES,
            'modern': modern, 'historical': historic, 'coverage_certified': False,
            'accuracy_verified': False, 'safe_to_import': False,
            'limitations': 'ASSIST geometric and Miriade astrometric differ in corrections and models; historical tighter-tolerance run incomplete'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    inputs = {}
    for name, expected in HASHES.items():
        with getattr(args, name).open('rb') as source:
            raw = source.read(2_097_153)
        if len(raw) > 2_097_152 or hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('size or SHA-256 mismatch: ' + name)
        inputs[name] = raw
    raw = (json.dumps(audit(inputs), indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as output:
        output.write(raw)
    print('report SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
