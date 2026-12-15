# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
import copy
import unittest

from eclipse_nasa import epoch, names
from generate_eclipses import compare, event


class EclipseTests(unittest.TestCase):
    def setUp(self):
        self.solar = "solar,Annular,100,99.9,100.1,99.95,100.05,99.96,100.04,,".split(",")
        self.lunar = "lunar,Penumbral,-405,-405.1,-404.9,,,,,0,0.12".split(",")

    def test_point_estimates_and_absent_contacts(self):
        lunar = event(self.lunar)
        self.assertEqual(lunar["start_jd_tt"], lunar["end_jd_tt"])
        self.assertEqual(lunar["contacts_jd_tt"], {"penumbral_begin": -405.1, "penumbral_end": -404.9})
        self.assertNotIn("central", lunar)
        solar = event(self.solar)
        self.assertTrue(solar["central"])
        self.assertNotIn("umbral_magnitude", solar)
        self.solar[7:9] = ["", ""]
        self.assertFalse(event(self.solar)["central"])

    def test_contact_and_magnitude_invariants(self):
        for row, i, replacement in [(self.solar, 3, "101"), (self.solar, 7, "99.94"),
                                    (self.solar, 7, ""), (self.lunar, 1, "Total"),
                                    (self.lunar, 2, "NaN"), (self.lunar, 9, "0.5"),
                                    (self.lunar, 10, "inf")]:
            changed = row.copy()
            changed[i] = replacement
            with self.assertRaises(ValueError):
                event(changed)

    def test_contact_nesting_only_allows_numerical_resolution(self):
        self.solar[7] = "99.9499999995"
        self.assertEqual(event(self.solar)["contacts_jd_tt"]["central_begin"], float(self.solar[7]))
        self.solar[7] = "99.949999997"
        with self.assertRaises(ValueError):
            event(self.solar)

    def test_reference_disagreement_keeps_candidate(self):
        rows = [event(self.solar), event(self.lunar)]
        references = copy.deepcopy(rows)
        compare(rows, references, annotate=True)
        self.assertTrue(all(r["reference_within_limits"] for r in rows))
        references[0]["kind"] = "hybrid"
        references[1]["start_jd_tt"] += 30
        result = compare(rows, references, annotate=True)
        self.assertFalse(any(r["reference_within_limits"] for r in rows))
        self.assertEqual(result["lunar_eclipse"]["unmatched_reference"], 1)
        self.assertEqual(result["solar_eclipse"]["matched_failures_by_test"], {"kind": 1})
        self.assertEqual(rows[0]["kind"], "annular")

    def test_julian_gregorian_transition_and_leap_rules(self):
        midnight = "00:00:00"
        self.assertEqual(epoch(1582, 10, 4, midnight) + 1, epoch(1582, 10, 15, midnight))
        self.assertEqual(epoch(800, 2, 28, midnight) + 2, epoch(800, 3, 1, midnight))
        self.assertEqual(epoch(1900, 2, 28, midnight) + 1, epoch(1900, 3, 1, midnight))
        self.assertEqual(epoch(2000, 1, 1, "12:00:00"), 2451545.0)
        self.assertEqual(len(set(names("LE"))), 50)
