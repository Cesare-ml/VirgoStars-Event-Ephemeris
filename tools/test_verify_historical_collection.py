# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic source integration against the installed native Rust binding."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from verify_historical_collection import prepare, read_pinned, verify


class HistoricalCollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def make_source(self, name, origin, label, times):
        rows = [{'aspetto':'congiunzione', 'elA':'Sun', 'elB':'Moon',
                 'dataIngresso':time, 'dataUscita':time, 'dateEffettive':[time]} for time in times]
        path = self.root / name
        raw = json.dumps(rows).encode()
        path.write_bytes(raw)
        return {'origin':origin, 'year_label':label, 'path':str(path),
                'sha256':hashlib.sha256(raw).hexdigest(), 'expected_count':len(times)}

    def test_cross_year_events_and_duplicates_are_preserved(self):
        first = self.make_source('first.json', 'historical', 1969,
                                 ['1968-12-31 23:59:59', '1970-01-01 00:00:00'])
        second = self.make_source('second.json', 'recovered', 1970,
                                  ['1970-01-01 00:00:00', '1971-01-01 00:00:00'])
        report = verify([first, second], 1969, 1970)
        rows = report['interval_summary']
        self.assertEqual([row['source_occurrences'] for row in rows], [1, 0, 2, 1])
        self.assertEqual([row['exact_grouped_records'] for row in rows], [1, 0, 1, 1])
        self.assertEqual(report['source_occurrences_outside_labeled_year'], {'historical':2, 'recovered':1})
        self.assertEqual(report['source_occurrences'], 4)
        self.assertEqual(report['exact_grouped_records'], 3)
        self.assertIs(report['coverage_certified'], False)

    def test_mismatch_and_hash_tampering_fail(self):
        source = self.make_source('one.json', 'historical', 1970, ['1970-01-01 00:00:00'])
        with self.assertRaisesRegex(ValueError, 'count mismatch'):
            verify([dict(source, expected_count=2)], 1970, 1970)
        Path(source['path']).write_text('[]')
        with self.assertRaises(ValueError): verify([source], 1970, 1970)
        path = self.root / 'manifest.json'
        path.write_text('{}')
        with self.assertRaises(ValueError): read_pinned(path, '0' * 64)

    def test_pinned_inventories_and_missing_years_are_checked(self):
        source = self.make_source('tabella_aspetti_1970.json','historical',1970,['1970-01-01 00:00:00'])
        other = self.make_source('recovered.json','recovered',1971,['1971-01-01 00:00:00'])
        history = {'kind':'RECORDED_SOURCE_INVENTORY_NOT_VALIDATION','source_window_inclusive_years':[0,2200],
                   'years_with_invalid_rows':[],'missing_source_years':[y for y in range(2201) if y!=1970],
                   'totals':{'exact_timestamps':1}, 'files':[{'year':1970,'sha256':source['sha256'],
                   'counts':{'exact_timestamps':1}}]}
        recovered = {'kind':'LOCAL_UNREVIEWED_ASPECT_COLLECTION_NOT_COVERAGE','coverage_certified':False,
                     'accuracy_verified':False,'safe_to_import':False,'source_count':1,'source_occurrences':1,
                     'sources':[{'year':1971,'path':other['path'],'sha256':other['sha256'],'expected_count':1}]}
        def write(name, value):
            raw=json.dumps(value).encode();path=self.root/name;path.write_bytes(raw)
            return path,hashlib.sha256(raw).hexdigest()
        h,hh=write('history.json',history);r,rh=write('recovered-manifest.json',recovered)
        sources=prepare(h,hh,self.root,r,rh)
        self.assertEqual(len(sources),2)
        self.assertEqual(verify(sources,1970,1971)['source_occurrences'],2)
        history['missing_source_years'].remove(1969)
        h,hh=write('history.json',history)
        with self.assertRaisesRegex(ValueError,'inventory year'):prepare(h,hh,self.root,r,rh)


if __name__ == '__main__':
    unittest.main()
