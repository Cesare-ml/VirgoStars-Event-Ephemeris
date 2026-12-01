# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Regression checks for the extended event assembly conventions."""

import unittest

from assemble_event_mvp import (
    APSIS, INGRESS, STATION, SYNOD, attach_planetary_stations, compare, four_month_cutoff,
    groups, label_series, validate_rows, year_tick,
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
