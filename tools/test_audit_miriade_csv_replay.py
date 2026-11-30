# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import audit_miriade_csv_replay as tool

CSV = (b"Num, Name, OscEpoch, a (AU), Ecc, Inc (deg), AscNodeLongitude (deg), "
       b"ArgOfPerihelion (deg), MeanAnomaly (deg), CEU (arcsec), CEU_rate (arcsec/day), "
       b"H_Bowell (mag), G_Bowell\n"
       b"2060, Chiron, 2026-12-26, 13.6, 0.3, 6, 200, 300, 220, 0.01, -0.00001, 5.54, 0.15\n")
CUSTOM = {"type": "asteroid", "num": 2060, "name": "VirgoStarsChironControl",
          "physical_parameters": {"H": 5.54, "G": 0.15}, "dynamical_parameters": {
              "ref_epoch": 2461400.5, "semi_major_axis": 13.6, "eccentricity": 0.3,
              "inclination": 6, "node_longitude": 200, "perihelion_argument": 300,
              "mean_anomaly": 220, "ceu": 0.01, "ceu_rate": -0.00001}}


def response(source, epoch, lon="+010:00:00.00000"):
    return {"sso": {"num": 2060, "name": "VirgoStarsChironControl" if source == "custom" else "Chiron",
                    "parameters": {"source": source.upper()}},
            "ephemeris": {"time_scale": "TT", "planetary_theory": "DE431", "coordinates": "spherical",
                "reference_frame": {"type": "apparent (true equator; equinoxe of the date)",
                                    "plane": "ecliptic", "center": "geocenter"}},
            "unit": {"Longitude": "deg", "Latitude": "deg", "Dobs": "au"},
            "data": [{"Date": epoch, "Longitude": lon, "Latitude": "-02:00:00.00", "Dobs": 10.0}]}


def inputs():
    data = {"csv_astorb": CSV, "csv_mpcorb": CSV, "custom_input": json.dumps(CUSTOM).encode()}
    for label, epoch in tool.EPOCHS.items():
        for source in ("custom", "astorb", "mpcorb"):
            lon = "+009:59:59.00000" if source == "mpcorb" else "+010:00:00.00000"
            data[f"{source}_{label}"] = json.dumps(response(source, epoch, lon)).encode()
    return data


class CsvReplayTests(unittest.TestCase):
    def test_replay_distinguishes_matching_and_differing_source(self):
        report = tool.audit(inputs())
        self.assertTrue(report["csv_bytes_identical_for_source_labels"])
        self.assertFalse(report["accuracy_verified"])
        for item in report["samples"]:
            self.assertTrue(item["astorb_same_printed_longitude"])
            self.assertTrue(item["astorb_same_printed_latitude"])
            self.assertAlmostEqual(item["custom_minus_astorb_arcsec"], 0)
            self.assertAlmostEqual(item["custom_minus_mpcorb_arcsec"], 1)

    def test_rejects_changed_elements_or_source_csv(self):
        altered = inputs()
        altered["csv_mpcorb"] += b"\n"
        with self.assertRaises(ValueError):
            tool.audit(altered)
        altered = inputs()
        wrong = copy.deepcopy(CUSTOM); wrong["dynamical_parameters"]["eccentricity"] = 0.4
        altered["custom_input"] = json.dumps(wrong).encode()
        with self.assertRaises(ValueError):
            tool.audit(altered)

    def test_rejects_changed_epoch_frame_source_and_nonfinite_distance(self):
        for case in ("epoch", "frame", "source", "distance", "latitude"):
            payload = response("mpcorb", tool.EPOCHS["0674"])
            if case == "epoch": payload["data"][0]["Date"] += 1
            if case == "frame": payload["ephemeris"]["reference_frame"]["center"] = "heliocenter"
            if case == "source": payload["sso"]["parameters"]["source"] = "ASTORB"
            if case == "distance": payload["data"][0]["Dobs"] = float("nan")
            if case == "latitude": payload["data"][0]["Latitude"] = "+91:00:00.00"
            with self.subTest(case=case), self.assertRaises(ValueError):
                tool.row(json.dumps(payload).encode(), "mpcorb", tool.EPOCHS["0674"])

    def test_pins_inputs_and_refuses_existing_output(self):
        data = inputs()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); argv = ["audit"]; hashes = {}
            for name, raw in data.items():
                path = root / name; path.write_bytes(raw)
                argv += ["--" + name.replace("_", "-"), str(path)]
                hashes[name] = hashlib.sha256(raw).hexdigest()
            output = root / "report"; output.write_text("existing", encoding="utf-8")
            argv += ["--output", str(output)]
            with patch.object(tool, "HASHES", hashes), patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(FileExistsError):
                    tool.main()
                self.assertEqual(output.read_text(encoding="utf-8"), "existing")
                (root / "custom_0674").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    tool.main()


if __name__ == "__main__":
    unittest.main()
