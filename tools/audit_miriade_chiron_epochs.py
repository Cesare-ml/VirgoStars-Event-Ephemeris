#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Replay additional pinned Chiron model comparisons, without certifying an orbit."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned
from audit_miriade_chiron import position, signed_difference, swiss_position

HASHES = {
    'y700_astorb':'0fd00e12be0b83e70018debba9cc87ca08f922b6ee2419c8484b53603799564e',
    'y700_mpcorb':'68cd771398ffc1b8604b0b4a5fff4a343aa25c157a7294eed38b21021b0cf684',
    'y1000_astorb':'0a5005d4b5e13288e6a362e237b8bf5f55d4ac2e57dbdf632897c21e38727dc3',
    'y1000_mpcorb':'27b1936686c43a9fcd573a3c8cb2fb359eb39f68f502a00ce470a1aebf78e4a0',
    'y1700_astorb':'3b5acd7b87cb7371ddf909d685847041255775159551df9d9701314d4108d5fb',
    'y1700_mpcorb':'5bdbe0bfcebaefa2b7ee8ff3fd03ef747d841d3da157f94044e0f4ff0e1a4812',
    'swiss':'06fc3e7cc4e79bd8f67da51776b73b243034f416f14116d5daa16e6860f980fa',
    'horizons':'48b8890fe61f0d2a9be969fa4346e98e07035a41edd70aca392104ee4aa03e20',
}


def audit(inputs):
    horizon_raw=inputs['horizons'];payload=json.loads(horizon_raw);text=payload.get('result','')
    if ('Target body name: 2060 Chiron' not in text or 'soln ref.= JPL#171' not in text
            or 'Date__(TT)' not in text or 'SMAA_3sig' not in text):
        raise ValueError('unexpected JPL target, solution, time scale or uncertainty column')
    horizon=horizons_rows(horizon_raw)
    key='1700-Jan-01 00:00:00.000'
    if (set(horizon) != {key,'2000-Jan-01 00:00:00.000'}
            or any(not math.isfinite(value) or not 0 <= value < 360 for value in horizon.values())):
        raise ValueError('unexpected JPL epochs')
    rows=list(csv.reader(io.StringIO(text.split('$$SOE',1)[1].split('$$EOE',1)[0])))
    selected=[r for r in rows if r and r[0].strip()==key]
    if len(selected)!=1 or len(selected[0])<8:
        raise ValueError('missing formal uncertainty')
    major=float(selected[0][7])
    if not 0 <= major < 1_000_000:
        raise ValueError('invalid uncertainty')
    results=[]
    for year,jd in ((700,1976729.5),(1000,2086302.5),(1700,2341972.5)):
        a=position(inputs[f'y{year}_astorb'],'Chiron','ASTORB',jd)
        b=position(inputs[f'y{year}_mpcorb'],'Chiron','MPCORB',jd)
        swiss=swiss_position(inputs['swiss'],'Chiron',jd)
        row={'year':year,'jd_tt':jd,'astorb_minus_mpcorb_degrees':signed_difference(a,b),
             'astorb_minus_swiss_degrees':signed_difference(a,swiss),
             'mpcorb_minus_swiss_degrees':signed_difference(b,swiss)}
        if year==1700:
            row.update(astorb_minus_horizons_arcsec=signed_difference(a,horizon[key])*3600,
                       mpcorb_minus_horizons_arcsec=signed_difference(b,horizon[key])*3600,
                       swiss_minus_horizons_arcsec=signed_difference(swiss,horizon[key])*3600,
                       horizons_sky_ellipse_semimajor_3sigma_arcsec=major)
        results.append(row)
    return {'kind':'CHIRON_EPOCH_MODEL_COMPARISON_NOT_COVERAGE','input_sha256':HASHES,
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Three sample epochs only; differing orbit fits, kernels and possible frame corrections. Formal sky-plane uncertainty is not longitude or event-time uncertainty.',
            'samples':results}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in HASHES:parser.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();inputs={name:pinned(getattr(args,name),digest) for name,digest in HASHES.items()}
    for name in inputs:
        if name!='horizons':inputs[name]=json.loads(inputs[name])
    report=audit(inputs);raw=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:f.write(raw)
    print(json.dumps(report['samples'],indent=2));print('report SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
