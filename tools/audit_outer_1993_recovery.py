#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Recover traceable 1993 conjunction brackets, not release-ready exact events."""
import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_historical_reference_matrix import difference, rows

INPUTS = {
    'uranus_daily': ('d4d15ed38c1f0b713ffea59faf258cfaeb69ea3e47ae4715abbaeae580068b65', 'Uranus (799)'),
    'neptune_daily': ('93038bf8bc35fdcf62df22e0abbcb132ec128306946d2beed4c2f5ca39cf002b', 'Neptune (899)'),
    'uranus_center': ('9e5518e1630f4e20a4d93569ef34f81254a84f37fdf2b62ad745abdc2cdff7f5', 'Uranus (799)'),
    'neptune_center': ('0b81251f7a60bd3acf122d2d307106ebd1edf079af4cf87836411d81167ffc82', 'Neptune (899)'),
    'uranus_bary': ('fc1299379eb9b86a1dad3a20268c19c3eca4a3270948fe0528ad0517222a92a7', 'Uranus Barycenter (7)'),
    'neptune_bary': ('d48d36b1022ecb88a92398725bd140aff067cc95e0e6cda229bad2487a9962c7', 'Neptune Barycenter (8)'),
    'uranus_compare': ('80e8a8129f951924045191a79cb993a9fb0261a4ff54867368e4215baac2dcdd', 'Uranus Barycenter (7)'),
    'neptune_compare': ('a7be20b0ab80bdedaa15b05894580f6d9e7d2836c66b1105a4deb1264454e326', 'Neptune Barycenter (8)'),
    'swiss': ('0fd952ce3d8dde415ca1b495e4effb800b23ae6646615ee9898444dd75bf1a1f', None),
    'de441': ('3daba424220a580edfd011515c31b5bee076c66c8d664d92971cb20fb1e74dd8', None),
}
DATES = ('1993-02-02', '1993-08-20', '1993-10-24')


def instant(label):
    for form in ('%Y-%b-%d %H:%M:%S.%f', '%Y-%b-%d %H:%M:%S'):
        try:
            return dt.datetime.strptime(label, form).replace(tzinfo=dt.timezone.utc)
        except ValueError:
            pass
    raise ValueError('invalid Horizons date')


def iso(value):
    return value.isoformat(timespec='seconds').replace('+00:00', 'Z')


def differences(left, right):
    if set(left) != set(right):
        raise ValueError('unmatched response epochs')
    result = []
    for key in left:
        lon_a, time_a = left[key]
        lon_b, time_b = right[key]
        if abs(time_a - time_b) > 0.00001:
            raise ValueError('inconsistent reference time scales')
        result.append((instant(key), difference(lon_a, lon_b)))
    result.sort()
    if len({x[0] for x in result}) != len(result):
        raise ValueError('duplicate reference instant')
    return result


def crossings(series):
    found, previous = [], None
    for time, residual in series:
        if not math.isfinite(residual):
            raise ValueError('nonfinite residual')
        if residual == 0:
            continue  # printed zero may hide either sign
        if previous is not None and previous[1] * residual < 0 and abs(previous[1] - residual) < 180:
            found.append((previous, (time, residual)))
        previous = (time, residual)
    return found


def detailed_brackets(series, expected_counts):
    result = []
    for date, expected in zip(DATES, expected_counts):
        subset = [(time, value) for time, value in series if time.date().isoformat() == date]
        if len(subset) != expected or any((b[0] - a[0]).total_seconds() != 1 for a, b in zip(subset, subset[1:])):
            raise ValueError('missing or irregular fine grid')
        crossing = crossings(subset)
        if len(crossing) != 1 or (crossing[0][1][0] - crossing[0][0][0]).total_seconds() > 5:
            raise ValueError('ambiguous fine crossing')
        (a, va), (b, vb) = crossing[0]
        result.append({'lower_utc': iso(a), 'upper_utc': iso(b),
                       'lower_residual_deg': va, 'upper_residual_deg': vb})
    if len(series) != sum(expected_counts):
        raise ValueError('unexpected fine-grid data')
    return result


