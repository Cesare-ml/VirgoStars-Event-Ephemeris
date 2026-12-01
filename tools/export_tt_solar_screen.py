#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Derive a compact, explicitly unreviewed midpoint-screening sidecar."""
import argparse
import hashlib
import json
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json

SCAN = '40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494'
EVIDENCE = 'b81eda7567187fe165beff980eda289956955e5a48610f406f431b8c2c85c4fd'


def derive(data):
    if (data.get('kind') != 'UNREVIEWED_PLANETARY_TT_CROSS_IMPLEMENTATION_DIAGNOSTIC'
            or data.get('time_scale') != 'TT' or data.get('sample_count') != 660
            or data.get('limb_guard_arcsec') != 30 or data.get('input_sha256', {}).get('daily') != SCAN
            or any(data.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))
            or len(data.get('samples', [])) != 660):
        raise ValueError('invalid evidence metadata')
    flagged = []
    for i, row in enumerate(data['samples']):
        if row.get('candidate_index') != i:
            raise ValueError('invalid candidate ordering')
        statuses = [row.get('uranus_solar_status'), row.get('neptune_solar_status')]
        allowed = ('outside_apparent_disk', 'inside_apparent_disk', 'near_apparent_limb', 'not_certainly_behind_sun')
        if any(s not in allowed for s in statuses):
            raise ValueError('invalid solar projection')
        expected = 'unreviewed_no_solar_flag' if statuses == ['outside_apparent_disk'] * 2 else 'solar_projection_needs_review'
        if row.get('review_status') != expected:
            raise ValueError('inconsistent review status')
        if expected == 'solar_projection_needs_review':
            flagged.append(i)
    if flagged != data.get('solar_projection_not_outside_indices'):
        raise ValueError('inconsistent flagged indices')
    return {'kind':'UNREVIEWED_SOLAR_MIDPOINT_SCREEN', 'scan_sha256':SCAN,
            'evidence_sha256':EVIDENCE, 'candidate_count':660, 'flagged_indices':flagged,
            'limb_guard_arcsec':30, 'scope':'candidate_midpoint', 'accuracy_verified':False,
            'coverage_certified':False, 'safe_to_import':False}


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    raw=encode(derive(strict_json(pinned(args.evidence,EVIDENCE,8*1024*1024))))
    with args.output.open('xb') as output:output.write(raw)
    print('SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    main()
