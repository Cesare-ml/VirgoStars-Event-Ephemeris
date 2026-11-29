# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic recovered-event audit regressions.
import unittest

from audit_recovered_horizons_samples import find_one, signed_residual_arcsec


class RecoveredAuditTests(unittest.TestCase):
    def test_source_match_requires_one_exact_event(self):
        row = {'elA': 'Moon', 'elB': 'Sun', 'aspetto': 'trigono',
               'dateEffettive': ['0000-01-03 14:31:38']}
        find_one([row], 'Moon', 'trigono', '0000-01-03 14:31:38')
        for rows in ([], [row, row]):
            with self.assertRaises(ValueError):
                find_one(rows, 'Moon', 'trigono', '0000-01-03 14:31:38')
        with self.assertRaises(ValueError):
            find_one([row], 'Moon', 'congiunzione', '0000-01-03 14:31:38')

    def test_oriented_trine_wraps_across_zero(self):
        self.assertAlmostEqual(signed_residual_arcsec(43.2753606 - 120, 283.2959011), -73.9458, places=5)


if __name__ == '__main__':
    unittest.main()
