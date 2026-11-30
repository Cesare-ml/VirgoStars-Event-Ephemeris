#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Create a local, unreviewed Chiron covariance-axis sensitivity plan.

This is not a random Monte Carlo sample, a confidence region, a validated
uncertainty propagation, or an event generator. No network calls are made.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_mpc_miriade_periods import mpc_orbit

MPC_SHA256 = "44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1"
NAMES = ("semi_major_axis", "eccentricity", "inclination", "node_longitude",
         "perihelion_argument", "mean_anomaly")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("nonfinite or nonnumeric covariance entry")
    return float(value)


def correlation_cholesky(cov):
    if len(cov) != 6 or any(len(row) != 6 for row in cov):
        raise ValueError("covariance must be 6 by 6")
    sigma = [math.sqrt(number(cov[i][i])) if number(cov[i][i]) > 0 else 0.0 for i in range(6)]
    if any(s == 0 for s in sigma):
        raise ValueError("nonpositive variance")
    corr = [[number(cov[i][j]) / (sigma[i] * sigma[j]) for j in range(6)] for i in range(6)]
    if any(abs(corr[i][j] - corr[j][i]) > 1e-12 for i in range(6) for j in range(6)):
        raise ValueError("nonsymmetric covariance")
    factor = [[0.0] * 6 for _ in range(6)]
    for i in range(6):
        for j in range(i + 1):
            value = corr[i][j] - sum(factor[i][k] * factor[j][k] for k in range(j))
            if i == j:
                if value <= 1e-14:
                    raise ValueError("covariance is not positive definite")
                factor[i][j] = math.sqrt(value)
            else:
                factor[i][j] = value / factor[j][j]
    return [[factor[i][j] * sigma[i] for j in range(6)] for i in range(6)]


def plan(payload, source_hash):
    if source_hash != MPC_SHA256:
        raise ValueError("unexpected MPC snapshot")
    meta = mpc_orbit(payload, "2060", "Chiron")
    item = payload[0]["mpc_orb"][0]
    if item["non_grav_booleans"]["non_gravs"] is not False:
        raise ValueError("nongravitational terms require a separate model")
    kep = item["KEP"]
    mean = [number(x) for x in kep["coefficient_values"]]
    c = kep["covariance"]
    cov = [[number(c[f"cov{min(i,j)}{max(i,j)}"]) for j in range(6)] for i in range(6)]
    sigmas = [number(s) for s in kep["coefficient_uncertainties"]]
    if len(sigmas) != 6 or any(s <= 0 or not math.isclose(s, math.sqrt(cov[i][i]), rel_tol=5e-5)
                                for i, s in enumerate(sigmas)):
        raise ValueError("covariance diagonal does not match reported uncertainties")
    factor = correlation_cholesky(cov)
    samples = []
    # Directions are columns of one Cholesky factor; +/- 3 is the distance in
    # standardized coordinates, not a 99.7% joint-confidence boundary in 6D.
    for label, axis, sign in [("nominal", None, 0)] + [
            (f"axis{axis}_{'plus' if sign > 0 else 'minus'}", axis, sign)
            for axis in range(6) for sign in (1, -1)]:
        values = [mean[i] + (0.0 if axis is None else 3 * sign * factor[i][axis]) for i in range(6)]
        if values[0] <= 0 or not 0 <= values[1] < 1 or not 0 <= values[2] <= 180:
            raise ValueError("sample is outside valid elliptic element range")
        dynamic = dict(zip(NAMES, values))
        dynamic.update(ref_epoch=meta["jd_tt"], orbit_ref="MPC covariance sensitivity",
                       author="VirgoStars diagnostic")
        target = {"type": "asteroid", "num": 2060, "name": f"VSCov_{label}",
                  "physical_parameters": {k: item["magnitude_data"][k] for k in ("H", "G")},
                  "dynamical_parameters": dynamic}
        samples.append({"label": label, "cholesky_axis": axis, "sign": sign, "target": target})
    return {"kind": "LOCAL_CHIRON_COVARIANCE_AXIS_PROBES_NOT_COVERAGE_OR_VALIDATION",
            "mpc_sha256": source_hash, "reference_epoch_jd_tt": meta["jd_tt"],
            "coverage_certified": False, "accuracy_verified": False, "safe_to_import": False,
            "selection": "nominal and +/- 3 standardized Cholesky directions; not Monte Carlo or a confidence bound",
            "requested_jd_tt": [1721059.5, 1967233.5], "samples": samples}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mpc-orbit", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    with args.mpc_orbit.open("rb") as f:
        raw = f.read(2_097_153)
    digest = hashlib.sha256(raw).hexdigest()
    if len(raw) > 2_097_152 or digest != MPC_SHA256:
        raise ValueError("MPC orbit size or SHA-256 mismatch")
    result = (json.dumps(plan(json.loads(raw), digest), indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as f:
        f.write(result)
    print("plan SHA-256", hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    main()
