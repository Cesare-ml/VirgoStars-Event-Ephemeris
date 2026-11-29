# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): exercise installed grouped aspect reader.
"""Synthetic installed-native integration tests, not astronomy validation."""
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest

from virgostars_events import LegacyAspectCollection
from virgostars_events._native import NativeAspectCollectionReader


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.a = self.root / 'a.json'
        self.b = self.root / 'b.json'
        common = {'aspetto':'congiunzione','elA':'Sun','elB':'Moon',
                  'dataIngresso':'1969-12-31 23:59:59','dataUscita':'1970-01-01 00:00:02',
                  'dateEffettive':['1970-01-01 00:00:00']}
        zero = {'aspetto':'trigono','elA':'Mars','elB':'Moon',
                'dataIngresso':'0000-01-01 00:00:00','dataUscita':'0000-01-01 00:00:01',
                'dateEffettive':['0000-01-01 00:00:00']}
        second = dict(common, elA='Moon', elB='Sun',
                      dateEffettive=['1970-01-01 00:00:00','1970-01-01 00:00:01'])
        self.ha = self.write(self.a, [common, zero])
        self.hb = self.write(self.b, [second, dict(zero, elA='Moon', elB='Mars')])

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def write(path, data):
        raw = json.dumps(data).encode()
        path.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def open(self):
        return LegacyAspectCollection.open([(self.b, self.hb.upper()), (self.a, self.ha)], assume_utc_posix=True)

    def test_grouping_sources_bounds_filters_and_year_zero(self):
        with self.open() as collection:
            result = collection.between(0, 2_000_000, body_a='Sun', body_b='Moon', aspect='conjunction')
            self.assertEqual(result['source_sha256'], sorted([self.ha, self.hb]))
            self.assertFalse(result['coverage_reviewed'])
            self.assertEqual(result['time_interpretation'], 'assumed_utc_posix')
            self.assertEqual([e['timestamp_us'] for e in result['events']], [0, 1_000_000])
            self.assertEqual([s['sha256'] for s in result['events'][0]['sources']], sorted([self.ha,self.hb]))
            self.assertEqual(len(result['events'][1]['sources']), 1)
            self.assertEqual(result['events'][1]['sources'][0]['source_occurrence'], 1)
            self.assertEqual(len(collection.between(0, 1_000_000)['events']), 1)
            year_zero = -62_167_219_200_000_000
            self.assertEqual(len(collection.between(year_zero, year_zero + 1)['events'][0]['sources']), 2)
            self.a.write_text('changed')
            self.assertEqual(len(collection.between(0, 1_000_000)['events'][0]['sources']), 2)
        self.assertTrue(collection.closed)
        with self.assertRaises(RuntimeError): collection.between(0, 1)
        with self.assertRaises(ValueError): self.open()

    def test_invalid_inputs_and_direct_native_guards(self):
        for sources, assume in [([], True), ([(self.a,self.ha)], False),
                ([(self.a,self.ha), (self.a,self.ha.upper())], True), ([(self.a,'bad')], True)]:
            with self.assertRaises(ValueError): LegacyAspectCollection.open(sources, assume_utc_posix=assume)
        with self.assertRaises(ValueError): NativeAspectCollectionReader([(str(self.a),self.ha)], False)
        with self.assertRaises(ValueError): NativeAspectCollectionReader([(str(self.a),self.ha)] * 2, True)
        with self.assertRaisesRegex(ValueError, '4096'):
            LegacyAspectCollection.open([(self.a,self.ha)] * 4097, assume_utc_posix=True)
        with self.assertRaisesRegex(ValueError, '4096'):
            NativeAspectCollectionReader([(str(self.a),self.ha)] * 4097, True)
        with self.open() as collection:
            with self.assertRaises(ValueError): collection.between(0, 0)
            with self.assertRaises(TypeError): collection.between(False, 1)
            with self.assertRaises(ValueError): collection.between(0, 1, body_a='Sun')
            with self.assertRaises(ValueError): collection.between(0, 1, aspect='unknown')

    def test_malformed_native_provenance_is_rejected(self):
        hashes = tuple(sorted([self.ha,self.hb]))
        event = {'timestamp_us':0,'body_a':'Moon','body_b':'Sun','aspect':'conjunction',
                 'sources':[{'sha256':hashes[0],'source_row':0,'source_occurrence':0}]}
        class Fake:
            def __init__(self, result): self.result = result
            def between_us(self, *args): return json.dumps(self.result)
        def result(): return {'source_sha256':list(hashes),'coverage_reviewed':False,
                              'time_interpretation':'assumed_utc_posix','events':[json.loads(json.dumps(event))]}
        for mode in ('coverage','hashes','unknown','duplicate','empty','ordinal','out_of_range'):
            raw = result()
            if mode == 'coverage': raw['coverage_reviewed'] = True
            if mode == 'hashes': raw['source_sha256'] = list(reversed(hashes))
            if mode == 'unknown': raw['events'][0]['sources'][0]['sha256'] = '0' * 64
            if mode == 'duplicate': raw['events'][0]['sources'] *= 2
            if mode == 'empty': raw['events'][0]['sources'] = []
            if mode == 'ordinal': raw['events'][0]['sources'][0]['source_row'] = True
            if mode == 'out_of_range': raw['events'][0]['timestamp_us'] = 1
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                LegacyAspectCollection(Fake(raw), hashes).between(0, 1)

    def test_oversized_grouped_result_is_not_truncated(self):
        origin = datetime(1970, 1, 1)
        row = {'aspetto':'sestile','elA':'Mars','elB':'Venus','dataIngresso':'1970-01-01 00:00:00',
               'dataUscita':'1970-01-01 03:00:00',
               'dateEffettive':[(origin+timedelta(seconds=i)).strftime('%Y-%m-%d %H:%M:%S') for i in range(10_001)]}
        digest = self.write(self.a, [row])
        with LegacyAspectCollection.open([(self.a,digest)], assume_utc_posix=True) as collection:
            with self.assertRaisesRegex(ValueError, '10000'): collection.between(0, 10_001_000_000)
            self.assertEqual(len(collection.between(0, 1_000_000)['events']), 1)

    def test_explicit_continuous_pair_does_not_change_recorded_query(self):
        row = {'aspetto':'opposizione', 'elA':'true Node', 'elB':'true Node Sud',
               'dataIngresso':'1969-12-31 23:59:59', 'dataUscita':'1970-01-01 00:00:02',
               'dateEffettive':['1970-01-01 00:00:00']}
        self.ha = self.write(self.a, [row])
        with self.open() as collection:
            kwargs = dict(body_a='true Node Sud', body_b='true Node', aspect='opposition',
                          convention='legacy_derived_opposites')
            self.assertEqual(len(collection.between(0, 1, body_a=kwargs['body_a'],
                             body_b=kwargs['body_b'], aspect='opposition')['events']), 1)
            result = collection.classify_pair(0, 1, **kwargs)
            self.assertEqual(result['classification'], 'declared_continuous_opposition')
            self.assertEqual((result['start_us'], result['end_us']), (0, 1))
            self.assertIs(result['coverage_reviewed'], False)
            self.assertNotIn('events', result)
            self.assertEqual(collection.classify_pair(0, 1, body_a='osc. Apogee', body_b='osc. Perigee',
                aspect='opposition', convention=kwargs['convention'])['classification'], 'declared_continuous_opposition')
            discrete = collection.classify_pair(0, 1, body_a='Sun', body_b='Moon',
                aspect='conjunction', convention=kwargs['convention'])
            self.assertEqual(discrete['classification'], 'recorded_events')
            self.assertEqual(len(discrete['result']['events']), 1)
            self.assertEqual(collection.classify_pair(0, 1, **dict(kwargs, aspect='trine'))['classification'], 'recorded_events')
            with self.assertRaises(ValueError): collection.classify_pair(0, 1, **dict(kwargs, convention=''))
            with self.assertRaises(ValueError): collection.classify_pair(0, 0, **kwargs)
            with self.assertRaises(ValueError): collection._native.declared_opposition('', 'Moon', 0, 1)
        with self.assertRaises(RuntimeError): collection.classify_pair(0, 1, **kwargs)


if __name__ == '__main__': unittest.main()
