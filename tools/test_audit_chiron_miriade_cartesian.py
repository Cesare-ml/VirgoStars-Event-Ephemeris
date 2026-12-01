# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic audit controls and pinned summary; not scientific validation."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import audit_chiron_miriade_cartesian as audit


def fixture():
    inputs = {'mpc': {}, 'target': {}, 'assist_e25': {},
              'control_2026': {'lon': 15., 'pos': (2., 2., 3.)}}
    for label in ('2026', '2000', '1700', '0675', '0000'):
        inputs['car_'+label] = {'lon': 10., 'pos': (1., 2., 3.)}
        inputs['kep_'+label] = {'lon': 9., 'pos': (1., 2., 3.)}
    return inputs


class CartesianAuditTests(unittest.TestCase):
    def test_committed_summary_digest_and_unreviewed_flags(self):
        path = Path(__file__).resolve().parents[1] / 'docs/evidence/chiron-miriade-cartesian-audit-2026-12-01.json'
        raw = path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), 'c44abdfb9780903d3c37cdb38d8a17303337b85264eb061f8ead283587191ce1')
        data = json.loads(raw)
        self.assertEqual(data['input_sha256'], audit.HASHES)
        self.assertEqual([x['year'] for x in data['samples']], ['2026', '2000', '1700', '0675', '0000'])
        self.assertNotIn('assist_car_minus_miriade_car_degrees', data['samples'][-1])
        for key in ('accuracy_verified', 'coverage_certified', 'safe_to_import'):
            self.assertIs(data[key], False)

    @patch.object(audit, 'check_input')
    @patch.object(audit, 'read_state', return_value=[1., 2., 3., 0., 0., 0.])
    @patch.object(audit, 'point', side_effect=lambda payload, _epoch: (payload['lon'], payload['pos']))
    @patch.object(audit, 'integration')
    def test_displaced_control_must_change_returned_position(self, integration, _point, _state, _check):
        integration.return_value = {audit.EPOCHS[y]: {'longitude_deg': 11.} for y in ('2026', '2000', '1700', '0675')}
        values = fixture(); result = audit.audit(values)
        self.assertEqual(result['samples'][-1]['miriade_car_minus_kep_degrees'], 1.)
        self.assertNotIn('assist_car_minus_miriade_car_degrees', result['samples'][-1])
        self.assertIs(result['coverage_certified'], False)
        bad = copy.deepcopy(values); bad['control_2026']['pos'] = (1., 2., 3.)
        with self.assertRaises(ValueError): audit.audit(bad)
        bad = copy.deepcopy(values); bad['car_2026']['pos'] = (4., 2., 3.)
        with self.assertRaises(ValueError): audit.audit(bad)


if __name__ == '__main__': unittest.main()
