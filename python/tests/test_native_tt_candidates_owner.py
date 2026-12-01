# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Opt-in local research report test; no scientific certification is implied."""
import os
import unittest

from virgostars_events import TtCandidateReport


class LocalResearchScanTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("VSEPH_TT_CANDIDATES"), "optional local research scan")
    def test_local_research_scan(self):
        sha = "40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494"
        with TtCandidateReport.open(os.environ["VSEPH_TT_CANDIDATES"], expected_sha256=sha, allow_unreviewed=True) as report:
            rows=report.between_tt_jd(1721059.5, 2524958.5)["candidates"]
            self.assertEqual(len(rows), 660)
            self.assertEqual(rows[261]['candidate_index'], 261)
            self.assertEqual(rows[261]['solar_screen']['status'], 'solar_projection_needs_review')
            self.assertEqual(rows[0]['solar_screen']['status'], 'unreviewed_no_solar_flag')
            self.assertIs(rows[261]['solar_screen']['physical_occultation_verified'], False)
            filtered=report.between_tt_jd(2033492.4,2033492.5,target_degrees=120)['candidates']
            self.assertEqual(len(filtered),1)
            self.assertEqual(filtered[0]['candidate_index'],261)
            self.assertEqual(filtered[0]['solar_screen']['status'],'solar_projection_needs_review')
            self.assertEqual(len(report.between_tt_jd(2449000.0, 2449400.0, target_degrees=0)["candidates"]), 3)
        halfday = os.environ.get('VSEPH_TT_HALFDAY_CANDIDATES')
        if halfday:
            sha_half = '1701b51aeb97ba3d12fa2d2c4c0da4cafbcbbe4050d42973357b747b45b3ca15'
            with TtCandidateReport.open(halfday, expected_sha256=sha_half, allow_unreviewed=True) as report:
                rows = report.between_tt_jd(1721059.5, 2524958.5)['candidates']
                self.assertEqual(len(rows), 660)
                self.assertEqual(rows[261]['solar_screen']['status'], 'unavailable')
                self.assertIsNone(rows[261]['solar_screen']['evidence_sha256'])
