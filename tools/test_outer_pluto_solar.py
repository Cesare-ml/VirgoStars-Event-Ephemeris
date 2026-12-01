# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic corruption checks and committed evidence/sidecar reproduction."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import audit_outer_pluto_solar as audit
import export_outer_pluto_solar_screen as export
from test_audit_outer_pluto_tt import fixture

ROOT = Path(__file__).resolve().parents[1]


class SolarAuditTests(unittest.TestCase):
    def test_committed_screen_is_derived_from_pinned_evidence(self):
        for pair, evidence_hash in export.EVIDENCE.items():
            raw = (ROOT / 'docs' / 'evidence' / f'outer-tt-{pair}-solar-audit-2026-12-01.json').read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), evidence_hash)
            screen = export.encode(export.derive(pair, json.loads(raw)))
            self.assertEqual(screen, (ROOT / 'crates' / 'events-rust' / 'data' / f'outer-tt-{pair}-solar-screen.json').read_bytes())
            broken = json.loads(raw); broken['coverage_certified'] = True
            with self.assertRaises(ValueError): export.derive(pair, broken)

    def test_synthetic_geometry_and_rejected_tampering(self):
        pair = 'uranus-pluto'
        report = fixture(pair, 1)
        _, _, scan_hash, probe_hash = audit.PAIRS[pair]
        sun = {'longitude_deg': 0, 'latitude_deg': 0, 'distance_au': 1}
        first = {'longitude_deg': 0.04, 'latitude_deg': 0, 'distance_au': 20}
        pluto = {'longitude_deg': 100, 'latitude_deg': 0, 'distance_au': 30}
        def proj(body):
            status, sep, radius, limb = audit.projection(sun, body)
            return {'status': status, 'separation_degrees': sep, 'apparent_solar_radius_degrees': radius, 'limb_offset_arcsec': limb}
        rows = []
        for i, c in enumerate(report['candidates']):
            jd = float(f"{(c['start_jd_tt'] + c['end_jd_tt']) / 2:.8f}")
            residual = ((first['longitude_deg'] - pluto['longitude_deg'] - c['target_degrees'] + 180) % 360 - 180) * 3600
            rows.append({'candidate_index': i, 'jd_tt': jd, 'jd_tdb': jd, 'target_degrees': c['target_degrees'],
                         'positions': {'Sun': sun, 'UranusBarycenter': first, 'PlutoBarycenter': pluto},
                         'residual_arcsec': residual, 'solar_projection': {'first': proj(first), 'second': proj(pluto)}})
        probe = {'kind': 'UNREVIEWED_OUTER_PLUTO_SOLAR_MIDPOINT_PROBE', 'pair': pair, 'time_scale': 'TT',
                 'input_scan_sha256': scan_hash, 'kernel_sha256_observed': audit.KERNEL,
                 'wrapper_sha256_observed': audit.WRAPPER, 'native_sha256_observed': audit.NATIVE,
                 'source_revision_self_reported': audit.REVISION, 'native_build_attested': False,
                 'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False, 'samples': rows}
        with patch.dict(audit.PAIRS, {pair: ('UranusBarycenter', len(rows), scan_hash, probe_hash)}):
            result = audit.audit(pair, report, probe)
            self.assertEqual(result['flagged_indices'], list(range(len(rows))))
            self.assertIs(result['safe_to_import'], False)
            for change in ('status', 'epoch', 'pair'):
                damaged = copy.deepcopy(probe)
                if change == 'status': damaged['samples'][0]['solar_projection']['first']['status'] = 'outside_apparent_disk'
                if change == 'epoch': damaged['samples'][0]['jd_tt'] += 1
                if change == 'pair': damaged['pair'] = 'neptune-pluto'
                with self.subTest(change=change), self.assertRaises(ValueError): audit.audit(pair, report, damaged)


if __name__ == '__main__':
    unittest.main()
