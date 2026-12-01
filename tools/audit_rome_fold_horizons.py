#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit a post-hoc 1992 Moon–Mercury fold check against Horizons."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from audit_compact_overlaps import pinned, parsed

MODEL = '585c62198b6b8a5d1e522cc2b1f8b23466d4db4358a07aa918a33ee8cbbad3a8'
MOON = '19f356d4d46831aae8fad8dde0283787f0dfa9001b283c9ec49b1805baa0f2cc'
MERCURY = '690dc43773aed96d8f306c23fa95431354543f7b9afa0429b66b564a067838e3'
EPOCHS = ('2448892.53362269','2448892.57528935','2448892.61695602')


def reference(payload, target):
    text = payload.get('result', '')
    if (payload.get('error') or payload.get('signature', {}).get('source') != 'NASA/JPL Horizons API'
            or f'Target body name: {target}' not in text or '{source: DE441}' not in text
            or 'Center-site name: GEOCENTRIC' not in text or 'Atmos refraction: NO (AIRLESS)' not in text
            or 'Observer-centered IAU76/80 ecliptic-of-date' not in text or 'Date_________JDUT' not in text
            or 'ObsEcLon' not in text or text.count('$$SOE') != 1 or text.count('$$EOE') != 1):
        raise ValueError('unexpected Horizons metadata')
    values = {}
    for line in text.split('$$SOE')[1].split('$$EOE')[0].splitlines():
        if not line.strip(): continue
        fields = [x.strip() for x in line.split(',')]
        if len(fields) < 4: raise ValueError('short reference row')
        jd, lon = float(fields[0]), float(fields[3])
        key = f'{jd:.8f}'
        if not math.isfinite(jd) or not math.isfinite(lon) or not 0 <= lon < 360 or key in values:
            raise ValueError('invalid reference row')
        values[key] = lon
    if set(values) != set(EPOCHS): raise ValueError('wrong reference epochs')
    return values


def audit(model, moon, mercury):
    if (model.get('kind') != 'LOCAL_ROME_FOLD_ALTERNATIVES_NOT_TIME_PROVENANCE'
            or any(model.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))):
        raise ValueError('invalid local comparison')
    selected = [x for x in model['samples'] if x.get('label') == '1992-09-27 02:48:25'
                and x.get('body_a') == 'Moon' and x.get('body_b') == 'Mercury'
                and x.get('aspect') == 'congiunzione' and x.get('origin') == 'historical']
    if len(selected) != 1: raise ValueError('missing selected sample')
    hypotheses = selected[0]['hypotheses']
    if [x.get('subtract_seconds_from_numeric_label') for x in hypotheses] != [0,7200,3600]:
        raise ValueError('unexpected alternative offsets')
    moon_rows, mercury_rows = reference(moon,'Moon (301)'), reference(mercury,'Mercury (199)')
    samples=[]
    for offset, epoch in ((7200,EPOCHS[0]),(3600,EPOCHS[1]),(0,EPOCHS[2])):
        signed = ((moon_rows[epoch] - mercury_rows[epoch] + 180) % 360 - 180) * 3600
        local = next(x['swiss_jpl_angular_residual_arcsec'] for x in hypotheses if x['subtract_seconds_from_numeric_label'] == offset)
        if not math.isfinite(local) or local < 0: raise ValueError('invalid local residual')
        samples.append({'subtract_seconds_from_numeric_label':offset,'jd_ut':epoch,
                        'horizons_signed_moon_minus_mercury_arcsec':signed,
                        'swiss_absolute_residual_arcsec':local})
    return {'kind':'POST_HOC_1992_FOLD_HORIZONS_COMPARISON_NOT_TIME_PROVENANCE',
            'model_sha256':MODEL,'moon_sha256':MOON,'mercury_sha256':MERCURY,
            'label':'1992-09-27 02:48:25','time_scale':'UT (Horizons modern UTC convention)',
            'target':'Moon and Mercury centers; Earth geocenter','samples':samples,
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Post-hoc one-event comparison; shared DE441 and different frame/time conventions; angular residuals are not event-time errors or source provenance.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('model','moon','mercury','output'): p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args()
    result=audit(parsed(pinned(a.model,MODEL,1024*1024)),parsed(pinned(a.moon,MOON,1024*1024)),
                 parsed(pinned(a.mercury,MERCURY,1024*1024)))
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with a.output.open('xb') as f:f.write(raw)
    print('audit SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
