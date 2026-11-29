# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic boundary comparison tests.
import unittest
from audit_chiron_boundaries import aspect_events, chiron_events, report


class ChironBoundaryAuditTests(unittest.TestCase):
    def test_compares_exact_identities_and_excludes_adjacent_year(self):
        row = {'aspetto': 'quadrato', 'elA': 'Uranus', 'elB': 'Chiron',
               'dateEffettive': ['1700-11-23 15:28:39', '1701-01-01 00:00:00']}
        found = chiron_events([row], 1700)
        self.assertEqual(len(found), 1)
        r = report(set(), found, 1700)
        self.assertEqual((r['before_count'], r['after_count'], r['exact_common']), (0, 1, 0))
        self.assertEqual(r['only_after'][0][0:2], ['Chiron', 'Uranus'])

    def test_invalid_date_or_duplicate_fails(self):
        row = {'aspetto': 'quadrato', 'elA': 'Chiron', 'elB': 'Sun',
               'dateEffettive': ['1700-02-29 00:00:00']}
        with self.assertRaises(ValueError):
            chiron_events([row], 1700)
        row['dateEffettive'] = ['1700-02-28 00:00:00']
        with self.assertRaises(ValueError):
            chiron_events([row, row], 1700)

    def test_all_body_scope_includes_other_pairs(self):
        row = {'aspetto': 'quadrato', 'elA': 'Mars', 'elB': 'Sun',
               'dateEffettive': ['1700-02-28 00:00:00']}
        self.assertEqual(len(chiron_events([row], 1700)), 0)
        self.assertEqual(len(aspect_events([row], 1700, None)), 1)
        self.assertEqual(report(set(), set(), 1700, None)['body_scope'], 'all')


if __name__ == '__main__':
    unittest.main()
