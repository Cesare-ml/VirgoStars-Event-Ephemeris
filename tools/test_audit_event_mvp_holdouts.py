# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Check the direct-obliquity convention and fixed-snapshot review rules."""

import math
import unittest

from audit_event_mvp_holdouts import AU_KM, SUN_RADIUS_KM, signed_arcsec, solar_geometry
from check_aspect_mvp_reference import J2000, direct_obliquity


class TtReviewTests(unittest.TestCase):
    def test_direct_obliquity_matches_published_j2000_value(self):
        arcsec = math.degrees(direct_obliquity(J2000)) * 3600
        self.assertAlmostEqual(arcsec, 84381.406, places=5)

    def test_direct_obliquity_at_the_historical_ingress(self):
        obliquity = math.degrees(direct_obliquity(1721371.7077291667))
        self.assertAlmostEqual(obliquity, 23.694916737946773, delta=1e-8)

    def test_limb_clearance_uses_center_distance_and_spherical_geometry(self):
        limb = math.degrees(math.asin(SUN_RADIUS_KM / AU_KM))
        self.assertAlmostEqual(solar_geometry((1, 359, 0), (10, 359, limb)), 0, places=8)
        self.assertLess(solar_geometry((1, 0, 0), (10, 0, limb / 2)), 0)
        self.assertGreater(solar_geometry((1, 0, 0), (10, 0, limb * 2)), 0)
        with self.assertRaises(ValueError):
            solar_geometry((1, 0, 0), (0.5, 0, 0))

    def test_signed_residual_is_continuous_across_zero_longitude(self):
        self.assertAlmostEqual(signed_arcsec(0.001, 359.999), 7.2, places=7)
        self.assertAlmostEqual(signed_arcsec(359.999, 0.001), -7.2, places=7)


if __name__ == "__main__":
    unittest.main()
