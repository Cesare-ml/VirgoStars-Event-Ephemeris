#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""One explicit IMCCE request for the pinned custom MPC-fit diagnostic."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from audit_compact_overlaps import pinned,parsed
from audit_assist_chiron import miriade_longitude
from audit_chiron_675_models import EPOCHS as COARSE,miriade
from audit_chiron_675_refined import EPOCHS as REFINED
from audit_mpc_miriade_replay import HASHES,check_input

ENDPOINT='https://ssp.imcce.fr/webservices/miriade/api/ephemcc.php'


def request_url(target,mode):
    settings={'geo-coarse':('1967598.5','9','12h','500','2','1'),
              'geo-refined':('1967599.0','13','3h','500','2','1'),
              'helio':('1967601.5','1','1d','@sun','1','2')}
    if mode not in settings:raise ValueError('unsupported mode')
    start,count,step,observer,teph,tcoor=settings[mode]
    params={'-target':json.dumps(target,separators=(',',':')),'-ep':start,'-nbd':count,'-step':step,
            '-tscale':'TT','-observer':observer,'-theory':'DE431','-teph':teph,'-tcoor':tcoor,
            '-rplane':'2','-mime':'json','-output':'--jd','-from':'VirgoStars'}
    return ENDPOINT+'?'+urlencode(params)


def validate(payload,mode):
    if (payload.get('sso',{}).get('num')!=2060
            or payload.get('ephemeris',{}).get('relativistic_perturbations')!='yes'):
        raise ValueError('invalid custom target or relativity metadata')
    if mode=='helio':
        return miriade_longitude(payload,1967601.5)
    if mode not in ('geo-coarse','geo-refined'):raise ValueError('unsupported mode')
    if (payload.get('ephemeris',{}).get('coordinates')!='spherical'
            or payload.get('coosys')!={'epoch':'J2000','equinox':'J2000','system':'ec_ICRF'}
            or payload.get('unit',{}).get('Longitude')!='deg'):
        raise ValueError('invalid custom target or coordinates')
    return miriade(payload,'VirgoStarsMpcControl',None,COARSE if mode=='geo-coarse' else REFINED)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mpc',type=Path,required=True);p.add_argument('--target',type=Path,required=True)
    p.add_argument('--mode',choices=('geo-coarse','geo-refined','helio'),required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('output already exists')
    mpc=parsed(pinned(a.mpc,HASHES['mpc_orbit'],2*1024*1024))
    target=parsed(pinned(a.target,HASHES['custom_input'],2*1024*1024));check_input(mpc,target)
    with urlopen(request_url(target,a.mode),timeout=180) as response:raw=response.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError('response exceeds size limit')
    validate(parsed(raw),a.mode)
    with a.output.open('xb') as f:f.write(raw)
    print('response SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
