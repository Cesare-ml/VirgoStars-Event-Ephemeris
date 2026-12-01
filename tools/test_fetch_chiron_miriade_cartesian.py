# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic request and representation tests; no astronomical validation."""
import copy
import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import fetch_chiron_miriade_cartesian as probe


def fixture():
    mpc = [{'mpc_orb': [{'epoch_data': {'epoch': 61200.},
                          'CAR': {'coefficient_values': [1., 2., 3., 4., 5., 6.]}}]}, 200]
    target = {'type': 'asteroid', 'name': 'test', 'num': 2060,
              'physical_parameters': {'H': 5., 'G': .15},
              'dynamical_parameters': {'ref_epoch': 2461200.5}}
    return mpc, target


class CartesianProbeTests(unittest.TestCase):
    @patch.object(probe, 'check_input')
    def test_control_only_changes_equatorial_x_and_keeps_caller_inputs(self, checked):
        mpc, target = fixture(); original = copy.deepcopy(target)
        normal = probe.cartesian_target(mpc, target)
        control = probe.cartesian_target(mpc, target, True)
        self.assertEqual(normal['eq_state_vector']['ref_epoch'], 2461200.5)
        self.assertEqual(control['eq_state_vector']['x'] - normal['eq_state_vector']['x'], 1.)
        for key in ('y', 'z', 'xdot', 'ydot', 'zdot'):
            self.assertEqual(normal['eq_state_vector'][key], control['eq_state_vector'][key])
        self.assertEqual(target, original)
        self.assertEqual(checked.call_count, 2)

    @patch.object(probe, 'check_input')
    def test_request_pins_frame_theory_center_and_epoch(self, _checked):
        target = probe.cartesian_target(*fixture())
        query = parse_qs(urlparse(probe.request_url(target, probe.EPOCHS['0675'])).query)
        for key, value in {'-ep': '1967601.5', '-tscale': 'TT', '-observer': '@sun',
                           '-theory': 'DE431', '-teph': '1', '-tcoor': '2', '-rplane': '2'}.items():
            self.assertEqual(query[key], [value])
        self.assertEqual(json.loads(query['-target'][0]), target)
        with self.assertRaises(ValueError): probe.request_url(target, 0.)


if __name__ == '__main__': unittest.main()
