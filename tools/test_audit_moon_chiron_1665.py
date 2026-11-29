# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): selected reference sample tests.
import unittest
from audit_moon_chiron_1665 import SAMPLES, compare


class MoonChironSamplesTests(unittest.TestCase):
    def test_selected_pairs_and_aspect_angles(self):
        source = {('Chiron', 'Moon', kind, time) for time, _, kind in SAMPLES}
        moon = {label: 0.0 for _, label, _ in SAMPLES}
        chiron = {SAMPLES[0][1]: 90.0, SAMPLES[1][1]: 300.0, SAMPLES[2][1]: 0.0}
        self.assertEqual([r['separation_minus_aspect_arcsec'] for r in compare(source, moon, chiron)], [0.0] * 3)
        source.remove(('Chiron', 'Moon', SAMPLES[0][2], SAMPLES[0][0]))
        with self.assertRaises(ValueError):
            compare(source, moon, chiron)

    def test_nonfinite_reference_is_rejected(self):
        source = {('Chiron', 'Moon', kind, time) for time, _, kind in SAMPLES}
        values = {label: 1.0 for _, label, _ in SAMPLES}
        values[SAMPLES[0][1]] = float('nan')
        with self.assertRaises(ValueError):
            compare(source, values, values)


if __name__ == '__main__':
    unittest.main()
