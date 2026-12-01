# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic provenance, vector and committed-evidence checks."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
import audit_chiron_isolated_convergence as check


def fixture():
    return {'kind':'SINGLE_PARTICLE_CHIRON_CONVERGENCE_NOT_PHYSICAL_VALIDATION',
            'plan_sha256':check.PLAN_SHA,'kernel_sha256_observed':check.KERNEL_SHA,
            'asteroid_sha256_observed':check.ASTEROID_SHA,'kernel_use_not_independently_traced':True,
            'label':'draw039','epsilon':'1e-25','schedule':'checkpoints','adaptive_mode':2,
            'simultaneous_massless_particles':1,'assist_version':'1.1.9','rebound_version':'4.4.11','erfa_version':'2.0.1.5',
            'coordinate':'heliocentric geometric ecliptic J2000 longitude degrees',
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'epochs':[{'jd_tt':jd,'jd_tdb':jd,'longitude_deg':1.,'position_au':[1.,2.,3.],
                       'velocity_au_day':[0.1,0.2,0.3]} for jd in check.EPOCHS]}


class IsolatedAuditTests(unittest.TestCase):
    def test_strict_metadata_and_finite_state_validation(self):
        value=fixture();self.assertEqual(len(check.single(value,'draw039','e25','checkpoints')),4)
        for field,bad_value in [('label','nominal'),('epsilon','1e-23'),('coverage_certified',True),
                                ('simultaneous_massless_particles',65),('kernel_use_not_independently_traced',False)]:
            bad=copy.deepcopy(value);bad[field]=bad_value
            with self.subTest(field=field),self.assertRaises(ValueError):check.single(bad,'draw039','e25','checkpoints')
        bad=copy.deepcopy(value);bad['epochs'][0]['position_au']=[1.,2.]
        with self.assertRaises(ValueError):check.single(bad,'draw039','e25','checkpoints')
        bad=copy.deepcopy(value);bad['epochs'][0]['longitude_deg']=float('nan')
        with self.assertRaises(ValueError):check.single(bad,'draw039','e25','checkpoints')
        bad=copy.deepcopy(value);bad['epochs'][0]['jd_tdb']+=1
        with self.assertRaises(ValueError):check.single(bad,'draw039','e25','checkpoints')

    def test_vector_norm_and_circular_wrap(self):
        a=(359.,[0.,0.,0.],[0.,0.,0.]);b=(1.,[3.,4.,0.],[0.,0.,2.])
        self.assertEqual(check.compare(a,b),{'abs_longitude_difference_deg':2.,'position_difference_au':5.,'velocity_difference_au_day':2.})

    def test_committed_summary_digest_and_unreviewed_flags(self):
        path=Path(__file__).resolve().parents[1]/'docs/evidence/chiron-single-ensemble-audit-2026-12-01.json'
        raw=path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'7d4fcdf028f52c853c3a0b6d842e8cdcc666c6ed3c1ede4f9cb214326b3f955f')
        value=json.loads(raw);self.assertEqual(value['input_sha256']['singles'],check.SINGLE)
        self.assertEqual(len(value['samples']),8)
        for flag in ('accuracy_verified','coverage_certified','safe_to_import'):self.assertIs(value[flag],False)


if __name__=='__main__':unittest.main()
