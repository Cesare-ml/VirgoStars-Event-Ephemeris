#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline audit of JPL TT sign brackets near modern Pluto conjunctions."""
import argparse
import hashlib
import json
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json
from audit_outer_pluto_tt import PAIRS,audit as audit_scans
from audit_outer_pluto_horizons import reference_values
from fetch_outer_pluto_horizons import control_samples


def audit(plan,daily,halfday,pair,input_hashes,first,pluto,ref_hashes):
    if plan!=audit_scans(daily,halfday,pair,input_hashes):raise ValueError('control plan does not match scans')
    epochs=control_samples(plan);u=reference_values(first,PAIRS[pair][0]);p=reference_values(pluto,'Pluto')
    expected={f"{r['jd_tt']:.8f}" for r in epochs}
    if set(u)!=expected or set(p)!=expected:raise ValueError('missing or unexpected reference epochs')
    brackets=[]
    for i,candidate in enumerate(plan['modern_conjunction_control_indices']):
        endpoints=[]
        for sample in epochs[2*i:2*i+2]:
            jd=sample['jd_tt'];key=f'{jd:.8f}';residual=((u[key]-p[key]+540)%360-180)*3600
            endpoints.append({'jd_tt':jd,'residual_arcsec':residual})
        a,b=endpoints
        if not ((a['residual_arcsec']<0<b['residual_arcsec']) or (b['residual_arcsec']<0<a['residual_arcsec'])):
            raise ValueError('control does not bracket a strict sign change')
        if abs(a['residual_arcsec']-b['residual_arcsec'])>=180*3600:raise ValueError('angular branch-cut crossing')
        brackets.append({'candidate_index':candidate,'horizons_bracket':endpoints})
    return {'kind':'UNREVIEWED_MODERN_OUTER_PLUTO_HORIZONS_SIGN_BRACKETS','pair':pair,'time_scale':'TT',
            'scan_sha256':input_hashes,'reference_sha256':ref_hashes,'brackets':brackets,
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Half-day sign-change intervals, same DE441 and different of-date conventions; not exact event times, uncertainties or completeness.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pair',choices=PAIRS,required=True)
    for name in ('plan','daily','halfday','first','pluto'):
        p.add_argument('--'+name,type=Path,required=True)
        p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    hashes={name:getattr(args,name+'_sha256') for name in ('plan','daily','halfday','first','pluto')}
    data={name:strict_json(pinned(getattr(args,name),digest,2*1024*1024)) for name,digest in hashes.items()}
    result=audit(data['plan'],data['daily'],data['halfday'],args.pair,
                 {k:hashes[k] for k in ('daily','halfday')},data['first'],data['pluto'],
                 {k:hashes[k] for k in ('first','pluto')})
    result['plan_sha256']=hashes['plan']
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:f.write(raw)
    print('control audit SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    main()
