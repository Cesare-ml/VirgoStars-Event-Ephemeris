#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Local MPC-state Chiron integration with heliocentric light-time diagnostic.

Research only. The caller supplies separately installed ASSIST/REBOUND/ERFA
and local kernels. This does not compute or validate an aspect event.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from integrate_chiron_isolated import ASTEROID_SHA,KERNEL_SHA,rotate_ecliptic_to_equatorial,sha256_file

MPC_SHA='44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1'
EPOCHS=(2461200.5,2451544.5,2341972.5,1967601.5)
C_AU_DAY=299792.458*86400/149597870.7


def read_state(payload):
    if not isinstance(payload,list) or len(payload)!=2 or payload[1]!=200:
        raise ValueError('invalid MPC response envelope')
    obj=payload[0]['mpc_orb'][0]
    epoch=obj['epoch_data']['epoch']
    state=obj['CAR']['coefficient_values']
    if (type(epoch) not in (int,float) or epoch+2400000.5!=EPOCHS[0]
            or not isinstance(state,list) or len(state)!=6
            or any(type(x) not in (int,float) or not math.isfinite(x) for x in state)):
        raise ValueError('invalid MPC epoch or Cartesian state')
    return state


def ecliptic_longitude(vector):
    x,y,z=vector
    c=math.cos(math.radians(84381.448/3600));s=math.sin(math.radians(84381.448/3600))
    yy=c*y+s*z
    if not all(math.isfinite(v) for v in (x,y,z,yy)) or (x==0 and yy==0):raise ValueError('invalid vector')
    return math.degrees(math.atan2(yy,x))%360


def run(payload,kernel,asteroid,epsilon):
    import assist
    import erfa
    import rebound
    state=read_state(payload);ephem=assist.Ephem(str(kernel),str(asteroid))
    def rel_tdb(jd):return jd-ephem.jd_ref+float(erfa.dtdb(ephem.jd_ref,jd-ephem.jd_ref,0.,0.,0.,0.))/86400
    t0=rel_tdb(EPOCHS[0]);sun=ephem.get_particle('sun',t0)
    pos=rotate_ecliptic_to_equatorial(state[:3]);vel=rotate_ecliptic_to_equatorial(state[3:])
    sim=rebound.Simulation();sim.integrator='ias15';sim.t=t0;sim.dt=-1;sim.ri_ias15.epsilon=float(epsilon)
    sim.add(x=pos[0]+sun.x,y=pos[1]+sun.y,z=pos[2]+sun.z,vx=vel[0]+sun.vx,vy=vel[1]+sun.vy,vz=vel[2]+sun.vz)
    sim.N_active=0;extras=assist.Extras(sim,ephem);sim.ri_ias15.adaptive_mode=2
    expected={'SUN','PLANETS','ASTEROIDS','NON_GRAVITATIONAL','EARTH_HARMONICS','SUN_HARMONICS','GR_EIH'}
    if set(extras.forces)!=expected or sim.ri_ias15.min_dt!=0:raise ValueError('unexpected forces or minimum timestep')
    rows=[]
    for epoch in EPOCHS:
        obs=rel_tdb(epoch);sim.integrate(obs,exact_finish_time=1);sol=ephem.get_particle('sun',obs);p=sim.particles[0]
        delay=math.dist((p.x,p.y,p.z),(sol.x,sol.y,sol.z))/C_AU_DAY
        for iteration in range(8):
            sim.integrate(obs-delay,exact_finish_time=1);p=sim.particles[0]
            vector=(p.x-sol.x,p.y-sol.y,p.z-sol.z);newdelay=math.hypot(*vector)/C_AU_DAY
            if not math.isfinite(newdelay) or newdelay<=0:raise ValueError('invalid light time')
            if abs(delay-newdelay)<1e-12:break
            delay=newdelay
        else:raise ValueError('light-time iteration did not converge')
        rows.append({'jd_tt':epoch,'jd_tdb_reception':obs+ephem.jd_ref,'light_time_days':newdelay,
                     'light_time_iterations':iteration+1,'longitude_deg':ecliptic_longitude(vector)})
        print('finished epoch',epoch,'epsilon',epsilon,flush=True)
    del extras
    return {'kind':'MPC_CHIRON_HELIOCENTRIC_LIGHTTIME_NOT_VALIDATION','mpc_sha256':MPC_SHA,
            'kernel_sha256_observed':KERNEL_SHA,'asteroid_sha256_observed':ASTEROID_SHA,
            'kernel_use_not_independently_traced':True,'epsilon':epsilon,'adaptive_mode':2,
            'assist_version':assist.__version__,'rebound_version':rebound.__version__,'erfa_version':erfa.__version__,
            'coordinate':'heliocentric astrometric ecliptic J2000 longitude degrees',
            'observer':'Sun reception; Chiron emission; iterative one-way light time without deflection or aberration',
            'time_conversion':'geocentric ERFA dtdb approximation TT to TDB; historical validity not independently established',
            'epochs':rows,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'One MPC orbit and force model; fitting, numerical, correction and physical uncertainties not determined; not an event or certified Chiron ephemeris.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('mpc','kernel','asteroid','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--epsilon',choices=('1e-21','1e-25'),required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('output already exists')
    for name,digest in (('mpc',MPC_SHA),('kernel',KERNEL_SHA),('asteroid',ASTEROID_SHA)):
        if sha256_file(getattr(a,name))!=digest:raise ValueError(name+' digest mismatch')
    payload=json.loads(a.mpc.read_bytes());read_state(payload)
    raw=(json.dumps(run(payload,a.kernel,a.asteroid,a.epsilon),indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with a.output.open('xb') as f:f.write(raw)
    print('report SHA-256',hashlib.sha256(raw).hexdigest(),flush=True)


if __name__=='__main__':main()
