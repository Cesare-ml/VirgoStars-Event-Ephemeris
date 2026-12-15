# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars. See LICENSE and NOTICE.
"""Public invariants and synthetic controls for the three TE02 peak diagnostics."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from audit_solar_peak_resolution import (
    CASES, GRID, REVIEW, REVIEW_SHA, TABLE_SHA, dates_for, digest,
    independent, maximum_interval, measure, original,
)


class SolarPeakTests(unittest.TestCase):
    def test_receipt_repeats_raw_failures_without_claiming_coverage(self):
        review = json.loads(REVIEW.read_bytes())
        result = json.loads((REVIEW.parent / "solar-peak-resolution-te02.json").read_bytes())
        self.assertEqual(digest(REVIEW), REVIEW_SHA)
        self.assertEqual(result["original_review_sha256"], REVIEW_SHA)
        self.assertEqual(result["horizons_numeric_sha256"], TABLE_SHA)
        self.assertIs(result["historical_response_bytes_match"], True)
        for name in ("Sun", "Mars", "Uranus"):
            self.assertEqual(result["horizons_response_sha256"][name], review["horizons_response_sha256"][name])
        self.assertIsNone(result["scientific_signoff"])
        for flag in ("accuracy_verified", "coverage_certified", "safe_to_import"):
            self.assertIs(result[flag], False)
        self.assertEqual(result["raw_horizons_outside_limits"], 3)
        self.assertEqual(result["independent_within_limits"], 3)
        self.assertEqual([row["occulted_stencil_points"] for row in result["samples"]], [3, 9, 3])
        holdouts = [row for row in review["samples"] if row["family"] == "speed_peak"]
        for (_, name), before, after in zip(CASES, holdouts, result["samples"], strict=True):
            self.assertEqual(after["body"], name)
            self.assertEqual(after["midpoint_jd_tt"], before["midpoint_jd_tt"])
            self.assertEqual(after["solar_review_status"], "horizons_outside_limits")
            for key, value in after["horizons"].items():
                self.assertEqual(before[key], value)
            for label, accepted in (("independent", True), ("swiss_replay", True), ("horizons", False),
                                    ("swiss_no_deflection_inside_disk", False)):
                check = after[label]
                a, _, b = check["reference_acceleration_degrees_per_day_squared"]
                self.assertEqual(check["max_margin_seconds"], 1800)
                self.assertIs(check["within_limits"], accepted)
                self.assertIs(a > 0 > b and check["speed_error_degrees_per_day"] <= 0.0002, accepted)
            self.assertLess(after["max_abs_switched_sun_relative_residual_arcsec"], 0.009)
            self.assertGreater(after["min_abs_occulted_sun_relative_residual_arcsec"], 0.48)
            self.assertLess(abs(after["control_minus_horizons_speed_degrees_per_day"]), 3.5e-7)

    def test_public_epoch_reconstruction_and_refreshed_table_guard(self):
        samples = json.loads(REVIEW.read_bytes())["samples"]
        observed = {body: len(dates_for(body, samples)) for body in ("Sun", "Mars", "Uranus")}
        self.assertEqual(observed, {"Sun": 80, "Mars": 22, "Uranus": 51})

        def changed(directory, name, dates):
            return {date: (1.0, 0.0, 0.0) for date in dates}, {}

        with patch("audit_solar_peak_resolution.fetch", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "numerical data changed"):
                original(Path.cwd(), refresh=True)

    def test_positive_peak_across_zero_longitude(self):
        positions = []
        for seconds in (-1800, 0, 1800):
            for i in range(-2, 3):
                t = seconds / 86400 + i / 2
                positions.append((0.2 * t - 0.01 * t**3) % 360)
        result = measure(positions, 0.2)
        self.assertTrue(result["within_limits"])
        self.assertAlmostEqual(result["reference_speed_degrees_per_day"], 0.2, places=10)
        self.assertFalse(measure(positions, 0.20021)["within_limits"])
        self.assertFalse(measure(list(reversed(positions)), -0.2)["within_limits"])
        for invalid in (positions[:-1], positions + [0], [float("nan")] * 15, [360] * 15):
            with self.assertRaises(ValueError):
                measure(invalid, 0.2)

    def test_grid_rejects_missing_ambiguous_or_nonfinite_crossing(self):
        values = [-second for second in GRID]
        self.assertEqual(maximum_interval(values), [-60, 0])
        for invalid in (values[:-1], [1] * len(GRID), [float("nan")] + values[1:],
                        [1, -1, 1] + values[3:]):
            with self.assertRaises(ValueError):
                maximum_interval(invalid)

    def test_independent_comparison_requires_requested_epoch_and_frame(self):
        plan = [{"tdb": [1], "b": 4}]
        for bad in ({"tdb": 2, "direct_obliquity": True}, {"tdb": 1, "direct_obliquity": False}):
            with self.assertRaisesRegex(ValueError, "incompatible independent observation"):
                independent(plan, [[bad]], 0.1)


if __name__ == "__main__":
    unittest.main()
