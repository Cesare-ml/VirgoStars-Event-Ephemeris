# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic tests of selected sample comparisons.
import unittest
from audit_uranus_chiron_1665 import SAMPLES, compare


class UranusChironSamplesTests(unittest.TestCase):
    def test_requires_each_identity_and_reports_circular_residual(self):
        source = {('Chiron', 'Uranus', 'congiunzione', time) for time, _ in SAMPLES}
        u = {label: 359.0 for _, label in SAMPLES}
        c = {label: 1.0 for _, label in SAMPLES}
        self.assertEqual([r['chiron_minus_uranus_arcsec'] for r in compare(source, u, c)], [7200.0] * 3)
        source.pop()
        with self.assertRaises(ValueError):
            compare(source, u, c)

    def test_rejects_missing_and_nonfinite_reference(self):
        source = {('Chiron', 'Uranus', 'congiunzione', time) for time, _ in SAMPLES}
        values = {label: 1.0 for _, label in SAMPLES}
        missing = dict(values)
        missing.pop(SAMPLES[0][1])
        with self.assertRaises(KeyError):
            compare(source, values, missing)
        values[SAMPLES[0][1]] = float('nan')
        with self.assertRaises(ValueError):
            compare(source, values, values)


if __name__ == '__main__':
    unittest.main()
