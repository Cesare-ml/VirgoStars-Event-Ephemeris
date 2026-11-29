# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): exercise installed Rust-backed aspect reader.
"""Requires a compiled binding: these are synthetic, not scientific data."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest

from virgostars_events import LegacyAspectArchive
from virgostars_events._native import NativeAspectReader

ROWS = [
    {'aspetto': 'opposizione', 'elA': 'Venus', 'elB': 'Mars',
     'dataIngresso': '1969-12-31 23:59:57', 'dataUscita': '1970-01-01 00:00:02',
     'dateEffettive': ['1969-12-31 23:59:59', '1970-01-01 00:00:01']},
    {'aspetto': 'congiunzione', 'elA': 'Moon', 'elB': 'Sun',
     'dataIngresso': '1970-01-01 00:00:00', 'dataUscita': '1970-01-01 00:00:02',
     'dateEffettive': ['1970-01-01 00:00:00']},
    {'aspetto': 'trigono', 'elA': 'Moon', 'elB': 'Mars',
     'dataIngresso': '0000-01-01 00:00:00', 'dataUscita': '0000-01-01 00:00:01',
     'dateEffettive': ['0000-01-01 00:00:00']},
]


class NativeLegacyAspectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'fictional.json'
        raw = json.dumps(ROWS).encode()
        self.path.write_bytes(raw)
        self.sha = hashlib.sha256(raw).hexdigest()

    def tearDown(self):
        self.tmp.cleanup()

    def open(self):
        return LegacyAspectArchive.open(self.path, expected_sha256=self.sha, assume_utc_posix=True)

    def test_pair_filter_half_open_and_unreviewed_metadata(self):
        with self.open() as archive:
            result = archive.between(-1_000_000, 1_000_000)
            self.assertFalse(result['coverage_reviewed'])
            self.assertEqual(result['time_interpretation'], 'assumed_utc_posix')
            self.assertEqual(result['sha256'], self.sha)
            self.assertEqual([r['timestamp_us'] for r in result['events']], [-1_000_000, 0])
            pair = archive.between(-2_000_000, 2_000_000, body_a='Venus', body_b='Mars',
                                   aspect='opposition')['events']
            self.assertEqual([r['timestamp_us'] for r in pair], [-1_000_000, 1_000_000])
            self.assertEqual((pair[0]['body_a'], pair[0]['body_b']), ('Mars', 'Venus'))
        self.assertTrue(archive.closed)
        with self.assertRaises(RuntimeError):
            archive.between(0, 1)

    def test_year_zero_works_without_datetime(self):
        with self.open() as archive:
            origin = -62_167_219_200_000_000
            events = archive.between(origin, origin + 1)['events']
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]['aspect'], 'trine')

    def test_source_changes_do_not_change_opened_reader(self):
        with self.open() as archive:
            self.path.write_text('changed', encoding='utf8')
            self.assertEqual(len(archive.between(-2_000_000, 2_000_000)['events']), 3)
        with self.assertRaises(ValueError):
            self.open()

    def test_invalid_inputs_and_filters_fail(self):
        with self.assertRaises(ValueError):
            LegacyAspectArchive.open(self.path, expected_sha256=self.sha, assume_utc_posix=False)
        with self.assertRaises(ValueError):
            NativeAspectReader(str(self.path), self.sha, False)
        with self.open() as archive:
            for start, end in [(0, 0), (1, 0), (-(1 << 63)-1, 0)]:
                with self.assertRaises(ValueError):
                    archive.between(start, end)
            with self.assertRaises(TypeError):
                archive.between(False, 1)
            with self.assertRaises(ValueError):
                archive.between(0, 1, body_a='Mars')
            with self.assertRaises(ValueError):
                archive.between(0, 1, aspect='not-an-aspect')

    def test_native_response_must_retain_time_and_coverage_guards(self):
        class BadNative:
            def between_us(self, *args):
                return json.dumps({'sha256': self_sha, 'coverage_reviewed': True,
                                   'time_interpretation': 'assumed_utc_posix', 'events': []})
        self_sha = self.sha
        archive = LegacyAspectArchive(BadNative(), self.sha)
        with self.assertRaises(ValueError):
            archive.between(0, 1)
        class DuplicateNative:
            def between_us(self, *args):
                event = {'timestamp_us': 0, 'body_a': 'Mars', 'body_b': 'Venus',
                         'aspect': 'opposition', 'source_row': 0, 'source_occurrence': 0}
                return json.dumps({'sha256': self_sha, 'coverage_reviewed': False,
                                   'time_interpretation': 'assumed_utc_posix', 'events': [event, event]})
        with self.assertRaises(ValueError):
            LegacyAspectArchive(DuplicateNative(), self.sha).between(0, 1)

    def test_large_query_fails_instead_of_truncating(self):
        origin = datetime(1970, 1, 1)
        row = {'aspetto': 'sestile', 'elA': 'Mars', 'elB': 'Venus',
               'dataIngresso': '1970-01-01 00:00:00', 'dataUscita': '1970-01-01 03:00:00',
               'dateEffettive': [(origin + timedelta(seconds=i)).strftime('%Y-%m-%d %H:%M:%S')
                                 for i in range(10_001)]}
        raw = json.dumps([row]).encode()
        self.path.write_bytes(raw)
        self.sha = hashlib.sha256(raw).hexdigest()
        with self.open() as archive:
            with self.assertRaisesRegex(ValueError, '10000'):
                archive.between(0, 10_001_000_000)
            self.assertEqual(len(archive.between(0, 1_000_000)['events']), 1)


if __name__ == '__main__':
    unittest.main()
