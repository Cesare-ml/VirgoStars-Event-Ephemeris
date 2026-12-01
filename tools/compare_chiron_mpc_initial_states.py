#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare two MPC representations in the same integrator; not validation."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from integrate_chiron_675_lighttime import MPC_SHA, read_state
from integrate_chiron_isolated import ASTEROID_SHA, KERNEL_SHA, rotate_ecliptic_to_equatorial, sha256_file

EPOCHS = (2461200.5, 2451544.5, 2341972.5, 1967601.5)
FORCES = {'SUN', 'PLANETS', 'ASTEROIDS', 'NON_GRAVITATIONAL', 'EARTH_HARMONICS', 'SUN_HARMONICS', 'GR_EIH'}


def elements(payload):
    read_state(payload)
    obj = payload[0]['mpc_orb'][0]
    data = obj['KEP']
    values = data['coefficient_values']
    if (data['coefficient_names'] != ['a', 'e', 'i', 'node', 'argperi', 'mean_anomaly']
            or not isinstance(values, list) or len(values) != 6
            or any(type(x) not in (int, float) or not math.isfinite(x) for x in values)
            or values[0] <= 0 or not 0 <= values[1] < 1
            or obj['non_grav_booleans']['non_gravs'] is not False):
        raise ValueError('invalid MPC KEP elements or nongravitational model')
    return values


def compare(car, kep):
    if (len(car) != 6 or len(kep) != 6
            or any(not math.isfinite(x) for x in (*car, *kep))):
        raise ValueError('invalid state')
    def lon(v):
        if v[0] == 0 and v[1] == 0:
            raise ValueError('undefined longitude')
        return math.degrees(math.atan2(v[1], v[0])) % 360
    return {'variant_minus_baseline_longitude_deg': (lon(kep) - lon(car) + 180) % 360 - 180,
            'position_difference_au': math.dist(car[:3], kep[:3]),
            'velocity_difference_au_per_day': math.dist(car[3:], kep[3:])}


def run(payload, kernel, asteroid, epsilon, experiment):
    import assist
    import erfa
    import rebound
    vals = elements(payload)
    ephem = assist.Ephem(str(kernel), str(asteroid))
    def tdb(jd):
        return jd - ephem.jd_ref + float(erfa.dtdb(ephem.jd_ref, jd - ephem.jd_ref, 0., 0., 0., 0.)) / 86400
    start = tdb(EPOCHS[0])
    sun = ephem.get_particle('sun', start)
    orbital = rebound.Simulation(); orbital.G = 1.; orbital.add(m=sun.m)
    a, e, inc, node, arg, anomaly = vals
    orbital.add(a=a, e=e, inc=math.radians(inc), Omega=math.radians(node),
                omega=math.radians(arg), M=math.radians(anomaly))
    p = orbital.particles[1]
    kep = (p.x, p.y, p.z, p.vx, p.vy, p.vz)
    car = read_state(payload)
    if experiment not in ('representation', 'asteroids'): raise ValueError('invalid experiment')
    states = {'baseline': car, 'variant': kep if experiment == 'representation' else car}
    # Separate simulations, same checkpoints: no shared adaptive timestep.
    sims = {}; callbacks = []
    for label, state in states.items():
        pos = rotate_ecliptic_to_equatorial(state[:3]); vel = rotate_ecliptic_to_equatorial(state[3:])
        sim = rebound.Simulation(); sim.integrator = 'ias15'; sim.t = start; sim.dt = -1
        sim.ri_ias15.epsilon = float(epsilon)
        sim.add(x=pos[0]+sun.x, y=pos[1]+sun.y, z=pos[2]+sun.z,
                vx=vel[0]+sun.vx, vy=vel[1]+sun.vy, vz=vel[2]+sun.vz)
        sim.N_active = 0
        callbacks.append(assist.Extras(sim, ephem)); sim.ri_ias15.adaptive_mode = 2
        expected = FORCES - {'ASTEROIDS'} if experiment == 'asteroids' and label == 'variant' else FORCES
        callbacks[-1].forces = sorted(expected)
        if set(callbacks[-1].forces) != expected or sim.ri_ias15.min_dt != 0:
            raise ValueError('unexpected forces or minimum timestep')
        sims[label] = sim
    rows = []
    angle = math.radians(84381.448 / 3600); c, s = math.cos(angle), math.sin(angle)
    for jd in EPOCHS:
        t = tdb(jd); sol = ephem.get_particle('sun', t); output = {}
        for label, sim in sims.items():
            if jd != EPOCHS[0]: sim.integrate(t, exact_finish_time=1)
            p = sim.particles[0]
            x, y, z = p.x-sol.x, p.y-sol.y, p.z-sol.z
            vx, vy, vz = p.vx-sol.vx, p.vy-sol.vy, p.vz-sol.vz
            output[label] = (x, c*y+s*z, -s*y+c*z, vx, c*vy+s*vz, -s*vy+c*vz)
        rows.append({'jd_tt': jd, **compare(output['baseline'], output['variant'])})
        print('finished epoch', jd, 'epsilon', epsilon, flush=True)
    kind = ('MPC_CHIRON_INITIAL_REPRESENTATION_SENSITIVITY_NOT_VALIDATION'
            if experiment == 'representation' else 'MPC_CHIRON_ASTEROID_FORCE_SENSITIVITY_NOT_VALIDATION')
    return {'kind': kind,
            'mpc_sha256': MPC_SHA, 'kernel_sha256_observed': KERNEL_SHA,
            'asteroid_sha256_observed': ASTEROID_SHA, 'kernel_use_not_independently_traced': True,
            'epsilon': epsilon, 'adaptive_mode': 2, 'independent_simulations': True,
            'experiment': experiment, 'baseline': 'CAR with all listed forces',
            'variant': 'KEP with all listed forces' if experiment == 'representation' else 'CAR without asteroid perturbations',
            'baseline_forces': sorted(FORCES),
            'variant_forces': sorted(FORCES - {'ASTEROIDS'} if experiment == 'asteroids' else FORCES),
            'assist_version': assist.__version__, 'rebound_version': rebound.__version__, 'erfa_version': erfa.__version__,
            'coordinate': 'heliocentric geometric ecliptic J2000, degrees and au; velocity au/day',
            'time_conversion': 'geocentric ERFA dtdb approximation TT to TDB; historical validity not independently established',
            'epochs': rows, 'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'Controlled local comparison with fixed checkpoints; not an event, independent orbit validation, or uncertainty bound.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mpc', 'kernel', 'asteroid', 'output'): parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--epsilon', choices=('1e-21', '1e-25'), required=True)
    parser.add_argument('--experiment', choices=('representation', 'asteroids'), required=True)
    args = parser.parse_args()
    if args.output.exists(): raise ValueError('output already exists')
    for name, digest in (('mpc', MPC_SHA), ('kernel', KERNEL_SHA), ('asteroid', ASTEROID_SHA)):
        if sha256_file(getattr(args, name)) != digest: raise ValueError(name+' digest mismatch')
    payload = json.loads(args.mpc.read_bytes()); elements(payload)
    raw = (json.dumps(run(payload, args.kernel, args.asteroid, args.epsilon, args.experiment), sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f: f.write(raw)
    print('report SHA-256', hashlib.sha256(raw).hexdigest(), flush=True)


if __name__ == '__main__': main()
