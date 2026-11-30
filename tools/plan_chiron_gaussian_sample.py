#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Plan a small reproducible Gaussian orbit-fit diagnostic, not validation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import plan_chiron_covariance as base

SEED, DRAW_COUNT = 20261201, 64


def plan(payload, source_hash):
    verified = base.plan(payload, source_hash)
    item = payload[0]['mpc_orb'][0]
    kep = item['KEP']
    mean = [base.number(v) for v in kep['coefficient_values']]
    covariance = [[base.number(kep['covariance'][f'cov{min(i,j)}{max(i,j)}'])
                   for j in range(6)] for i in range(6)]
    factor = base.correlation_cholesky(covariance)
    rng = random.Random(SEED)
    samples = [verified['samples'][0]]
    for index in range(DRAW_COUNT):
        z = [rng.gauss(0.0, 1.0) for _ in range(6)]
        values = [mean[i] + sum(factor[i][j] * z[j] for j in range(6)) for i in range(6)]
        if not all(math.isfinite(x) for x in values) or values[0] <= 0 or not 0 <= values[1] < 1 or not 0 <= values[2] <= 180:
            raise ValueError('draw outside supported elliptic element range')
        label = f'draw{index:03d}'
        dynamic = dict(zip(base.NAMES, values))
        dynamic.update(ref_epoch=verified['reference_epoch_jd_tt'], orbit_ref='MPC Gaussian diagnostic',
                       author='VirgoStars diagnostic')
        target = {'type':'asteroid', 'num':2060, 'name':f'VSGaussian_{label}',
                  'physical_parameters':{k:item['magnitude_data'][k] for k in ('H', 'G')},
                  'dynamical_parameters':dynamic}
        samples.append({'label':label, 'standard_normal':z, 'target':target})
    return {'kind':'UNREVIEWED_GAUSSIAN_CHIRON_PLAN_NOT_PHYSICAL_CONFIDENCE',
            'mpc_sha256':source_hash, 'reference_epoch_jd_tt':verified['reference_epoch_jd_tt'],
            'seed':SEED, 'draw_count':DRAW_COUNT, 'python_version':sys.version.split()[0],
            'distribution':'assumed multivariate Gaussian in MPC KEP elements; excludes systematic error',
            'samples':samples, 'accuracy_verified':False, 'coverage_certified':False, 'safe_to_import':False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mpc-orbit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    with args.mpc_orbit.open('rb') as f:
        raw = f.read(2_097_153)
    digest = hashlib.sha256(raw).hexdigest()
    if len(raw) > 2_097_152 or digest != base.MPC_SHA256:
        raise ValueError('MPC orbit size or SHA-256 mismatch')
    out = (json.dumps(plan(json.loads(raw), digest), sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f:
        f.write(out)
    print('Gaussian diagnostic plan SHA-256', hashlib.sha256(out).hexdigest())


if __name__ == '__main__':
    main()
