# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic wire and native binding checks; this is not astronomical validation."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from virgostars_events import TtCandidateReport


def fixture():
    return {"kind": "UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS",
        "start_jd_tt": 1721059.5, "end_jd_tt": 2524958.5, "step_days": 1,
        "frame": "Swiss apparent geocentric true ecliptic of date",
        "targets": "DE441 Uranus and Neptune system barycenters", "time_scale": "TT",
        "swiss_version": "test", "kernel_sha256_observed": "a" * 64,
        "file_use_not_independently_verified": True, "flags": "SEFLG_JPLEPH | SEFLG_SPEED",
        "candidates": [{"target_degrees": 0, "start_jd_tt": 2449000.0,
            "end_jd_tt": 2449000.000005, "start_residual_degrees": -0.001,
            "end_residual_degrees": 0.001}], "exact_zero_samples": 0,
        "accuracy_verified": False, "coverage_certified": False, "safe_to_import": False,
        "limitations": "synthetic test"}


class TtNativeTests(unittest.TestCase):
    def test_pluto_digest_binds_pair_and_screen(self):
        sha = '0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10'
        screen = {'status':'unreviewed_no_solar_flag', 'scope':'candidate_midpoint',
                  'evidence_sha256':'4f4e6ac9919b9eabbffc4ba421676723b805a68e2c4acfb14c149678b9628970',
                  'limb_guard_arcsec':30, 'physical_occultation_verified':False}
        result = {'sha256':sha, 'time_scale':'TT', 'frame':'Swiss apparent geocentric true ecliptic of date',
                  'pair':'uranus-pluto', 'targets':'DE441 Uranus and Pluto system barycenters',
                  'accuracy_verified':False, 'coverage_certified':False, 'safe_to_import':False,
                  'file_use_not_independently_verified':True, 'candidates':[{'candidate_index':0,'target_degrees':0,
                  'start_jd_tt':2449000.0, 'end_jd_tt':2449000.000005, 'solar_screen':screen}]}
        class Fake:
            def between_tt_jd(self, *args): return json.dumps(result)
        reader = TtCandidateReport(Fake(), sha)
        self.assertEqual(reader.between_tt_jd(2449000,2449001)['candidates'][0]['solar_screen']['status'], 'unreviewed_no_solar_flag')
        screen['evidence_sha256'] = 'a' * 64
        with self.assertRaises(ValueError): reader.between_tt_jd(2449000,2449001)
        screen['evidence_sha256'] = '4f4e6ac9919b9eabbffc4ba421676723b805a68e2c4acfb14c149678b9628970'
        result['pair']='neptune-pluto'; result['targets']='DE441 Neptune and Pluto system barycenters'
        with self.assertRaises(ValueError): reader.between_tt_jd(2449000,2449001)

    def test_snapshot_bounds_status_and_consent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            data = json.dumps(fixture()).encode()
            path.write_bytes(data)
            sha = hashlib.sha256(data).hexdigest()
            with self.assertRaises(ValueError):
                TtCandidateReport.open(path, expected_sha256=sha, allow_unreviewed=False)
            with TtCandidateReport.open(path, expected_sha256=sha.upper(), allow_unreviewed=True) as report:
                path.write_bytes(b"changed")
                result = report.between_tt_jd(2449000.0, 2449001.0, target_degrees=0)
                self.assertEqual(len(result["candidates"]), 1)
                self.assertEqual(result["candidates"][0]["candidate_index"], 0)
                self.assertEqual(result["candidates"][0]["solar_screen"]["status"], "unavailable")
                self.assertIsNone(result["candidates"][0]["solar_screen"]["evidence_sha256"])
                self.assertEqual(result["time_scale"], "TT")
                self.assertIs(result["coverage_certified"], False)
                self.assertIs(result["accuracy_verified"], False)
                self.assertEqual(report.between_tt_jd(2448999.0, 2449000.0)["candidates"], [])
                self.assertEqual(report.between_tt_jd(2449000.0, 2449001.0, target_degrees=60)["candidates"], [])
                with self.assertRaises(ValueError):
                    report.between_tt_jd(float("nan"), 2449001.0)
            with self.assertRaises(RuntimeError):
                report.between_tt_jd(2449000.0, 2449001.0)
            with self.assertRaises(ValueError):
                TtCandidateReport.open(path, expected_sha256=sha, allow_unreviewed=True)

    def test_rejects_unbound_or_fabricated_screen(self):
        sha = 'c' * 64
        pair = 'uranus-neptune'
        targets = 'DE441 Uranus and Neptune system barycenters'
        frame = 'Swiss apparent geocentric true ecliptic of date'
        class Fake:
            def between_tt_jd(self, *args):
                return json.dumps({'sha256':sha,'time_scale':'TT','frame':frame,'pair':pair,
                    'targets':targets,'accuracy_verified':False,
                    'coverage_certified':False,'safe_to_import':False,'file_use_not_independently_verified':True,
                    'candidates':[{'candidate_index':0,'target_degrees':0,'start_jd_tt':2449000.0,
                                   'end_jd_tt':2449000.000005,'solar_screen':screen}]})
        reader=TtCandidateReport(Fake(),sha)
        screen={'status':'unavailable','scope':None,'evidence_sha256':None,'limb_guard_arcsec':None,
                'physical_occultation_verified':False}
        self.assertEqual(reader.between_tt_jd(2449000,2449001)['candidates'][0]['solar_screen']['status'],'unavailable')
        for field,value in [('status','unreviewed_no_solar_flag'),('scope','candidate_midpoint'),
                            ('evidence_sha256','a'*64),('physical_occultation_verified',True)]:
            old=screen[field];screen[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):reader.between_tt_jd(2449000,2449001)
            screen[field]=old
        del screen['evidence_sha256']
        with self.assertRaises(ValueError):reader.between_tt_jd(2449000,2449001)
        screen['evidence_sha256']=None
        targets='DE441 Uranus and Pluto system barycenters'
        with self.assertRaises(ValueError):reader.between_tt_jd(2449000,2449001)
        targets='DE441 Uranus and Neptune system barycenters'
        frame='ICRF'
        with self.assertRaises(ValueError):reader.between_tt_jd(2449000,2449001)


if __name__ == "__main__":
    unittest.main()
