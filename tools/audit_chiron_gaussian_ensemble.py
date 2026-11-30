#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit a pinned small Gaussian Chiron ensemble; not physical validation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics

from audit_compact_overlaps import pinned

HASHES = {'plan':'dc9b8037e79a92faca218ccc21d515283b5bf92042247f168316768461e1344f',
          'e19':'7e53f0cdcfc28a7f6e7fa7da9782dd4a1df8aa67e3ebc1ecc0d6c838f61c6341',
          'e21':'9a2143771115cff297580621c9113a62cfc1b78b9e1db819856754f156ee11f7',
          'e23':'105394a03b689ec607b81dbf7fc136db19392fbe71ab1bc02b0a280e4dc06c2b',
          'e25':'fabcc0d401277a76f22974e837f38ba49e2c931598dee78c66fea58308c50b47'}
EPOCHS = (2451544.5, 2341972.5, 1967233.5, 1721059.5)
LABELS = {'nominal'} | {f'draw{i:03d}' for i in range(64)}
MPC = '44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1'


def finite(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError('invalid numerical value')
    return x


def difference(a, b):
    return (finite(a)-finite(b)+180) % 360 - 180


def check_plan(plan):
    samples = plan.get('samples', [])
    if (plan.get('kind') != 'UNREVIEWED_GAUSSIAN_CHIRON_PLAN_NOT_PHYSICAL_CONFIDENCE'
            or plan.get('mpc_sha256') != MPC or plan.get('seed') != 20261201 or plan.get('draw_count') != 64
            or len(samples) != 65 or {s['label'] for s in samples} != LABELS
            or any(plan.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))):
        raise ValueError('invalid ensemble plan')
    for row in samples:
        if row['label'] != 'nominal':
            z = row.get('standard_normal')
            if not isinstance(z, list) or len(z) != 6:
                raise ValueError('invalid Gaussian draw')
            for value in z:
                finite(value)


def check_report(report, epsilon):
    if (report.get('kind') != 'GAUSSIAN_ORBIT_ENSEMBLE_NOT_HISTORICAL_VALIDATION'
            or report.get('plan_sha256') != HASHES['plan'] or report.get('epsilon') != epsilon
            or report.get('adaptive_mode') != 2 or report.get('simultaneous_massless_particles') != 65
            or report.get('coordinate') != 'heliocentric geometric ecliptic J2000 longitude degrees'
            or any(report.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))
            or [e.get('jd_tt') for e in report.get('epochs', [])] != list(EPOCHS)):
        raise ValueError('invalid ensemble report metadata')
    result = {}
    for row in report['epochs']:
        samples = row.get('samples', [])
        if len(samples) != 65 or {s['label'] for s in samples} != LABELS:
            raise ValueError('missing or duplicate ensemble sample')
        values = {s['label']: finite(s['longitude_deg']) for s in samples}
        if any(not 0 <= v < 360 for v in values.values()):
            raise ValueError('longitude outside range')
        result[row['jd_tt']] = values
    return result


def audit(plan, reports):
    check_plan(plan)
    values = {name: check_report(reports[name], epsilon)
              for name, epsilon in (('e19', 1e-19), ('e21', 1e-21), ('e23', 1e-23), ('e25', 1e-25))}
    samples = []
    for epoch in EPOCHS:
        baseline = values['e25'][epoch]
        spread = sorted(abs(difference(v, baseline['nominal'])) for k, v in baseline.items() if k != 'nominal')
        convergence = {}
        for left, right in (('e19', 'e21'), ('e21', 'e23'), ('e23', 'e25')):
            deltas = {key: abs(difference(values[left][epoch][key], values[right][epoch][key])) for key in LABELS}
            worst = max(sorted(deltas), key=deltas.get)
            convergence[left+'_'+right] = {'max_abs_degrees':deltas[worst], 'sample':worst}
        samples.append({'jd_tt':epoch, 'draw_count':64, 'median_abs_from_nominal_deg':statistics.median(spread),
                        'max_abs_from_nominal_deg':max(spread),
                        'draws_above_1_deg':sum(x > 1 for x in spread),
                        'draws_above_30_deg':sum(x > 30 for x in spread),
                        'draws_above_90_deg':sum(x > 90 for x in spread), 'convergence':convergence})
    return {'kind':'GAUSSIAN_DIAGNOSTIC_NOT_PHYSICAL_CONFIDENCE_OR_EVENT_VALIDATION',
            'input_sha256':HASHES, 'samples':samples, 'accuracy_verified':False,
            'coverage_certified':False, 'safe_to_import':False,
            'limitations':'64 seeded draws assume a Gaussian current KEP fit; model/observation systematics and non-gravitational effects are not characterized; numerical convergence can fail.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    payload = {name:json.loads(pinned(getattr(args,name),digest,2*1024*1024)) for name,digest in HASHES.items()}
    raw = (json.dumps(audit(payload['plan'], payload), indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('ensemble audit SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
