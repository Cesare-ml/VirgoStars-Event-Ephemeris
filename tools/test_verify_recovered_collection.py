# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Real installed-native integration of synthetic recorded aspect sources."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from verify_recovered_collection import prepare, verify, year_start_us


class RecoveredCollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.row = {'aspetto':'congiunzione', 'elA':'Sun', 'elB':'Moon',
                    'dataIngresso':'1969-12-31 23:59:59', 'dataUscita':'1970-01-01 00:00:01',
                    'dateEffettive':['1970-01-01 00:00:00']}
        self.path = self.root / 'event.json'
        self.digest = self.write(self.path, [self.row])
        self.inventory = self.root / 'inventory.json'

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write(path, value):
        raw = json.dumps(value).encode()
        path.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def setup_inventory(self, year=1970, count=1):
        body = {'kind':'LOCAL_UNREVIEWED_CANDIDATE_FILE_INVENTORY_NOT_COVERAGE',
                'coverage_certified':False, 'accuracy_verified':False, 'safe_to_import':False,
                'years':1, 'record_count':count, 'files':[{'year':year, 'path':str(self.path),
                'candidate_sha256':self.digest, 'record_count':count, 'status':'unreviewed'}]}
        return self.write(self.inventory, body)

    def test_real_native_read_and_grouping(self):
        inventory_hash = self.setup_inventory()
        other = self.root / 'other.json'
        other_hash = self.write(other, [dict(self.row, elA='Moon', elB='Sun')])
        sources = prepare(self.inventory, inventory_hash, [('1970', str(other), other_hash, '1')])
        result = verify(sources, inventory_hash)
        self.assertEqual(result['source_count'], 2)
        self.assertEqual(result['source_occurrences'], 2)
        self.assertEqual(result['exact_grouped_records'], 1)
        self.assertIs(result['coverage_certified'], False)
        self.assertEqual(year_start_us(0), -62167219200000000)
        self.assertEqual(year_start_us(1970), 0)

    def test_bad_inventory_or_duplicate_digest_fails(self):
        h = self.setup_inventory()
        with self.assertRaises(ValueError): prepare(self.inventory, '0' * 64, [])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            prepare(self.inventory, h, [('1970', str(self.path), self.digest, '1')])
        raw = json.loads(self.inventory.read_text())
        raw['accuracy_verified'] = True
        h = self.write(self.inventory, raw)
        with self.assertRaisesRegex(ValueError, 'metadata'): prepare(self.inventory, h, [])

    def test_source_tampering_count_and_year_fail(self):
        h = self.setup_inventory(year=1969)
        with self.assertRaisesRegex(ValueError, 'annual'): verify(prepare(self.inventory, h, []), h)
        h = self.setup_inventory(count=2)
        with self.assertRaisesRegex(ValueError, 'count'): verify(prepare(self.inventory, h, []), h)
        h = self.setup_inventory()
        sources = prepare(self.inventory, h, [])
        self.path.write_text('[]')
        with self.assertRaises(ValueError): verify(sources, h)


if __name__ == '__main__':
    unittest.main()
