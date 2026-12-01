# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Check committed research evidence identity and internal summaries."""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'docs' / 'evidence'
FILES = {
    'outer-tt-horizons-midpoints-2026-12-01.json': 'b93a9449ba884785fb369e188415599313dca280bf091c1b700dc10c18689404',
    'outer-tt-solar-case-2026-12-01.json': '9a7aa2841cf87f74df562c8464fd5ba4d821a7a4e63ee03811d6f4152022f4d0',
    'outer-tt-solar-refinement-2026-12-01.json': '6ec39816fc028eab9deff88e079057fd63beea7991023e79952e220625d5226f',
}


class EvidenceTests(unittest.TestCase):
    def test_planetary_crosscheck_hash_and_explicit_quarantine(self):
        raw = (ROOT / 'outer-tt-planetary-crosscheck-2026-12-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         'b81eda7567187fe165beff980eda289956955e5a48610f406f431b8c2c85c4fd')
        data = json.loads(raw)
        self.assertEqual(data['sample_count'], 660)
        self.assertEqual(data['solar_projection_not_outside_indices'], [261])
        self.assertEqual(data['virgostars_above_one_arcsec'], 0)
        self.assertEqual(data['horizons_above_one_arcsec'], 1)
        self.assertEqual(data['samples'][261]['review_status'], 'solar_projection_needs_review')
        self.assertEqual(data['samples'][0]['review_status'], 'unreviewed_no_solar_flag')
        for key in ('accuracy_verified', 'coverage_certified', 'safe_to_import'):
            self.assertIs(data[key], False)

    def test_hashes_and_cross_report_outlier(self):
        reports = []
        for name, digest in FILES.items():
            raw = (ROOT / name).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
            data = json.loads(raw)
            for key in ('accuracy_verified', 'coverage_certified', 'safe_to_import'):
                self.assertIs(data[key], False)
            reports.append(data)
        full, solar, refinement = reports
        above = [item for item in full['samples'] if abs(item['horizons_residual_arcsec']) > full['triage_arcsec']]
        self.assertEqual(len(full['samples']), 660)
        self.assertEqual(len(above), 1)
        self.assertEqual(above[0]['candidate_index'], 261)
        self.assertEqual(above[0]['jd_tt'], solar['samples'][2]['jd_tt'])
        self.assertEqual(above[0]['target_degrees'], refinement['target_degrees'])


if __name__ == '__main__':
    unittest.main()
