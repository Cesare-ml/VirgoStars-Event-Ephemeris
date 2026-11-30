#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline comparison of pinned MPC orbit and Miriade period metadata.

The sources can have different fit revisions. Numeric consistency is not
proof of a service defect, ancient orbit accuracy or coverage.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_miriade_period_metadata import MU

HASHES = {
    "mpc_chiron": "44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1",
    "mpc_ceres": "ee8e044f0f5633dae2dbc4975b7962313cd57c84842b1f3c33b14a93e73740fa",
    "miriade_chiron": "251b68747a1c09f1944281aa12794161fac353a03ea8d01b8a6383e20dfa58ac",
    "miriade_ceres": "2867d730f0f4217d20fe1c47a54fb31747c3059eacb6bb8ca25b3b23d816b17d",
}
TARGETS = {"chiron": ("2060", "Chiron"), "ceres": ("1", "Ceres")}


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def mpc_orbit(payload, designation, name):
    if (not isinstance(payload, list) or len(payload) not in (1, 2)
            or (len(payload) == 2 and (type(payload[1]) is not int or payload[1] != 200))):
        raise ValueError("unexpected MPC response")
    entries = payload[0]["mpc_orb"]
    if len(entries) != 1:
        raise ValueError("unexpected MPC orbit count")
    item = entries[0]
    obj, epoch, system, kep = (item[k] for k in ("designation_data", "epoch_data", "system_data", "KEP"))
    if (obj["permid"] != designation or obj["name"] != name
            or epoch["timeform"] != "MJD" or epoch["timesystem"] != "TDT"
            or system["refframe"] != "ICRF" or system["refsys"] != "Ecliptic"
            or system["EclipticObliquityArcseconds"] != "84381.448"
            or system["eph"] != "DE431" or system["force_model"] != "AST17"
            or kep["coefficient_names"] != ["a", "e", "i", "node", "argperi", "mean_anomaly"]
            or len(kep["coefficient_values"]) != 6):
        raise ValueError("unexpected MPC target, epoch, frame or coefficients")
    values = [finite(x) for x in kep["coefficient_values"]]
    if values[0] <= 0 or not 0 <= values[1] < 1:
        raise ValueError("invalid elliptical elements")
    jd_tt = finite(epoch["epoch"]) + 2_400_000.5
    period = finite(item["orbit_fit_statistics"]["period"])
    if period <= 0:
        raise ValueError("invalid MPC period")
    stat = item["orbit_fit_statistics"]
    if type(stat["nobs_optical_sel"]) is not int or stat["nobs_optical_sel"] < 0:
        raise ValueError("invalid MPC observation count")
    fit = item["software_data"]["fitting_datetime"]
    if not isinstance(fit, str) or not fit:
        raise ValueError("missing fit timestamp")
    proxy = 2 * math.pi * math.sqrt(values[0]**3 / MU)
    return {"jd_tt": jd_tt, "semimajor_axis_au": values[0], "mpc_period_days": period,
            "two_body_period_days": proxy, "selected_optical_observations": stat["nobs_optical_sel"],
            "fitting_datetime": fit, "planetary_ephemeris": system["eph"],
            "force_model": system["force_model"]}


def miriade_period(payload, designation, name):
    obj, eph, units = payload["sso"], payload["ephemeris"], payload["unit"]
    frame = eph["reference_frame"]
    params = obj["parameters"]
    if (obj["num"] != int(designation) or obj["name"] != name or params["source"] != "MPCORB"
            or eph["time_scale"] != "TT" or eph["planetary_theory"] != "DE431"
            or eph["coordinates"] != "spherical"
            or payload["coosys"] != {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"}
            or frame != {"type": "apparent (true equator; equinoxe of the date)",
                         "plane": "ecliptic", "center": "geocenter"}
            or units["orbital_period"] != "day" or len(payload["data"]) != 1
            or payload["data"][0]["Date"] != 2451544.5):
        raise ValueError("unexpected Miriade target, epoch, frame, source or unit")
    value = finite(params["orbital_period"])
    count = params["number_observations"]
    if value <= 0 or type(count) is not int or count < 0:
        raise ValueError("invalid Miriade period or observation count")
    return {"reported_period_days": value, "reported_observations": count}


def audit(inputs):
    rows = []
    for key, (designation, name) in TARGETS.items():
        mpc = mpc_orbit(json.loads(inputs["mpc_" + key]), designation, name)
        miriade = miriade_period(json.loads(inputs["miriade_" + key]), designation, name)
        observed = miriade["reported_period_days"]
        expected = mpc["mpc_period_days"]
        rows.append({"target": name, "mpc": mpc, "miriade": miriade,
            "mpc_over_miriade": expected / observed,
            "scaled_miriade_days": observed * 180 / math.pi,
            "scaled_minus_mpc_days": observed * 180 / math.pi - expected,
            "scaled_relative_difference": observed * 180 / math.pi / expected - 1})
    return {"kind": "MPC_MIRIADE_PERIOD_SCALE_DIAGNOSTIC_NOT_ORBIT_VALIDATION",
            "input_sha256": HASHES, "coverage_certified": False, "accuracy_verified": False,
            "safe_to_import": False, "limitations": "MPC and Miriade fits may differ; matching scale does not prove service internals or ancient accuracy",
            "samples": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        p.add_argument("--" + name.replace("_", "-"), type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    inputs = {}
    for name, expected in HASHES.items():
        with getattr(args, name).open("rb") as f:
            raw = f.read(2_097_153)
        if len(raw) > 2_097_152 or hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"size or SHA-256 mismatch: {name}")
        inputs[name] = raw
    raw = (json.dumps(audit(inputs), indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as f:
        f.write(raw)
    print(f"report SHA-256 {hashlib.sha256(raw).hexdigest()}")
    print(raw.decode())


if __name__ == "__main__":
    main()
