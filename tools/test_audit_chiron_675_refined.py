# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic refinement guards and pinned evidence integrity."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
import audit_chiron_675_refined as check
from test_audit_chiron_675_models import miriade


class RefinedTests(unittest.TestCase):
    def test_rejects_changed_provider_fit_and_shared_epoch(self):
        coarse=miriade();fine=copy.deepcopy(coarse)
        fine['data']=[{'Date':t,'Longitude':'+100:00:00.00000'} for t in check.EPOCHS]
        self.assertEqual(len(check.validate_fine_model(coarse,fine,'ASTORB')),13)
        bad=copy.deepcopy(fine);bad['sso']['parameters']['source']='MPCORB'
        with self.assertRaises(ValueError):check.validate_fine_model(coarse,bad,'ASTORB')
        bad=copy.deepcopy(fine);bad['data'][0]['Longitude']='+101:00:00.00000'
        with self.assertRaises(ValueError):check.validate_fine_model(coarse,bad,'ASTORB')

    def test_refined_bracket_is_nested_and_matches_both_coarse_endpoints(self):
        partners=[{body:0. for body in check.BODIES} for _ in check.EPOCHS]
        values=[1.,0.5,-0.5,-1.,-2.]+[-2.]*8
        candidate={'body':'Moon','directed_target_deg':0,'start_jd_tt':check.EPOCHS[0],
                   'end_jd_tt':check.EPOCHS[4],'start_residual_deg':1.,'end_residual_deg':-2.}
        result=check.refine(candidate,values,partners)
        self.assertEqual(len(result['refined_brackets']),1)
        self.assertEqual(result['refined_brackets'][0]['start_jd_tt'],check.EPOCHS[1])
        self.assertEqual(result['refined_brackets'][0]['end_jd_tt'],check.EPOCHS[2])
        bad=copy.deepcopy(candidate);bad['end_residual_deg']=-1.
        with self.assertRaises(ValueError):check.refine(bad,values,partners)

    def test_committed_summary_is_bound_to_inputs_and_uncertified(self):
        p=Path(__file__).resolve().parents[1]/'docs/evidence/chiron-675-refined-grid-audit-2026-12-01.json'
        raw=p.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b')
        result=json.loads(raw);self.assertEqual(result['input_sha256'],check.HASHES)
        self.assertEqual([len(result['models'][x]) for x in ('ASTORB','MPCORB')],[3,1])
        for key in ('accuracy_verified','coverage_certified','safe_to_import'):self.assertIs(result[key],False)


if __name__=='__main__':unittest.main()
