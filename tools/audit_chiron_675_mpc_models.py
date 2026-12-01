#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare pinned custom MPC, named Miriade and local integrations offline."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from audit_compact_overlaps import pinned,parsed
from audit_assist_chiron import miriade_longitude,angular_difference
from audit_mpc_miriade_replay import HASHES as MPC_HASHES,check_input
from audit_chiron_675_models import HASHES as BASE_HASHES,EPOCHS as GEO_EPOCHS,brackets,miriade,validate_partners,validate_swiss
from audit_chiron_675_refined import HASHES as REFINED_HASHES,validate_fine_partners,refine
from integrate_chiron_675_lighttime import ASTEROID_SHA,KERNEL_SHA,MPC_SHA,EPOCHS,read_state
from fetch_chiron_675_custom_miriade import validate as validate_custom

HASHES={'mpc':MPC_HASHES['mpc_orbit'],'target':MPC_HASHES['custom_input'],
        'custom_geo':'b2dfa4f224b832ae2120508fbcd7b391d52fc99b7cda4979a4aeda635ee11cbe',
        'custom_fine':'26c889197dd336d8e9fb33833ba52eb68259c2ad9479879a6358251b6914a35e',
        'custom_helio':'bfc103721291a7f38fee43a88fb14705d1e74ffc0ce81611d5ca7a16e9a50faf',
        'mpcorb':BASE_HASHES['mpcorb'],'astorb':BASE_HASHES['astorb'],
        'swiss':BASE_HASHES['swiss'],'partners':BASE_HASHES['partners'],'partners_fine':REFINED_HASHES['partners_refined'],
        'light_e21':'21120707ab8cae9b92c369872c0c2516addf92c7949676af6061deab2b7831d0',
        'light_e25':'e76aaa6848351e2fba12656300c2e3d2cf2a96620f68719afaadfb84d2935554',
        'helio_2026':'4e3116741870e9fc8aca3d97ddebbb91eb94be7e1bf018cb95524823ba1c80d3',
        'helio_2000':'cc2bbe001cdd9670d7dd6b7e8c3d424f051824b99bb38b008df1178846b6531a',
        'helio_1700':'176599d0f03f56f5407ba4339b49e3e1e98254deb062fe96fe1612090e6d3f3a'}
FILES={'custom_geo':'chiron-675-mpc-custom-geo-20261201.json',
       'custom_fine':'chiron-675-mpc-custom-geo-refined-20261201.json',
       'custom_helio':'chiron-675-mpc-custom-helio-20261201.json',
       'mpcorb':'chiron-675-boundary-mpcorb-20261201.json','astorb':'chiron-675-boundary-astorb-20261201.json',
       'swiss':'chiron-675-boundary-swiss-v2-20261201.json','partners':'chiron-675-partners-20261201.json',
       'partners_fine':'chiron-675-partners-refined-20261201.json',
       'light_e21':'chiron-675-mpc-light-e21-20261201.json','light_e25':'chiron-675-mpc-light-e25-20261201.json',
       'helio_2026':'miriade-helio-2026.json','helio_2000':'miriade-helio-2000.json',
       'helio_1700':'miriade-helio-1700.json'}


def finite(x):
    if type(x) not in (int,float) or not math.isfinite(x):raise ValueError('invalid numerical value')
    return x


def integration(report,epsilon):
    if (report.get('kind')!='MPC_CHIRON_HELIOCENTRIC_LIGHTTIME_NOT_VALIDATION'
            or report.get('mpc_sha256')!=MPC_SHA or report.get('kernel_sha256_observed')!=KERNEL_SHA
            or report.get('asteroid_sha256_observed')!=ASTEROID_SHA or report.get('kernel_use_not_independently_traced') is not True
            or report.get('epsilon')!=epsilon or report.get('adaptive_mode')!=2
            or (report.get('assist_version'),report.get('rebound_version'),report.get('erfa_version'))!=('1.1.9','4.4.11','2.0.1.5')
            or report.get('coordinate')!='heliocentric astrometric ecliptic J2000 longitude degrees'
            or report.get('observer')!='Sun reception; Chiron emission; iterative one-way light time without deflection or aberration'
            or report.get('time_conversion')!='geocentric ERFA dtdb approximation TT to TDB; historical validity not independently established'
            or any(report.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))
            or [x.get('jd_tt') for x in report.get('epochs',[])]!=list(EPOCHS)):
        raise ValueError('invalid integration report')
    out={}
    for row in report['epochs']:
        lon=finite(row.get('longitude_deg'));delay=finite(row.get('light_time_days'))
        if (not 0<=lon<360 or not 0<delay<1 or type(row.get('light_time_iterations')) is not int
                or not 1<=row['light_time_iterations']<=8 or abs(finite(row.get('jd_tdb_reception'))-row['jd_tt'])>0.0001):
            raise ValueError('invalid integration state or light time')
        out[row['jd_tt']]=row
    return out


