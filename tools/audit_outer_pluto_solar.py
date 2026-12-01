#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Independently recompute the geometry in pinned local midpoint probes."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json
from audit_outer_pluto_tt import KERNEL, validate
from audit_planetary_tt_probe import check_projection, projection

PAIRS = {
    'uranus-pluto': ('UranusBarycenter', 634, '0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10',
                     '635101d5a58396361770376448a9dcb743ff08272702bd8e993549dcf5ed02ac'),
    'neptune-pluto': ('NeptuneBarycenter', 584, 'fc4e58c61aa2702005e1dfcb580256d1250d3c31faf100e7ad8d1d999eade498',
                      '01bcd1658f62f65f60ec1dbe3722a750996c2d38e8fcbb0ae5aab3c1543f6d45'),
}
WRAPPER = '5b0129b04876bfd18d214eb22862409ec71269250701980f4d359a476c1a46cc'
NATIVE = '8b61d4c2784e250b83b41cd775f1a798cad7a05141e4038c638b82031d30759a'
REVISION = 'f7df96fa600d4c14f9bae8ee812f91757b777aa1'


def audit(pair, report, probe):
    first, count, scan_hash, probe_hash = PAIRS[pair]
    candidates = validate(report, pair, 1)
    if (probe.get('kind') != 'UNREVIEWED_OUTER_PLUTO_SOLAR_MIDPOINT_PROBE'
            or probe.get('pair') != pair or probe.get('time_scale') != 'TT'
            or probe.get('input_scan_sha256') != scan_hash or probe.get('kernel_sha256_observed') != KERNEL
            or probe.get('wrapper_sha256_observed') != WRAPPER or probe.get('native_sha256_observed') != NATIVE
            or probe.get('source_revision_self_reported') != REVISION or probe.get('native_build_attested') is not False
            or any(probe.get(key) is not False for key in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))
            or not isinstance(probe.get('samples'), list) or len(probe['samples']) != count or len(candidates) != count):
        raise ValueError('invalid probe metadata')
    flagged, minimum = [], None
    for i, (row, candidate) in enumerate(zip(probe['samples'], candidates)):
        jd = float(f"{(candidate['start_jd_tt'] + candidate['end_jd_tt']) / 2:.8f}")
        if (row.get('candidate_index') != i or row.get('jd_tt') != jd
                or not candidate['start_jd_tt'] <= jd <= candidate['end_jd_tt']
                or row.get('target_degrees') != candidate['target_degrees']
                or type(row.get('jd_tdb')) not in (int, float) or not math.isfinite(row['jd_tdb'])
                or abs(row['jd_tdb'] - jd) > 0.0001):
            raise ValueError('candidate identity or epoch mismatch')
        positions = row['positions']
        if set(positions) != {'Sun', first, 'PlutoBarycenter'}:
            raise ValueError('body identity mismatch')
        for key, name in (('first', first), ('second', 'PlutoBarycenter')):
            computed = projection(positions['Sun'], positions[name])
            check_projection(row['solar_projection'][key], computed)
            if computed[0] != 'outside_apparent_disk':
                flagged.append(i)
            item = (computed[3], i, key)
            if minimum is None or item < minimum:
                minimum = item
        residual = ((positions[first]['longitude_deg'] - positions['PlutoBarycenter']['longitude_deg']
                     - candidate['target_degrees'] + 180) % 360 - 180) * 3600
        if (type(row.get('residual_arcsec')) not in (int, float) or not math.isfinite(row['residual_arcsec'])
                or abs(residual - row['residual_arcsec']) > 1e-6):
            raise ValueError('invalid angular residual')
    return {'kind': 'UNREVIEWED_OUTER_PLUTO_SOLAR_MIDPOINT_AUDIT', 'pair': pair, 'time_scale': 'TT',
            'scan_sha256': scan_hash, 'probe_sha256': probe_hash, 'candidate_count': count,
            'flagged_indices': sorted(set(flagged)), 'minimum_limb_offset_arcsec': minimum[0],
            'minimum_candidate_index': minimum[1], 'minimum_body': minimum[2], 'limb_guard_arcsec': 30,
            'scope': 'candidate_midpoint', 'accuracy_verified': False, 'coverage_certified': False,
            'safe_to_import': False,
            'limitations': 'Midpoint only; shared DE441; nominal radius and heuristic guard; no physical occultation or event-time uncertainty.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pair', choices=PAIRS, required=True)
    p.add_argument('--scan', type=Path, required=True)
    p.add_argument('--probe', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    _, _, scan_hash, probe_hash = PAIRS[args.pair]
    report = strict_json(pinned(args.scan, scan_hash, 2 * 1024 * 1024))
    probe = strict_json(pinned(args.probe, probe_hash, 8 * 1024 * 1024))
    raw = (json.dumps(audit(args.pair, report, probe), sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('audit SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
