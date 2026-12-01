# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Deterministic adapter guards; these do not test orbit accuracy."""
import copy
import math
from types import SimpleNamespace
import unittest
import integrate_chiron_isolated as check


def plan():
    d={'semi_major_axis':13.,'eccentricity':0.3,'inclination':6.,'node_longitude':200.,
       'perihelion_argument':300.,'mean_anomaly':210.,'ref_epoch':2461200.5}
    samples=[{'label':label,'target':{'dynamical_parameters':copy.deepcopy(d)}}
             for label in ('nominal',)+tuple(f'draw{i:03}' for i in range(64))]
    return {'kind':'UNREVIEWED_GAUSSIAN_CHIRON_PLAN_NOT_PHYSICAL_CONFIDENCE','reference_epoch_jd_tt':2461200.5,
            'draw_count':64,'samples':samples,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False}


class IsolatedIntegrationTests(unittest.TestCase):
    def test_select_requires_unique_identity_and_unreviewed_flags(self):
        value=plan();self.assertEqual(check.select(value,'draw039')['semi_major_axis'],13.)
        for field in ('accuracy_verified','coverage_certified','safe_to_import'):
            bad=copy.deepcopy(value);bad[field]=True
            with self.subTest(field=field),self.assertRaises(ValueError):check.select(bad,'draw039')
        bad=copy.deepcopy(value);bad['samples'][0]['label']='draw039'
        with self.assertRaises(ValueError):check.select(bad,'draw039')
        bad=copy.deepcopy(value);bad['samples'][40]['target']['dynamical_parameters']['eccentricity']=1.
        with self.assertRaises(ValueError):check.select(bad,'draw039')

    def test_frame_rotation_and_longitude_reject_undefined_vectors(self):
        x,y,z=check.rotate_ecliptic_to_equatorial((0,1,0))
        self.assertAlmostEqual(x,0);self.assertAlmostEqual(y*y+z*z,1)
        sun=SimpleNamespace(x=1.,y=2.,z=3.)
        p=SimpleNamespace(x=1.+x,y=2.+y,z=3.+z)
        self.assertAlmostEqual(check.heliocentric_longitude(p,sun),90.)
        with self.assertRaises(ValueError):check.heliocentric_longitude(sun,sun)
        with self.assertRaises(ValueError):check.heliocentric_longitude(SimpleNamespace(x=math.nan,y=2.,z=3.),sun)


if __name__=='__main__':unittest.main()
