# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import audit_mpc_miriade_replay as tool
from test_audit_mpc_miriade_periods import mpc


def orbit():
    payload = mpc("2060", "Chiron")
    row = payload[0]["mpc_orb"][0]
    row["non_grav_booleans"] = {"non_gravs": False}
    row["magnitude_data"] = {"H": 5.5, "G": 0.15}
    return payload


def target():
    return {"type": "asteroid", "num": 2060, "name": "VirgoStarsMpcControl",
      "physical_parameters": {"H": 5.5, "G": 0.15},
      "dynamical_parameters": {"ref_epoch": 2461200.5, "semi_major_axis": 4.0,
        "eccentricity": 0.1, "inclination": 1, "node_longitude": 2,
        "perihelion_argument": 3, "mean_anomaly": 4}}


def response(source, epoch):
    return {"sso": {"num": 2060, "name": "VirgoStarsMpcControl" if source == "custom" else "Chiron",
                    "parameters": {"source": "MPCORB", "number_observations": 9}},
      "coosys": {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"},
      "ephemeris": {"time_scale": "TT", "planetary_theory": "DE431", "coordinates": "spherical",
        "reference_frame": {"type": "apparent (true equator; equinoxe of the date)",
                            "plane": "ecliptic", "center": "geocenter"}},
      "unit": {"Longitude": "deg", "Latitude": "deg", "Dobs": "au"},
      "data": [{"Date": epoch, "Longitude": "+359:59:59.00000" if source == "custom" else "+000:00:00.00000",
                "Latitude": "+02:00:00.00", "Dobs": 10.0}]}


def inputs():
    result = {"mpc_orbit": json.dumps(orbit()).encode(), "custom_input": json.dumps(target()).encode()}
    for label, epoch in tool.EPOCHS.items():
        for source in ("custom", "mpcorb"):
            result[f"{source}_{label}"] = json.dumps(response(source, epoch)).encode()
    return result


class MpcReplayTests(unittest.TestCase):
    def test_wraps_longitude_and_preserves_source_status(self):
        result = tool.audit(inputs())
        self.assertFalse(result["accuracy_verified"])
        self.assertEqual(len(result["samples"]), 4)
        for sample in result["samples"]:
            self.assertAlmostEqual(sample["custom_minus_miriade_mpcorb_degrees"] * 3600, -1)
            self.assertEqual(sample["miriade_reported_observations"], 9)

    def test_rejects_changed_elements_epoch_and_nongravitational_model(self):
        for mode in ("epoch", "element", "nongrav", "photometry"):
            p = orbit(); t = target()
            if mode == "epoch": t["dynamical_parameters"]["ref_epoch"] += 1
            if mode == "element": t["dynamical_parameters"]["eccentricity"] = 0.2
            if mode == "nongrav": p[0]["mpc_orb"][0]["non_grav_booleans"]["non_gravs"] = True
            if mode == "photometry": t["physical_parameters"]["H"] = 4.0
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                tool.check_input(p, t)

    def test_rejects_wrong_source_frame_units_date_and_latitude(self):
        for mode in ("source", "frame", "coosys", "unit", "date", "latitude"):
            p = response("mpcorb", tool.EPOCHS["0674"])
            if mode == "source": p["sso"]["parameters"]["source"] = "ASTORB"
            if mode == "frame": p["ephemeris"]["reference_frame"]["center"] = "heliocenter"
            if mode == "coosys": p["coosys"]["epoch"] = "J1900"
            if mode == "unit": p["unit"]["Dobs"] = "km"
            if mode == "date": p["data"][0]["Date"] += 1
            if mode == "latitude": p["data"][0]["Latitude"] = "+99:00:00.0"
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                tool.row(json.dumps(p).encode(), "mpcorb", tool.EPOCHS["0674"])

    def test_pins_inputs_and_never_overwrites_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); hashes = {}; argv = ["audit"]
            for name, raw in inputs().items():
                p = root / name; p.write_bytes(raw)
                hashes[name] = hashlib.sha256(raw).hexdigest()
                argv += ["--" + name.replace("_", "-"), str(p)]
            output = root / "report"; output.write_text("existing", encoding="utf8")
            argv += ["--output", str(output)]
            with patch.object(tool, "HASHES", hashes), patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(FileExistsError):
                    tool.main()
                self.assertEqual(output.read_text(encoding="utf8"), "existing")
                (root / "custom_0000").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    tool.main()


if __name__ == "__main__":
    unittest.main()
