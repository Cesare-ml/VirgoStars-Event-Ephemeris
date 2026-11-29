# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from estimate_compact_aspects import estimate


class CompactEstimateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'fixture.json'
        row={'aspetto':'congiunzione','elA':'Sun','elB':'Moon','dataIngresso':'1970-01-01 00:00:00',
             'dataUscita':'1970-01-01 00:00:01','dateEffettive':['1970-01-01 00:00:00']}
        raw=json.dumps([row]).encode();self.path.write_bytes(raw)
        self.source={'path':str(self.path),'sha256':hashlib.sha256(raw).hexdigest(),'expected_count':1}
    def tearDown(self):self.tmp.cleanup()

    def test_real_native_source_projection_is_deterministic_and_unreviewed(self):
        first=estimate([self.source]);second=estimate([self.source])
        self.assertEqual(first,second);self.assertEqual(first['source_occurrences'],1)
        self.assertEqual(first['raw_bytes'],19);self.assertIs(first['coverage_certified'],False)
        self.assertIs(first['safe_to_import'],False)

    def test_rejects_duplicates_count_mismatch_and_changed_source(self):
        with self.assertRaises(ValueError):estimate([self.source,self.source])
        with self.assertRaises(ValueError):estimate([dict(self.source,expected_count=2)])
        self.path.write_text('[]')
        with self.assertRaises(ValueError):estimate([self.source])


if __name__=='__main__':unittest.main()
