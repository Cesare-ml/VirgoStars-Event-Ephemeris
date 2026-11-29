# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic scope and bracket regressions.
import unittest
from audit_1700_chiron_scope import CANDIDATE, compare


class ChironScopeTests(unittest.TestCase):
    def test_candidate_must_be_scope_specific_and_reference_must_bracket(self):
        t = ['1700-Nov-23 15:28:39.000', '1700-Nov-23 15:38:39.000',
             '1700-Nov-23 15:48:39.000']
        c1, u1 = {t[0]: 89, t[1]: 89.5}, {t[0]: 0, t[1]: 0}
        c2, u2 = {t[2]: 90.5}, {t[2]: 0}
        result = compare(set(), {CANDIDATE}, c1, u1, c2, u2)
        self.assertEqual(result['focused_only'], [list(CANDIDATE)])
        with self.assertRaises(ValueError):
            compare({CANDIDATE}, {CANDIDATE}, c1, u1, c2, u2)
        with self.assertRaises(ValueError):
            compare(set(), {CANDIDATE}, c1, u1, {t[2]: 89}, u2)
        with self.assertRaises(ValueError):
            compare(set(), {CANDIDATE, ('Mars', 'Sun', 'quadrato', '1700-01-01 00:00:00')}, c1, u1, c2, u2)


if __name__ == '__main__':
    unittest.main()
