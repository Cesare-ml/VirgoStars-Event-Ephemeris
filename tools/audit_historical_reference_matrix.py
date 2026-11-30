#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare a fixed historical sample and one outer-planet bracket, without certifying coverage."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

from audit_aspect_observation_matrix import DAY_US, SAMPLE_PARTNERS, SAMPLE_YEARS, year_bounds
from audit_compact_overlaps import KINDS, pinned

MATRIX_SHA = '91d6eb6c7fbb62241b1125482ce2b5aab4c78a612798a51b1953fc92503fc502'
SOURCES = {
    'Moon_0000': ('9e77651cb897be6afc87c59e3c868db5d943bd7e14a7dd6256ad6fcb8e6ed6ba', 'Moon (301)'),
    'Moon_0900': ('12163ed388cf4cd4825ec388e9f054469f41f4daaa04b5f52a4fbb01d9333e3a', 'Moon (301)'),
    'Moon_2000': ('c9ed9b9a30d2c411467fb849c9a4039ac9d8af6af0fe39b7d9f7034ddc60ccc8', 'Moon (301)'),
    'Sun': ('d72d0c351e5a0daed80112aa9ab4ffbbfa524eae96a566370c418b99d8c5c120', 'Sun (10)'),
    'Mars': ('f14203dfd00c8bd63ee0b509f08ef6c47baf4db930d8f24048d9e5957a5f7634', 'Mars Barycenter (4)'),
    'Jupiter': ('f9e0130ff147979f32d3c09322e73fcda8b60673b2de5d98156c12147cfde168', 'Jupiter Barycenter (5)'),
    'Saturn': ('8eb951e395c9db7b3bf13edb7f4cefc064975ad6e1020df10b10bba8ad7b371f', 'Saturn Barycenter (6)'),
    'Neptune': ('bd91fc9769aded35a5b4af2b4522083b0fee31e3861f05695d90174121886a5d', 'Neptune Barycenter (8)'),
    'Pluto': ('bb10147d4a2d9e583ceb1e87aa832441383a773db8d154bca99510e5d8e23794', 'Pluto Barycenter (9)'),
    'outer_Uranus': ('2201f8fac96fb820132428373b94559145e1f2c3899920cd4b4ddd31bee15178', 'Uranus (799)'),
    'outer_Neptune': ('50e102206ce64c03af0b6948a241fcb180d9524a1581c82e643860d0b1928263', 'Neptune (899)'),
    'outer_minute_Uranus': ('ce3db1f04ecb644b1096970bcb361f3c585ed21b500c85ebafae56f58125e8e5', 'Uranus (799)'),
    'outer_minute_Neptune': ('89cec1e57cc0565574860986e8cd0b5e63f34d61919cf73a76b60028ce5dce14', 'Neptune (899)'),
}
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
ANGLES = dict(zip(KINDS, (0, 60, 90, 120, 180)))


def label_from_time(year, time_us):
    begin, end = year_bounds(year, year)
    if type(time_us) is not int or time_us % 1_000_000 or not begin <= time_us < end:
        raise ValueError('invalid whole-second sample epoch')
    days, remainder = divmod(time_us - begin, DAY_US)
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    lengths = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    month = 0
    while days >= lengths[month]:
        days -= lengths[month]
        month += 1
    seconds = remainder // 1_000_000
    hour, seconds = divmod(seconds, 3600)
    minute, second = divmod(seconds, 60)
    prefix = 'b0001' if year == 0 else f'{year:04d}'
    return f'{prefix}-{MONTHS[month]}-{days + 1:02d} {hour:02d}:{minute:02d}:{second:02d}.000'


def rows(payload, target, include_deltat=True):
    text = payload.get('result', '')
    if (payload.get('error') or payload.get('signature', {}).get('source') != 'NASA/JPL Horizons API'
            or f'Target body name: {target}' not in text or 'Center-site name: GEOCENTRIC' not in text
            or 'Date__(UT)' not in text or 'ObsEcLon' not in text
            or text.count('$$SOE') != 1 or text.count('$$EOE') != 1
            or (include_deltat and 'TDB-UT' not in text)):
        raise ValueError('unexpected Horizons metadata')
    data = {}
    for row in csv.reader(io.StringIO(text.split('$$SOE')[1].split('$$EOE')[0])):
        if not row:
            continue
        key = row[0].strip()
        if key in data or len(row) < (5 if include_deltat else 4):
            raise ValueError('duplicate or malformed Horizons row')
        dt = float(row[3]) if include_deltat else None
        lon = float(row[4 if include_deltat else 3])
        if not math.isfinite(lon) or not 0 <= lon < 360 or (dt is not None and not math.isfinite(dt)):
            raise ValueError('invalid reference values')
        data[key] = (lon, dt)
    return data


