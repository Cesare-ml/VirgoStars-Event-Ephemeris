#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit explicitly pinned Miriade covariance-axis sensitivity probes offline.

Partial response sets are reported as partial. This diagnostic does not
compute events, establish coverage, or provide a confidence interval.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from audit_miriade_chiron import longitude, signed_difference
from plan_chiron_covariance import MPC_SHA256, plan

PLAN_SHA256 = "a1cd0f0ffc45e0dc13ef5701be3b56ab91c25eb2434cf975296c5633c0c71dba"
EPOCHS = {"0000": 1721059.5, "0674": 1967233.5, "2000": 2451544.5}
HEX = re.compile(r"[0-9a-f]{64}\Z")


def json_document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    def constant(_):
        raise ValueError("nonfinite JSON constant")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def read_pinned(path, expected, limit):
    if not isinstance(expected, str) or not HEX.fullmatch(expected):
        raise ValueError("expected lowercase SHA-256")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("input size or SHA-256 mismatch")
    return raw


def response(raw, label, epoch, theory="DE431"):
    if theory not in ("DE431", "DE406"):
        raise ValueError("unsupported theory")
    p = json_document(raw)
    obj, eph, unit = p["sso"], p["ephemeris"], p["unit"]
    if (obj["num"] != 2060 or obj["name"] != f"VSCov_{label}" or obj["type"] != "asteroid"
            or eph["time_scale"] != "TT"
            or eph["planetary_theory"] != {"DE431": "DE431", "DE406": "DE406/LE406"}[theory]
            or eph["relativistic_perturbations"] != "yes" or eph["coordinates"] != "spherical"
            or eph["reference_frame"] != {"type": "apparent (true equator; equinoxe of the date)",
                                          "plane": "ecliptic", "center": "geocenter"}
            or p["coosys"] != {"epoch": "J2000", "equinox": "J2000", "system": "ec_ICRF"}
            or unit["Longitude"] != "deg" or unit["Latitude"] != "deg" or unit["Dobs"] != "au"
            or len(p["data"]) != 1 or p["data"][0]["Date"] != epoch):
        raise ValueError("unexpected response identity, frame, epoch or units")
    row = p["data"][0]
    value = longitude(row["Longitude"])
    lat = row["Latitude"]
    if not isinstance(lat, str) or re.fullmatch(r"[+-]\d{2}:\d{2}:\d{2}\.\d+", lat) is None:
        raise ValueError("invalid latitude")
    degrees, minutes, seconds = map(float, lat[1:].split(":"))
    if degrees > 90 or minutes >= 60 or seconds >= 60 or (degrees == 90 and (minutes != 0 or seconds != 0)):
        raise ValueError("latitude out of range")
    dist = row["Dobs"]
    if isinstance(dist, bool) or not isinstance(dist, (int, float)) or not math.isfinite(dist) or dist <= 0:
        raise ValueError("invalid observer distance")
    return value


def audit(expected_plan, manifest, responses):
    labels = [s["label"] for s in expected_plan["samples"]]
    expected = {(year, label) for year in EPOCHS for label in labels}
    expected_labels = ["nominal"] + [f"axis{i}_{sign}" for i in range(6) for sign in ("plus", "minus")]
    if (labels != expected_labels
            or manifest.get("kind") != "LOCAL_CHIRON_COVARIANCE_RESPONSES_NOT_VALIDATION"
            or manifest.get("plan_sha256") != PLAN_SHA256
            or not isinstance(manifest.get("responses"), list)):
        raise ValueError("invalid response manifest")
    found = {}
    for entry in manifest["responses"]:
        if not isinstance(entry, dict) or set(entry) != {"year", "label", "sha256"}:
            raise ValueError("invalid response entry")
        key = (entry["year"], entry["label"])
        digest = entry["sha256"]
        if key not in expected or key in found or not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError("duplicate or unknown response entry")
        raw = responses.get(key)
        if raw is None or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("response SHA-256 mismatch or missing")
        found[key] = response(raw, key[1], EPOCHS[key[0]])
    if set(responses) != set(found):
        raise ValueError("unlisted response supplied")
    years = []
    for year in EPOCHS:
        available = [label for label in labels if (year, label) in found]
        if available and "nominal" not in available:
            raise ValueError("nominal response required for each sampled year")
        base = found.get((year, "nominal"))
        rows = [{"label": label, "longitude_degrees": found[(year, label)],
                 "difference_from_nominal_degrees": signed_difference(found[(year, label)], base)}
                for label in available]
        diffs = [r["difference_from_nominal_degrees"] for r in rows]
        years.append({"year": year, "jd_tt": EPOCHS[year],
                      "predeclared_epoch": EPOCHS[year] in expected_plan["requested_jd_tt"], "expected": len(labels),
                      "observed": len(available), "complete_axis_sweep": len(available) == len(labels),
                      "missing_labels": [label for label in labels if label not in available],
                      "max_abs_circular_difference_degrees": max((abs(x) for x in diffs), default=None),
                      "samples": rows})
    return {"kind": "CHIRON_COVARIANCE_AXIS_SENSITIVITY_NOT_UNCERTAINTY_CERTIFICATION",
            "coverage_certified": False, "accuracy_verified": False, "safe_to_import": False,
            "plan_sha256": PLAN_SHA256, "mpc_sha256": MPC_SHA256,
            "limitations": "13 directed points, not Monte Carlo or confidence bounds; one shared service, with optional model controls",
            "years": years}


