# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import contextlib
import copy
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import audit_miriade_period_metadata as tool


def state(target="2060", source="astorb", epoch=2461400.5):
    radius = 4.0
    speed = math.sqrt(tool.MU / radius)
    omega = speed / radius
    points = []
    for offset in (-1 / 24, 0, 1 / 24):
        angle = omega * offset
        points.append({"Date": epoch + offset, "px": radius * math.cos(angle),
                       "py": radius * math.sin(angle), "pz": 0.0,
                       "vx": -speed * math.sin(angle), "vy": speed * math.cos(angle), "vz": 0.0})
    return {"sso": {"num": int(target), "name": tool.TARGETS[target], "parameters": {
                "source": source.upper(), "orbital_period": 123.0}},
            "ephemeris": {"time_scale": "TT", "planetary_theory": "DE431",
                "coordinates": "rectangular", "reference_frame": {
                    "type": "astrometric J2000", "plane": "ecliptic", "center": "heliocenter"}},
            "coosys": {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"},
            "unit": {**{"p" + a: "au" for a in "xyz"}, **{"v" + a: "au/d" for a in "xyz"},
                     "orbital_period": "day"}, "data": points}


class PeriodAuditTests(unittest.TestCase):
    def test_two_body_circular_orbit_is_a_derived_proxy(self):
        result = tool.estimate(state(), "2060", "astorb", 2461400.5)
        self.assertAlmostEqual(result["two_body_proxy_a_au"], 4.0, places=12)
        self.assertAlmostEqual(result["two_body_proxy_period_days"], 2 * math.pi * math.sqrt(64 / tool.MU), places=8)
        self.assertEqual(result["reported_period_days"], 123.0)
        self.assertLess(result["velocity_central_difference_max_au_per_day"], 1e-8)

    def test_rejects_wrong_source_epoch_frame_units_and_nonfinite_values(self):
        original = state()
        cases = []
        for section, key, value in (("sso", "name", "Ceres"),
                                    ("ephemeris", "time_scale", "UTC"),
                                    ("unit", "px", "km")):
            p = copy.deepcopy(original); p[section][key] = value; cases.append(p)
        p = copy.deepcopy(original); p["ephemeris"]["reference_frame"]["center"] = "geocenter"; cases.append(p)
        p = copy.deepcopy(original); p["sso"]["parameters"]["source"] = "MPCORB"; cases.append(p)
        p = copy.deepcopy(original); p["unit"]["orbital_period"] = "year"; cases.append(p)
        p = copy.deepcopy(original); p["data"].pop(); cases.append(p)
        p = copy.deepcopy(original); p["data"][0]["Date"] += 1; cases.append(p)
        p = copy.deepcopy(original); p["data"][1]["vx"] = float("nan"); cases.append(p)
        p = copy.deepcopy(original); p["data"][1]["vx"] = 1.0; cases.append(p)
        p = copy.deepcopy(original); p["sso"]["parameters"]["orbital_period"] = True; cases.append(p)
        for p in cases:
            with self.subTest(p=p), self.assertRaises(ValueError):
                tool.estimate(p, "2060", "astorb", 2461400.5)

    def test_csv_target_and_semimajor_axis_are_checked(self):
        data = b"Num, Name, a (AU), OscEpoch\n2060, Chiron, 13.6, 2026-12-26\n"
        self.assertEqual(tool.parse_elements(data, "2060")["catalog_a_au"], 13.6)
        for bad in (data.replace(b"Chiron", b"Ceres"), data.replace(b"13.6", b"NaN"),
                    data.replace(b"2060", b"1"), data + b"2060, Chiron, 1, 2026-12-26\n"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tool.parse_elements(bad, "2060")

    def test_pinned_inputs_and_existing_report_are_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); hashes = {}
            for epoch in tool.EPOCHS:
                (root / epoch).mkdir()
                for target in tool.TARGETS:
                    for source in ("astorb", "mpcorb"):
                        key = f"{epoch}/{target}-{source}.json"
                        raw = json.dumps(state(target, source, tool.EPOCHS[epoch])).encode()
                        (root / key).write_bytes(raw); hashes[key] = hashlib.sha256(raw).hexdigest()
            (root / "elements").mkdir()
            for target, name in tool.TARGETS.items():
                for source in ("astorb", "mpcorb"):
                    key = f"elements/{target}-{source}-elements.txt"
                    raw = f"Num, Name, a (AU), OscEpoch\n{target}, {name}, 4, 2026-12-26\n".encode()
                    (root / key).write_bytes(raw); hashes[key] = hashlib.sha256(raw).hexdigest()
            output = root / "report.json"; output.write_text("existing", encoding="utf-8")
            args = ["audit", "--states-2000", str(root / "2000"), "--states-2026", str(root / "2026"),
                    "--elements", str(root / "elements"), "--output", str(output)]
            with patch.object(tool, "HASHES", hashes), patch.object(sys, "argv", args):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(FileExistsError):
                    tool.main()
                self.assertEqual(output.read_text(encoding="utf-8"), "existing")
                (root / "2000/2060-astorb.json").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    tool.main()


if __name__ == "__main__":
    unittest.main()
