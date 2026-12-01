# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Verify compact screening against the pinned project-generated evidence."""
import copy
import hashlib
from pathlib import Path
import unittest

import export_tt_solar_screen as screen
from audit_outer_tt_full_horizons import strict_json

ROOT=Path(__file__).resolve().parents[1]


class SolarScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(ROOT/'docs/evidence/outer-tt-planetary-crosscheck-2026-12-01.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=screen.EVIDENCE:
            raise AssertionError('evidence digest mismatch')
        cls.data=strict_json(raw)

    def test_committed_sidecar_is_exactly_derived(self):
        expected=screen.encode(screen.derive(self.data))
        self.assertEqual(expected,(ROOT/'crates/events-rust/data/outer-tt-solar-screen.json').read_bytes())
        self.assertEqual(screen.derive(self.data)['flagged_indices'],[261])

    def test_rejects_mismatched_hash_order_and_promoted_flags(self):
        for mutation in ('hash','order','certified','status','summary'):
            data=copy.deepcopy(self.data)
            if mutation=='hash':data['input_sha256']['daily']='0'*64
            elif mutation=='order':data['samples'][0]['candidate_index']=1
            elif mutation=='certified':data['coverage_certified']=True
            elif mutation=='status':data['samples'][261]['review_status']='unreviewed_no_solar_flag'
            else:data['solar_projection_not_outside_indices']=[]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):screen.derive(data)


if __name__=='__main__':
    unittest.main()
