#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline diagnostics for pinned Miriade period metadata and returned states.

Two-body estimates from astrometric states are approximate consistency checks,
not independent validation of a trajectory or of historical event times.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

# JPL DE440/441 solar GM (km^3/s^2) and IAU 2012 exact astronomical unit.
SUN_GM_KM3_S2 = 132_712_440_041.279419
AU_KM = 149_597_870.7
MU = SUN_GM_KM3_S2 * 86400**2 / AU_KM**3
EPOCHS = {"2000": 2451544.5, "2026": 2461400.5}
TARGETS = {"2060": "Chiron", "1": "Ceres"}
HASHES = {
    "2000/2060-astorb.json": "0f7ee44e6a276c6f1f151b00fdb165e37a924b8d6cbcde6b4151f853b9e350c9",
    "2000/2060-mpcorb.json": "30c36d6fd33f052251ab82a101d3a2c42b0f584e722904b056ba1578c6aebb54",
    "2000/1-astorb.json": "d1d990f68063adc71604c4acf35e04e8baf61fb0c058c61fa0938156407496b4",
    "2000/1-mpcorb.json": "e2ed2a2e1127d3782386bc34a616317e3619870b1cd82fa925cfcb8617c81797",
    "2026/2060-astorb.json": "ca74006682bd590dff3c341aa8660c807ed0a694e8bd71fe234f183ee4467f7f",
    "2026/2060-mpcorb.json": "48f3d512c13c465ec4a556105515ea5139f7d5a8d3a71dcc29ee00b86227ed08",
    "2026/1-astorb.json": "9c5d05f56c185d86a6dbe3a5ba70d0f53a13431d4c78332d77286fff2c4a797f",
    "2026/1-mpcorb.json": "5011de96fa7c0dd99959557873054c639ea527db27acfb5c0615753e0ddee9df",
    "elements/2060-astorb-elements.txt": "a8ffeadf4526a32b16f48610c545760cbc3d2d2335af4447161a406fc2ce2b68",
    "elements/2060-mpcorb-elements.txt": "a8ffeadf4526a32b16f48610c545760cbc3d2d2335af4447161a406fc2ce2b68",
    "elements/1-astorb-elements.txt": "1b00b81403f25edae2591c1fad03b27fc5b7bfa3e1540b7a324fa230e371888a",
    "elements/1-mpcorb-elements.txt": "1b00b81403f25edae2591c1fad03b27fc5b7bfa3e1540b7a324fa230e371888a",
}


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite numeric value")
    return float(value)


def estimate(payload, target, source, epoch):
    obj, eph, units = payload["sso"], payload["ephemeris"], payload["unit"]
    frame = eph["reference_frame"]
    if (obj["num"] != int(target) or obj["name"] != TARGETS[target]
            or obj["parameters"]["source"] != source.upper()
            or eph["time_scale"] != "TT" or eph["planetary_theory"] != "DE431"
            or eph["coordinates"] != "rectangular" or frame != {
                "type": "astrometric J2000", "plane": "ecliptic", "center": "heliocenter"}
            or payload["coosys"] != {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"}
            or any(units.get("p" + axis) != "au" or units.get("v" + axis) != "au/d" for axis in "xyz")
            or units.get("orbital_period") != "day"):
        raise ValueError("unexpected target, source, time, frame or units")
    points = payload["data"]
    if not isinstance(points, list) or len(points) != 3:
        raise ValueError("expected three state samples")
    times = [finite(p["Date"]) for p in points]
    if any(abs(actual - expected) > 1e-8 for actual, expected in zip(
            times, (epoch - 1 / 24, epoch, epoch + 1 / 24))):
        raise ValueError("unexpected sample dates")
    positions = [[finite(p["p" + axis]) for axis in "xyz"] for p in points]
    velocities = [[finite(p["v" + axis]) for axis in "xyz"] for p in points]
    radius = math.sqrt(sum(x * x for x in positions[1]))
    speed2 = sum(x * x for x in velocities[1])
    if radius <= 0:
        raise ValueError("invalid radius")
    inverse_a = 2 / radius - speed2 / MU
    if inverse_a <= 0:
        raise ValueError("not an elliptic two-body proxy")
    semi_major = 1 / inverse_a
    period = 2 * math.pi * math.sqrt(semi_major**3 / MU)
    reported = finite(obj["parameters"]["orbital_period"])
    if reported <= 0 or not math.isfinite(period):
        raise ValueError("invalid period")
    finite_difference = [(positions[2][i] - positions[0][i]) / (times[2] - times[0])
                         for i in range(3)]
    difference = max(abs(finite_difference[i] - velocities[1][i]) for i in range(3))
    return {"target": TARGETS[target], "source": source.upper(), "jd_tt": epoch,
            "reported_period_days": reported, "two_body_proxy_a_au": semi_major,
            "two_body_proxy_period_days": period, "proxy_divided_by_reported": period / reported,
            "velocity_central_difference_max_au_per_day": difference}


def parse_elements(raw, target):
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8")), skipinitialspace=True))
    if len(rows) != 1 or rows[0].get("Num") != target or rows[0].get("Name") != TARGETS[target]:
        raise ValueError("unexpected orbital parameter CSV")
    a = float(rows[0]["a (AU)"])
    if not math.isfinite(a) or a <= 0:
        raise ValueError("invalid catalog semimajor axis")
    return {"catalog_a_au": a, "catalog_epoch": rows[0]["OscEpoch"]}


def audit(inputs):
    results = []
    for epoch_name, epoch in EPOCHS.items():
        for target in TARGETS:
            for source in ("astorb", "mpcorb"):
                key = f"{epoch_name}/{target}-{source}.json"
                results.append(estimate(json.loads(inputs[key]), target, source, epoch))
    elements = {}
    for target in TARGETS:
        a = inputs[f"elements/{target}-astorb-elements.txt"]
        b = inputs[f"elements/{target}-mpcorb-elements.txt"]
        elements[TARGETS[target]] = {**parse_elements(a, target), "csv_bytes_identical": a == b,
                                     "mpcorb_csv": parse_elements(b, target)}
    return {"kind": "MIRIADE_PERIOD_METADATA_DIAGNOSTIC_NOT_SCIENTIFIC_VALIDATION",
            "input_sha256": HASHES, "coverage_certified": False, "accuracy_verified": False,
            "safe_to_import": False, "sun_gm_km3_s2": SUN_GM_KM3_S2, "au_km": AU_KM,
            "assumption": "two-body proxy from astrometric heliocentric state; not a propagated orbit or independent reference",
            "states": results, "orbital_parameter_csv": elements}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--states-2000", type=Path, required=True)
    p.add_argument("--states-2026", type=Path, required=True)
    p.add_argument("--elements", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    roots = {"2000": args.states_2000, "2026": args.states_2026, "elements": args.elements}
    inputs = {}
    for key, expected in HASHES.items():
        folder, name = key.split("/", 1)
        with (roots[folder] / name).open("rb") as f:
            raw = f.read(1_048_577)
        if len(raw) > 1_048_576 or hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"size or SHA-256 mismatch: {key}")
        inputs[key] = raw
    raw = (json.dumps(audit(inputs), indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as f:
        f.write(raw)
    print(f"report SHA-256 {hashlib.sha256(raw).hexdigest()}")
    print(raw.decode())


if __name__ == "__main__":
    main()
