#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline diagnosis of one TT candidate near the apparent solar disk."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json

HASHES = {
    'full_audit': 'b93a9449ba884785fb369e188415599313dca280bf091c1b700dc10c18689404',
    'swiss': '19d96d10b58acdd6ea97a775cf136d190d8223ea9414b1a3f1d76f87992fa83d',
    'sun': '3e44b5eca40c80adc42fb6da6b6b0870aa422d25ccbe65d81f375f788d5ce86e',
    'uranus': 'dee3522a086b144db9d6527db2aeebebc902390a8b4312549c6a40065e3fd018',
    'neptune': 'd99a03bde43da8b7b28691049d5a5cb6cb90b0aba83f8ae5a7c5845004c86dd4',
    'diameter': '16c001bacf32f5f21f3153b571edd5a1560b7708b966a602a7dbed8b654227d9',
}
EPOCHS = (2033491.45911026, 2033492.41744359, 2033492.45911026,
          2033492.50077693, 2033493.45911026)
MIDPOINT = EPOCHS[2]


def reference(payload, name, diameter=False):
    text = payload.get('result', '')
    expected_body = {'sun': 'Sun (10)', 'uranus': 'Uranus Barycenter (7)',
                     'neptune': 'Neptune Barycenter (8)'}[name]
    if (payload.get('error') or payload.get('signature', {}).get('source') != 'NASA/JPL Horizons API'
            or f'Target body name: {expected_body}' not in text or '{source: DE441}' not in text
            or 'Center body name: Earth (399)' not in text or 'Center-site name: GEOCENTRIC' not in text
            or 'Atmos refraction: NO (AIRLESS)' not in text or 'JDTT' not in text
            or 'Observer-centered IAU76/80 ecliptic-of-date' not in text
            or text.count('$$SOE') != 1 or text.count('$$EOE') != 1
            or ('Ang-diam' not in text if diameter else 'S-O-T' not in text)):
        raise ValueError('unexpected Horizons geometry metadata')
    rows = {}
    for row in csv.reader(io.StringIO(text.split('$$SOE')[1].split('$$EOE')[0])):
        if not row:
            continue
        if len(row) < (5 if diameter else 7):
            raise ValueError('short geometry row')
        jd, angle = float(row[0]), float(row[3])
        lon = float(row[4] if diameter else row[5])
        if not all(math.isfinite(x) for x in (jd, angle, lon)) or not 0 <= lon < 360 or angle < 0 or jd in rows:
            raise ValueError('invalid geometry row')
        rows[jd] = (angle, lon)
    if set(rows) != ({MIDPOINT} if diameter else set(EPOCHS)):
        raise ValueError('unplanned geometry epoch')
    return rows


def signed_residual(u, n):
    return ((u - n - 120 + 540) % 360 - 180) * 3600


def audit(data):
    full, swiss = data['full_audit'], data['swiss']
    if (full.get('sample_count') != 660 or full.get('above_triage') != 1
            or full.get('samples', [])[261].get('jd_tt') != MIDPOINT
            or full['samples'][261].get('target_degrees') != 120
            or swiss.get('kind') != 'UNREVIEWED_SWISS_SOLAR_CASE_DIAGNOSTIC'
            or swiss.get('time_scale') != 'TT' or swiss.get('swiss_version') != '2.09.03'
            or swiss.get('file_use_not_independently_verified') is not True
            or any(swiss.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))):
        raise ValueError('unexpected full audit or probe metadata')
    ref = {name: reference(data[name], name) for name in ('sun', 'uranus', 'neptune')}
    solar_diameter = reference(data['diameter'], 'sun', diameter=True)[MIDPOINT][0]
    if not 1800 < solar_diameter < 2000:
        raise ValueError('unexpected solar angular diameter')
    local = {}
    for record in swiss['records']:
        key = (record['jd_tt'], record['mode'])
        if key in local or key[0] not in EPOCHS or key[1] not in ('apparent', 'no_gravitational_deflection'):
            raise ValueError('unexpected local geometry sample')
        for body in ('sun', 'uranus', 'neptune'):
            position = record[body]
            if (not all(isinstance(position[k], (int, float)) and math.isfinite(position[k])
                        for k in ('longitude', 'latitude', 'longitude_speed'))
                    or not 0 <= position['longitude'] < 360
                    or position['rflag'] != (257 if key[1] == 'apparent' else 769)):
                raise ValueError('invalid local position or provider flags')
        local[key] = record
    if len(local) != 10:
        raise ValueError('missing local geometry samples')
    rows = []
    for jd in EPOCHS:
        horizon = signed_residual(ref['uranus'][jd][1], ref['neptune'][jd][1])
        apparent = local[(jd, 'apparent')]
        no_deflection = local[(jd, 'no_gravitational_deflection')]
        local_apparent = signed_residual(apparent['uranus']['longitude'], apparent['neptune']['longitude'])
        local_no_deflection = signed_residual(no_deflection['uranus']['longitude'], no_deflection['neptune']['longitude'])
        rows.append({'jd_tt': jd, 'horizons_uranus_solar_elongation_deg': ref['uranus'][jd][0],
                     'horizons_residual_arcsec': horizon, 'swiss_apparent_residual_arcsec': local_apparent,
                     'swiss_no_deflection_residual_arcsec': local_no_deflection,
                     'horizons_minus_no_deflection_arcsec': horizon - local_no_deflection})
    return {'kind': 'UNREVIEWED_SOLAR_OCCULTATION_DIAGNOSTIC', 'input_sha256': HASHES,
            'time_scale': 'TT', 'solar_diameter_arcsec_at_midpoint': solar_diameter,
            'samples': rows, 'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'Conditional comparison, shared DE441 and stated but not independently traced kernel; deflection behavior is inferred, not a physical uncertainty bound.'}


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
