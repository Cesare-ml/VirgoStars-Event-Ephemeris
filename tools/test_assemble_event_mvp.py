# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Regression checks for the extended event assembly conventions."""

import unittest

from assemble_event_mvp import (
    APSIS, INGRESS, LATITUDE_SYNOD, SPEED_PEAK, STATION, SYNOD, attach_latitude_synods,
    attach_planetary_stations, compare, four_month_cutoff,
    groups, label_series, one_direction, short_motion_pairs, validate_rows, year_tick,
)
from verify_aspect_mvp_dataset import TICKS


class EventAssemblyTests(unittest.TestCase):
    def test_selects_stations_enclosing_r3_without_dropping_other_stations(self):
        def row(start, kind, value):
            return [start, 10, 8, kind, value]

        stream = [
            (0, row(0, SYNOD, 0)), (0, row(100, STATION, 1)), (0, row(200, STATION, 0)),
            (0, row(300, STATION, 1)), (0, row(400, SYNOD, 2)), (0, row(500, STATION, 0)),
            (0, row(1000, SYNOD, 0)),
        ]
        rows = {0: [item[1] for item in stream]}
        findings, secondary = attach_planetary_stations(rows, {8: stream}, 0, 0)
        self.assertEqual(findings, [])
        self.assertEqual(secondary, {"Neptune": 2})
        self.assertEqual(rows[0][-2:], [row(300, SYNOD, 1), row(500, SYNOD, 3)])
        self.assertEqual(sum(event[3] == STATION for event in rows[0]), 4)

    def test_does_not_invent_missing_phase_boundaries(self):
        rows = {0: [[0, 10, 2, SYNOD, 0], [100, 10, 2, SYNOD, 2], [200, 10, 2, SYNOD, 0]]}
        findings, _ = attach_planetary_stations(rows, {2: [(0, event) for event in rows[0]]}, 0, 0)
        self.assertEqual(len(findings), 1)
        self.assertEqual(len(rows[0]), 3)

    def test_latitude_half_cycles_share_d1_across_the_year_boundary(self):
        def event(year, tick, code):
            return year, [tick, 10, 9, LATITUDE_SYNOD, code]

        d1 = event(0, 365 * TICKS, 0)
        first_max = event(0, 365 * TICKS + 100, 1)
        extra_max = event(0, 365 * TICKS + 300, 1)
        r3 = event(1, 100, 2)
        d4 = event(1, 200, 3)
        stream = [d1, first_max, event(0, 365 * TICKS + 200, 3), extra_max,
                  r3, d4, event(2, 100, 0)]
        result = {0: [], 1: []}
        findings = attach_latitude_synods(result, {9: stream}, 0, 1)
        self.assertEqual(findings, [])
        anchor = 365 * TICKS
        self.assertEqual(result[0], [[*d1[1], anchor], [*first_max[1], anchor]])
        self.assertEqual(result[1], [[*r3[1], anchor], [*d4[1], anchor]])
        for year, rows in result.items():
            validate_rows(year, rows, raw=False, extended=True)

    def test_missing_latitude_turn_is_reported_without_inserting_it(self):
        rows = {0: []}
        stream = [(0, [100, 10, 2, LATITUDE_SYNOD, 0]),
                  (0, [200, 10, 2, LATITUDE_SYNOD, 2]), (1, [100, 10, 2, LATITUDE_SYNOD, 0])]
        findings = attach_latitude_synods(rows, {2: stream}, 0, 0)
        self.assertEqual([item["reason"] for item in findings], ["absent_latitude_turn"] * 2)
        self.assertEqual([row[4] for row in rows[0]], [0, 2])

    def test_rejects_unsigned_or_wrong_version_speed_peaks(self):
        direct = [100, 10, 2, SPEED_PEAK, 0, 1000000000]
        validate_rows(5000, [direct], raw=True, extended=True)
        for row, extended in ((direct, False), ([*direct[:5], 0], True), ([*direct[:5], -10], True)):
            with self.assertRaises(ValueError):
                validate_rows(5000, [row], raw=False, extended=extended)

    def test_occultation_review_only_considers_isolated_pairs(self):
        def turn(tick, code):
            return 5000, [tick, 10, 9, LATITUDE_SYNOD, code]

        first, second = turn(100, 1), turn(200, 3)
        following = [turn(2 * TICKS, 1), turn(2 * TICKS + 100, 3), turn(2 * TICKS + 200, 1)]
        with_crossing = [first, turn(150, 2), second, *following]
        self.assertEqual(list(short_motion_pairs({}, {9: with_crossing})), [(first, second, LATITUDE_SYNOD)])
        self.assertTrue(one_direction([0.001] * 5))
        self.assertTrue(one_direction([-0.001] * 5))
        self.assertFalse(one_direction([0.001, -0.001, 0.001, 0.001, 0.001]))
        self.assertFalse(one_direction([0.001, 0.001, 0.0, 0.001, 0.001]))

    def test_isolates_touching_brackets_from_a_later_reversal(self):
        first = 4205, [100, 66, 12, STATION, 0]
        second = 4205, [166, 65, 12, STATION, 1]
        later = 4205, [136_000, 66, 12, STATION, 0]
        streams = {12: [first, second, later]}
        self.assertEqual(list(short_motion_pairs(streams, {})), [])
        self.assertEqual(list(short_motion_pairs(streams, {}, 100)), [(first, second, STATION)])

    def test_ancient_phase_anchor_respects_the_catalog_padding(self):
        row = [10, 10, 9, LATITUDE_SYNOD, 2, year_tick(-5150)]
        validate_rows(-5000, [row], raw=False, extended=True, first_year=-5000)
        row[5] = year_tick(-5301)
        with self.assertRaisesRegex(ValueError, "latitude synod anchor"):
            validate_rows(-5000, [row], raw=False, extended=True, first_year=-5000)

    def test_apsis_series_on_both_sides_of_leap_year_boundary(self):
        item = [365 * TICKS, 10, 12, APSIS, 0]
        later = [TICKS, 10, 12, APSIS, 0]
        separate = [180 * TICKS, 10, 12, APSIS, 0]
        label_series({12: [(0, item), (1, later), (1, separate)]})
        self.assertEqual(item[5:], [365 * TICKS, 1, 2])
        self.assertEqual(later[5:], [365 * TICKS, 2, 2])
        self.assertEqual(separate[5:], [year_tick(1) + 180 * TICKS, 1, 1])
        validate_rows(0, [item], raw=False)
        validate_rows(1, [later, separate], raw=False)

    def test_cutoff_clamps_may_31_into_september(self):
        self.assertEqual(four_month_cutoff(0, (31 + 29 + 31 + 30 + 30) * TICKS),
                         (31 + 29 + 31 + 30 + 31 + 30 + 31 + 31 + 29) * TICKS)

    def test_grid_check_preserves_extra_passages_and_ingress_direction(self):
        lower = groups([[1000, 1, 2, INGRESS, 0]])
        higher = groups([[1001, 1, 2, INGRESS, 0], [1100, 2, 2, INGRESS, 23]])
        self.assertEqual(list(compare(lower, higher)), [((2, INGRESS, 23), "right_only", (1100, 1102))])


if __name__ == "__main__":
    unittest.main()
