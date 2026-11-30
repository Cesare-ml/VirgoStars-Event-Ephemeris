# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import datetime as dt
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import audit_outer_1993_recovery as audit


def times(start, count, step=1):
    begin = dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc)
    return [begin + dt.timedelta(seconds=i * step) for i in range(count)]


def fixture():
    payload = {}
    daily = times('1993-01-01T00:00:00', 366, 86400)
    feb, aug, octo = (dt.date(1993, 2, 3), dt.date(1993, 8, 21), dt.date(1993, 10, 25))
    def day_sign(t):
        return -1 if t.date() < feb else 1 if t.date() < aug else -1 if t.date() < octo else 1
    def row_map(values):
        return {t.strftime('%Y-%b-%d %H:%M:%S.000'): (lon % 360, 60.0) for t, lon in values}
    payload['uranus_daily'] = row_map([(t, day_sign(t)) for t in daily])
    payload['neptune_daily'] = row_map([(t, 0) for t in daily])
    center = (times('1993-02-02T08:06:20',11) + times('1993-08-20T07:53:40',21)
              + times('1993-10-24T20:08:10',11))
    bary = (times('1993-02-02T08:06:05',16) + times('1993-08-20T07:54:10',16)
            + times('1993-10-24T20:07:45',16))
    center_signs = [-1 if i < n//2 else 1 for n in (11,21,11) for i in range(n)]
    bary_signs = [-1 if i < n//2 else 1 for n in (16,16,16) for i in range(n)]
    payload['uranus_center'] = row_map(list(zip(center, center_signs)))
    payload['neptune_center'] = row_map([(t, 0) for t in center])
    payload['uranus_bary'] = row_map(list(zip(bary, bary_signs)))
    payload['neptune_bary'] = row_map([(t, 0) for t in bary])
    selected = [center[i] for i in (0, 10, 11, 31, 32, 42)]
    payload['uranus_compare'] = row_map([(t, 0.001) for t in selected])
    payload['neptune_compare'] = row_map([(t, 0) for t in selected])
    for mode in ('swiss', 'de441'):
        digest = ('0b7e416e3c1be9e6a0dd1d711dae7f7685793a0e7df13f76363a493dc27b6ea1' if mode == 'swiss'
                  else '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da')
        payload[mode] = {'kind': 'UNREVIEWED_SWISS_1993_OUTER_CONJUNCTION_BRACKETS',
            'mode': mode, 'data_file_sha256_observed': digest, 'swiss_version': '2.09.03',
            'source_flags': 'SEFLG_SWIEPH | SEFLG_SPEED' if mode == 'swiss' else 'SEFLG_JPLEPH | SEFLG_SPEED',
            'file_use_not_independently_verified': True,
            'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
            'candidates': [{'lower_utc': date+'T08:00:00Z', 'upper_utc': date+'T08:00:01Z',
                            'lower_residual_degrees': -1, 'upper_residual_degrees': 1} for date in audit.DATES]}
    return payload


class RecoveryTests(unittest.TestCase):
    def test_zero_rounding_does_not_create_an_exact_instant(self):
        t = times('1993-02-02T08:00:00', 3)
        found = audit.crossings(list(zip(t, [-0.1, 0, 0.1])))
        self.assertEqual((found[0][0][0], found[0][1][0]), (t[0], t[2]))

    def test_wrap_is_not_a_crossing(self):
        t = times('1993-02-02T08:00:00', 2)
        self.assertEqual(audit.crossings(list(zip(t, [-179, 179]))), [])

    def test_full_fixture_returns_three_unreviewed_brackets(self):
        with mock.patch.object(audit, 'rows', side_effect=lambda data, target: data):
            result = audit.audit(fixture())
        self.assertEqual(len(result['candidates']), 3)
        self.assertFalse(result['safe_to_import'])
        self.assertFalse(result['coverage_certified'])
        self.assertEqual(len(result['center_barycenter_differences']), 6)

    def test_missing_grid_and_claimed_certification_fail(self):
        data = fixture()
        data['uranus_daily'].pop(next(iter(data['uranus_daily'])))
        with mock.patch.object(audit, 'rows', side_effect=lambda item, target: item):
            with self.assertRaises(ValueError):
                audit.audit(data)
        data = fixture()
        data['swiss']['accuracy_verified'] = True
        with self.assertRaises(ValueError):
            audit.checked_local(data['swiss'], 'swiss')

    def test_local_bracket_wrong_date_or_sign_is_rejected(self):
        data = fixture()['de441']
        data['candidates'][0]['upper_residual_degrees'] = -1
        with self.assertRaises(ValueError):
            audit.checked_local(data, 'de441')

    def test_cli_rejects_unpinned_input_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'source.json', Path(directory) / 'output.json'
            source.write_text('{}')
            cmd = [sys.executable, audit.__file__]
            for name in audit.INPUTS:
                cmd.extend(['--' + name.replace('_', '-'), str(source)])
            result = subprocess.run(cmd + ['--output', str(output)], capture_output=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'SHA-256 mismatch', result.stderr)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
