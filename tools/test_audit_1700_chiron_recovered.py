# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic recovered conjunction tests.
import unittest
from audit_1700_chiron_recovered import SAMPLES, compare


class ChironRecoveredTests(unittest.TestCase):
    def test_candidates_must_be_new_and_references_present(self):
        corrected = {('Chiron', 'Mercury', 'trigono', time) for time, _ in SAMPLES}
        c = {label: 180 for _, label in SAMPLES}
        m = {label: 300 for _, label in SAMPLES}
        self.assertEqual(len(compare(set(), corrected, c, m)), 2)
        with self.assertRaises(ValueError):
            compare(corrected, corrected, c, m)
        with self.assertRaises(KeyError):
            compare(set(), corrected, {}, m)


if __name__ == '__main__':
    unittest.main()
