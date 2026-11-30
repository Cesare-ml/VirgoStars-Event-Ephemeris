#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit pinned IAS15 diagnostics, not astronomical data or coverage."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_assist_chiron import angular_difference, finite_number, miriade_longitude, one_epoch

HASHES = {
    'plan': 'a1cd0f0ffc45e0dc13ef5701be3b56ab91c25eb2434cf975296c5633c0c71dba',
    'nominal_19': '7ba500e5b2bd989325864ffb10e164684aba71c1bf3609d63dd150a8494c92b2',
    'nominal_21': '1a262f55249b58b2bdbfbcc5346f913c316342d43821d72879ce9bddfd96f9c2',
    'covariance_19': 'dda5de6652e64d44c85e5173d5476a07f347e39a9185b68b26bc66b355db27bb',
    'covariance_21': '58e91b093bff0cfdf23035c2029eb964a9fcf100e738b934283753cf0e485356',
    'light_19': 'a819ece3b94e58e57d8d3951f791b3751a32cf02f82bae939d90d56dfe4b01bb',
    'light_21': 'e0a61dc87950fd299783c83cc7288de68a967bff93793db7477d95cb798de35d',
    'modern_19': '586c0bbcfc97184506ffc90a8f56c8b14993e019b4e70992504ee2ea04dec19a',
    'modern_21': '3c3ee0e0905b9eda88ede760a7540c0c3c252daf668672fc09401145a5b9a597',
    'miriade_2026': '4e3116741870e9fc8aca3d97ddebbb91eb94be7e1bf018cb95524823ba1c80d3',
    'miriade_2000': 'cc2bbe001cdd9670d7dd6b7e8c3d424f051824b99bb38b008df1178846b6531a',
    'miriade_1700': '176599d0f03f56f5407ba4339b49e3e1e98254deb062fe96fe1612090e6d3f3a',
    'miriade_0674': '824c86e8b7d9c704a726cc3e1ba1ad1cc65e6cf887887758913072260e982a59',
    'miriade_0000': 'b2de7bf520f8cbfb4bc2d31ab735a082c075a1ec3ec62c01e1dc33509d4927a4',
}
EPOCHS = {'2026': 2461200.5, '2000': 2451544.5, '1700': 2341972.5,
          '0674': 1967233.5, '0000': 1721059.5}
LABELS = {'nominal'} | {f'axis{axis}_{sign}' for axis in range(6) for sign in ('plus', 'minus')}


def samples(row):
    entries = row['samples']
    result = {entry['label']: entry for entry in entries}
    if len(entries) != 13 or set(result) != LABELS:
        raise ValueError('missing or duplicate covariance samples')
    return result


def audit(inputs):
    docs = {name: json.loads(raw) for name, raw in inputs.items()}
    plan = docs['plan']
    if (len(plan['samples']) != 13 or {row['label'] for row in plan['samples']} != LABELS
            or plan['accuracy_verified'] is not False or plan['coverage_certified'] is not False):
        raise ValueError('unexpected covariance plan')
    for kind in ('nominal', 'covariance', 'light', 'modern'):
        for suffix, epsilon in (('19', 1e-19), ('21', 1e-21)):
            item = docs[kind + '_' + suffix]
            if (item['epsilon'] != epsilon or item['adaptive_mode'] != 2
                    or item['accuracy_verified'] is not False or item['coverage_certified'] is not False):
                raise ValueError('unexpected integrator metadata')
    for key in ('covariance_19', 'covariance_21'):
        if (docs[key]['plan_sha256'] != HASHES['plan']
                or docs[key]['simultaneous_massless_particles'] != 13
                or docs[key]['safe_to_import'] is not False):
            raise ValueError('unexpected covariance report')

    covariance = []
    for label in ('2000', '1700', '0674', '0000'):
        epoch = EPOCHS[label]
        left, right = (samples(one_epoch(docs['covariance_' + suffix], epoch, 'jd_tt'))
                       for suffix in ('19', '21'))
        nominal = finite_number(right['nominal']['longitude_deg'])
        spread = max(abs(angular_difference(entry['longitude_deg'], nominal)) for entry in right.values())
        differences = {name: abs(angular_difference(left[name]['longitude_deg'], right[name]['longitude_deg']))
                       for name in sorted(LABELS)}
        worst = max(differences, key=differences.get)
        covariance.append({'year': label, 'jd_tt': epoch, 'samples': 13,
                           'max_nominal_spread_deg': spread,
                           'worst_tolerance_difference_deg': differences[worst], 'worst_sample': worst})

    nominal = []
    for label in ('1700', '0674', '0000'):
        epoch = EPOCHS[label]
        rows = [one_epoch(docs['nominal_' + suffix], epoch, 'jd_tt') for suffix in ('19', '21')]
        values = [finite_number(row['sun_ecliptic_j2000_longitude_deg']) for row in rows]
        nominal.append({'year': label, 'jd_tt': epoch,
                        'tolerance_difference_deg': angular_difference(values[0], values[1])})

    light = []
    for label, epoch in EPOCHS.items():
        ref = miriade_longitude(docs['miriade_' + label], epoch)
        rows = []
        for suffix in ('19', '21'):
            matches = [row for row in docs['light_' + suffix]['rows'] if row['year'] == label]
            if len(matches) != 1 or matches[0]['jd_tt'] != epoch:
                raise ValueError('unexpected light-time epoch')
            row = matches[0]
            if abs(angular_difference(row['miriade_astrometric_lon_deg'], ref)) > 1e-10:
                raise ValueError('Miriade longitude mismatch')
            if finite_number(row['delay_days']) <= 0:
                raise ValueError('invalid light time')
            rows.append(row)
        light.append({'year': label, 'jd_tt': epoch,
                      'assist_minus_miriade_deg': angular_difference(rows[1]['assist_astrometric_lon_deg'], ref),
                      'tolerance_difference_deg': angular_difference(rows[0]['assist_astrometric_lon_deg'],
                                                                     rows[1]['assist_astrometric_lon_deg'])})

    modern = []
    for epoch in (2461200.5, 2451544.5, 2341972.5):
        rows = [one_epoch(docs['modern_' + suffix], epoch, 'jd_tdb') for suffix in ('19', '21')]
        vectors = [[finite_number(value) for value in row['position_au']] for row in rows]
        if any(len(v) != 3 for v in vectors):
            raise ValueError('unexpected Cartesian position')
        if epoch in (2461200.5, 2451544.5) and any(row['sanity_pass'] is not True for row in rows):
            raise ValueError('modern frame sanity check failed')
        modern.append({'jd_tdb': epoch, 'tolerance_position_difference_au': math.dist(*vectors),
                       'horizons_difference_au': finite_number(rows[1]['jpl_difference_au'])})
    return {'kind': 'ADAPTIVE_DIAGNOSTIC_NOT_HISTORICAL_VALIDATION', 'input_sha256': HASHES,
            'nominal': nominal, 'covariance': covariance, 'light_time': light, 'modern': modern,
            'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'directed samples do not establish uncertainty; dynamics and observations differ'}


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
