# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import audit_assist_chiron as audit


def fixture():
    reports = {}
    for name, epsilon in (('modern_e9', 1e-9), ('modern_e11', 1e-11),
                          ('ancient_e9', 1e-9), ('checkpoint_e9', 1e-9)):
        modern = name.startswith('modern')
        epochs = ([2461200.5, 2451544.5, 2341972.5] if modern else list(audit.EPOCHS.values()))
        rows = []
        for epoch in epochs:
            if modern:
                rows.append({'jd_tdb': epoch, 'position_au': [1, 2, 3], 'jpl_difference_au': 0.01})
            else:
                rows.append({'jd_tt': epoch, 'sun_ecliptic_j2000_longitude_deg': 359.0})
        reports[name] = {'mpc_sha256': audit.MPC, 'epsilon': epsilon, 'accuracy_verified': False,
                         'coverage_certified': False, 'epochs': rows}
    for label, epoch in audit.EPOCHS.items():
        reports['miriade_' + label] = {
            'sso': {'num': 2060, 'name': 'VirgoStarsMpcControl'},
            'coosys': {'epoch': 'J2000', 'equinox': 'J2000', 'system': 'ec_ICRF'},
            'ephemeris': {'time_scale': 'TT', 'planetary_theory': 'DE431',
                          'coordinates': 'rectangular', 'reference_frame': {
                              'type': 'astrometric J2000', 'plane': 'ecliptic', 'center': 'heliocenter'}},
            'unit': {'px': 'au', 'py': 'au'}, 'data': [{'Date': epoch, 'px': 1, 'py': 0}]}
    return {name: json.dumps(data).encode() for name, data in reports.items()}


class AuditTests(unittest.TestCase):
    def test_differences_wrap_and_remain_uncertified(self):
        result = audit.audit(fixture())
        self.assertEqual(result['historical'][0]['assist_minus_miriade_deg'], -1.0)
        self.assertEqual(result['modern'][0]['epsilon_position_difference_au'], 0.0)
        self.assertFalse(result['coverage_certified'])
        self.assertFalse(result['safe_to_import'])

    def test_incompatible_frame_is_rejected(self):
        inputs = fixture()
        data = json.loads(inputs['miriade_0000'])
        data['ephemeris']['reference_frame']['center'] = 'geocenter'
        inputs['miriade_0000'] = json.dumps(data).encode()
        with self.assertRaises(ValueError):
            audit.audit(inputs)

    def test_duplicate_epoch_is_rejected(self):
        inputs = fixture()
        data = json.loads(inputs['ancient_e9'])
        data['epochs'].append(data['epochs'][0])
        inputs['ancient_e9'] = json.dumps(data).encode()
        with self.assertRaises(ValueError):
            audit.audit(inputs)

    def test_nonfinite_and_undefined_longitudes_are_rejected(self):
        with self.assertRaises(ValueError):
            audit.angular_difference(math.nan, 0)
        inputs = fixture()
        data = json.loads(inputs['miriade_0000'])
        data['data'][0].update(px=0, py=0)
        with self.assertRaises(ValueError):
            audit.miriade_longitude(data, audit.EPOCHS['0000'])

    def test_cli_rejects_unpinned_input_without_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'untrusted.json'
            source.write_bytes(b'{}')
            output = root / 'report.json'
            args = [sys.executable, str(Path(audit.__file__))]
            for name in audit.HASHES:
                args.extend(['--' + name.replace('_', '-'), str(source)])
            result = subprocess.run(args + ['--output', str(output)], capture_output=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'SHA-256 mismatch', result.stderr)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
