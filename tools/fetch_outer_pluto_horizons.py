#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Explicit, sequential JPL requests for a pinned outer-Pluto TT plan."""
import argparse
import math
import time
import urllib.parse
import urllib.request
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json
from audit_outer_pluto_tt import PAIRS,TARGETS
from audit_outer_pluto_horizons import reference_values

ENDPOINT='https://ssd.jpl.nasa.gov/api/horizons.api'
MAX_BYTES=2*1024*1024


def request_url(body,samples):
    ids={'Uranus':7,'Neptune':8,'Pluto':9}
    if body not in ids or not 1<=len(samples)<=40:
        raise ValueError('invalid target or sample count')
    params={'format':'json','COMMAND':f"'{ids[body]}'",'MAKE_EPHEM':"'YES'",'EPHEM_TYPE':"'OBSERVER'",
            'CENTER':"'500@399'",'QUANTITIES':"'31'",'CSV_FORMAT':"'YES'",'TIME_TYPE':"'TT'",
            'TLIST_TYPE':"'JD'",'CAL_FORMAT':"'JD'",'ANG_FORMAT':"'DEG'",'APPARENT':"'AIRLESS'",
            'TLIST':' '.join(f"'{s['jd_tt']:.8f}'" for s in samples)}
    return ENDPOINT+'?'+urllib.parse.urlencode(params)


def validate_plan(plan):
    pair=plan.get('pair')
    if (plan.get('kind')!='UNREVIEWED_OUTER_PLUTO_SCAN_COMPARISON_AND_REFERENCE_PLAN' or pair not in PAIRS
            or plan.get('time_scale')!='TT' or plan.get('reference_triage_arcsec')!=1.0
            or any(plan.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))
            or not isinstance(plan.get('reference_sample'),list) or not 1<=len(plan['reference_sample'])<=40):
        raise ValueError('invalid reference plan')
    last=-1;epochs=set()
    for row in plan['reference_sample']:
        index,jd,target=row['candidate_index'],row['jd_tt'],row['target_degrees']
        if (type(index) is not int or index<=last or type(target) is not int or target not in TARGETS
                or type(jd) not in (int,float) or not math.isfinite(jd) or not 1721059.5<=jd<2524958.5
                or f'{jd:.8f}' in epochs):raise ValueError('invalid reference sample')
        last=index;epochs.add(f'{jd:.8f}')
    return pair,plan['reference_sample']


def control_samples(plan):
    _,samples=validate_plan(plan)
    ids=plan.get('modern_conjunction_control_indices')
    if not isinstance(ids,list) or not ids or len(ids)>10 or any(type(i) is not int for i in ids) or ids!=sorted(set(ids)):
        raise ValueError('invalid modern control indices')
    by_id={row['candidate_index']:row for row in samples}
    if any(i not in by_id or by_id[i]['target_degrees']!=0 for i in ids):
        raise ValueError('modern control missing from plan')
    result=[]
    for i in ids:
        jd=by_id[i]['jd_tt']
        result.extend([{'jd_tt':float(f'{jd-0.25:.8f}')},{'jd_tt':float(f'{jd+0.25:.8f}')}])
    epochs=[r['jd_tt'] for r in result]
    if epochs!=sorted(set(epochs)):
        raise ValueError('overlapping or duplicate control epochs')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--plan-sha256',required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--control-windows',action='store_true',help='request ±0.25 day around each preselected modern conjunction')
    args=p.parse_args()
    plan=strict_json(pinned(args.plan,args.plan_sha256,2*1024*1024));pair,samples=validate_plan(plan)
    if args.control_windows:samples=control_samples(plan)
    if not args.output_dir.is_dir():raise ValueError('output directory must exist')
    suffix='-controls' if args.control_windows else ''
    targets=[(PAIRS[pair][0],args.output_dir/f'first{suffix}.json'),('Pluto',args.output_dir/f'pluto{suffix}.json')]
    if any(path.exists() for _,path in targets):raise ValueError('refusing to overwrite an existing response')
    for body,path in targets:
        with urllib.request.urlopen(request_url(body,samples),timeout=60) as response:
            raw=response.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError('reference response too large')
        values=reference_values(strict_json(raw),body)
        if set(values)!={f"{s['jd_tt']:.8f}" for s in samples}:raise ValueError('reference epoch mismatch')
        with path.open('xb') as f:f.write(raw)
        print('received',path.name,flush=True)
        time.sleep(1)


if __name__=='__main__':
    main()
