# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars. See LICENSE Exhibit A and NOTICE.
"""UTC/POSIX boundary checks using synthetic instants only."""
import unittest

from virgostars_events._time import iso_utc_from_microseconds, to_utc_microseconds


class UtcBoundaries(unittest.TestCase):
    def test_explicit_offset_rolls_back_across_epoch(self):
        self.assertEqual(to_utc_microseconds("1970-01-01T05:29:59.999999+05:30"), -1)
        self.assertEqual(to_utc_microseconds("1969-12-31T20:00:00-04:00"), 0)
        self.assertEqual(to_utc_microseconds("1970-01-01T00:00:00.000001Z"), 1)

    def test_limit_round_trip_without_float_rounding(self):
        for micros, utc in (
            (-62135596800000000, "0001-01-01T00:00:00.000000Z"),
            (253402300799999999, "9999-12-31T23:59:59.999999Z"),
        ):
            self.assertEqual(to_utc_microseconds(utc), micros)
            self.assertEqual(iso_utc_from_microseconds(micros), utc)

    def test_invalid_instants_never_normalize(self):
        for value in ("2000-01-01T00:00:00", "2000-01-01T00:00:00+00:60",
                      "2000-01-01T00:00:00-01:99", "2000-01-01T00:00:00+24:00",
                      "2000-01-01T00:00:00.0000001Z", "1900-02-29T12:00:00Z"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                to_utc_microseconds(value)
