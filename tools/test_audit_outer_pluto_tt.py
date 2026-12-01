# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic scan validation and reference-plan tests."""
import copy
import unittest

import audit_outer_pluto_tt as check


def fixture(pair,step):
    first,second,year,_=check.PAIRS[pair]
    rows=[]
    for i,target in enumerate(check.TARGETS):
        jd=check.year_jd(10)+i
        rows.append({'target_degrees':target,'start_jd_tt':jd,'end_jd_tt':jd+0.000005,
                     'start_residual_degrees':-0.01,'end_residual_degrees':0.01})
    jd=check.year_jd(year)+10
    rows.append({'target_degrees':0,'start_jd_tt':jd,'end_jd_tt':jd+0.000005,
                 'start_residual_degrees':-0.01,'end_residual_degrees':0.01})
    return {'kind':'UNREVIEWED_OUTER_PLUTO_TT_CANDIDATE_BRACKETS','pair':pair,
        'start_jd_tt':check.START,'end_jd_tt':check.END,'step_days':step,
        'frame':'Swiss apparent geocentric true ecliptic of date',
        'targets':f'DE441 {first} and {second} system barycenters',
        'time_scale':'TT','swiss_version':'2.09.03','kernel_sha256_observed':check.KERNEL,
        'file_use_not_independently_verified':True,'flags':'SEFLG_JPLEPH | SEFLG_SPEED',
        'exact_zero_samples':0,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
        'candidates':rows}


class PlutoAuditTests(unittest.TestCase):
    def test_stratified_plan_and_preselected_control_for_both_pairs(self):
        for pair in check.PAIRS:
            data=check.audit(fixture(pair,1),fixture(pair,0.5),pair,{'daily':'a'*64,'halfday':'b'*64})
            self.assertEqual(data['scan_candidate_count'],9)
            self.assertEqual(data['modern_conjunction_control_indices'],[8])
            self.assertEqual(len(data['reference_sample']),9)
            self.assertIs(data['coverage_certified'],False)
            self.assertEqual(set(data['target_counts']),set(map(str,check.TARGETS)))

    def test_rejects_bad_provider_metadata_and_mismatched_scans(self):
        a,b=fixture('uranus-pluto',1),fixture('uranus-pluto',0.5)
        for key,value in [('accuracy_verified',True),('pair','neptune-pluto'),('time_scale','UTC'),('exact_zero_samples',1)]:
            damaged=copy.deepcopy(a);damaged[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):check.validate(damaged,'uranus-pluto',1)
        b['candidates'][0]['start_jd_tt']+=0.1;b['candidates'][0]['end_jd_tt']+=0.1
        with self.assertRaises(ValueError):check.audit(a,b,'uranus-pluto',{})

    def test_rejects_absent_control_or_invalid_bracket(self):
        a=fixture('neptune-pluto',1)
        with self.assertRaises(ValueError):check.select(a['candidates'][:-1],'neptune-pluto')
        a['candidates'][0]['end_residual_degrees']=-0.1
        with self.assertRaises(ValueError):check.validate(a,'neptune-pluto',1)


if __name__=='__main__':
    unittest.main()
