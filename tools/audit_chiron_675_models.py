#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit pinned 675 model comparisons and finite-grid candidate intervals."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from audit_compact_overlaps import pinned, parsed
from audit_miriade_chiron import longitude

HASHES={'astorb':'ca52508dde3d64618cf5d659459eb751fece32656c09d52537a4d9ed575f3bd4',
        'mpcorb':'d4b51c0ead6dc9ebecc4ec80adc9f52455cb1ce8794041d48f4ac4a1c7342108',
        'sun':'b9f94fd78845020ed3bcdc3c082538c65f63f51a73a646b7a73b389fc3f2c5b3',
        'swiss':'71046a8a0e54aa1b6f9682dccf2485501d50d927e903d642bd1eb2d3a17a9928',
        'partners':'d94b3e78bff822d9fd994dd3c560c87cdf3163a754347747adab579e554fdab9'}
EPOCHS=tuple(1967598.5+i*0.5 for i in range(9))
BOUNDARY=1967601.5
BODIES=('Sun','Moon','Mercury','Venus','Mars','Jupiter','Saturn','Uranus','Neptune','Pluto',
        'true Node','true Node Sud','osc. Apogee','osc. Perigee')
ANGLES=(0,60,90,120,180,240,270,300)


def finite(x):
    if type(x) not in (int,float) or not math.isfinite(x):raise ValueError('invalid numeric value')
    return x


def circular(a,b):return (finite(a)-finite(b)+180)%360-180


def miriade(payload,body,source,epochs=EPOCHS):
    obj,eph=payload.get('sso',{}),payload.get('ephemeris',{})
    if not isinstance(obj,dict) or not isinstance(eph,dict):raise ValueError('invalid Miriade metadata')
    frame=eph.get('reference_frame',{})
    if not isinstance(frame,dict):raise ValueError('invalid Miriade frame')
    if (obj.get('name')!=body or (body=='Chiron' and obj.get('num')!=2060)
            or (source is not None and obj.get('parameters',{}).get('source')!=source)
            or eph.get('time_scale')!='TT' or eph.get('planetary_theory')!='DE431'
            or (body=='Chiron' and eph.get('relativistic_perturbations')!='yes') or frame.get('center')!='geocenter'
            or frame.get('plane')!='ecliptic' or not frame.get('type','').startswith('apparent')
            or payload.get('coosys',{}).get('system')!='ec_ICRF'
            or [x.get('Date') for x in payload.get('data',[])]!=list(epochs)):
        raise ValueError('invalid Miriade target, time or frame metadata')
    return [longitude(x.get('Longitude')) for x in payload['data']]


def validate_swiss(data):
    if (data.get('kind')!='LOCAL_CHIRON_675_SWISS_TT_BOUNDARY_NOT_VALIDATION' or data.get('time_scale')!='TT'
            or data.get('observer')!='Earth geocenter' or data.get('coordinates')!='apparent tropical ecliptic of date'
            or data.get('swiss_version')!='2.09.03' or data.get('flags')!='SEFLG_SWIEPH | SEFLG_SPEED'
            or data.get('seas_06_sha256_observed')!='b038770575dff28f4c22cd92cc77fe2d9881a340d98fd1405335f857500bb548'
            or data.get('file_use_not_independently_verified') is not True
            or any(data.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))
            or [r.get('jd_tt') for r in data.get('samples',[])]!=list(EPOCHS)):
        raise ValueError('invalid Swiss boundary metadata')
    for row in data['samples']:
        sun=finite(row.get('sun_longitude_deg'))
        if not 0<=sun<360 or type(row.get('sun_rflag')) is not int or not row['sun_rflag']&2:raise ValueError('invalid solar control')
        if row['jd_tt']<BOUNDARY:
            if row.get('status')!='provider_out_of_range' or 'longitude_deg' in row:raise ValueError('invalid unavailable status')
        else:
            value=finite(row.get('longitude_deg'))
            if row.get('status')!='returned' or not 0<=value<360 or type(row.get('rflag')) is not int or not row['rflag']&2:
                raise ValueError('invalid Chiron status or fallback')
    return data['samples']


