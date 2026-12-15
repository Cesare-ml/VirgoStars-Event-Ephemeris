# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import audit_moon_gaps as audit


class MoonAuditTests(unittest.TestCase):
    def test_source_pins_sign_order_and_exact_gap_threshold(self):
        raw = (b"id,segno,dataora_utc,elemento_celeste\n"
               b"1,0,2000-03-31 00:00:01+00,Moon\n"
               b"2,1,2000-01-01 00:00:00+00,Moon\n"
               b"3,2,2000-02-15 00:00:00+00,Moon\n"
               b"4,3,2000-01-01 00:00:00+00,Sun\n")
        digest = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(audit.SOURCE, {"x": (len(raw), digest)}):
            path = Path(tmp) / "x"
            path.write_bytes(raw)
            rows = audit.moon_rows(Path(tmp), "x")
            self.assertEqual([r[1] for r in rows], [2, 3, 1])
            self.assertEqual(audit.gaps(rows), [(rows[1], rows[2])])
            for bad in [raw[:-1], raw + b"x", raw.replace(b"Sun", b"Foo")]:
                path.write_bytes(bad)
                with self.assertRaises(ValueError):
                    audit.moon_rows(Path(tmp), "x")

    def between_tt_jd(self, start, end, *, family, body):
        self.calls.append((start, end))
        return {
            "time_scale": "TT", "manifest_sha256": audit.EVENTS_SHA,
            "accuracy_verified": False, "coverage_certified": False, "safe_to_import": False,
            "events": [{"start_jd_tt": end if self.at_end else start, "family": family,
                        "body": body, "sign_index": 11, "phase": "new_moon"}],
        }

    def test_pages_use_contiguous_tt_calendar_bounds(self):
        self.calls, self.at_end = [], False
        report = audit.tt_counts(self, "ingress", 2000, 2021)
        self.assertEqual(self.calls, [(2451544.5, 2458849.5), (2458849.5, 2459215.5)])
        self.assertEqual(report["by_sign_index"][11], 2)
        self.assertEqual(report["by_sign_index"][0], 0)
        self.assertEqual(audit.tt_counts(self, "lunar_phase", 1919, 1920)["by_phase"]["new_moon"], 1)

    def test_rejects_out_of_window_tt_row(self):
        self.calls, self.at_end = [], True
        with self.assertRaises(ValueError):
            audit.tt_counts(self, "ingress", 2000, 2001)
