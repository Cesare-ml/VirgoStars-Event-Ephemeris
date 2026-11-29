# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): exploratory reference audit regressions.
import hashlib
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from audit_horizons_chiron_samples import LATE_SHA, REFERENCE_SHA, TARGET_IDS, compare, pinned, reference_label


def fixture():
    bodies = sorted(set(REFERENCE_SHA) - {'Chiron'})
    samples, files, tables, lookup = [], [], {'Chiron':{}}, {}
    for i, body in enumerate(bodies):
        for j, period in enumerate(('early','late')):
            year = (1627 if period == 'early' else 1800) + i
            time = f'{year}-01-02 12:34:56'
            digest = f'{year:064x}'
            sample = {'body':body,'period':period,'candidate_year':year,'candidate_sha256':digest,'horizons_command':TARGET_IDS[body],
                      'aspect':'congiunzione','numeric_time':time}
            samples.append(sample)
            files.append({'year':year,'path':f'{year}.json','candidate_sha256':digest,'status':'unreviewed'})
            lookup[str(year)] = [tuple(sorted(('Chiron',body))) + ('congiunzione',time)]
            label = reference_label(time)
            tables['Chiron'][label] = 1.0
            if body not in LATE_SHA or period == 'late':
                key = 'late:'+body if body in LATE_SHA else body
                tables.setdefault(key,{})[label] = 1.0
    plan = {'kind':'PREDECLARED_EXPLORATORY_REFERENCE_SAMPLE_PLAN_NOT_COVERAGE',
            'exploratory_abs_arcsec_threshold':30,'coverage_certified':False,'accuracy_verified':False,
            'safe_to_import':False,'samples':samples}
    inv = {'kind':'LOCAL_UNREVIEWED_CANDIDATE_FILE_INVENTORY_NOT_COVERAGE',
           'coverage_certified':False,'accuracy_verified':False,'safe_to_import':False,'files':files}
    def load(_path,_digest,year): return lookup[year]
    return plan,inv,tables,load


class HorizonsSampleTests(unittest.TestCase):
    def test_missing_centers_are_reported_not_passed(self):
        plan,inv,tables,load = fixture()
        with patch('audit_horizons_chiron_samples.load_candidates', side_effect=load):
            report = compare(plan,inv,tables)
        self.assertEqual(report['measured_count'],17)
        self.assertEqual(report['reference_unavailable_count'],3)
        self.assertEqual(report['over_exploratory_30_arcsec'],0)
        self.assertFalse(report['accuracy_verified'])
        self.assertFalse(report['coverage_certified'])

    def test_barycenter_diagnostics_do_not_replace_missing_centers(self):
        plan,inv,tables,load = fixture()
        barycenters = {body:{} for body in LATE_SHA}
        for sample in plan['samples']:
            if sample['body'] in LATE_SHA and sample['period'] == 'early':
                barycenters[sample['body']][reference_label(sample['numeric_time'])] = 1.0
        with patch('audit_horizons_chiron_samples.load_candidates', side_effect=load):
            report = compare(plan,inv,tables,barycenters)
        self.assertEqual(report['measured_count'],17)
        self.assertEqual(report['reference_unavailable_count'],3)
        self.assertEqual(report['barycenter_diagnostic_count'],3)
        for row in report['samples']:
            if row['status'] == 'reference_unavailable':
                self.assertIn('system barycenter', row['barycenter_diagnostic']['target'])
                self.assertNotIn('exceeds_exploratory_30_arcsec', row)

    def test_detects_sample_corruption_and_missing_reference(self):
        plan,inv,tables,load = fixture()
        with patch('audit_horizons_chiron_samples.load_candidates', return_value=[]):
            with self.assertRaises(ValueError): compare(plan,inv,tables)
        del tables['Chiron'][reference_label(plan['samples'][0]['numeric_time'])]
        with patch('audit_horizons_chiron_samples.load_candidates', side_effect=load):
            with self.assertRaises(KeyError): compare(plan,inv,tables)

    def test_rejects_wrong_target_year_and_coverage_claim(self):
        for mode in ('target','year','coverage'):
            plan,inv,tables,load = fixture()
            if mode == 'target': plan['samples'][0]['horizons_command'] = '6'
            if mode == 'year': plan['samples'][0]['candidate_year'] = 1900
            if mode == 'coverage': inv['safe_to_import'] = True
            with self.subTest(mode=mode), patch('audit_horizons_chiron_samples.load_candidates', side_effect=load):
                with self.assertRaises(ValueError): compare(plan,inv,tables)

    def test_pinned_input_requires_exact_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'reference.json'
            p.write_bytes(b'example')
            self.assertEqual(pinned(p,hashlib.sha256(b'example').hexdigest()),b'example')
            with self.assertRaises(ValueError): pinned(p,'0'*64)


if __name__ == '__main__': unittest.main()