def validate_partners(data,swiss):
    if (data.get('kind')!='LOCAL_CHIRON_PARTNER_675_GRID_NOT_COVERAGE' or data.get('time_scale')!='TT'
            or data.get('observer')!='Earth geocenter' or data.get('coordinates')!='apparent tropical ecliptic of date'
            or data.get('swiss_version')!='2.09.03' or data.get('flags')!='SEFLG_SWIEPH | SEFLG_SPEED'
            or data.get('file_use_not_independently_verified') is not True
            or any(data.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))
            or [r.get('jd_tt') for r in data.get('samples',[])]!=list(EPOCHS)):
        raise ValueError('invalid Swiss partner grid')
    rows=[]
    for row,control in zip(data['samples'],swiss):
        p=row.get('longitudes_deg')
        if not isinstance(p,dict) or set(p)!=set(BODIES) or any(not 0<=finite(v)<360 for v in p.values()):raise ValueError('invalid partner positions')
        if abs(circular(p['Sun'],control['sun_longitude_deg']))>1e-10:raise ValueError('solar grids disagree')
        for a,b in (('true Node Sud','true Node'),('osc. Perigee','osc. Apogee')):
            if abs(circular(p[a],(p[b]+180)%360))>1e-10:raise ValueError('invalid declared antipodes')
        rows.append(p)
    return rows


def brackets(chiron,partners):
    result=[];zero=[]
    for body in BODIES:
        for angle in ANGLES:
            values=[circular(c-p[body],angle) for c,p in zip(chiron,partners)]
            for i,v in enumerate(values[:6]):
                if v==0:zero.append({'body':body,'directed_target_deg':angle,'jd_tt':EPOCHS[i]})
            for i in range(6):
                a,b=values[i],values[i+1]
                if a*b<0 and abs(a-b)<180:
                    result.append({'body':body,'directed_target_deg':angle,'start_jd_tt':EPOCHS[i],
                                   'end_jd_tt':EPOCHS[i+1],'start_residual_deg':a,'end_residual_deg':b})
    return result,zero


def audit(inputs):
    a=miriade(inputs['astorb'],'Chiron','ASTORB');b=miriade(inputs['mpcorb'],'Chiron','MPCORB')
    sun=miriade(inputs['sun'],'Sun',None);swiss=validate_swiss(inputs['swiss']);partners=validate_partners(inputs['partners'],swiss)
    rows=[]
    for jd,x,y,z,s in zip(EPOCHS,a,b,sun,swiss):
        row={'jd_tt':jd,'astorb_minus_mpcorb_deg':circular(x,y),
             'sun_miriade_minus_swiss_arcsec':circular(z,s['sun_longitude_deg'])*3600,
             'local_chiron_status':s['status']}
        if s['status']=='returned':
            row.update(astorb_minus_swiss_deg=circular(x,s['longitude_deg']),mpcorb_minus_swiss_deg=circular(y,s['longitude_deg']))
        rows.append(row)
    candidates={}
    for name,position in (('ASTORB',a),('MPCORB',b)):
        found,zeros=brackets(position,partners)
        candidates[name]={'bracket_count':len(found),'exact_grid_zeros':zeros,'brackets':found}
    return {'kind':'CHIRON_675_BOUNDARY_MODEL_GRID_NOT_VALIDATION','input_sha256':HASHES,'time_scale':'TT',
            'coordinates':'geocentric apparent ecliptic-of-date as reported; model conventions not fully reconciled',
            'samples':rows,'candidate_search_end_exclusive_jd_tt':BOUNDARY,'models':candidates,
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Mixed-provider finite 12-hour grids and different orbit fits, ephemerides and possible frame corrections; sign changes are unreviewed candidate intervals, not exact or certified events. Tangencies and multiple crossings may be missed.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in HASHES:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    inputs={name:parsed(pinned(getattr(a,name),digest,2*1024*1024)) for name,digest in HASHES.items()}
    raw=(json.dumps(audit(inputs),indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with a.output.open('xb') as f:f.write(raw)
    print('audit SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
