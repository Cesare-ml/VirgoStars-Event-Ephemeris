#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare two local outer-planet TT scans and preselect reference epochs."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_aspect_observation_matrix import days_before_year
from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json

START,END=1721059.5,2524958.5
KERNEL='476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da'
TARGETS=(0,60,90,120,180,240,270,300)
PAIRS={'uranus-pluto':('Uranus','Pluto',1965,1967),
       'neptune-pluto':('Neptune','Pluto',1891,1894)}


def year_jd(year):
    return START+days_before_year(year)


def validate(report,pair,step):
    first,second,_,_=PAIRS[pair]
    if (report.get('kind')!='UNREVIEWED_OUTER_PLUTO_TT_CANDIDATE_BRACKETS'
            or report.get('pair')!=pair or report.get('start_jd_tt')!=START or report.get('end_jd_tt')!=END
            or type(report.get('step_days')) not in (int,float) or report['step_days']!=step
            or report.get('frame')!='Swiss apparent geocentric true ecliptic of date'
            or report.get('targets')!=f'DE441 {first} and {second} system barycenters'
            or report.get('time_scale')!='TT' or report.get('swiss_version')!='2.09.03'
            or report.get('kernel_sha256_observed')!=KERNEL or report.get('file_use_not_independently_verified') is not True
            or report.get('flags')!='SEFLG_JPLEPH | SEFLG_SPEED' or report.get('exact_zero_samples')!=0
            or any(report.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))
            or not isinstance(report.get('candidates'),list) or len(report['candidates'])>100000):
        raise ValueError('unsupported scan metadata')
    previous=None
    for row in report['candidates']:
        target,lo,hi,a,b=(row[k] for k in ('target_degrees','start_jd_tt','end_jd_tt','start_residual_degrees','end_residual_degrees'))
        if (type(target) is not int or target not in TARGETS or any(type(v) not in (int,float) or not math.isfinite(v) for v in (lo,hi,a,b))
                or not START<=lo<hi<=END or (hi-lo)*86400>1.001 or not ((a<0<b) or (b<0<a))
                or abs(a-b)>=180 or (previous is not None and (lo,target)<=previous)):
            raise ValueError('invalid candidate bracket')
        previous=(lo,target)
    return report['candidates']


def select(candidates,pair):
    selected=set()
    for target in TARGETS:
        match=next((i for i,r in enumerate(candidates) if r['target_degrees']==target),None)
        if match is not None:selected.add(match)
    for first in range(0,2201,200):
        match=next((i for i,r in enumerate(candidates) if year_jd(first)<=r['start_jd_tt']<year_jd(min(first+200,2201))),None)
        if match is not None:selected.add(match)
    _,_,first,last=PAIRS[pair]
    controls=[i for i,r in enumerate(candidates) if r['target_degrees']==0 and year_jd(first)<=r['start_jd_tt']<year_jd(last)]
    if not controls:
        raise ValueError('predefined modern conjunction control not found')
    selected.update(controls)
    samples=[]
    for i in sorted(selected):
        row=candidates[i];jd=float(f"{(row['start_jd_tt']+row['end_jd_tt'])/2:.8f}")
        if not row['start_jd_tt']<=jd<=row['end_jd_tt']:
            raise ValueError('rounded sample outside bracket')
        samples.append({'candidate_index':i,'target_degrees':row['target_degrees'],'jd_tt':jd})
    if len(samples)>40 or len({r['jd_tt'] for r in samples})!=len(samples):
        raise ValueError('unexpected sample count or duplicate time')
    return samples,controls


def audit(daily,halfday,pair,input_hashes):
    a,b=validate(daily,pair,1),validate(halfday,pair,0.5)
    if len(a)!=len(b):raise ValueError('scan candidate count mismatch')
    for x,y in zip(a,b):
        if x['target_degrees']!=y['target_degrees'] or x['start_jd_tt']>y['end_jd_tt'] or y['start_jd_tt']>x['end_jd_tt']:
            raise ValueError('nonoverlapping scan brackets')
    samples,controls=select(a,pair)
    counts={str(t):sum(r['target_degrees']==t for r in a) for t in TARGETS}
    return {'kind':'UNREVIEWED_OUTER_PLUTO_SCAN_COMPARISON_AND_REFERENCE_PLAN',
            'pair':pair,'input_sha256':input_hashes,'time_scale':'TT','scan_candidate_count':len(a),
            'target_counts':counts,'modern_conjunction_control_indices':controls,'reference_sample':samples,
            'reference_triage_arcsec':1.0,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Same-provider sampling does not establish completeness; the 1 arcsecond threshold is exploratory, not a physical uncertainty bound.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pair',choices=PAIRS,required=True)
    for name in ('daily','halfday'):
        p.add_argument('--'+name,type=Path,required=True)
        p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    hashes={name:getattr(args,name+'_sha256') for name in ('daily','halfday')}
    docs={name:strict_json(pinned(getattr(args,name),hashes[name],2*1024*1024)) for name in hashes}
    raw=(json.dumps(audit(docs['daily'],docs['halfday'],args.pair,hashes),sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:f.write(raw)
    print('plan SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    main()
