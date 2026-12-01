#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Explicit Miriade Cartesian-state probe; not historical orbit validation."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from audit_assist_chiron import miriade_longitude
from audit_compact_overlaps import pinned, parsed
from audit_mpc_miriade_replay import HASHES, check_input
from integrate_chiron_675_lighttime import read_state
from integrate_chiron_isolated import rotate_ecliptic_to_equatorial

EPOCHS = {'0000': 1721059.5, '0675': 1967601.5, '1700': 2341972.5,
          '2000': 2451544.5, '2026': 2461200.5}
ENDPOINT = 'https://ssp.imcce.fr/webservices/miriade/api/ephemcc.php'


def cartesian_target(mpc, custom, control=False):
    check_input(mpc, custom)
    state = read_state(mpc)
    position = rotate_ecliptic_to_equatorial(state[:3])
    velocity = rotate_ecliptic_to_equatorial(state[3:])
    vector = dict(zip(('x', 'y', 'z', 'xdot', 'ydot', 'zdot'), (*position, *velocity)))
    vector['ref_epoch'] = 2461200.5
    # A deliberately displaced control must produce a distinct epoch position;
    # it is not an orbit estimate and is never used for historical queries.
    if control: vector['x'] += 1.0
    return {'type': custom['type'], 'name': custom['name'], 'num': custom['num'],
            'physical_parameters': dict(custom['physical_parameters']),
            'dynamical_parameters': dict(custom['dynamical_parameters']), 'eq_state_vector': vector}


def request_url(target, epoch):
    if epoch not in EPOCHS.values(): raise ValueError('unsupported epoch')
    params = {'-target': json.dumps(target, separators=(',', ':'), allow_nan=False),
              '-ep': str(epoch), '-nbd': '1', '-step': '1d', '-tscale': 'TT',
              '-observer': '@sun', '-theory': 'DE431', '-teph': '1', '-tcoor': '2',
              '-rplane': '2', '-mime': 'json', '-output': '--jd', '-from': 'VirgoStars'}
    return ENDPOINT + '?' + urlencode(params)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mpc', 'target', 'output'): parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--epoch', choices=EPOCHS, required=True)
    parser.add_argument('--displaced-control', action='store_true')
    args = parser.parse_args()
    if args.output.exists(): raise ValueError('output already exists')
    if args.displaced_control and args.epoch != '2026': raise ValueError('control is limited to the fit epoch')
    mpc = parsed(pinned(args.mpc, HASHES['mpc_orbit'], 2*1024*1024))
    target = parsed(pinned(args.target, HASHES['custom_input'], 2*1024*1024))
    target = cartesian_target(mpc, target, args.displaced_control)
    with urlopen(request_url(target, EPOCHS[args.epoch]), timeout=180) as response:
        raw = response.read(2*1024*1024+1)
    if len(raw) > 2*1024*1024: raise ValueError('response exceeds size limit')
    payload = parsed(raw)
    miriade_longitude(payload, EPOCHS[args.epoch])
    if payload['ephemeris']['relativistic_perturbations'] != 'yes':
        raise ValueError('relativistic metadata mismatch')
    with args.output.open('xb') as f: f.write(raw)
    print('response SHA-256', hashlib.sha256(raw).hexdigest(), flush=True)


if __name__ == '__main__': main()
