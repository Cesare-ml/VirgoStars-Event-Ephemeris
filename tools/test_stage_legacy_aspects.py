# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): test provenance-preserving local staging.
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import stage_legacy_aspects as subject


def row(date='2018-01-01 00:00:00', **changes):
    result = {'aspetto': 'opposizione', 'elA': 'Venus', 'elB': 'Mars',
              'dataIngresso': '2017-12-31 00:00:00', 'dataUscita': '2019-01-01 00:00:00',
              'dateEffettive': [date]}
    result.update(changes)
    return result


class LegacyAspectStagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def source(self, label, rows, filename=None):
        path = self.root / (filename or f'{label}.json')
        data = json.dumps(rows).encode()
        path.write_bytes(data)
        return label, path, hashlib.sha256(data).hexdigest()

    def test_exact_dedup_keeps_both_sources_and_excludes_adjacent_year(self):
        a = self.source(8, [row(), row('2019-01-01 00:00:00')])
        b = self.source(3, [row(), row('2018-06-01 00:00:00')])
        records, summary = subject.stage(2018, [b, a])
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]['elA'], 'Mars')
        self.assertEqual([x['orb_label_degrees'] for x in records[0]['staging_sources']], [8, 3])
        self.assertEqual(records[0]['staging_status'], 'unreviewed')
        self.assertFalse(summary['coverage_certified'])
        self.assertFalse(summary['safe_to_import'])
        self.assertEqual(records, subject.stage(2018, [a, b])[0])

    def test_wrong_hash_duplicate_input_and_duplicate_source_event_fail(self):
        a = self.source(8, [row()])
        with self.assertRaises(ValueError):
            subject.stage(2018, [(8, a[1], '0' * 64)])
        with self.assertRaises(ValueError):
            subject.stage(2018, [a, a])
        duplicate = self.source(3, [row(), row()])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            subject.stage(2018, [duplicate])

    def test_distinct_files_with_same_orb_are_allowed(self):
        a = self.source(6, [row()], 'previous.json')
        b = self.source(6, [row('2018-06-01 00:00:00')], 'next.json')
        records, _ = subject.stage(2018, [a, b])
        self.assertEqual(len(records), 2)
        self.assertEqual(records, subject.stage(2018, [b, a])[0])

    def test_invalid_window_is_never_written_as_an_event(self):
        a = self.source(8, [row('2018-01-01 00:00:00', dataUscita='2017-12-31 12:00:00')])
        with self.assertRaises(ValueError):
            subject.stage(2018, [a])

    def test_year_zero_is_preserved(self):
        a = self.source(8, [row('0000-02-29 00:00:00', dataIngresso='0000-02-28 00:00:00',
                                dataUscita='0000-03-01 00:00:00')])
        records, _ = subject.stage(0, [a])
        self.assertEqual(records[0]['dateEffettive'], ['0000-02-29 00:00:00'])

    def test_negative_year_window_orders_numerically_and_rejects_negative_zero(self):
        a = self.source(6, [row('0000-01-01 07:46:10', dataIngresso='-0001-12-31 20:25:32',
                                dataUscita='0000-01-01 18:58:00')])
        records, _ = subject.stage(0, [a])
        self.assertEqual(records[0]['dataIngresso'], '-0001-12-31 20:25:32')
        bad = self.source(3, [row('0000-01-01 07:46:10', dataIngresso='-0000-12-31 20:25:32',
                                  dataUscita='0000-01-01 18:58:00')])
        with self.assertRaises(ValueError):
            subject.stage(0, [bad])
        reversed_negative = self.source(2, [row('0000-01-01 07:46:10', dataIngresso='-0001-12-31 20:25:32',
                                                dataUscita='-0002-01-01 00:00:00')])
        with self.assertRaises(ValueError):
            subject.stage(0, [reversed_negative])
        unicode_digits = self.source(1, [row('0000-01-01 07:46:10', dataIngresso='００００-01-01 00:00:00',
                                             dataUscita='0000-01-01 18:58:00')])
        with self.assertRaises(ValueError):
            subject.stage(0, [unicode_digits])

    def test_cli_never_overwrites_an_existing_candidate(self):
        label, path, digest = self.source(8, [row()])
        target = self.root / 'existing.json'
        target.write_bytes(b'keep me')
        proc = subprocess.run([sys.executable, str(Path(subject.__file__).resolve()), '--year', '2018',
                               '--source', str(label), str(path), digest, '--output', str(target)],
                              capture_output=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(target.read_bytes(), b'keep me')


if __name__ == '__main__':
    unittest.main()
