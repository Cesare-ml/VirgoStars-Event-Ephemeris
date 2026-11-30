# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import contextlib
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import audit_mpc_miriade_periods as tool


def mpc(number, name):
    return [{"mpc_orb": [{"designation_data": {"permid": number, "name": name},
       "epoch_data": {"timeform": "MJD", "timesystem": "TDT", "epoch": 61200.0},
       "system_data": {"refframe": "ICRF", "refsys": "Ecliptic", "eph": "DE431", "force_model": "AST17",
                       "EclipticObliquityArcseconds": "84381.448"},
       "KEP": {"coefficient_names": ["a", "e", "i", "node", "argperi", "mean_anomaly"],
               "coefficient_values": [4.0, 0.1, 1, 2, 3, 4]},
       "orbit_fit_statistics": {"period": 1000.0, "nobs_optical_sel": 10},
       "software_data": {"fitting_datetime": "2026-11-28T00:00:00Z"}}]}, 200]


def miriade(number, name):
    return {"sso": {"num": int(number), "name": name, "parameters": {
              "source": "MPCORB", "orbital_period": 1000 * math.pi / 180, "number_observations": 9}},
      "coosys": {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"},
      "ephemeris": {"time_scale": "TT", "planetary_theory": "DE431", "coordinates": "spherical", "reference_frame": {
          "type": "apparent (true equator; equinoxe of the date)", "plane": "ecliptic", "center": "geocenter"}},
      "unit": {"orbital_period": "day"}, "data": [{"Date": 2451544.5}]}


def inputs():
    data = {}
    for label, (number, name) in tool.TARGETS.items():
        data["mpc_" + label] = json.dumps(mpc(number, name)).encode()
        data["miriade_" + label] = json.dumps(miriade(number, name)).encode()
    return data


class PeriodComparisonTests(unittest.TestCase):
    def test_recovers_expected_scale_without_claiming_accuracy(self):
        result = tool.audit(inputs())
        self.assertFalse(result["accuracy_verified"])
        for sample in result["samples"]:
            self.assertAlmostEqual(sample["mpc_over_miriade"], 180 / math.pi)
            self.assertAlmostEqual(sample["scaled_minus_mpc_days"], 0)
            self.assertEqual(sample["mpc"]["selected_optical_observations"], 10)
            self.assertEqual(sample["miriade"]["reported_observations"], 9)

    def test_rejects_wrong_mpc_epoch_frame_number_and_nonfinite_values(self):
        for case in ("status", "epoch", "frame", "obliquity", "model", "permid", "coefficients", "nan", "count"):
            payload = mpc("2060", "Chiron")
            row = payload[0]["mpc_orb"][0]
            if case == "status": payload[1] = 500
            if case == "epoch": row["epoch_data"]["timesystem"] = "UTC"
            if case == "frame": row["system_data"]["refsys"] = "Equatorial"
            if case == "obliquity": row["system_data"]["EclipticObliquityArcseconds"] = "0"
            if case == "model": row["system_data"]["force_model"] = "unknown"
            if case == "permid": row["designation_data"]["permid"] = "1"
            if case == "coefficients": row["KEP"]["coefficient_names"].reverse()
            if case == "nan": row["orbit_fit_statistics"]["period"] = float("nan")
            if case == "count": row["orbit_fit_statistics"]["nobs_optical_sel"] = True
            with self.subTest(case=case), self.assertRaises(ValueError):
                tool.mpc_orbit(payload, "2060", "Chiron")

    def test_rejects_wrong_miriade_units_source_and_frame(self):
        for case in ("units", "source", "frame", "coosys", "epoch", "period"):
            payload = miriade("2060", "Chiron")
            if case == "units": payload["unit"]["orbital_period"] = "year"
            if case == "source": payload["sso"]["parameters"]["source"] = "ASTORB"
            if case == "frame": payload["ephemeris"]["reference_frame"]["center"] = "heliocenter"
            if case == "coosys": payload["coosys"]["epoch"] = "J1900"
            if case == "epoch": payload["data"][0]["Date"] += 1
            if case == "period": payload["sso"]["parameters"]["orbital_period"] = 0
            with self.subTest(case=case), self.assertRaises(ValueError):
                tool.miriade_period(payload, "2060", "Chiron")

    def test_pins_inputs_and_never_overwrites_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); argv = ["audit"]; hashes = {}
            for name, raw in inputs().items():
                path = root / name; path.write_bytes(raw)
                hashes[name] = hashlib.sha256(raw).hexdigest()
                argv += ["--" + name.replace("_", "-"), str(path)]
            out = root / "report"; out.write_text("existing", encoding="utf-8")
            argv += ["--output", str(out)]
            with patch.object(tool, "HASHES", hashes), patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(FileExistsError):
                    tool.main()
                self.assertEqual(out.read_text(encoding="utf-8"), "existing")
                (root / "mpc_chiron").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    tool.main()


if __name__ == "__main__":
    unittest.main()
