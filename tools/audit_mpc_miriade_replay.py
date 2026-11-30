#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline replay of pinned MPC Chiron elements through Miriade.

The two sampled solutions share the same service and are not independently
validated. No conclusion about historical uncertainty follows from one pair.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from audit_miriade_chiron import longitude, signed_difference
from audit_mpc_miriade_periods import mpc_orbit

HASHES = {
    "mpc_orbit": "44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1",
    "custom_input": "95dca6805afc4a4b80fba92a1c12eea55b65a3e3685c7153418f6bdcbd22d95b",
    "custom_0000": "fe0fdd9d988cceeb3e8e37e1e709b75f2e3e981787e12151d3c5c3f01297fd9e",
    "mpcorb_0000": "a95be89b7c5add46037205d8af59ce7f733afade75a3035b6c44e522080b6cce",
    "custom_0674": "6224cea2a0cc6a56c5d30aa24802575a148d3a7f3322d8aa792896648663d4d3",
    "mpcorb_0674": "fdfda542e7a7b6546789616d409a888e841844ad4f19fb671fc1fd96577454d9",
    "custom_2000": "9380d40e1005d1f53406b60dfbe9cbd19f3eeccd7d1d627534f966edae6661cb",
    "mpcorb_2000": "251b68747a1c09f1944281aa12794161fac353a03ea8d01b8a6383e20dfa58ac",
    "custom_2026": "293262fde8bf872fc5fa839f2a53bae780244f37ae34b127601a08b721592180",
    "mpcorb_2026": "16144f3909b46841937eedc636cc66fefe5b66096f2ab142034e2e375ba81632",
}
EPOCHS = {"0000": 1721059.5, "0674": 1967233.5, "2000": 2451544.5, "2026": 2461200.5}


def check_input(mpc_payload, custom):
    meta = mpc_orbit(mpc_payload, "2060", "Chiron")
    item = mpc_payload[0]["mpc_orb"][0]
    if (item["non_grav_booleans"]["non_gravs"] is not False
            or custom["type"] != "asteroid" or custom["num"] != 2060
            or custom["name"] != "VirgoStarsMpcControl"):
        raise ValueError("unexpected custom identity or nongravitational model")
    d = custom["dynamical_parameters"]
    keys = ("semi_major_axis", "eccentricity", "inclination", "node_longitude",
            "perihelion_argument", "mean_anomaly")
    if d["ref_epoch"] != meta["jd_tt"]:
        raise ValueError("custom epoch differs from MPC")
    for key, value in zip(keys, item["KEP"]["coefficient_values"]):
        if isinstance(d[key], bool) or d[key] != value:
            raise ValueError(f"custom element differs from MPC: {key}")
    for key in ("H", "G"):
        if custom["physical_parameters"][key] != item["magnitude_data"][key]:
            raise ValueError("custom magnitude parameters differ from MPC")
    return meta


def row(raw, source, epoch):
    payload = json.loads(raw)
    obj, eph, units = payload["sso"], payload["ephemeris"], payload["unit"]
    name = "VirgoStarsMpcControl" if source == "custom" else "Chiron"
    if (obj["num"] != 2060 or obj["name"] != name
            or (source != "custom" and obj["parameters"]["source"] != "MPCORB")
            or eph["time_scale"] != "TT" or eph["planetary_theory"] != "DE431"
            or eph["coordinates"] != "spherical"
            or payload["coosys"] != {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"}
            or eph["reference_frame"] != {"type": "apparent (true equator; equinoxe of the date)",
                                           "plane": "ecliptic", "center": "geocenter"}
            or units["Longitude"] != "deg" or units["Latitude"] != "deg" or units["Dobs"] != "au"
            or len(payload["data"]) != 1 or payload["data"][0]["Date"] != epoch):
        raise ValueError("unexpected response target, date, source, frame or units")
    result = payload["data"][0]
    lon = longitude(result["Longitude"])
    lat = result["Latitude"]
    if not isinstance(lat, str) or re.fullmatch(r"[+-]\d{2}:\d{2}:\d{2}\.\d+", lat) is None:
        raise ValueError("invalid latitude")
    deg, minute, second = map(float, lat[1:].split(":"))
    if deg > 90 or minute >= 60 or second >= 60 or (deg == 90 and (minute != 0 or second != 0)):
        raise ValueError("latitude out of range")
    distance = result["Dobs"]
    if isinstance(distance, bool) or not isinstance(distance, (int, float)) or not math.isfinite(distance) or distance <= 0:
        raise ValueError("invalid observer distance")
    observations = None if source == "custom" else obj["parameters"]["number_observations"]
    if observations is not None and (type(observations) is not int or observations < 0):
        raise ValueError("invalid observation count")
    return {"longitude_degrees": lon, "reported_observations": observations}


def audit(inputs):
    meta = check_input(json.loads(inputs["mpc_orbit"]), json.loads(inputs["custom_input"]))
    samples = []
    for label, epoch in EPOCHS.items():
        custom = row(inputs["custom_" + label], "custom", epoch)
        reference = row(inputs["mpcorb_" + label], "mpcorb", epoch)
        samples.append({"year": label, "jd_tt": epoch,
            "custom_minus_miriade_mpcorb_degrees": signed_difference(
                custom["longitude_degrees"], reference["longitude_degrees"]),
            "miriade_reported_observations": reference["reported_observations"]})
    return {"kind": "MPC_CURRENT_ELEMENTS_SAME_SERVICE_REPLAY_NOT_ORBIT_VALIDATION",
            "input_sha256": HASHES, "coverage_certified": False, "accuracy_verified": False,
            "safe_to_import": False, "mpc": meta, "samples": samples,
            "limitations": "single current MPC fit vs Miriade's possibly older fit, same service; no propagated uncertainty or proof of causes"}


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
