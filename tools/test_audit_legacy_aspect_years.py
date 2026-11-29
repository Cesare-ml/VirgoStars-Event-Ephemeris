# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic inventory and calendar tests.
import json
from pathlib import Path
import tempfile
import unittest

import audit_legacy_aspect_years as subject


def record(date, *, a='Mars', b='Venus', kind='opposizione'):
    return {'aspetto': kind, 'elA': a, 'elB': b, 'dateEffettive': [date],
            'dataIngresso': '2026-12-31 00:00:00', 'dataUscita': '2027-01-02 00:00:00'}


class AspectSourceAuditTests(unittest.TestCase):
    def test_astronomical_year_zero_and_calendar_validation(self):
        self.assertTrue(subject.timestamp_ok('0000-02-29 23:59:59'))
        self.assertFalse(subject.timestamp_ok('0001-02-29 00:00:00'))
        self.assertFalse(subject.timestamp_ok('2000-02-30 00:00:00'))
        self.assertFalse(subject.timestamp_ok('2026-01-01 00:00:60'))
        self.assertFalse(subject.timestamp_ok('2026-01-01T00:00:00Z'))

    def test_duplicate_and_missing_year_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row = record('2027-01-01 00:00:00')
            (root / 'tabella_aspetti_2026.json').write_text(json.dumps([row, row]), encoding='utf8')
            (root / 'tabella_aspetti_2027.json').write_text(json.dumps([row]), encoding='utf8')
            result = subject.audit(root, 2026, 2028)
            self.assertEqual(result['missing_source_years'], [2028])
            self.assertEqual(result['totals']['exact_timestamps'], 3)
            self.assertEqual(result['totals']['duplicates_in_file'], 1)
            self.assertEqual(result['totals']['duplicates_previous_file'], 1)
            self.assertEqual(result['totals']['outside_file_year'], 2)
            self.assertEqual(result['body_recorded_year_ranges']['Mars'], [[2026, 2027]])
            self.assertEqual(result['kind'], 'RECORDED_SOURCE_INVENTORY_NOT_VALIDATION')

    def test_invalid_rows_are_counted_and_not_promoted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'tabella_aspetti_2026.json').write_text(json.dumps([
                record('2026-12-31 01:00:00'), record('2026-02-29 00:00:00'),
                record('2026-12-31 01:00:00', a='Mars', b='Mars'), None,
                record('2026-12-31 01:00:00', kind='quinconce'),
            ]), encoding='utf8')
            result = subject.audit(root, 2026, 2026)
            self.assertEqual(result['years_with_invalid_rows'], [2026])
            self.assertEqual(result['totals']['invalid_rows'], 3)
            self.assertEqual(result['totals']['other_aspect_rows'], 1)
            self.assertEqual(result['totals']['exact_timestamps'], 1)

    def test_ranges_and_input_bounds(self):
        self.assertEqual(subject.year_ranges({1, 2, 4}), [[1, 2], [4, 4]])
        with tempfile.TemporaryDirectory() as temp:
            for start, end in [(2, 1), (-1, 2), (0, 10000)]:
                with self.assertRaises(ValueError):
                    subject.audit(Path(temp), start, end)

    def test_ambiguous_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'tabella_aspetti_2026.json'
            for raw in ('[{"elA":"Mars","elA":"Venus"}]', '[{"value": NaN}]'):
                path.write_text(raw, encoding='utf8')
                with self.assertRaises(ValueError):
                    subject.audit(Path(temp), 2026, 2026)


if __name__ == '__main__':
    unittest.main()
