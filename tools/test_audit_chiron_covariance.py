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

import audit_chiron_covariance as tool
from test_plan_chiron_covariance import fixture
from plan_chiron_covariance import MPC_SHA256, plan


def response(label, epoch, lon):
    return json.dumps({"sso": {"num": 2060, "name": f"VSCov_{label}", "type": "asteroid"},
      "coosys": {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"},
      "ephemeris": {"time_scale": "TT", "planetary_theory": "DE431", "relativistic_perturbations": "yes",
        "coordinates": "spherical", "reference_frame": {
          "type": "apparent (true equator; equinoxe of the date)", "plane": "ecliptic", "center": "geocenter"}},
      "unit": {"Longitude": "deg", "Latitude": "deg", "Dobs": "au"},
      "data": [{"Date": epoch, "Longitude": lon, "Latitude": "+02:00:00.0", "Dobs": 10.0}]}).encode()


def probe_plan():
    return plan(fixture(), MPC_SHA256)


def inputs():
    p = probe_plan(); data = {}; entries = []
    for year, selected in (("0000", p["samples"]), ("0674", p["samples"][:3]), ("2000", p["samples"][:3])):
        for sample in selected:
            label = sample["label"]
            lon = "+359:00:00.00000" if label == "nominal" else "+001:00:00.00000"
            raw = response(label, tool.EPOCHS[year], lon)
            entries.append({"year": year, "label": label, "sha256": hashlib.sha256(raw).hexdigest()})
            data[(year, label)] = raw
    manifest = {"kind": "LOCAL_CHIRON_COVARIANCE_RESPONSES_NOT_VALIDATION",
                "plan_sha256": tool.PLAN_SHA256, "responses": entries}
    return p, manifest, data


class ChironCovarianceAuditTests(unittest.TestCase):
    def test_full_and_partial_years_are_reported_without_certification(self):
        p, m, data = inputs()
        result = tool.audit(p, m, data)
        self.assertFalse(result["accuracy_verified"])
        first, second, control = result["years"]
        self.assertTrue(first["complete_axis_sweep"])
        self.assertEqual(first["observed"], 13)
        self.assertAlmostEqual(first["max_abs_circular_difference_degrees"], 2.0)
        self.assertFalse(second["complete_axis_sweep"])
        self.assertEqual(second["observed"], 3)
        self.assertEqual(len(second["missing_labels"]), 10)
        self.assertTrue(first["predeclared_epoch"])
        self.assertFalse(control["predeclared_epoch"])
        self.assertFalse(control["complete_axis_sweep"])

    def test_rejects_missing_nominal_duplicate_tamper_and_unknown_label(self):
        for mode in ("nominal", "duplicate", "tamper", "unknown"):
            p, manifest, data = inputs()
            if mode == "nominal":
                manifest["responses"] = [e for e in manifest["responses"] if (e["year"], e["label"]) != ("0000", "nominal")]
                del data[("0000", "nominal")]
            if mode == "duplicate": manifest["responses"].append(copy.deepcopy(manifest["responses"][0]))
            if mode == "tamper": data[("0000", "nominal")] += b"x"
            if mode == "unknown": manifest["responses"][0]["label"] = "../other"
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                tool.audit(p, manifest, data)

    def test_rejects_response_wrong_target_frame_time_or_units(self):
        p, manifest, data = inputs()
        key = ("0000", "nominal")
        original = json.loads(data[key])
        for mode in ("target", "frame", "time", "units", "latitude"):
            raw = copy.deepcopy(original)
            if mode == "target": raw["sso"]["name"] = "VSCov_axis0_plus"
            if mode == "frame": raw["ephemeris"]["reference_frame"]["center"] = "heliocenter"
            if mode == "time": raw["data"][0]["Date"] += 1
            if mode == "units": raw["unit"]["Dobs"] = "km"
            if mode == "latitude": raw["data"][0]["Latitude"] = "+99:00:00.0"
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                tool.response(json.dumps(raw).encode(), "nominal", tool.EPOCHS["0000"])
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            tool.json_document(b'{"epoch":1,"epoch":2}')
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            tool.json_document(b'{"epoch":NaN}')

    def test_main_pins_inputs_and_preserves_existing_output(self):
        p, m, data = inputs()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root / "0000").mkdir(); (root / "0674").mkdir(); (root / "2000").mkdir()
            mpc_raw = json.dumps(fixture()).encode(); mpc_sha = hashlib.sha256(mpc_raw).hexdigest()
            plan_raw = json.dumps(p).encode(); plan_sha = hashlib.sha256(plan_raw).hexdigest()
            m["plan_sha256"] = plan_sha
            manifest_raw = json.dumps(m).encode(); manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
            (root / "mpc").write_bytes(mpc_raw); (root / "plan").write_bytes(plan_raw)
            (root / "manifest").write_bytes(manifest_raw)
            for (year, label), raw in data.items(): (root / year / (label + ".json")).write_bytes(raw)
            output = root / "report"; output.write_text("existing", encoding="utf8")
            argv = ["audit", "--mpc-orbit", str(root / "mpc"), "--plan", str(root / "plan"),
                    "--manifest", str(root / "manifest"), "--manifest-sha256", manifest_sha,
                    "--responses-0000", str(root / "0000"), "--responses-0674", str(root / "0674"),
                    "--responses-2000", str(root / "2000"),
                    "--output", str(output)]
            with patch.object(tool, "MPC_SHA256", mpc_sha), patch.object(tool, "PLAN_SHA256", plan_sha), \
                 patch.object(tool, "plan", return_value=p), patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(FileExistsError):
                    tool.main()
                self.assertEqual(output.read_text(encoding="utf8"), "existing")
                (root / "0000/nominal.json").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    tool.main()

    def test_repeat_checks_require_identical_pinned_bytes(self):
        _, manifest, data = inputs()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for label in ("nominal", "axis2_minus"):
                (root / (label + ".json")).write_bytes(data[("0000", label)])
            self.assertEqual(len(tool.check_repeats(manifest, data, root)), 2)
            (root / "axis2_minus.json").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                tool.check_repeats(manifest, data, root)

    def test_optional_model_controls_check_theory_and_digests(self):
        _, _, data = inputs()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); hashes = {}
            for label in ("nominal", "axis2_minus"):
                payload = json.loads(data[("0000", label)])
                payload["ephemeris"]["planetary_theory"] = "DE406/LE406"
                raw = json.dumps(payload).encode()
                (root / (label + ".json")).write_bytes(raw)
                hashes[label] = hashlib.sha256(raw).hexdigest()
            controls = tool.check_model_controls(data, root, hashes)
            self.assertEqual(len(controls), 2)
            self.assertTrue(all(c["de406_minus_de431_degrees"] == 0 for c in controls))
            payload["ephemeris"]["planetary_theory"] = "DE431"
            raw = json.dumps(payload).encode(); (root / "axis2_minus.json").write_bytes(raw)
            hashes["axis2_minus"] = hashlib.sha256(raw).hexdigest()
            with self.assertRaisesRegex(ValueError, "unexpected response"):
                tool.check_model_controls(data, root, hashes)


if __name__ == "__main__":
    unittest.main()