def checked_local(data, mode):
    flags = 'SEFLG_SWIEPH | SEFLG_SPEED' if mode == 'swiss' else 'SEFLG_JPLEPH | SEFLG_SPEED'
    digest = ('0b7e416e3c1be9e6a0dd1d711dae7f7685793a0e7df13f76363a493dc27b6ea1' if mode == 'swiss'
              else '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da')
    if (data.get('kind') != 'UNREVIEWED_SWISS_1993_OUTER_CONJUNCTION_BRACKETS'
            or data.get('mode') != mode or data.get('data_file_sha256_observed') != digest
            or data.get('source_flags') != flags or data.get('swiss_version') != '2.09.03'
            or data.get('file_use_not_independently_verified') is not True
            or data.get('accuracy_verified') is not False or data.get('coverage_certified') is not False
            or data.get('safe_to_import') is not False or len(data.get('candidates', [])) != 3):
        raise ValueError('unexpected local report metadata')
    result = []
    for date, item in zip(DATES, data['candidates']):
        a = dt.datetime.fromisoformat(item['lower_utc'].replace('Z', '+00:00'))
        b = dt.datetime.fromisoformat(item['upper_utc'].replace('Z', '+00:00'))
        lo, hi = item['lower_residual_degrees'], item['upper_residual_degrees']
        if (a.date().isoformat() != date or b.date().isoformat() != date or not 0 < (b-a).total_seconds() <= 2
                or not math.isfinite(lo) or not math.isfinite(hi) or lo * hi >= 0 or abs(lo-hi) >= 180):
            raise ValueError('invalid local bracket')
        result.append({'lower_utc': iso(a), 'upper_utc': iso(b), 'lower_residual_deg': lo, 'upper_residual_deg': hi})
    return result


def audit(payload):
    tables = {name: rows(payload[name], target) for name, (_, target) in INPUTS.items() if target}
    daily = differences(tables['uranus_daily'], tables['neptune_daily'])
    if (len(daily) != 366 or iso(daily[0][0]) != '1993-01-01T00:00:00Z'
            or iso(daily[-1][0]) != '1994-01-01T00:00:00Z'
            or any((b[0]-a[0]).total_seconds() != 86400 for a, b in zip(daily, daily[1:]))):
        raise ValueError('invalid daily grid')
    coarse = crossings(daily)
    if len(coarse) != 3 or tuple(a[0].date().isoformat() for a, _ in coarse) != DATES:
        raise ValueError('unexpected daily crossings')
    center = detailed_brackets(differences(tables['uranus_center'], tables['neptune_center']), (11, 21, 11))
    bary = detailed_brackets(differences(tables['uranus_bary'], tables['neptune_bary']), (16, 16, 16))
    swiss, de441 = checked_local(payload['swiss'], 'swiss'), checked_local(payload['de441'], 'de441')
    center_rows = differences(tables['uranus_center'], tables['neptune_center'])
    center_by_time = dict(center_rows)
    bary_compare = differences(tables['uranus_compare'], tables['neptune_compare'])
    if len(bary_compare) != 6 or any(time not in center_by_time for time, _ in bary_compare):
        raise ValueError('invalid center/barycenter comparison')
    center_offsets = [{'utc': iso(time), 'bary_minus_center_arcsec': difference(value, center_by_time[time]) * 3600}
                      for time, value in bary_compare]
    return {'kind': 'UNREVIEWED_1993_OUTER_CONJUNCTION_CANDIDATES',
            'response_sha256': {name: value[0] for name, value in INPUTS.items()},
            'time_scale': 'JPL UTC in 1993; local Swiss UT numerically supplied from UTC',
            'geometry': 'Earth geocenter; apparent ecliptic longitude of date',
            'candidates': [{'date': date, 'jpl_planet_centers': c, 'jpl_system_barycenters': b,
                            'local_swiss_ephemeris': s, 'local_swiss_de441': d}
                           for date, c, b, s, d in zip(DATES, center, bary, swiss, de441)],
            'center_barycenter_differences': center_offsets,
            'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'One-day survey can miss crossings; only brackets, not exact event times; UT1/UTC and model differences; no approved release dataset.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in INPUTS:
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    payload = {name: json.loads(pinned(getattr(args, name), digest, 8*1024*1024))
               for name, (digest, _) in INPUTS.items()}
    raw = (json.dumps(audit(payload), indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('candidate report SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
