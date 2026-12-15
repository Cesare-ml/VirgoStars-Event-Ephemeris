# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): fail-closed residual diagnostic tests.
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from audit_aspect_residuals import audit, load_candidates, residual_arcsec, timestamp_us


def fake_provider(path: Path, mode: str = 'ok') -> None:
    path.write_text('''
const readline = require('readline');
const mode = MODE;
console.log(JSON.stringify({protocol:mode === 'badmeta' ? 'wrong' : 'virgostars.longitude.v2',provider:'fake',version:'test',
 frame:process.env.TZ === 'UTC' ? 'geocentric-tropical-ecliptic-degrees' : 'wrong',input_time_scale:'utc-posix-microseconds',source_digest:'a'.repeat(64)}));
const rl = readline.createInterface({input:process.stdin});
rl.on('line', text => {
 const r = JSON.parse(text);
 if (mode === 'hang') return;
 if (mode === 'close') { process.exit(1); return; }
 console.log(JSON.stringify({body:mode === 'wrong' ? 'other' : r.body, utc_microseconds:r.utc_microseconds,
 longitude_degrees:r.body === 'Chiron' ? 359 : 59}));
});
rl.on('close', () => { if (mode === 'badexit') process.exitCode = 1; });
'''.replace('MODE', json.dumps(mode)), encoding='utf8')


class ResidualTests(unittest.TestCase):
    def test_circular_angles_and_invalid_values(self):
        self.assertEqual(residual_arcsec(359, 59, 'sestile'), 0)
        self.assertEqual(residual_arcsec(1, 359, 'congiunzione'), 7200)
        self.assertEqual(residual_arcsec(0, 180, 'opposizione'), 0)
        for a, b, kind in [(float('nan'), 0, 'congiunzione'), (360, 0, 'trigono'), (True, 0, 'trigono'), (0, 0, 'unknown')]:
            with self.assertRaises(ValueError):
                residual_arcsec(a, b, kind)
        self.assertEqual(timestamp_us('1970-01-01 00:00:00'), '0')
        self.assertEqual(timestamp_us('1969-12-31 23:59:59'), '-1000000')

    def test_candidate_integrity_and_duplicate_rejection(self):
        row = {'elA':'Chiron', 'elB':'Sun', 'aspetto':'sestile', 'dateEffettive':['1665-01-01 00:00:00']}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.json'
            data = json.dumps([row]).encode()
            path.write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            self.assertEqual(len(load_candidates(path, digest, '1665')), 1)
            for bad_hash, year in [('0' * 64, '1665'), (digest, '0000'), (digest, '1666'), ('bad', '1665')]:
                with self.assertRaises(ValueError):
                    load_candidates(path, bad_hash, year)
            data = json.dumps([row, row]).encode()
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                load_candidates(path, hashlib.sha256(data).hexdigest(), '1665')
            data = b'[{"elA":"Chiron","elA":"Moon"}]'
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                load_candidates(path, hashlib.sha256(data).hexdigest(), '1665')

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for provider integration')
    def test_real_pipe_and_mismatched_or_failed_provider(self):
        records = [('Chiron', 'Sun', 'sestile', '1665-01-01 00:00:00')]
        with tempfile.TemporaryDirectory() as directory:
            provider = Path(directory) / 'provider.cjs'
            fake_provider(provider)
            # Keep the real process environment intact. On Windows clearing and
            # restoring it loses empty values such as Git configuration entries.
            with patch('audit_aspect_residuals.os.environ', {**os.environ, 'TZ': 'Europe/Rome'}):
                result = asyncio.run(audit(records, provider, 5))
            self.assertEqual(result['record_count'], 1)
            self.assertEqual(result['largest_absolute_residual_arcsec'], 0)
            self.assertFalse(result['accuracy_verified'])
            self.assertFalse(result['coverage_certified'])
            for mode in ('wrong', 'close', 'badmeta', 'badexit'):
                fake_provider(provider, mode)
                with self.assertRaises((ValueError, BrokenPipeError, ConnectionResetError)):
                    asyncio.run(audit(records, provider, 5))
            fake_provider(provider, 'hang')
            with self.assertRaises(TimeoutError):
                asyncio.run(audit(records, provider, 1))

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for provider integration')
    def test_cli_never_overwrites_or_writes_failed_report(self):
        row = {'elA':'Chiron', 'elB':'Sun', 'aspetto':'sestile', 'dateEffettive':['1665-01-01 00:00:00']}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate, provider, output = root / 'source.json', root / 'provider.cjs', root / 'report.json'
            data = json.dumps([row]).encode()
            candidate.write_bytes(data)
            fake_provider(provider, 'wrong')
            command = [sys.executable, str(Path(__file__).with_name('audit_aspect_residuals.py')),
                '--candidate', str(candidate), '--sha256', hashlib.sha256(data).hexdigest(), '--year', '1665',
                '--provider', str(provider), '--output', str(output), '--timeout-seconds', '5']
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())
            fake_provider(provider)
            output.write_text('keep', encoding='utf8')
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(output.read_text(encoding='utf8'), 'keep')


if __name__ == '__main__':
    unittest.main()
