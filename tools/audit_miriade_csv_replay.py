#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare Miriade Chiron source labels with a custom CSV-element replay.

The same service and force model are used on all sides. Matching results
demonstrate replay consistency, not an independent astronomical validation.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

from audit_miriade_chiron import longitude, signed_difference

HASHES = {
    "csv_astorb": "a8ffeadf4526a32b16f48610c545760cbc3d2d2335af4447161a406fc2ce2b68",
    "csv_mpcorb": "a8ffeadf4526a32b16f48610c545760cbc3d2d2335af4447161a406fc2ce2b68",
    "custom_input": "b1875b41e40139dbac9ff60ec5f16c43fa0313b1dfa5a97001527ca3ffc22a66",
    "custom_0000": "d1f35bf2cafaee6f9be2acae7e95e11027981ee498d03c722deeb99bbac18aaf",
    "astorb_0000": "7884b6fec6a4301ffb6ca609303cc0eaa2997c8679254e7d363b9295a8cf7466",
    "mpcorb_0000": "a95be89b7c5add46037205d8af59ce7f733afade75a3035b6c44e522080b6cce",
    "custom_0674": "ea84fc078144423c3392a45e6e2a1e0ab86159a39fbf002ae313a26cc4536053",
    "astorb_0674": "cff030665bb97cb6ccd4a36959d34ee2988570c73cd642ed9afe823e47433e12",
    "mpcorb_0674": "fdfda542e7a7b6546789616d409a888e841844ad4f19fb671fc1fd96577454d9",
    "custom_2000": "77ccfe91aa655f21ae64f8c20753516f7cc585c1c80470fbb2151b234604a0b6",
    "astorb_2000": "1efe5b55c5686fe8ba9884a2f52ca905980236d1b185c9dbdd7824c24ba4fc76",
    "mpcorb_2000": "251b68747a1c09f1944281aa12794161fac353a03ea8d01b8a6383e20dfa58ac",
}
EPOCHS = {"0000": 1721059.5, "0674": 1967233.5, "2000": 2451544.5}


def check_elements(csv_bytes, raw_input):
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8")), skipinitialspace=True))
    target = json.loads(raw_input)
    if (len(rows) != 1 or rows[0]["Num"] != "2060" or rows[0]["Name"] != "Chiron"
            or rows[0]["OscEpoch"] != "2026-12-26"
            or target["type"] != "asteroid" or target["num"] != 2060
            or target["name"] != "VirgoStarsChironControl"):
        raise ValueError("unexpected CSV target or epoch")
    dynamic = target["dynamical_parameters"]
    columns = {"semi_major_axis": "a (AU)", "eccentricity": "Ecc", "inclination": "Inc (deg)",
               "node_longitude": "AscNodeLongitude (deg)", "perihelion_argument": "ArgOfPerihelion (deg)",
               "mean_anomaly": "MeanAnomaly (deg)", "ceu": "CEU (arcsec)", "ceu_rate": "CEU_rate (arcsec/day)"}
    if dynamic["ref_epoch"] != 2461400.5:
        raise ValueError("unexpected custom epoch")
    for key, column in columns.items():
        value = float(rows[0][column])
        if not math.isfinite(value) or isinstance(dynamic[key], bool) or dynamic[key] != value:
            raise ValueError(f"custom element does not match CSV: {key}")
    for key, column in (("H", "H_Bowell (mag)"), ("G", "G_Bowell")):
        if target["physical_parameters"][key] != float(rows[0][column]):
            raise ValueError("custom photometric inputs do not match CSV")


def row(raw, source, epoch):
    payload = json.loads(raw)
    obj, eph, units = payload["sso"], payload["ephemeris"], payload["unit"]
    name = "VirgoStarsChironControl" if source == "custom" else "Chiron"
    if (obj["num"] != 2060 or obj["name"] != name
            or (source != "custom" and obj["parameters"]["source"] != source.upper())
            or eph["time_scale"] != "TT" or eph["planetary_theory"] != "DE431"
            or eph["coordinates"] != "spherical"
            or eph["reference_frame"] != {"type": "apparent (true equator; equinoxe of the date)",
                                           "plane": "ecliptic", "center": "geocenter"}
            or units["Longitude"] != "deg" or units["Latitude"] != "deg" or units["Dobs"] != "au"
            or len(payload["data"]) != 1 or payload["data"][0]["Date"] != epoch):
        raise ValueError("unexpected target, date, source, frame or units")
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
        raise ValueError("invalid distance")
    return {"longitude": lon, "longitude_text": result["Longitude"],
            "latitude_text": lat, "distance_au": distance}


def audit(inputs):
    if inputs["csv_astorb"] != inputs["csv_mpcorb"]:
        raise ValueError("the saved CSV responses differ")
    check_elements(inputs["csv_astorb"], inputs["custom_input"])
    results = []
    for label, epoch in EPOCHS.items():
        records = {source: row(inputs[f"{source}_{label}"], source, epoch)
                   for source in ("custom", "astorb", "mpcorb")}
        custom, astorb, mpcorb = records["custom"], records["astorb"], records["mpcorb"]
        results.append({"year": label, "jd_tt": epoch,
            "custom_minus_astorb_arcsec": signed_difference(custom["longitude"], astorb["longitude"]) * 3600,
            "custom_minus_mpcorb_arcsec": signed_difference(custom["longitude"], mpcorb["longitude"]) * 3600,
            "astorb_same_printed_longitude": custom["longitude_text"] == astorb["longitude_text"],
            "astorb_same_printed_latitude": custom["latitude_text"] == astorb["latitude_text"],
            "astorb_distance_difference_au": custom["distance_au"] - astorb["distance_au"]})
    return {"kind": "MIRIADE_SAME_SERVICE_CSV_REPLAY_NOT_SCIENTIFIC_VALIDATION",
            "input_sha256": HASHES, "coverage_certified": False, "accuracy_verified": False,
            "safe_to_import": False, "csv_bytes_identical_for_source_labels": True,
            "limitations": "same service/model and three samples; cannot establish correctness or ancient uncertainty",
            "samples": results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        p.add_argument("--" + name.replace("_", "-"), type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    inputs = {}
    for name, expected in HASHES.items():
        with getattr(args, name).open("rb") as f:
            raw = f.read(1_048_577)
        if len(raw) > 1_048_576 or hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"size or SHA-256 mismatch: {name}")
        inputs[name] = raw
    raw = (json.dumps(audit(inputs), indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as f:
        f.write(raw)
    print(f"report SHA-256 {hashlib.sha256(raw).hexdigest()}")
    print(raw.decode())


if __name__ == "__main__":
    main()
