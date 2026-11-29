# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic source and reference comparison tests.
import unittest
from audit_1700_mars_pluto import SAMPLES, compare


class MarsPlutoAuditTests(unittest.TestCase):
    def test_source_presence_and_signed_orientation(self):
        old = {('Mars', 'Pluto', 'quadrato', time) for source, time, _ in SAMPLES if source == 'old'}
        new = {('Mars', 'Pluto', 'quadrato', time) for source, time, _ in SAMPLES if source == 'new'}
        mars = {label: 359.999 for _, _, label in SAMPLES}
        pluto = {label: 270 for _, _, label in SAMPLES}
        found = compare(old, new, mars, pluto)
        self.assertEqual(len(found), 4)
        self.assertAlmostEqual(found[0]['mars_minus_pluto_minus_90_arcsec'], -3.6)
        with self.assertRaises(ValueError):
            compare(set(), new, mars, pluto)
        with self.assertRaises(KeyError):
            compare(old, new, {}, pluto)


if __name__ == '__main__':
    unittest.main()
