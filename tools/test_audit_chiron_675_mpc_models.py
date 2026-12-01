# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic provenance guards and pinned diagnostic evidence checks."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from urllib.parse import parse_qs,urlparse
import audit_chiron_675_mpc_models as check
import fetch_chiron_675_custom_miriade as fetch


def integration():
    return {'kind':'MPC_CHIRON_HELIOCENTRIC_LIGHTTIME_NOT_VALIDATION','mpc_sha256':check.MPC_SHA,
            'kernel_sha256_observed':check.KERNEL_SHA,'asteroid_sha256_observed':check.ASTEROID_SHA,
            'kernel_use_not_independently_traced':True,'epsilon':'1e-25','adaptive_mode':2,
            'assist_version':'1.1.9','rebound_version':'4.4.11','erfa_version':'2.0.1.5',
            'coordinate':'heliocentric astrometric ecliptic J2000 longitude degrees',
            'observer':'Sun reception; Chiron emission; iterative one-way light time without deflection or aberration',
            'time_conversion':'geocentric ERFA dtdb approximation TT to TDB; historical validity not independently established',
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'epochs':[{'jd_tt':jd,'jd_tdb_reception':jd,'light_time_days':0.1,'light_time_iterations':3,'longitude_deg':10.} for jd in check.EPOCHS]}


class MpcModelTests(unittest.TestCase):
    def test_request_modes_pin_observer_epoch_and_coordinates(self):
        target={'name':'synthetic'}
        for mode,observer,teph,start,count in (('geo-coarse','500','2','1967598.5','9'),
                                                ('geo-refined','500','2','1967599.0','13'),
                                                ('helio','@sun','1','1967601.5','1')):
            q=parse_qs(urlparse(fetch.request_url(target,mode)).query)
            self.assertEqual((q['-observer'],q['-teph'],q['-ep'],q['-nbd']),([observer],[teph],[start],[count]))
            self.assertEqual(json.loads(q['-target'][0]),target);self.assertEqual(q['-tscale'],['TT'])
        with self.assertRaises(ValueError):fetch.request_url(target,'unrecognized')

    def test_integration_metadata_and_epoch_guards(self):
        value=integration();self.assertEqual(len(check.integration(value,'1e-25')),4)
        for field,bad_value in [('coordinate','geometric'),('observer','Earth'),('coverage_certified',True),
                                ('kernel_use_not_independently_traced',False),('epsilon','1e-21')]:
            bad=copy.deepcopy(value);bad[field]=bad_value
            with self.subTest(field=field),self.assertRaises(ValueError):check.integration(bad,'1e-25')
        bad=copy.deepcopy(value);bad['epochs'][0]['light_time_days']=float('nan')
        with self.assertRaises(ValueError):check.integration(bad,'1e-25')
        bad=copy.deepcopy(value);bad['epochs'][0]['jd_tdb_reception']+=1
        with self.assertRaises(ValueError):check.integration(bad,'1e-25')

    def test_pinned_summary_and_explicit_noncertification(self):
        p=Path(__file__).resolve().parents[1]/'docs/evidence/chiron-675-mpc-model-audit-2026-12-01.json'
        raw=p.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'f5223f31839ae0bb1c8e72dd03dec4ad2d817af1ca5a96e4ba586d8524bb4aac')
        data=json.loads(raw);self.assertEqual(data['input_sha256'],check.HASHES)
        self.assertEqual(len(data['geocentric_comparisons']),9);self.assertEqual(len(data['heliocentric_comparisons']),4)
        self.assertEqual(data['custom_refined_candidates'][0]['body'],'Moon')
        for flag in ('accuracy_verified','coverage_certified','safe_to_import'):self.assertIs(data[flag],False)


if __name__=='__main__':unittest.main()
