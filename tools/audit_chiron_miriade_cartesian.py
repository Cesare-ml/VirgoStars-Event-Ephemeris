#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit pinned, same-service Chiron representation comparisons offline."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_assist_chiron import angular_difference, miriade_longitude
from audit_chiron_675_mpc_models import integration
from audit_compact_overlaps import pinned, parsed
from audit_mpc_miriade_replay import HASHES as MPC_HASHES, check_input
from fetch_chiron_miriade_cartesian import EPOCHS
from integrate_chiron_675_lighttime import read_state

HASHES = {
    'mpc': MPC_HASHES['mpc_orbit'], 'target': MPC_HASHES['custom_input'],
    'car_2026': '9ef185f1226b2aec171e64b4775f681ff908643fa3040d52e10f35f422b58753',
    'control_2026': 'b21d0d2d9b77da15f046dae122f9531a0769395bcb41e6c73f12ba5840013046',
    'car_2000': 'c3e311b5ebf9d40bf259b0058b63b5a36d5303c2cf7f2812ddf2daab73c9865b',
    'car_1700': 'c02092f5127a3ce694d4f76e09a0eeb6262539343aa2fa9fbfa2cebc58b0fc7d',
    'car_0675': '595d2c6bf017b568ecda32e76dfadb49fff2d8a1d7a8f66b81df4060b937c3cc',
    'car_0000': '10e6c565bb2d29b2dc5545f8ea9792b47d608ca4437790068003bf451fbb2f2c',
    'kep_2026': '4e3116741870e9fc8aca3d97ddebbb91eb94be7e1bf018cb95524823ba1c80d3',
    'kep_2000': 'cc2bbe001cdd9670d7dd6b7e8c3d424f051824b99bb38b008df1178846b6531a',
    'kep_1700': '176599d0f03f56f5407ba4339b49e3e1e98254deb062fe96fe1612090e6d3f3a',
    'kep_0675': 'bfc103721291a7f38fee43a88fb14705d1e74ffc0ce81611d5ca7a16e9a50faf',
    'kep_0000': 'b2de7bf520f8cbfb4bc2d31ab735a082c075a1ec3ec62c01e1dc33509d4927a4',
    'assist_e25': 'e76aaa6848351e2fba12656300c2e3d2cf2a96620f68719afaadfb84d2935554',
}
FILES = {
    'car_2026': 'miriade-chiron-car-normal-2026-20261201.json',
    'control_2026': 'miriade-chiron-car-control-2026-20261201.json',
    'car_2000': 'miriade-chiron-car-2000-20261201.json',
    'car_1700': 'miriade-chiron-car-1700-20261201.json',
    'car_0675': 'miriade-chiron-car-0675-20261201.json',
    'car_0000': 'miriade-chiron-car-0000-20261201.json',
    'kep_2026': 'miriade-helio-2026.json', 'kep_2000': 'miriade-helio-2000.json',
    'kep_1700': 'miriade-helio-1700.json', 'kep_0675': 'chiron-675-mpc-custom-helio-20261201.json',
    'kep_0000': 'miriade-helio-0000.json',
    'assist_e25': 'chiron-675-mpc-light-e25-20261201.json',
}


def point(payload, epoch):
    longitude = miriade_longitude(payload, epoch)
    if payload['ephemeris']['relativistic_perturbations'] != 'yes':
        raise ValueError('relativity metadata mismatch')
    row = payload['data'][0]
    xyz = tuple(row[k] for k in ('px', 'py', 'pz'))
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in xyz):
        raise ValueError('invalid position')
    return longitude, xyz


def audit(inputs):
    check_input(inputs['mpc'], inputs['target'])
    state = read_state(inputs['mpc'])
    normal_lon, normal_pos = point(inputs['car_2026'], EPOCHS['2026'])
    control_lon, control_pos = point(inputs['control_2026'], EPOCHS['2026'])
    control_delta = control_pos[0] - normal_pos[0]
    if not (.99 < control_delta < 1.01 and math.dist(state[:3], normal_pos) < .001):
        raise ValueError('initial state or displaced control was not reflected in service output')
    local = integration(inputs['assist_e25'], '1e-25')
    rows = []
    for label in ('2026', '2000', '1700', '0675', '0000'):
        jd = EPOCHS[label]
        car, carpos = point(inputs['car_' + label], jd)
        kep, keppos = point(inputs['kep_' + label], jd)
        row = {'year': label, 'jd_tt': jd,
               'miriade_car_minus_kep_degrees': angular_difference(car, kep),
               'miriade_car_kep_position_distance_au': math.dist(carpos, keppos)}
        if jd in local:
            row['assist_car_minus_miriade_car_degrees'] = angular_difference(local[jd]['longitude_deg'], car)
        rows.append(row)
    return {'kind': 'CHIRON_MIRIADE_CARTESIAN_REPRESENTATION_DIAGNOSTIC_NOT_VALIDATION',
            'input_sha256': HASHES, 'time_scale': 'TT',
            'coordinate': 'heliocentric astrometric ecliptic J2000 longitude degrees',
            'control_displacement_equatorial_x_au': 1.0,
            'control_returned_ecliptic_x_difference_au': control_delta,
            'control_minus_normal_longitude_degrees': angular_difference(control_lon, normal_lon),
            'samples': rows, 'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'One current fit, two representations in one service; response does not echo the propagated input and force details are incomplete. ASSIST comparison retains different ephemerides, forces, time conversion and possible corrections; no event or physical uncertainty validation.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mpc', 'target', 'research-dir', 'output'): parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    paths = {k: args.research_dir / v for k, v in FILES.items()}
    paths.update(mpc=args.mpc, target=args.target)
    inputs = {k: parsed(pinned(paths[k], digest, 2*1024*1024)) for k, digest in HASHES.items()}
    raw = (json.dumps(audit(inputs), indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f: f.write(raw)
    print('audit SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__': main()
