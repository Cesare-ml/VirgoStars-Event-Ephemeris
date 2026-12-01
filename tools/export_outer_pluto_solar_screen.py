#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Derive a compact, explicitly unreviewed digest-bound midpoint screen."""
import argparse
import hashlib
import json
from pathlib import Path
from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json
from audit_outer_pluto_solar import PAIRS

EVIDENCE = {
    'uranus-pluto': '4f4e6ac9919b9eabbffc4ba421676723b805a68e2c4acfb14c149678b9628970',
    'neptune-pluto': 'e49149f7be616750f2ea6a19b947540bc97d51267050f010323805c5d9f26333',
}


def derive(pair, data):
    _, count, scan_hash, probe_hash = PAIRS[pair]
    indices = data.get('flagged_indices')
    if (data.get('kind') != 'UNREVIEWED_OUTER_PLUTO_SOLAR_MIDPOINT_AUDIT'
            or data.get('pair') != pair or data.get('time_scale') != 'TT'
            or data.get('scan_sha256') != scan_hash or data.get('probe_sha256') != probe_hash
            or data.get('candidate_count') != count or data.get('limb_guard_arcsec') != 30
            or data.get('scope') != 'candidate_midpoint' or not isinstance(indices, list)
            or any(type(i) is not int or not 0 <= i < count for i in indices)
            or any(a >= b for a, b in zip(indices, indices[1:]))
            or any(data.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))):
        raise ValueError('invalid solar audit')
    return {'kind': 'UNREVIEWED_SOLAR_MIDPOINT_SCREEN', 'scan_sha256': scan_hash,
            'evidence_sha256': EVIDENCE[pair], 'candidate_count': count, 'flagged_indices': indices,
            'limb_guard_arcsec': 30, 'scope': 'candidate_midpoint', 'accuracy_verified': False,
            'coverage_certified': False, 'safe_to_import': False}


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pair', choices=PAIRS, required=True)
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    data = strict_json(pinned(args.evidence, EVIDENCE[args.pair], 1024 * 1024))
    raw = encode(derive(args.pair, data))
    with args.output.open('xb') as f:
        f.write(raw)
    print('screen SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