def check_repeats(manifest, responses, directory):
    """Check two post-hoc repeated requests byte-for-byte; this is not independence."""
    if not directory.is_dir():
        raise ValueError("repeat response directory not found")
    result = []
    for label in ("nominal", "axis2_minus"):
        matches = [e for e in manifest["responses"] if e["year"] == "0000" and e["label"] == label]
        if len(matches) != 1 or ("0000", label) not in responses:
            raise ValueError("original response required for repeat")
        raw = read_pinned(directory / (label + ".json"), matches[0]["sha256"], 1_048_576)
        if raw != responses[("0000", label)]:
            raise ValueError("repeated response differs")
        result.append({"year": "0000", "label": label, "sha256": matches[0]["sha256"], "identical": True})
    return result


def check_model_controls(responses, directory, digests):
    """Compare post-hoc DE406 controls with DE431, using the same service."""
    if not directory.is_dir() or set(digests) != {"nominal", "axis2_minus"}:
        raise ValueError("two model controls required")
    result = []
    for label in ("nominal", "axis2_minus"):
        original = responses.get(("0000", label))
        if original is None:
            raise ValueError("original DE431 response required")
        old = response(original, label, EPOCHS["0000"])
        raw = read_pinned(directory / (label + ".json"), digests[label], 1_048_576)
        new = response(raw, label, EPOCHS["0000"], "DE406")
        result.append({"year": "0000", "label": label, "theory": "DE406/LE406",
                       "sha256": digests[label], "longitude_degrees": new,
                       "de406_minus_de431_degrees": signed_difference(new, old)})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mpc-orbit", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--manifest-sha256", required=True)
    p.add_argument("--responses-0000", type=Path, required=True)
    p.add_argument("--responses-0674", type=Path, required=True)
    p.add_argument("--responses-2000", type=Path, required=True)
    p.add_argument("--repeat-0000", type=Path, help="Optional post-hoc repeated nominal and axis2-minus responses")
    p.add_argument("--de406-0000", type=Path, help="Optional post-hoc DE406 response directory")
    p.add_argument("--de406-nominal-sha256", help="Trusted SHA-256 for DE406 nominal response")
    p.add_argument("--de406-axis2-minus-sha256", help="Trusted SHA-256 for DE406 axis2-minus response")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    mpc = json_document(read_pinned(args.mpc_orbit, MPC_SHA256, 2_097_152))
    expected_plan = plan(mpc, MPC_SHA256)
    saved_plan = json_document(read_pinned(args.plan, PLAN_SHA256, 1_048_576))
    if saved_plan != expected_plan:
        raise ValueError("saved plan does not match pinned orbit and covariance")
    manifest = json_document(read_pinned(args.manifest, args.manifest_sha256, 1_048_576))
    roots = {"0000": args.responses_0000, "0674": args.responses_0674, "2000": args.responses_2000}
    labels = {s["label"] for s in expected_plan["samples"]}
    responses = {}
    for entry in manifest.get("responses", []):
        year, label = entry["year"], entry["label"]
        if year not in roots or label not in labels or (year, label) in responses:
            raise ValueError("unknown or duplicate response")
        responses[(year, label)] = read_pinned(roots[year] / (label + ".json"), entry["sha256"], 1_048_576)
    result = audit(expected_plan, manifest, responses)
    result["repeat_checks"] = (check_repeats(manifest, responses, args.repeat_0000)
                               if args.repeat_0000 else [])
    model_args = (args.de406_0000, args.de406_nominal_sha256, args.de406_axis2_minus_sha256)
    if any(model_args) and not all(model_args):
        raise ValueError("DE406 directory and both SHA-256 values must be supplied together")
    result["model_controls"] = (check_model_controls(responses, args.de406_0000, {
        "nominal": args.de406_nominal_sha256, "axis2_minus": args.de406_axis2_minus_sha256})
        if args.de406_0000 else [])
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as f:
        f.write(raw)
    print("report SHA-256", hashlib.sha256(raw).hexdigest())
    print(raw.decode())


if __name__ == "__main__":
    main()
