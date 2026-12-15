# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
import copy
import unittest

from eclipse_resolution import adjudicate, nearest, residuals


class ResolutionTests(unittest.TestCase):
    def setUp(self):
        self.contacts = {"partial_begin": -0.1, "partial_end": 0.1}
        self.row = dict(family="solar_eclipse", body="Sun", start_jd_tt=0, end_jd_tt=0,
                        kind="partial", contacts_jd_tt=self.contacts, central=False,
                        reference_within_limits=True)
        self.control = dict(kind="partial", contacts=self.contacts.copy(), central=False,
                            margins={"partial": 10, "umbral": -2, "central": -3}, maximum=0)

    def test_one_day_match_does_not_follow_ordinal(self):
        dates = [-180, 0, 360]
        self.assertIsNone(nearest(dates, 180))
        self.assertEqual(nearest(dates, 359), 2)
        self.assertEqual(nearest(dates, 361), 2)
        self.assertIsNone(nearest(dates, 361.01))

    def test_maximum_and_contact_thresholds(self):
        other = copy.deepcopy(self.row)
        other["start_jd_tt"] = 30 / 86400
        other["contacts_jd_tt"]["partial_end"] += 179.999 / 86400
        self.assertEqual(residuals(self.row, other)[0], [])
        other["start_jd_tt"] += 0.001 / 86400
        other["contacts_jd_tt"]["partial_end"] += 0.002 / 86400
        self.assertEqual(residuals(self.row, other)[0],
                         ["maximum_over_30_seconds", "contact_over_180_seconds"])

    def test_wrong_kind_centrality_missing_contact_and_nan_rejected(self):
        for key, bad in (("kind", "total"), ("central", True), ("contacts", {}),
                         ("maximum", float("nan")), ("maximum", 31 / 86400)):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    adjudicate(0, self.row, self.row, dict(self.control, **{key: bad}), self.row, None)

    def test_missing_reference_cannot_be_overridden(self):
        with self.assertRaises(ValueError):
            adjudicate(1, self.row, self.row, self.control, None, None)
        flagged = dict(self.row, reference_within_limits=False)
        out = adjudicate(1, flagged, flagged, self.control, None, None)
        self.assertFalse(out["reference_within_limits"])
        self.assertEqual(out["swiss_failure_reasons"], ["absent"])
        self.assertIsNone(out["nasa_kind_matches"])

    def test_new_grazing_contacts_preserve_old_search_status(self):
        more = dict(self.contacts, umbral_begin=-0.001, umbral_end=0.001)
        changed = dict(self.row, kind="annular", contacts_jd_tt=more, reference_within_limits=False)
        direct = dict(self.control, kind="annular", contacts=more)
        out = adjudicate(3, self.row, changed, direct, self.row, "annular")
        self.assertTrue(out["original_reference_within_limits"])
        self.assertFalse(out["reference_within_limits"])
        self.assertTrue(out["nasa_kind_matches"])
        self.assertEqual(out["swiss_failure_reasons"], ["kind", "contacts"])
        self.assertEqual(out["replacement"]["contacts_jd_tt"], more)
        self.assertEqual(self.row["kind"], "partial")
        with self.assertRaises(ValueError):
            adjudicate(3, self.row, dict(changed, start_jd_tt=0.001), direct, self.row, None)


if __name__ == "__main__":
    unittest.main()
