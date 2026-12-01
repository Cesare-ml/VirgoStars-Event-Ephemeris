# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic sign-bracket audit; no network or astronomy validation."""
import unittest

import audit_outer_tt_solar_refinement as check


def reference(body, epochs, longitudes):
    label = 'Uranus Barycenter (7)' if body == 'uranus' else 'Neptune Barycenter (8)'
    rows = '\n'.join(f'{jd:.8f}, , , {lon:.7f}, 0.0,' for jd, lon in zip(epochs, longitudes))
    return {'signature': {'source': 'NASA/JPL Horizons API'}, 'result':
            f'Target body name: {label} {{source: DE441}}\nCenter body name: Earth (399)\n'
            f'Center-site name: GEOCENTRIC\nJDTT ObsEcLon\n$$SOE\n{rows}\n$$EOE\n'}


class SolarRefinementTests(unittest.TestCase):
    def test_strict_sign_change_bracket(self):
        epochs = [1722000.0, 1722000.5, 1722001.0]
        u = reference('uranus', epochs, [59.99, 60.01, 60.02])
        n = reference('neptune', epochs, [300, 300, 300])
        rows, (lo, hi) = check.bracket(epochs, u, n)
        self.assertEqual(len(rows), 3)
        self.assertEqual((lo['jd_tt'], hi['jd_tt']), tuple(epochs[:2]))
        self.assertLess(lo['residual_arcsec'], 0)
        self.assertGreater(hi['residual_arcsec'], 0)

    def test_rejects_missing_exact_zero_and_wrapped_jumps(self):
        epochs = [1722000.0, 1722000.5, 1722001.0]
        n = reference('neptune', epochs, [300, 300, 300])
        for longitudes in ([59.99, 60.0, 60.01], [239.9, 240.1, 240.2], [59.99, 59.98, 59.97]):
            with self.subTest(values=longitudes), self.assertRaises(ValueError):
                check.bracket(epochs, reference('uranus', epochs, longitudes), n)
        with self.assertRaises(ValueError):
            check.bracket(epochs, reference('uranus', epochs[:2], [59, 61]), n)


if __name__ == '__main__':
    unittest.main()
