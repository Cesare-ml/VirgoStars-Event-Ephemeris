#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline audit of a preselected Pluto-pair TT plan against JPL Horizons."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json
from audit_outer_tt_horizons import reference
from audit_outer_pluto_tt import PAIRS, audit as audit_scans


def reference_values(payload,body):
    text=payload.get('result','')
    if ('Atmos refraction: NO (AIRLESS)' not in text
            or 'Observer-centered IAU76/80 ecliptic-of-date' not in text
            or 'stellar aberrations' not in text
            or 'Terrestrial Time ("TT") output was requested' not in text):
        raise ValueError('unexpected Horizons correction, frame or time metadata')
    target_id={'Uranus':7,'Neptune':8,'Pluto':9}[body]
    return reference(payload,f'{body} Barycenter ({target_id})')


def audit(plan,daily,halfday,pair,input_hashes,first,pluto,ref_hashes):
    expected=audit_scans(daily,halfday,pair,input_hashes)
    if plan!=expected:
        raise ValueError('reference plan does not match scans and fixed selection rule')
    body=PAIRS[pair][0]
    u=reference_values(first,body);p=reference_values(pluto,'Pluto')
    expected_epochs={f"{r['jd_tt']:.8f}" for r in plan['reference_sample']}
    if set(u)!=expected_epochs or set(p)!=expected_epochs:
        raise ValueError('missing or unplanned Horizons epochs')
    samples=[]
    for row in plan['reference_sample']:
        jd,target=row['jd_tt'],row['target_degrees'];key=f'{jd:.8f}'
        residual=((u[key]-p[key]-target+540)%360-180)*3600
        if not math.isfinite(residual):raise ValueError('nonfinite residual')
        samples.append({**row,'horizons_residual_arcsec':residual})
    return {'kind':'UNREVIEWED_OUTER_PLUTO_HORIZONS_MIDPOINT_TRIAGE','pair':pair,'time_scale':'TT',
            'scan_sha256':input_hashes,'reference_sha256':ref_hashes,'sample_count':len(samples),
            'triage_arcsec':1.0,'max_absolute_residual_arcsec':max(abs(r['horizons_residual_arcsec']) for r in samples),
            'above_triage':sum(abs(r['horizons_residual_arcsec'])>1 for r in samples),'samples':samples,
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Preselected midpoints only; shared DE441 and different of-date conventions; no time uncertainty or missing-root coverage.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pair',choices=PAIRS,required=True)
    for name in ('plan','daily','halfday','first','pluto'):
        p.add_argument('--'+name,type=Path,required=True)
        p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    hashes={name:getattr(args,name+'_sha256') for name in ('plan','daily','halfday','first','pluto')}
    payload={name:strict_json(pinned(getattr(args,name),digest,2*1024*1024)) for name,digest in hashes.items()}
    result=audit(payload['plan'],payload['daily'],payload['halfday'],args.pair,
                 {k:hashes[k] for k in ('daily','halfday')},payload['first'],payload['pluto'],
                 {k:hashes[k] for k in ('first','pluto')})
    result['plan_sha256']=hashes['plan']
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:f.write(raw)
    print('reference audit SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    main()
