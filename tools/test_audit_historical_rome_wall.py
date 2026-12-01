# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic half-open transition and provenance classification tests."""
import copy
import unittest
import audit_historical_rome_wall as audit


def plan():
    return {'kind':'HYPOTHETICAL_ROME_WALL_TRANSITIONS_NOT_SOURCE_PROVENANCE',
            'zone':'Europe/Rome','tzdb_version':'2025b','start_utc_seconds':0,
            'end_utc_seconds':1767225600,'probe_step_seconds':21600,
            'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'windows':[{'transition_utc_seconds':100,'offset_before_seconds':0,'offset_after_seconds':3600,
                        'start_wall_seconds':100,'end_wall_seconds':3700,'kind':'gap'},
                       {'transition_utc_seconds':10000,'offset_before_seconds':3600,'offset_after_seconds':0,
                        'start_wall_seconds':10000,'end_wall_seconds':13600,'kind':'fold'}]}


class RomeWallTests(unittest.TestCase):
    def test_exact_half_open_boundaries_and_separate_origins(self):
        rows=[(t*1_000_000,src,0,0,0,1,0) for t,src in
              [(99,0),(100,0),(3699,1),(3700,0),(10000,1),(13599,1),(13600,0)]]
        result=audit.classify(rows,['a','b'],{'a':'historical','b':'recovered'},audit.validate_plan(plan()))
        self.assertEqual(result['counts'],{'historical:gap':1,'historical:fold':0,'recovered:gap':1,'recovered:fold':2})
        self.assertEqual(result['source_counts']['recovered:fold'],1)
        self.assertEqual(result['considered_occurrences'],{'historical':4,'recovered':3})

    def test_rejects_bad_transition_and_unverified_provenance_flags(self):
        for key,value in [('zone','UTC'),('tzdb_version','other'),('accuracy_verified',True)]:
            damaged=copy.deepcopy(plan());damaged[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):audit.validate_plan(damaged)
        damaged=plan();damaged['windows'][0]['end_wall_seconds']-=1
        with self.assertRaises(ValueError):audit.validate_plan(damaged)
        damaged=plan();damaged['windows'][1]['kind']='gap'
        with self.assertRaises(ValueError):audit.validate_plan(damaged)


if __name__=='__main__': unittest.main()
