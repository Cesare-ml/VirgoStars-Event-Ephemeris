# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import datetime
import unittest

import audit_aspect_observation_matrix as matrix


class MatrixTests(unittest.TestCase):
    def test_year_boundaries_and_year_zero_leap(self):
        bounds = matrix.year_bounds(0, 1)
        self.assertEqual((bounds[1] - bounds[0]) // matrix.DAY_US, 366)
        self.assertEqual((bounds[2] - bounds[1]) // matrix.DAY_US, 365)
        self.assertEqual(matrix.year_bounds(1970, 1970)[0], 0)
        self.assertEqual(matrix.year_bounds(2000, 2000)[0],
                         int(datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc).timestamp()) * 1_000_000)

    def test_absence_ranges(self):
        self.assertEqual(matrix.absent_ranges(0b01010, 0, 4), [[0, 0], [2, 2], [4, 4]])
        self.assertEqual(matrix.absent_ranges(0, 0, 2), [[0, 2]])
        self.assertEqual(matrix.absent_ranges(0b111, 0, 2), [])

    def test_record_year_binning_and_first_sample(self):
        header = {'bodies': ['Moon', 'Sun'], 'sources': ['a' * 64]}
        first, second, end = matrix.year_bounds(0, 1)
        rows = [(first - 1, 0, 0, 0, 0, 1, 0), (first, 0, 1, 0, 0, 1, 0),
                (second - 1, 0, 2, 0, 0, 1, 0), (second, 0, 3, 0, 0, 1, 1),
                (end, 0, 4, 0, 0, 1, 0)]
        result = matrix.scan_records(header, rows, 0, 1)
        conjunction = result['pairs_aspects'][0]
        self.assertEqual((result['before_range'], result['after_range']), (1, 1))
        self.assertEqual(conjunction['occurrences'], 2)
        self.assertEqual(conjunction['years_with_records'], 1)
        self.assertEqual(conjunction['no_record_year_ranges'], [[1, 1]])
        self.assertEqual(result['sample_plan'][0]['source_row'], 1)

    def test_missing_pair_aspect_is_reported_not_certified(self):
        header = {'bodies': ['Moon', 'Sun'], 'sources': ['a' * 64]}
        result = matrix.scan_records(header, [], 0, 1)
        self.assertEqual(len(result['pairs_aspects']), 5)
        self.assertTrue(all(row['no_record_year_ranges'] == [[0, 1]] for row in result['pairs_aspects']))


if __name__ == '__main__':
    unittest.main()
