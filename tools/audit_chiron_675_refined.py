#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare selected 12-hour brackets against same-provider three-hour grids."""
import argparse
import hashlib
import json
from pathlib import Path
from audit_compact_overlaps import pinned, parsed
from audit_miriade_chiron import longitude
from audit_chiron_675_models import BODIES, circular, finite, miriade

HASHES={'coarse_audit':'f77c4d6407488ceaa34cf1a1edaec9cdcc4ca7f1fdbeee161385cca5fb92ec09',
        'astorb':'ca52508dde3d64618cf5d659459eb751fece32656c09d52537a4d9ed575f3bd4',
        'mpcorb':'d4b51c0ead6dc9ebecc4ec80adc9f52455cb1ce8794041d48f4ac4a1c7342108',
        'partners':'d94b3e78bff822d9fd994dd3c560c87cdf3163a754347747adab579e554fdab9',
        'astorb_refined':'92b38c48d1443fd473eea73cee16aea82e964c64785fa0b85986dfbacea2fb5c',
        'mpcorb_refined':'c0d33887beb7a315a0463861d63cb7a917fd14dddb5987412bcc3150ab995312',
        'partners_refined':'c78e2bae429d69fab6859263512e558a535ccb2ad2c67436ab0875438d12b55e'}
EPOCHS=tuple(1967599+i*0.125 for i in range(13))


def validate_fine_model(coarse,fine,source):
    miriade(coarse,'Chiron',source)
    values=miriade(fine,'Chiron',source,EPOCHS)
    if (any(coarse.get(k)!=fine.get(k) for k in ('sso','ephemeris','coosys'))
            or [x.get('Date') for x in fine.get('data',[])]!=list(EPOCHS)):
        raise ValueError('refined Miriade metadata or epochs do not match')
    original={x['Date']:x['Longitude'] for x in coarse['data']}
    for row in fine['data']:
        longitude(row.get('Longitude'))
        if row['Date'] in original and row['Longitude']!=original[row['Date']]:
            raise ValueError('refined Miriade grid disagrees at a shared epoch')
    return values


def validate_fine_partners(coarse,fine):
    if (coarse.get('kind')!='LOCAL_CHIRON_PARTNER_675_GRID_NOT_COVERAGE'
            or fine.get('kind')!='LOCAL_CHIRON_PARTNER_675_REFINED_GRID_NOT_COVERAGE'
            or any(coarse.get(k)!=fine.get(k) for k in ('time_scale','observer','coordinates','swiss_version','flags',
                'file_use_not_independently_verified','derived_points','accuracy_verified','coverage_certified','safe_to_import'))
            or [r.get('jd_tt') for r in fine.get('samples',[])]!=list(EPOCHS)):
        raise ValueError('refined partner metadata or epochs do not match')
    original={r['jd_tt']:r['longitudes_deg'] for r in coarse['samples']}
    result=[]
    for row in fine['samples']:
        positions=row.get('longitudes_deg')
        if not isinstance(positions,dict) or set(positions)!=set(BODIES) or any(not 0<=finite(v)<360 for v in positions.values()):
            raise ValueError('invalid refined positions')
        for a,b in (('true Node Sud','true Node'),('osc. Perigee','osc. Apogee')):
            if abs(circular(positions[a],(positions[b]+180)%360))>1e-10:raise ValueError('invalid antipode')
        if row['jd_tt'] in original and any(abs(circular(positions[k],original[row['jd_tt']][k]))>1e-10 for k in BODIES):
            raise ValueError('refined Swiss grid disagrees at a shared epoch')
        result.append(positions)
    return result


def refine(candidate,chiron,partners):
    body,angle,start,end=(candidate[k] for k in ('body','directed_target_deg','start_jd_tt','end_jd_tt'))
    if body not in BODIES or start not in EPOCHS or end not in EPOCHS or end-start!=0.5:
        raise ValueError('coarse candidate outside refined grid')
    ids=[i for i,jd in enumerate(EPOCHS) if start<=jd<=end]
    values=[circular(chiron[i]-partners[i][body],angle) for i in ids]
    if (abs(values[0]-candidate['start_residual_deg'])>1e-9
            or abs(values[-1]-candidate['end_residual_deg'])>1e-9):raise ValueError('coarse endpoint residual changed')
    zero=[EPOCHS[i] for i,v in zip(ids,values) if v==0]
    rows=[]
    for j in range(len(ids)-1):
        a,b=values[j:j+2]
        if a*b<0 and abs(a-b)<180:
            rows.append({'start_jd_tt':EPOCHS[ids[j]],'end_jd_tt':EPOCHS[ids[j+1]],
                         'start_residual_deg':a,'end_residual_deg':b})
    return {'body':body,'directed_target_deg':angle,'coarse_start_jd_tt':start,'coarse_end_jd_tt':end,
            'refined_brackets':rows,'exact_grid_zeros_jd_tt':zero}


def audit(inputs):
    base=inputs['coarse_audit']
    if (base.get('kind')!='CHIRON_675_BOUNDARY_MODEL_GRID_NOT_VALIDATION'
            or any(base.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))):
        raise ValueError('invalid coarse audit')
    partners=validate_fine_partners(inputs['partners'],inputs['partners_refined'])
    output={}
    for key,source in (('astorb','ASTORB'),('mpcorb','MPCORB')):
        data=validate_fine_model(inputs[key],inputs[key+'_refined'],source)
        coarse=base['models'][source]['brackets']
        if len(coarse)!=base['models'][source]['bracket_count']:raise ValueError('coarse count mismatch')
        output[source]=[refine(candidate,data,partners) for candidate in coarse]
    return {'kind':'CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION','input_sha256':HASHES,'time_scale':'TT',
            'models':output,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Same-provider three-hour refinement of selected mixed-model 12-hour intervals; not independent root validation, completeness, time accuracy or physical Chiron uncertainty.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in HASHES:p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    inputs={k:parsed(pinned(getattr(a,k),v,2*1024*1024)) for k,v in HASHES.items()}
    raw=(json.dumps(audit(inputs),indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with a.output.open('xb') as f:f.write(raw)
    print('audit SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
