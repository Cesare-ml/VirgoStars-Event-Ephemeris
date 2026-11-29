# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic candidate identity regressions.
import unittest
from audit_chiron_gap_years import identities


class ChironGapAuditTests(unittest.TestCase):
    def test_requires_chiron_valid_year_and_unique_identity(self):
        row = {'elA': 'Sun', 'elB': 'Chiron', 'aspetto': 'congiunzione',
               'dateEffettive': ['1627-03-19 20:00:42']}
        self.assertEqual(len(identities([row], '1627')), 1)
        for data, year in (([row, row], '1627'), ([row], '1628'),
                           ([dict(row, elB='Moon')], '1627'),
                           ([dict(row, dateEffettive=['1627-02-30 00:00:00'])], '1627')):
            with self.assertRaises(ValueError):
                identities(data, year)


if __name__ == '__main__':
    unittest.main()
