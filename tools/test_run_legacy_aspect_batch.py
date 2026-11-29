# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic batch safety and staging tests.
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import run_legacy_aspect_batch as subject


class LegacyBatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.backend = self.root / 'backend'
        self.ephemeris = self.root / 'ephemeris'
        self.backend.mkdir()
        self.ephemeris.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def source(self, body='Chiron'):
        rows = [{'aspetto': 'sestile', 'elA': body, 'elB': 'Sun',
                 'dataIngresso': '1700-01-01 00:00:00', 'dataUscita': '1700-01-03 00:00:00',
                 'dateEffettive': ['1700-01-02 12:00:00']}]
        data = json.dumps(rows).encode()
        path = self.root / 'source.json'
        path.write_bytes(data)
        manifest = {'kind': 'LOCAL_UNREVIEWED_CANDIDATES', 'year': 1700, 'scope': 'chiron',
                    'source_sha256': subject.SOURCE_SHA, 'source_output_sha256': hashlib.sha256(data).hexdigest(),
                    'source_output_bytes': len(data), 'coverage_certified': False,
                    'accuracy_verified': False, 'safe_to_import': False}
        return path, manifest

    def test_stages_with_provenance_and_never_overwrites(self):
        source, manifest = self.source()
        dest = self.root / 'staged.json'
        result = subject.checked_stage(1700, 'chiron', source, manifest, dest)
        self.assertEqual(result['record_count'], 1)
        self.assertEqual(result['candidate_sha256'], hashlib.sha256(dest.read_bytes()).hexdigest())
        self.assertEqual(json.loads(dest.read_text(encoding='utf8'))[0]['staging_status'], 'unreviewed')
        with self.assertRaises(FileExistsError):
            subject.checked_stage(1700, 'chiron', source, manifest, dest)

    def test_fails_closed_on_digest_manifest_and_scope_mismatches(self):
        source, manifest = self.source()
        dest = self.root / 'staged.json'
        for changed in (dict(manifest, source_output_sha256='0' * 64),
                        dict(manifest, source_output_bytes=0),
                        dict(manifest, coverage_certified=True),
                        dict(manifest, year=1701)):
            with self.assertRaises(ValueError):
                subject.checked_stage(1700, 'chiron', source, changed, dest)
            self.assertFalse(dest.exists())
        source, manifest = self.source(body='Mars')
        with self.assertRaises(ValueError):
            subject.checked_stage(1700, 'chiron', source, manifest, dest)
        self.assertFalse(dest.exists())

    def test_output_path_must_be_outside_inputs(self):
        valid = self.root / 'new-batch'
        self.assertEqual(subject.validate_output(valid, self.backend, self.ephemeris), valid)
        for invalid in (self.backend / 'new-batch', self.ephemeris / 'new-batch', Path('relative')):
            with self.assertRaises(ValueError):
                subject.validate_output(invalid, self.backend, self.ephemeris)

    def test_all_scope_accepts_non_chiron_events(self):
        source, manifest = self.source(body='Mars')
        manifest['scope'] = 'all'
        result = subject.checked_stage(1700, 'all', source, manifest, self.root / 'all.json')
        self.assertEqual(result['record_count'], 1)

    def test_invalid_source_fails_before_output_creation(self):
        routines = self.backend / 'routines'
        routines.mkdir()
        (routines / 'calcolo-aspetti-per-db.js').write_text('not the owner calculator')
        args = argparse.Namespace(first_year=1700, last_year=1701, scope='chiron', workers=2,
                                  timeout_seconds=60, backend=self.backend, ephemeris=self.ephemeris,
                                  output=self.root / 'new-batch')
        with patch.object(subject.shutil, 'which', return_value='node'):
            with self.assertRaises(ValueError):
                subject.run_batch(args)
        self.assertFalse(args.output.exists())

    def test_failed_workers_are_recorded_without_staged_files(self):
        routines = self.backend / 'routines'
        routines.mkdir()
        data = b'synthetic calculator'
        (routines / 'calcolo-aspetti-per-db.js').write_bytes(data)
        args = argparse.Namespace(first_year=1700, last_year=1701, scope='chiron', workers=2,
                                  timeout_seconds=60, backend=self.backend, ephemeris=self.ephemeris,
                                  output=self.root / 'new-batch')
        with patch.object(subject.shutil, 'which', return_value='node'), \
                patch.object(subject, 'SOURCE_SHA', hashlib.sha256(data).hexdigest()), \
                patch.object(subject.subprocess, 'run', return_value=SimpleNamespace(returncode=1)):
            result = subject.run_batch(args)
        self.assertEqual([item['status'] for item in result['results']], ['failed', 'failed'])
        self.assertFalse(result['coverage_certified'])
        self.assertEqual(list((args.output / 'staged').iterdir()), [])
        saved = json.loads((args.output / 'summary.json').read_text(encoding='utf8'))
        self.assertEqual(saved, result)

    def test_worker_timeout_is_reported_without_staging(self):
        routines = self.backend / 'routines'
        routines.mkdir()
        data = b'synthetic calculator'
        (routines / 'calcolo-aspetti-per-db.js').write_bytes(data)
        args = argparse.Namespace(first_year=1700, last_year=1700, scope='chiron', workers=1,
                                  timeout_seconds=1, backend=self.backend, ephemeris=self.ephemeris,
                                  output=self.root / 'timed-out-batch')
        with patch.object(subject.shutil, 'which', return_value='node'), \
                patch.object(subject, 'SOURCE_SHA', hashlib.sha256(data).hexdigest()), \
                patch.object(subject.subprocess, 'run', side_effect=subprocess.TimeoutExpired('node', 1)):
            result = subject.run_batch(args)
        self.assertEqual(result['results'][0]['status'], 'failed')
        self.assertIn('TimeoutExpired', result['results'][0]['reason'])
        self.assertEqual(list((args.output / 'staged').iterdir()), [])


if __name__ == '__main__':
    unittest.main()
