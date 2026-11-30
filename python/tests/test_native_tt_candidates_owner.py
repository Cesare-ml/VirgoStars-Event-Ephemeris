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
            self.assertEqual(len(report.between_tt_jd(1721059.5, 2524958.5)["candidates"]), 660)
            self.assertEqual(len(report.between_tt_jd(2449000.0, 2449400.0, target_degrees=0)["candidates"]), 3)
