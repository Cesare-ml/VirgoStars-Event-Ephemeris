#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare pinned TT candidate scans and preselect a reference sample."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_aspect_observation_matrix import days_before_year
from audit_compact_overlaps import pinned

HASHES = {'daily': '40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494',
          'halfday': '1701b51aeb97ba3d12fa2d2c4c0da4cafbcbbe4050d42973357b747b45b3ca15'}
KERNEL = '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da'
TARGETS = (0, 60, 90, 120, 180, 240, 270, 300)
BANDS = ((0, 440), (440, 880), (880, 1320), (1320, 1760), (1760, 2201))
START, END = 1721059.5, 2524958.5


def year_jd(year):
    return 1721059.5 + days_before_year(year)


def validate(report, step):
    if (report.get('kind') != 'UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS'
            or report.get('start_jd_tt') != START or report.get('end_jd_tt') != END
            or report.get('step_days') != step or report.get('time_scale') != 'TT'
            or type(report.get('step_days')) not in (int, float)
            or report.get('frame') != 'Swiss apparent geocentric true ecliptic of date'
            or report.get('targets') != 'DE441 Uranus and Neptune system barycenters'
            or report.get('kernel_sha256_observed') != KERNEL or report.get('swiss_version') != '2.09.03'
            or report.get('flags') != 'SEFLG_JPLEPH | SEFLG_SPEED'
            or report.get('file_use_not_independently_verified') is not True
            or any(report.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))
            or report.get('exact_zero_samples') != 0 or not isinstance(report.get('candidates'), list)):
        raise ValueError('unexpected scan metadata')
    previous = None
    for row in report['candidates']:
        target, lo, hi, a, b = (row[k] for k in ('target_degrees', 'start_jd_tt', 'end_jd_tt',
                                                 'start_residual_degrees', 'end_residual_degrees'))
        if (type(target) is not int or target not in TARGETS or any(isinstance(v, bool) or not isinstance(v, (int, float))
                or not math.isfinite(v) for v in (lo, hi, a, b))
                or not START <= lo < hi <= END or (hi-lo)*86400 > 1.001
                or a*b >= 0 or abs(a-b) >= 180 or (previous is not None and (lo, target) <= previous)):
            raise ValueError('invalid candidate bracket')
        previous = (lo, target)
    return report['candidates']


def select(candidates):
    indices = set()
    for first, last in BANDS:
        for target in TARGETS:
            found = next((i for i, row in enumerate(candidates) if row['target_degrees'] == target
                          and year_jd(first) <= row['start_jd_tt'] < year_jd(last)), None)
            if found is None:
                raise ValueError('missing stratified target/era')
            indices.add(found)
    control = [i for i, row in enumerate(candidates) if row['target_degrees'] == 0
               and year_jd(1993) <= row['start_jd_tt'] < year_jd(1994)]
    if len(control) != 3:
        raise ValueError('expected three 1993 control brackets')
    indices.update(control)
    samples = []
    for i in sorted(indices):
        row = candidates[i]
        jd = float(f"{(row['start_jd_tt'] + row['end_jd_tt']) / 2:.8f}")
        if not row['start_jd_tt'] <= jd <= row['end_jd_tt']:
            raise ValueError('rounded sample outside bracket')
        samples.append({'candidate_index': i, 'target_degrees': row['target_degrees'], 'jd_tt': jd})
    if len(samples) != 43 or len({r['jd_tt'] for r in samples}) != len(samples):
        raise ValueError('unexpected sample count or duplicate time')
    return samples


def audit(daily, halfday):
    a, b = validate(daily, 1), validate(halfday, 0.5)
    if len(a) != len(b):
        raise ValueError('scan candidate count mismatch')
    for left, right in zip(a, b):
        if (left['target_degrees'] != right['target_degrees']
                or left['start_jd_tt'] > right['end_jd_tt']
                or right['start_jd_tt'] > left['end_jd_tt']):
            raise ValueError('nonoverlapping scan brackets')
    counts = {str(target): sum(row['target_degrees'] == target for row in a) for target in TARGETS}
    return {'kind': 'UNREVIEWED_TT_SCAN_COMPARISON_AND_REFERENCE_PLAN', 'input_sha256': HASHES,
            'time_scale': 'TT', 'scan_candidate_count': len(a), 'target_counts': counts,
            'reference_sample': select(a), 'reference_triage_arcsec': 1.0,
            'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'limitations': 'Same-provider sampling does not establish completeness; reference threshold is exploratory, not a physical uncertainty bound.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--daily', type=Path, required=True)
    p.add_argument('--halfday', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    data = {name: json.loads(pinned(getattr(args, name), digest, 2 * 1024 * 1024)) for name, digest in HASHES.items()}
    raw = (json.dumps(audit(data['daily'], data['halfday']), indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('comparison and plan SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
