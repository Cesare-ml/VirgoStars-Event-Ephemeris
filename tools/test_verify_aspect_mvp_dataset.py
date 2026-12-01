# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Regression tests for the independent TT dataset checks."""

import unittest

from check_aspect_mvp_reference import measure
from verify_aspect_mvp_dataset import check_1993, check_rows, grid_disagreements, january1, year_label


class DatasetChecks(unittest.TestCase):
    def test_calendar_and_distinct_grid_crossings(self):
        self.assertEqual(january1(-5000), -105152.5)
        self.assertEqual(january1(-4799) - january1(-4800), 366)
        self.assertEqual(january1(0) - january1(-1), 365)
        self.assertEqual(year_label(-1), "-0001")
        self.assertEqual(january1(0), 1721059.5)
        self.assertEqual(january1(1) - january1(0), 366)
        self.assertEqual(january1(2201), 2524958.5)
        primary = [(100, 40, 7, 8, 0), (150, 40, 7, 8, 0)]
        fine = [(105, 30, 7, 8, 0), (180, 30, 7, 8, 0)]
        self.assertEqual(list(grid_disagreements(primary, fine)), [])
        self.assertEqual(list(grid_disagreements(primary, fine[:1])), [(7, 8, 0, "primary_only", 150, 190)])

    def test_derived_oppositions_are_absent_and_derived_records_are_required(self):
        direct = [(0, 100, a, a + 1, 0) for a in range(0, 10, 2)]
        derived = [(20, 40, 5, 10, 0), (20, 40, 5, 11, 4), (30, 40, 7, 12, 1), (30, 40, 7, 13, 5)]
        check_rows(0, direct + derived)
        with self.assertRaisesRegex(ValueError, "missing derived"):
            check_rows(0, direct + derived[:-1])
        with self.assertRaisesRegex(ValueError, "invalid"):
            check_rows(0, direct + derived + [(40, 30, 10, 11, 4)])

    def test_missing_1993_conjunction_does_not_pass(self):
        with self.assertRaisesRegex(ValueError, "three discrete"):
            check_1993([])

    def test_reference_checks_time_even_with_small_angular_residual(self):
        event = {"target_degrees": 0}
        self.assertFalse(measure(event, (1., 120), [(0.01, 0.), (0.0001, 0.), (0.001, 0.)])["within_limits"])
        self.assertTrue(measure(event, (1., 120), [(359.99, 0.), (0.0001, 0.), (0.001, 0.)])["within_limits"])
        self.assertFalse(measure(event, (1., 120), [(179.99, 0.), (180., 0.), (180.01, 0.)])["within_limits"])


if __name__ == "__main__":
    unittest.main()
