# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic 1700 comparison regressions.
import unittest
from audit_recovered_1700 import compare, events, nearest_bucket


class Recovered1700Tests(unittest.TestCase):
    def test_nearest_buckets_at_boundaries(self):
        self.assertEqual([nearest_bucket(n) for n in (0, 1, 2, 60, 61, 3600, 3601)],
                         ['exact', 'up_to_1_second', 'over_1_up_to_60_seconds',
                          'over_1_up_to_60_seconds', 'over_60_up_to_3600_seconds',
                          'over_60_up_to_3600_seconds', 'over_3600_seconds_or_missing'])

    def test_compare_is_per_pair_and_missing_is_explicit(self):
        old = {('Mars', 'Sun', 'sestile', '1700-01-01 00:00:00'),
               ('Moon', 'Sun', 'trigono', '1700-01-01 00:00:00')}
        new = {('Mars', 'Sun', 'sestile', '1700-01-01 00:00:01')}
        self.assertEqual(compare(old, new), {'over_3600_seconds_or_missing': 1, 'up_to_1_second': 1})

    def test_duplicate_source_identity_fails(self):
        row = {'aspetto': 'trigono', 'elA': 'Sun', 'elB': 'Moon',
               'dateEffettive': ['1700-01-01 00:00:00']}
        with self.assertRaises(ValueError):
            events([row, row])


if __name__ == '__main__':
    unittest.main()