def difference(a, b):
    return (a - b + 180) % 360 - 180


def aspect_residual(moon, other, angle):
    separation = difference(moon, other)
    return min((difference(separation, angle), difference(separation, -angle)), key=abs) * 3600


def audit(matrix, responses):
    if (matrix.get('kind') != 'OBSERVED_OCCURRENCE_MATRIX_NOT_SCIENTIFIC_COVERAGE'
            or matrix.get('coverage_certified') is not False or matrix.get('accuracy_verified') is not False
            or matrix.get('sample_plan_complete') is not True or len(matrix['sample_plan']) != 90):
        raise ValueError('unexpected sample plan')
    tables = {name: rows(responses[name], target, not name.startswith('outer_'))
              for name, (_, target) in SOURCES.items()}
    seen, comparisons = set(), []
    for item in matrix['sample_plan']:
        year, partner, aspect = item['year'], item['partner'], item['aspect']
        key = (year, partner, aspect)
        if year not in SAMPLE_YEARS or partner not in SAMPLE_PARTNERS or aspect not in KINDS or key in seen:
            raise ValueError('unexpected or duplicate sample')
        seen.add(key)
        label = label_from_time(year, item['time_us_assumed_ut'])
        moon, dt = tables[f'Moon_{year:04d}'][label]
        other, dt_other = tables[partner][label]
        if abs(dt - dt_other) > 0.00001:
            raise ValueError('inconsistent reference times')
        comparisons.append({'year': year, 'partner': partner, 'aspect': aspect, 'label_ut_assumed': label,
                            'tdb_minus_ut_seconds': dt,
                            'residual_arcsec': aspect_residual(moon, other, ANGLES[aspect])})
    if len(seen) != 90:
        raise ValueError('incomplete sample plan')
    pairs = [p for p in matrix['pairs_aspects'] if {p['body_a'], p['body_b']} == {'Uranus', 'Neptune'}
             and p['aspect'] == 'conjunction']
    if len(pairs) != 1 or pairs[0]['occurrences'] != 0:
        raise ValueError('outer-pair occurrence status changed')
    endpoints = ['1993-Feb-01 00:00:00.000', '1993-Feb-03 00:00:00.000']
    diff = [difference(tables['outer_Uranus'][t][0], tables['outer_Neptune'][t][0]) for t in endpoints]
    if not diff[0] < 0 < diff[1]:
        raise ValueError('reference does not bracket conjunction')
    minute_endpoints = ['1993-Feb-02 08:05:00.000', '1993-Feb-02 08:08:00.000']
    minute_diff = [difference(tables['outer_minute_Uranus'][t][0], tables['outer_minute_Neptune'][t][0])
                   for t in minute_endpoints]
    if not minute_diff[0] < 0 < minute_diff[1]:
        raise ValueError('fine reference does not bracket conjunction')
    groups = {}
    for year in SAMPLE_YEARS:
        part = [r for r in comparisons if r['year'] == year]
        groups[str(year)] = {'samples': len(part), 'max_abs_residual_arcsec': max(abs(r['residual_arcsec']) for r in part)}
    return {'kind': 'SELECTED_REFERENCES_AND_BRACKET_NOT_FULL_VALIDATION', 'matrix_sha256': MATRIX_SHA,
            'response_sha256': {name: item[0] for name, item in SOURCES.items()}, 'samples': comparisons,
            'by_year': groups, 'outer_bracket': {'body_pair': ['Uranus', 'Neptune'], 'aspect': 'conjunction',
              'endpoint_labels_ut': endpoints, 'uranus_minus_neptune_degrees': diff,
              'fine_endpoint_labels_ut': minute_endpoints, 'fine_uranus_minus_neptune_degrees': minute_diff,
              'recorded_occurrences_in_0000_2200': 0},
            'coverage_certified': False, 'accuracy_verified': False, 'safe_to_import': False,
            'limitations': 'Selected residuals at recorded instants; UT assumed; planets are barycenters; source settings unknown; no global tolerance or event completeness.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--matrix', type=Path, required=True)
    p.add_argument('--responses', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    matrix = json.loads(pinned(args.matrix, MATRIX_SHA, 8 * 1024 * 1024))
    responses = {}
    for name, (digest, _) in SOURCES.items():
        file = ('vseph-horizons-' + ('outer-' + name[6:].replace('_', '-') if name.startswith('outer_') else 'matrix-' + name) + '.json')
        responses[name] = json.loads(pinned(args.responses / file, digest, 2 * 1024 * 1024))
    raw = (json.dumps(audit(matrix, responses), sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('report SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
