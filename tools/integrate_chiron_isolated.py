#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Explicit, local single-particle Chiron convergence experiment.

This development adapter requires separately installed ASSIST/REBOUND/ERFA
and user-supplied kernels. It does not generate event dates or certify a fit.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

PLAN_SHA = 'dc9b8037e79a92faca218ccc21d515283b5bf92042247f168316768461e1344f'
KERNEL_SHA = '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da'
ASTEROID_SHA = '919d612ce3c72a78fc7158f9120156542d0f21e6b8b052e4c1339c759747fd90'
EPOCHS = (2451544.5, 2341972.5, 1967233.5, 1721059.5)
LABELS = ('nominal', 'draw039')
EPSILONS = ('1e-21', '1e-23', '1e-25', '1e-27')


def sha256_file(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def select(plan, label):
    if (label not in LABELS or plan.get('kind') != 'UNREVIEWED_GAUSSIAN_CHIRON_PLAN_NOT_PHYSICAL_CONFIDENCE'
            or plan.get('reference_epoch_jd_tt') != 2461200.5 or plan.get('draw_count') != 64
            or any(plan.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))
            or not isinstance(plan.get('samples'), list) or len(plan['samples']) != 65):
        raise ValueError('invalid plan metadata')
    rows = [x for x in plan['samples'] if x.get('label') == label]
    if len(rows) != 1: raise ValueError('missing or duplicate sample')
    d = rows[0]['target']['dynamical_parameters']
    names = ('semi_major_axis', 'eccentricity', 'inclination', 'node_longitude', 'perihelion_argument', 'mean_anomaly')
    if (any(type(d.get(k)) not in (int, float) or not math.isfinite(d[k]) for k in names)
            or d['semi_major_axis'] <= 0 or not 0 <= d['eccentricity'] < 1
            or d.get('ref_epoch') != plan['reference_epoch_jd_tt']):
        raise ValueError('invalid orbit parameters')
    return d


def rotate_ecliptic_to_equatorial(vector):
    a = math.radians(84381.448 / 3600)
    c, s = math.cos(a), math.sin(a)
    return vector[0], c * vector[1] - s * vector[2], s * vector[1] + c * vector[2]


def heliocentric_longitude(particle, sun):
    a = math.radians(84381.448 / 3600)
    x, y, z = particle.x-sun.x, particle.y-sun.y, particle.z-sun.z
    ecliptic_y = math.cos(a)*y + math.sin(a)*z
    if not all(math.isfinite(v) for v in (x, y, z, ecliptic_y)) or (x == 0 and ecliptic_y == 0):
        raise ValueError('invalid heliocentric vector')
    return math.degrees(math.atan2(ecliptic_y, x)) % 360


def run(plan, kernel, asteroid, label, epsilon, schedule):
    import assist
    import erfa
    import rebound
    d = select(plan, label)
    ephem = assist.Ephem(str(kernel), str(asteroid))
    def rel_tdb(jd):
        return jd-ephem.jd_ref+float(erfa.dtdb(ephem.jd_ref,jd-ephem.jd_ref,0.,0.,0.,0.))/86400
    t0 = rel_tdb(plan['reference_epoch_jd_tt'])
    sun = ephem.get_particle('sun', t0)
    orbital = rebound.Simulation(); orbital.G = 1.; orbital.add(m=sun.m)
    orbital.add(a=d['semi_major_axis'], e=d['eccentricity'], inc=math.radians(d['inclination']),
                Omega=math.radians(d['node_longitude']), omega=math.radians(d['perihelion_argument']),
                M=math.radians(d['mean_anomaly']))
    p = orbital.particles[1]
    pos = rotate_ecliptic_to_equatorial((p.x,p.y,p.z))
    vel = rotate_ecliptic_to_equatorial((p.vx,p.vy,p.vz))
    sim = rebound.Simulation(); sim.integrator='ias15'; sim.t=t0; sim.dt=-1
    sim.ri_ias15.epsilon=float(epsilon)
    sim.add(x=pos[0]+sun.x,y=pos[1]+sun.y,z=pos[2]+sun.z,vx=vel[0]+sun.vx,vy=vel[1]+sun.vy,vz=vel[2]+sun.vz)
    sim.N_active=0
    extras=assist.Extras(sim,ephem)  # Keep callbacks alive throughout integration.
    sim.ri_ias15.adaptive_mode=2
    expected_forces={'SUN','PLANETS','ASTEROIDS','NON_GRAVITATIONAL','EARTH_HARMONICS','SUN_HARMONICS','GR_EIH'}
    if set(extras.forces)!=expected_forces or sim.ri_ias15.min_dt!=0:
        raise ValueError('unexpected force configuration or minimum timestep')
    rows=[]
    for epoch in (EPOCHS if schedule == 'checkpoints' else (EPOCHS[-1],)):
        t=rel_tdb(epoch);sim.integrate(t,exact_finish_time=1)
        p=sim.particles[0];sol=ephem.get_particle('sun',t)
        state=[p.x,p.y,p.z,p.vx,p.vy,p.vz]
        if not all(math.isfinite(v) for v in state): raise ValueError('nonfinite state')
        rows.append({'jd_tt':epoch,'jd_tdb':t+ephem.jd_ref,
                     'longitude_deg':heliocentric_longitude(p,sol),'position_au':state[:3],
                     'velocity_au_day':state[3:]})
        print('finished epoch',epoch,'for',label,'epsilon',epsilon,flush=True)
    del extras
    return {'kind':'SINGLE_PARTICLE_CHIRON_CONVERGENCE_NOT_PHYSICAL_VALIDATION',
            'plan_sha256':PLAN_SHA,'kernel_sha256_observed':KERNEL_SHA,'asteroid_sha256_observed':ASTEROID_SHA,
            'kernel_use_not_independently_traced':True,'label':label,'epsilon':epsilon,'adaptive_mode':2,
            'schedule':schedule,'simultaneous_massless_particles':1,
            'assist_version':assist.__version__,'rebound_version':rebound.__version__,'erfa_version':erfa.__version__,
            'coordinate':'heliocentric geometric ecliptic J2000 longitude degrees',
            'epoch_conversion':'geocentric ERFA dtdb approximation TT to TDB; historical validity not independently established',
            'epochs':rows,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Conditional integration of one current orbit fit, not a physical uncertainty bound or validated historical event.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('plan','kernel','asteroid','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--label',choices=LABELS,required=True);p.add_argument('--epsilon',choices=EPSILONS,required=True)
    p.add_argument('--schedule',choices=('checkpoints','direct'),required=True)
    args=p.parse_args()
    if args.output.exists():raise ValueError('output already exists')
    for name,digest in (('plan',PLAN_SHA),('kernel',KERNEL_SHA),('asteroid',ASTEROID_SHA)):
        if sha256_file(getattr(args,name)) != digest:raise ValueError(name+' digest mismatch')
    plan=json.loads(args.plan.read_bytes());select(plan,args.label)
    report=run(plan,args.kernel,args.asteroid,args.label,args.epsilon,args.schedule)
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:f.write(raw)
    print('report SHA-256',hashlib.sha256(raw).hexdigest(),flush=True)


if __name__=='__main__':main()
