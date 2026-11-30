# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import audit_chiron_adaptive_convergence as audit
from test_audit_assist_chiron import fixture as old_fixture


def fixture():
    old = old_fixture()
    reports = {}
    reports['plan'] = {'samples': [{'label': name} for name in sorted(audit.LABELS)],
                       'accuracy_verified': False, 'coverage_certified': False}
    common = {'adaptive_mode': 2, 'accuracy_verified': False, 'coverage_certified': False}
    for suffix, epsilon in (('19', 1e-19), ('21', 1e-21)):
        base = dict(common, epsilon=epsilon)
        reports['nominal_' + suffix] = dict(base, epochs=[
            {'jd_tt': audit.EPOCHS[y], 'sun_ecliptic_j2000_longitude_deg': 359.0}
            for y in ('1700', '0674', '0000')])
        entries = [{'label': label, 'longitude_deg': 0.0} for label in sorted(audit.LABELS)]
        reports['covariance_' + suffix] = dict(base, plan_sha256=audit.HASHES['plan'],
            simultaneous_massless_particles=13, safe_to_import=False, epochs=[
                {'jd_tt': audit.EPOCHS[y], 'samples': entries} for y in ('2000', '1700', '0674', '0000')])
        reports['light_' + suffix] = dict(base, rows=[
            {'year': y, 'jd_tt': epoch, 'delay_days': 0.1, 'assist_astrometric_lon_deg': 359.0,
             'miriade_astrometric_lon_deg': 0.0} for y, epoch in audit.EPOCHS.items()])
        reports['modern_' + suffix] = dict(base, epochs=[
            {'jd_tdb': audit.EPOCHS[y], 'position_au': [1, 2, 3], 'jpl_difference_au': 0.01,
             'sanity_pass': True} for y in ('2026', '2000', '1700')])
    template = json.loads(old['miriade_0000'])
    for year, epoch in audit.EPOCHS.items():
        item = json.loads(json.dumps(template))
        item['data'][0]['Date'] = epoch
        reports['miriade_' + year] = item
    return {name: json.dumps(item).encode() for name, item in reports.items()}


class AuditTests(unittest.TestCase):
    def test_consistent_synthetic_data_remain_uncertified(self):
        result = audit.audit(fixture())
        self.assertEqual(result['covariance'][0]['samples'], 13)
        self.assertEqual(result['light_time'][0]['assist_minus_miriade_deg'], -1)
        self.assertFalse(result['accuracy_verified'])
        self.assertFalse(result['safe_to_import'])

    def test_missing_or_duplicate_sample_fails(self):
        inputs = fixture()
        report = json.loads(inputs['covariance_19'])
        report['epochs'][0]['samples'][0] = report['epochs'][0]['samples'][1]
        inputs['covariance_19'] = json.dumps(report).encode()
        with self.assertRaises(ValueError):
            audit.audit(inputs)

    def test_model_or_epoch_mismatch_fails(self):
        inputs = fixture()
        report = json.loads(inputs['miriade_0000'])
        report['ephemeris']['reference_frame']['center'] = 'geocenter'
        inputs['miriade_0000'] = json.dumps(report).encode()
        with self.assertRaises(ValueError):
            audit.audit(inputs)

    def test_false_validation_claim_fails(self):
        inputs = fixture()
        report = json.loads(inputs['nominal_19'])
        report['accuracy_verified'] = True
        inputs['nominal_19'] = json.dumps(report).encode()
        with self.assertRaises(ValueError):
            audit.audit(inputs)

    def test_cli_rejects_unpinned_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / 'input.json', root / 'output.json'
            source.write_text('{}')
            args = [sys.executable, str(Path(audit.__file__))]
            for name in audit.HASHES:
                args.extend(['--' + name.replace('_', '-'), str(source)])
            result = subprocess.run(args + ['--output', str(output)], capture_output=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'SHA-256 mismatch', result.stderr)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
