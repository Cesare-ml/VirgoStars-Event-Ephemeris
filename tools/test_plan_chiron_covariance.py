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

import plan_chiron_covariance as tool
from test_audit_mpc_miriade_periods import mpc


def fixture():
    payload = mpc("2060", "Chiron")
    row = payload[0]["mpc_orb"][0]
    row["non_grav_booleans"] = {"non_gravs": False}
    row["magnitude_data"] = {"H": 5.5, "G": 0.15}
    sigmas = [0.0001, 0.00001, 0.001, 0.001, 0.001, 0.001]
    cov = {f"cov{i}{j}": sigmas[i] * sigmas[j] * (1 if i == j else (0.25 if (i, j) == (0, 1) else 0))
           for i in range(6) for j in range(i, 6)}
    row["KEP"]["coefficient_uncertainties"] = sigmas
    row["KEP"]["covariance"] = cov
    return payload


class CovariancePlanTests(unittest.TestCase):
    def test_cholesky_reconstructs_correlated_matrix(self):
        cov = [[(1 if i == j else (0.3 if {i, j} == {0, 1} else 0))
                * (i + 1) * (j + 1) for j in range(6)] for i in range(6)]
        factor = tool.correlation_cholesky(cov)
        for i in range(6):
            for j in range(6):
                self.assertAlmostEqual(sum(factor[i][k] * factor[j][k] for k in range(6)), cov[i][j], places=11)

    def test_rejects_asymmetric_nonpositive_or_indefinite_covariance(self):
        matrix = [[1.0 if i == j else 0.0 for j in range(6)] for i in range(6)]
        cases = []
        a = copy.deepcopy(matrix); a[0][1] = 0.2; cases.append(a)
        a = copy.deepcopy(matrix); a[0][0] = 0; cases.append(a)
        a = copy.deepcopy(matrix); a[0][1] = a[1][0] = 1.1; cases.append(a)
        a = copy.deepcopy(matrix); a[0][0] = float("nan"); cases.append(a)
        cases.append([[1.0]])
        for bad in cases:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tool.correlation_cholesky(bad)

    def test_nominal_and_twelve_symmetric_covariance_probes(self):
        with patch.object(tool, "MPC_SHA256", "0" * 64):
            plan = tool.plan(fixture(), "0" * 64)
        self.assertEqual(len(plan["samples"]), 13)
        self.assertEqual(len({s["target"]["name"] for s in plan["samples"]}), 13)
        self.assertFalse(plan["accuracy_verified"])
        self.assertEqual(plan["requested_jd_tt"], [1721059.5, 1967233.5])
        nominal = plan["samples"][0]["target"]["dynamical_parameters"]
        for axis in range(6):
            plus = plan["samples"][1 + 2 * axis]["target"]["dynamical_parameters"]
            minus = plan["samples"][2 + 2 * axis]["target"]["dynamical_parameters"]
            for name in tool.NAMES:
                self.assertAlmostEqual(plus[name] + minus[name], 2 * nominal[name], places=12)
        self.assertNotEqual(plan["samples"][1]["target"]["dynamical_parameters"]["semi_major_axis"],
                            nominal["semi_major_axis"])

    def test_rejects_bad_sigma_source_and_nongrav_model(self):
        for mode in ("sigma", "source", "nongrav"):
            data = fixture()
            if mode == "sigma": data[0]["mpc_orb"][0]["KEP"]["coefficient_uncertainties"][0] *= 2
            if mode == "nongrav": data[0]["mpc_orb"][0]["non_grav_booleans"]["non_gravs"] = True
            with patch.object(tool, "MPC_SHA256", "0" * 64):
                with self.subTest(mode=mode), self.assertRaises(ValueError):
                    tool.plan(data, "1" * 64 if mode == "source" else "0" * 64)

    def test_pinned_input_and_existing_output_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "mpc.json"; raw = json.dumps(fixture()).encode()
            path.write_bytes(raw); out = root / "report"; out.write_text("existing", encoding="utf8")
            args = ["plan", "--mpc-orbit", str(path), "--output", str(out)]
            with patch.object(tool, "MPC_SHA256", hashlib.sha256(raw).hexdigest()), patch.object(sys, "argv", args):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(FileExistsError):
                    tool.main()
                self.assertEqual(out.read_text(encoding="utf8"), "existing")
                path.write_bytes(b"tampered")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    tool.main()


if __name__ == "__main__":
    unittest.main()