def audit(inputs):
    meta=check_input(inputs['mpc'],inputs['target']);read_state(inputs['mpc'])
    custom=validate_custom(inputs['custom_geo'],'geo-coarse')
    fine=validate_custom(inputs['custom_fine'],'geo-refined')
    geo,fine_geo=inputs['custom_geo'],inputs['custom_fine']
    if any(geo.get(k)!=fine_geo.get(k) for k in ('sso','coosys','ephemeris')):
        raise ValueError('custom model metadata changed')
    original={x['Date']:x['Longitude'] for x in geo['data']}
    for row in fine_geo['data']:
        if row['Date'] in original and row['Longitude']!=original[row['Date']]:raise ValueError('custom shared epoch changed')
    named=miriade(inputs['mpcorb'],'Chiron','MPCORB');astorb=miriade(inputs['astorb'],'Chiron','ASTORB')
    swiss=validate_swiss(inputs['swiss']);partners=validate_partners(inputs['partners'],swiss)
    partners_fine=validate_fine_partners(inputs['partners'],inputs['partners_fine'])
    geo_rows=[]
    for jd,c,n,a,s in zip(GEO_EPOCHS,custom,named,astorb,swiss):
        row={'jd_tt':jd,'custom_minus_mpcorb_deg':angular_difference(c,n),'custom_minus_astorb_deg':angular_difference(c,a),
             'local_chiron_status':s['status']}
        if s['status']=='returned':row['custom_minus_swiss_deg']=angular_difference(c,s['longitude_deg'])
        geo_rows.append(row)
    candidates,zeros=brackets(custom,partners)
    refined=[refine(row,fine,partners_fine) for row in candidates]
    left=integration(inputs['light_e21'],'1e-21');right=integration(inputs['light_e25'],'1e-25')
    references=(('2026',EPOCHS[0],'helio_2026'),('2000',EPOCHS[1],'helio_2000'),
                ('1700',EPOCHS[2],'helio_1700'),('0675',EPOCHS[3],'custom_helio'))
    helio=[]
    for label,epoch,key in references:
        ref=miriade_longitude(inputs[key],epoch)
        helio.append({'year':label,'jd_tt':epoch,'assist_e25_minus_miriade_deg':angular_difference(right[epoch]['longitude_deg'],ref),
                      'assist_e21_minus_e25_deg':angular_difference(left[epoch]['longitude_deg'],right[epoch]['longitude_deg'])})
    return {'kind':'CHIRON_675_MPC_FIT_AND_PROPAGATOR_DIAGNOSTIC_NOT_VALIDATION','input_sha256':HASHES,
            'time_scale':'TT','mpc_fit_epoch_jd_tt':meta['jd_tt'],
            'geocentric':'apparent ecliptic of date, as reported; model/frame conventions not fully reconciled',
            'geocentric_comparisons':geo_rows,'custom_coarse_brackets':candidates,'custom_exact_grid_zeros':zeros,
            'custom_refined_candidates':refined,'heliocentric':'astrometric ecliptic J2000 longitude',
            'heliocentric_comparisons':helio,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Same-service fit comparison and different-integrator same-fit comparison; DE431/DE441, forces, initial representations and corrections differ. No exact event-time, coverage or physical uncertainty validation.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--research-dir',type=Path,required=True);p.add_argument('--mpc',type=Path,required=True)
    p.add_argument('--target',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    paths={k:a.research_dir/v for k,v in FILES.items()};paths.update(mpc=a.mpc,target=a.target)
    inputs={k:parsed(pinned(paths[k],v,2*1024*1024)) for k,v in HASHES.items()}
    raw=(json.dumps(audit(inputs),indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with a.output.open('xb') as f:f.write(raw)
    print('audit SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
