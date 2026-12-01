# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic state and frame guards, not astronomical validation."""
import copy
import math
import unittest
import integrate_chiron_675_lighttime as check
from integrate_chiron_isolated import rotate_ecliptic_to_equatorial


def fixture():
    return [{'mpc_orb':[{'epoch_data':{'epoch':61200.},'CAR':{'coefficient_values':[1.,2.,3.,4.,5.,6.]}}]},200]


class LightTimeTests(unittest.TestCase):
    def test_requires_mpc_envelope_epoch_and_six_finite_elements(self):
        value=fixture();self.assertEqual(check.read_state(value),[1.,2.,3.,4.,5.,6.])
        bad=copy.deepcopy(value);bad[1]=404
        with self.assertRaises(ValueError):check.read_state(bad)
        bad=copy.deepcopy(value);bad[0]['mpc_orb'][0]['epoch_data']['epoch']=61201
        with self.assertRaises(ValueError):check.read_state(bad)
        bad=copy.deepcopy(value);bad[0]['mpc_orb'][0]['CAR']['coefficient_values'][0]=float('nan')
        with self.assertRaises(ValueError):check.read_state(bad)
        bad=copy.deepcopy(value);bad[0]['mpc_orb'][0]['CAR']['coefficient_values'].pop()
        with self.assertRaises(ValueError):check.read_state(bad)

    def test_inverse_frame_and_undefined_longitude(self):
        for deg in (0.,45.,90.,180.,270.,359.):
            a=math.radians(deg);v=rotate_ecliptic_to_equatorial((math.cos(a),math.sin(a),0.))
            self.assertAlmostEqual(check.ecliptic_longitude(v),deg,places=11)
        with self.assertRaises(ValueError):check.ecliptic_longitude((0.,0.,0.))
        with self.assertRaises(ValueError):check.ecliptic_longitude((float('inf'),0.,0.))


if __name__=='__main__':unittest.main()
