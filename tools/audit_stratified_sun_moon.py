#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Replay 23 pinned exploratory Sun/Moon reference comparisons offline."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec

PLAN_SHA = '69ce739c136aa5f5f4f1453d37924ac101b0f3abd67c38c66a51d4690bd918d4'
SUN_SHA = 'ceaa8ec1a21d317bd5bc3c32bb21e43fc9635c004d31860d86d4051136d07ec2'
MOON_SHA = '1aeb395f4bcabd78ca391f3d940025d3d413cf9d7f99ae368d0c4695604d39e1'
MONTHS = ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')


def label(time):
    year = 'b0001' if time[:4] == '0000' else time[:4]
    return year + '-' + MONTHS[int(time[5:7]) - 1] + '-' + time[8:10] + ' ' + time[11:] + '.000'


def audit(plan, sun, moon):
    if (plan.get('kind') != 'STRATIFIED_SUN_MOON_CONJUNCTION_SAMPLES_NOT_COVERAGE'
            or plan.get('accuracy_verified') is not False or plan.get('coverage_certified') is not False
            or len(plan.get('samples', [])) != 23 or [s.get('year') for s in plan['samples']] != list(range(0, 2201, 100))):
        raise ValueError('invalid sample plan')
    tables = []
    for raw, target in ((sun, 'Sun (10)'), (moon, 'Moon (301)')):
        data = json.loads(raw)
        text = data.get('result', '')
        if f'Target body name: {target}' not in text or 'ObsEcLon' not in text or 'Date__(UT)' not in text:
            raise ValueError('unexpected Horizons target or coordinate frame')
        tables.append(horizons_rows(raw))
    sun_rows, moon_rows = tables
    labels = [label(s['numeric_time']) for s in plan['samples']]
    if len(set(labels)) != 23 or set(labels) != set(sun_rows) or set(labels) != set(moon_rows):
        raise ValueError('incomplete or duplicate reference epochs')
    results = []
    for sample, key in zip(plan['samples'], labels):
        source = json.loads(pinned(Path(sample['source_path']), sample['source_sha256']))
        row = source[sample['source_row']]
        if (row.get('aspetto') != 'congiunzione' or {row.get('elA'),row.get('elB')} != {'Sun','Moon'}
                or row.get('dateEffettive', [])[sample['source_occurrence']] != sample['numeric_time']):
            raise ValueError('selected occurrence differs from source')
        lon_a, lon_b = moon_rows[key], sun_rows[key]
        if not (math.isfinite(lon_a) and math.isfinite(lon_b) and 0 <= lon_a < 360 and 0 <= lon_b < 360):
            raise ValueError('invalid longitude')
        results.append({'year':sample['year'], 'numeric_time':sample['numeric_time'],
                        'moon_minus_sun_arcsec':signed_residual_arcsec(lon_a,lon_b),
                        'source_sha256':sample['source_sha256']})
    return {'kind':'STRATIFIED_SUN_MOON_COMPARISONS_NOT_COVERAGE',
            'plan_sha256':PLAN_SHA, 'sun_sha256':SUN_SHA, 'moon_sha256':MOON_SHA,
            'sample_count':len(results), 'max_abs_arcsec':max(abs(x['moon_minus_sun_arcsec']) for x in results),
            'samples':results, 'accuracy_verified':False, 'coverage_certified':False, 'safe_to_import':False,
            'limitations':'One selected event per century; original time scale, frame and corrections are unverified; UT and shared ephemeris assumptions affect residuals; not event-time uncertainty.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('plan','sun','moon','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args=parser.parse_args()
    report=audit(json.loads(pinned(args.plan,PLAN_SHA)),pinned(args.sun,SUN_SHA),pinned(args.moon,MOON_SHA))
    raw=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:f.write(raw)
    print(f"{report['sample_count']} residuals; maximum absolute {report['max_abs_arcsec']:.6f} arcsec; SHA-256 {hashlib.sha256(raw).hexdigest()}")


if __name__=='__main__': main()
