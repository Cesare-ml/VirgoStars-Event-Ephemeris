# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Installed native reader checks on two committed unreviewed research summaries."""
import json
from pathlib import Path
import tempfile
import unittest
from virgostars_events import Chiron675Report

ROOT=Path(__file__).resolve().parents[2]/'docs'/'evidence'
GRID='e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b'
CUSTOM='f5223f31839ae0bb1c8e72dd03dec4ad2d817af1ca5a96e4ba586d8524bb4aac'


class Chiron675NativeTests(unittest.TestCase):
    def test_pinned_reports_preserve_models_and_unreviewed_provenance(self):
        path=ROOT/'chiron-675-refined-grid-audit-2026-12-01.json'
        with Chiron675Report.open(path,expected_sha256=GRID.upper(),allow_unreviewed=True) as report:
            data=report.between_tt_jd(1967598.5,1967601.5)
            self.assertEqual(len(data['candidates']),4)
            self.assertEqual(len(report.between_tt_jd(1967598.5,1967601.5,model='ASTORB')['candidates']),3)
            self.assertEqual(len(report.between_tt_jd(1967598.5,1967601.5,model='MPCORB',body='Moon',target_degrees=60)['candidates']),1)
            self.assertEqual(report.between_tt_jd(1967598.5,1967601.5,model='MPC_CUSTOM')['candidates'],[])
            self.assertIs(data['accuracy_verified'],False);self.assertIs(data['coverage_certified'],False);self.assertIs(data['safe_to_import'],False)
            node=report.between_tt_jd(1967599.5,1967599.625,body='true Node')['candidates'][0]
            self.assertEqual(node['directed_target_deg'],120)
            self.assertEqual(len(report.between_tt_jd(node['end_jd_tt'],1967600,body='true Node')['candidates']),1)
        with self.assertRaises(RuntimeError):report.between_tt_jd(1967598.5,1967601.5)
        with Chiron675Report.open(ROOT/'chiron-675-mpc-model-audit-2026-12-01.json',expected_sha256=CUSTOM,allow_unreviewed=True) as report:
            result=report.between_tt_jd(1967598.5,1967601.5)
            self.assertEqual(len(result['candidates']),1)
            self.assertEqual(result['candidates'][0]['model'],'MPC_CUSTOM')
            self.assertEqual(result['candidates'][0]['start_jd_tt'],1967599.125)

    def test_consent_authentication_snapshot_and_bad_inputs(self):
        path=ROOT/'chiron-675-refined-grid-audit-2026-12-01.json'
        with self.assertRaises(ValueError):Chiron675Report.open(path,expected_sha256=GRID,allow_unreviewed=False)
        with self.assertRaises(ValueError):Chiron675Report.open(path,expected_sha256='0'*64,allow_unreviewed=True)
        with tempfile.TemporaryDirectory() as tmp:
            copy=Path(tmp)/'report.json';copy.write_bytes(path.read_bytes())
            with Chiron675Report.open(copy,expected_sha256=GRID,allow_unreviewed=True) as report:
                copy.write_bytes(b'changed')
                self.assertEqual(len(report.between_tt_jd(1967598.5,1967601.5)['candidates']),4)
                for args in [(float('nan'),1967601.5),(1967598.5,1967601.6),(1967600,1967600)]:
                    with self.assertRaises(ValueError):report.between_tt_jd(*args)
                with self.assertRaises(ValueError):report.between_tt_jd(1967598.5,1967601.5,model='other')
                with self.assertRaises(ValueError):report.between_tt_jd(1967598.5,1967601.5,target_degrees=True)
            with self.assertRaises(ValueError):Chiron675Report.open(copy,expected_sha256=GRID,allow_unreviewed=True)

    def test_rejects_forged_native_safety_metadata(self):
        payload={'sha256':GRID,'report_kind':'CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION','time_scale':'TT',
                 'observer':'Earth geocenter','frame':'mixed-provider apparent ecliptic of date; conventions not fully reconciled',
                 'directed_quantity':'Chiron longitude minus partner longitude','candidate_semantics':'sampled sign-change bracket, not a validated event',
                 'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,'file_use_not_independently_verified':True,'candidates':[]}
        class Fake:
            def between_tt_jd(self,*args):return json.dumps(payload)
        report=Chiron675Report(Fake(),GRID)
        self.assertEqual(report.between_tt_jd(1967598.5,1967601.5)['candidates'],[])
        for field in ('accuracy_verified','coverage_certified','safe_to_import'):
            payload[field]=True
            with self.subTest(field=field),self.assertRaises(ValueError):report.between_tt_jd(1967598.5,1967601.5)
            payload[field]=False


if __name__=='__main__':unittest.main()
