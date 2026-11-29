# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): fail-closed batch residual audit tests.
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from audit_aspect_batch_residuals import load_batch, run_batch
from test_audit_aspect_residuals import fake_provider


def make_batch(root: Path) -> tuple[Path, str]:
    source = root / 'batch'
    staged = source / 'staged'
    staged.mkdir(parents=True)
    results = []
    for year in (1700, 1701):
        rows = [{'elA':'Chiron', 'elB':'Sun', 'aspetto':'sestile', 'dateEffettive':[f'{year}-01-01 00:00:00']}]
        data = json.dumps(rows).encode()
        (staged / f'{year}.json').write_bytes(data)
        results.append({'year':year, 'status':'unreviewed', 'record_count':1,
                        'candidate_sha256':hashlib.sha256(data).hexdigest()})
    summary = {'kind':'LOCAL_UNREVIEWED_BATCH', 'scope':'chiron', 'first_year':1700, 'last_year':1701,
               'coverage_certified':False, 'accuracy_verified':False, 'safe_to_import':False, 'results':results}
    data = json.dumps(summary).encode()
    path = source / 'summary.json'
    path.write_bytes(data)
    return path, hashlib.sha256(data).hexdigest()


class BatchResidualTests(unittest.TestCase):
    def test_pinned_summary_requires_complete_valid_years(self):
        with tempfile.TemporaryDirectory() as directory:
            path, digest = make_batch(Path(directory))
            self.assertEqual([r['year'] for r in load_batch(path, digest)], [1700, 1701])
            with self.assertRaises(ValueError):
                load_batch(path, '0' * 64)
            content = json.loads(path.read_text())
            for mutation in ('failed', 'duplicate', 'coverage', 'missing'):
                value = json.loads(json.dumps(content))
                if mutation == 'failed': value['results'][0]['status'] = 'failed'
                if mutation == 'duplicate': value['results'][1]['year'] = 1700
                if mutation == 'coverage': value['coverage_certified'] = True
                if mutation == 'missing': value['results'].pop()
                raw = json.dumps(value).encode()
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    load_batch(path, hashlib.sha256(raw).hexdigest())

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for provider integration')
    def test_real_batch_preserves_output_and_fails_bad_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            summary, digest = make_batch(root)
            provider = root / 'provider' / 'provider.cjs'
            provider.parent.mkdir()
            fake_provider(provider)
            with self.assertRaises(ValueError):
                run_batch(summary, digest, provider, summary.parent / 'inside', 2, 5, 30)
            report = run_batch(summary, digest, provider, root / 'out', 2, 5, 30)
            self.assertEqual(report['record_count'], 2)
            self.assertTrue(report['provider_identity_consistent_self_reported'])
            self.assertFalse(report['accuracy_verified'])
            self.assertEqual([r['status'] for r in report['results']], ['unreviewed', 'unreviewed'])
            old = (root / 'out' / 'summary.json').read_bytes()
            with self.assertRaises(FileExistsError):
                run_batch(summary, digest, provider, root / 'out', 2, 5, 30)
            self.assertEqual((root / 'out' / 'summary.json').read_bytes(), old)
            (summary.parent / 'staged' / '1701.json').write_text('corrupt')
            report = run_batch(summary, digest, provider, root / 'failed', 2, 5, 30)
            self.assertEqual([r['status'] for r in report['results']], ['unreviewed', 'failed'])
            self.assertFalse((root / 'failed' / '1701.json').exists())
            self.assertFalse(report['coverage_certified'])

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for provider integration')
    def test_inconsistent_metadata_and_whole_year_timeout_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            summary, digest = make_batch(root)
            provider = root / 'provider' / 'provider.cjs'
            provider.parent.mkdir()
            fake_provider(provider)
            content = provider.read_text(encoding='utf8').replace("'a'.repeat(64)", "require('crypto').randomBytes(32).toString('hex')")
            provider.write_text(content, encoding='utf8')
            report = run_batch(summary, digest, provider, root / 'inconsistent', 2, 5, 30)
            self.assertFalse(report['provider_identity_consistent_self_reported'])
            self.assertEqual(len(report['provider_metadata_hashes_self_reported']), 2)
            fake_provider(provider, 'hang')
            report = run_batch(summary, digest, provider, root / 'timeout', 2, 5, 1)
            self.assertEqual([r['status'] for r in report['results']], ['failed', 'failed'])
            self.assertFalse(report['provider_identity_consistent_self_reported'])
            self.assertFalse((root / 'timeout' / '1700.json').exists())


if __name__ == '__main__':
    unittest.main()
