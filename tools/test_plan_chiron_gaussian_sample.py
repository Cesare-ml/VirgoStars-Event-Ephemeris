# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
import unittest
from unittest.mock import patch

import plan_chiron_covariance as base
import plan_chiron_gaussian_sample as tool
from test_plan_chiron_covariance import fixture


class GaussianPlanTests(unittest.TestCase):
    def test_seeded_plan_is_reproducible_and_uncertified(self):
        with patch.object(base, 'MPC_SHA256', '0'*64):
            a = tool.plan(fixture(), '0'*64)
            b = tool.plan(fixture(), '0'*64)
        self.assertEqual(a, b)
        self.assertEqual(a['draw_count'], 64)
        self.assertEqual(len(a['samples']), 65)
        self.assertEqual(len({x['label'] for x in a['samples']}), 65)
        self.assertFalse(a['accuracy_verified'])
        self.assertFalse(a['safe_to_import'])
        self.assertNotEqual(a['samples'][1]['standard_normal'], a['samples'][2]['standard_normal'])

    def test_rejects_bad_covariance_and_source(self):
        broken = copy.deepcopy(fixture())
        broken[0]['mpc_orb'][0]['KEP']['covariance']['cov00'] = -1
        with patch.object(base, 'MPC_SHA256', '0'*64):
            with self.assertRaises(ValueError):
                tool.plan(broken, '0'*64)
            with self.assertRaises(ValueError):
                tool.plan(fixture(), '1'*64)


if __name__ == '__main__':
    unittest.main()
