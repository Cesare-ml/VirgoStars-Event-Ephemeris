# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Check committed research evidence identity and cross-report links."""
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]/'docs'/'evidence'
HASHES={
 'uranus-pluto':{'plan':'fd9dfe203fb3531999a6ebe114c5e535a7acd8d1d313977d80ad3f37f646a7cf',
                 'audit':'e8a891857b92122b8ed06c8605688bcac2fb45778bc148172a96effe29a60f8f',
                 'controls-audit':'699984d030ca8290107885c0a1d6a83e713234e96c4c0dda550e25dfd7f81a7c'},
 'neptune-pluto':{'plan':'42be48e471b82d511366d3eb5027943fdfa35f53694c689a96dd0b11690b8ec1',
                  'audit':'0c926ef2da8e90dda5a0d67bc16f0aed158bda5593ac80e81bc1d2193d8f941f',
                  'controls-audit':'fd6ad352607361ba0f4c9cb910717ceaeb2caa60ef9b61585da0a1457305202d'}}


class PlutoEvidenceTests(unittest.TestCase):
    def test_hashes_reference_links_and_unreviewed_status(self):
        for pair,hashes in HASHES.items():
            data={}
            for kind,digest in hashes.items():
                raw=(ROOT/f'outer-tt-{pair}-{kind}-2026-12-01.json').read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
                report=json.loads(raw);self.assertEqual(report['pair'],pair)
                for key in ('accuracy_verified','coverage_certified','safe_to_import'):
                    self.assertIs(report[key],False)
                data[kind]=report
            self.assertEqual(data['audit']['plan_sha256'],hashes['plan'])
            self.assertEqual(data['controls-audit']['plan_sha256'],hashes['plan'])
            self.assertEqual(data['audit']['sample_count'],len(data['plan']['reference_sample']))
            self.assertEqual([x['candidate_index'] for x in data['controls-audit']['brackets']],
                             data['plan']['modern_conjunction_control_indices'])
            self.assertEqual(len(data['controls-audit']['brackets']),3)


if __name__=='__main__':
    unittest.main()
