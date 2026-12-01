#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare pinned single-particle and earlier ensemble integrations offline."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from audit_compact_overlaps import pinned, parsed
from audit_chiron_gaussian_ensemble import HASHES as ENSEMBLE_HASHES, check_report
from integrate_chiron_isolated import ASTEROID_SHA, EPOCHS, KERNEL_SHA, LABELS, PLAN_SHA

SINGLE = {
    'nominal-e21-checkpoints':'7098c4538c81b6de30530b3811f6415c433e8cb2d2317a8ba051183a6431ca16',
    'nominal-e23-checkpoints':'609cf3bc15ff6b4a38ac2f45e29b3e6801d77cdda509981f0023c4483a77b694',
    'nominal-e25-checkpoints':'47e31f3d527c966fcc790e42cd40596ffc26c505cbacbab7f22a1ffe6101d4d8',
    'nominal-e27-checkpoints':'214d9c204ddf2d0f2ea83f70418dd0be10b7301c1fedfab73ade8df44651704f',
    'draw039-e21-checkpoints':'69468349508571a147e7b64657d14c0ef2396046d1d363c9006b7a0d4daa1590',
    'draw039-e23-checkpoints':'c5e569d69aaae2ef9c82a6aee03405bd08395c526638d2637ea61ee3d61367e8',
    'draw039-e25-checkpoints':'ac82085aaadc9493b35720dbeb22d357ff05d8448bec8ab329bca9d2a3173141',
    'draw039-e27-checkpoints':'46d64871ee1e14edaa8c5915de80cc7f8b7e3972938857fffc72864f466cc785',
    'draw039-e25-direct':'e2bcbd7b99b8cdd4248109643e9b95f9f555a151d6d9ce7596dc8f89a2804a85',
    'nominal-e25-direct':'bd0160526210ef31b6aaf40a935f499cdcbc9c08b2d3453d5fde8fcdf8dbdc0a',
}
EPS = ('e21','e23','e25','e27')


def finite(x):
    if type(x) not in (int,float) or not math.isfinite(x): raise ValueError('invalid numeric value')
    return x


def vector(value):
    if not isinstance(value,list) or len(value)!=3: raise ValueError('invalid state vector')
    return [finite(x) for x in value]


def state(row):
    longitude=finite(row.get('longitude_deg'))
    if not 0 <= longitude < 360: raise ValueError('invalid longitude')
    return longitude, vector(row.get('position_au')), vector(row.get('velocity_au_day'))


def single(report,label,epsilon,schedule):
    epochs=EPOCHS if schedule=='checkpoints' else (EPOCHS[-1],)
    if (report.get('kind')!='SINGLE_PARTICLE_CHIRON_CONVERGENCE_NOT_PHYSICAL_VALIDATION'
            or report.get('plan_sha256')!=PLAN_SHA or report.get('kernel_sha256_observed')!=KERNEL_SHA
            or report.get('asteroid_sha256_observed')!=ASTEROID_SHA or report.get('kernel_use_not_independently_traced') is not True
            or report.get('label')!=label or report.get('epsilon')!=f'1e-{epsilon[1:]}'
            or report.get('schedule')!=schedule or report.get('adaptive_mode')!=2
            or report.get('simultaneous_massless_particles')!=1
            or (report.get('assist_version'),report.get('rebound_version'),report.get('erfa_version'))!=('1.1.9','4.4.11','2.0.1.5')
            or report.get('coordinate')!='heliocentric geometric ecliptic J2000 longitude degrees'
            or any(report.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))
            or [r.get('jd_tt') for r in report.get('epochs',[])]!=list(epochs)):
        raise ValueError('invalid single-particle report metadata')
    out={}
    for row in report['epochs']:
        if abs(finite(row.get('jd_tdb'))-row['jd_tt'])>0.0001: raise ValueError('invalid TT/TDB epoch')
        out[row['jd_tt']]=state(row)
    return out


def compare(a,b):
    lon=(a[0]-b[0]+180)%360-180
    return {'abs_longitude_difference_deg':abs(lon),
            'position_difference_au':math.dist(a[1],b[1]),
            'velocity_difference_au_day':math.dist(a[2],b[2])}


def audit(singles,ensembles):
    one={}
    for key,report in singles.items():
        label,epsilon,schedule=key.split('-')
        one[key]=single(report,label,epsilon,schedule)
    group={}
    for epsilon in ('e21','e23','e25'):
        report=ensembles[epsilon]
        check_report(report,float(f'1e-{epsilon[1:]}'))
        group[epsilon]={epoch['jd_tt']:{x['label']:state(x) for x in epoch['samples'] if x['label'] in LABELS}
                        for epoch in report['epochs']}
    results=[]
    for epoch in EPOCHS:
        for label in LABELS:
            tolerance={f'{a}_{b}':compare(one[f'{label}-{a}-checkpoints'][epoch],one[f'{label}-{b}-checkpoints'][epoch])
                       for a,b in zip(EPS,EPS[1:])}
            ensemble={e:compare(one[f'{label}-{e}-checkpoints'][epoch],group[e][epoch][label]) for e in ('e21','e23','e25')}
            row={'jd_tt':epoch,'label':label,'isolated_tolerance_differences':tolerance,'isolated_vs_65_particle':ensemble}
            if epoch==EPOCHS[-1]:
                row['direct_vs_checkpoint_e25']=compare(one[f'{label}-e25-direct'][epoch],one[f'{label}-e25-checkpoints'][epoch])
            results.append(row)
    return {'kind':'SINGLE_VS_ENSEMBLE_CHIRON_NUMERICAL_DIAGNOSTIC_NOT_VALIDATION',
            'input_sha256':{'singles':SINGLE,'ensembles':{e:ENSEMBLE_HASHES[e] for e in ('e21','e23','e25')}},
            'coordinate':'heliocentric geometric ecliptic J2000 longitude; barycentric ICRF position and velocity',
            'samples':results,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Same fit, integrator and ephemerides; numerical agreement is not a physical uncertainty bound, independent trajectory validation, or event coverage.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--single-dir',type=Path,required=True);p.add_argument('--ensemble-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    singles={key:parsed(pinned(a.single_dir/f'chiron-single-{key}-20261201.json',sha,1024*1024)) for key,sha in SINGLE.items()}
    ensembles={e:parsed(pinned(a.ensemble_dir/f'chiron-gaussian-{e}.json',ENSEMBLE_HASHES[e],2*1024*1024)) for e in ('e21','e23','e25')}
    raw=(json.dumps(audit(singles,ensembles),indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with a.output.open('xb') as f:f.write(raw)
    print('audit SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
