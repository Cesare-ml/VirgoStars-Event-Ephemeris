# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
from decimal import Decimal
import math
import unittest

import audit_outer_1993_c1 as audit
from test_audit_outer_tt import fixture as scan_fixture


def fixture():
    scan, _ = scan_fixture()
    pairs = [('1993-02-02T08:06:11Z','1993-02-02T08:06:13Z'),
             ('1993-08-20T07:54:16Z','1993-08-20T07:54:19Z'),
             ('1993-10-24T20:07:50Z','1993-10-24T20:07:52Z')]
    references, candidates = [], []
    for date, (lo, hi) in zip(audit.DATES, pairs):
        midpoint=(audit.utc_1993_to_jd_tt(lo)+audit.utc_1993_to_jd_tt(hi))/2
        a=float(midpoint-Decimal('0.2')/Decimal(86400))
        b=float(midpoint+Decimal('0.2')/Decimal(86400))
        candidates.append({'target_degrees':0,'start_jd_tt':a,'end_jd_tt':b,
                           'start_residual_degrees':-1e-7,'end_residual_degrees':1e-7})
        references.append({'date':date,'jpl_system_barycenters':{'lower_utc':lo,'upper_utc':hi,
                           'lower_residual_deg':-1e-7,'upper_residual_deg':1e-7}})
    scan['candidates']=candidates
    reference={'kind':'UNREVIEWED_1993_OUTER_CONJUNCTION_CANDIDATES','candidates':references,
               'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False}
    return scan,reference


class CrosscheckTests(unittest.TestCase):
    def test_known_utc_tt_offsets_and_restricted_dates(self):
        a=audit.utc_1993_to_jd_tt('1993-02-02T08:06:11Z')
        b=audit.utc_1993_to_jd_tt('1993-02-02T08:06:12Z')
        self.assertAlmostEqual(float((b-a)*Decimal(86400)),1.0,places=12)
        feb_expected=Decimal('2449020.5')+(Decimal(8*3600+6*60+11)+Decimal('59.184'))/Decimal(86400)
        aug_expected=Decimal('2449219.5')+(Decimal(7*3600+54*60+16)+Decimal('60.184'))/Decimal(86400)
        self.assertAlmostEqual(float((a-feb_expected)*Decimal(86400)),0.0,places=12)
        self.assertAlmostEqual(float((audit.utc_1993_to_jd_tt('1993-08-20T07:54:16Z')-aug_expected)*Decimal(86400)),0.0,places=12)
        with self.assertRaises(ValueError):
            audit.utc_1993_to_jd_tt('1993-02-02T08:06:11')
        with self.assertRaises(ValueError):
            audit.utc_1993_to_jd_tt('1900-02-02T08:06:11Z')

    def test_overlapping_barycenter_brackets_are_only_numerical_check(self):
        result=audit.audit(*fixture())
        self.assertEqual(len(result['samples']),3)
        self.assertTrue(result['numerical_crosscheck_passed'])
        self.assertFalse(result['coverage_certified'])
        self.assertFalse(result['safe_to_import'])

    def test_nonoverlap_or_same_sign_fails(self):
        scan,ref=fixture()
        ref['candidates'][0]['jpl_system_barycenters']['lower_utc']='1993-02-02T08:10:11Z'
        ref['candidates'][0]['jpl_system_barycenters']['upper_utc']='1993-02-02T08:10:13Z'
        with self.assertRaises(ValueError):audit.audit(scan,ref)
        scan,ref=fixture()
        ref['candidates'][0]['jpl_system_barycenters']['upper_residual_deg']=-1e-7
        with self.assertRaises(ValueError):audit.audit(scan,ref)
        scan,ref=fixture()
        ref['candidates'][0]['jpl_system_barycenters']['upper_residual_deg']=math.nan
        with self.assertRaises(ValueError):audit.audit(scan,ref)


if __name__ == '__main__':
    unittest.main()
