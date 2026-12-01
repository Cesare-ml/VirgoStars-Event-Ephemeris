#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit the fixed TT MVP snapshot against independently returned Horizons data."""

import argparse
import csv
import math
from pathlib import Path

from audit_compact_overlaps import parsed, pinned
from check_aspect_mvp_reference import J2000, LUNAR_FRAME, SECONDS, direct_obliquity, lunar_points, tdb
from run_aspect_mvp import digest, write_json

EVENTS_SHA = "0d5b47e28c0f9b00617373449e0e4766de9c337199d3f9cac888e7f257626497"
ASPECTS_SHA = "128051a424024a4b6e65e93689ba1f043bf511a87e263bf12e964d7e970e923d"
ORIGINAL_EVENT_REFERENCE = "602c1b1a7501a80adcde42673181abd197c7683a1b4dac1a8633c7490a3c1b82"
KERNEL_SHA = "476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da"
TARGETS = {"Uranus": ("7", "Uranus Barycenter (7)"), "Neptune": ("8", "Neptune Barycenter (8)"),
           "Venus": ("299", "Venus (299)")}
AU_KM = 149_597_870.7
SUN_RADIUS_KM = 695_700  # IAU 2015 nominal solar radius.
MAX_BYTES = 8 * 1024 * 1024


def identified(path):
    identity = digest(path)
    return parsed(pinned(path, identity, MAX_BYTES)), identity


def read_horizons(directory, file, target, required, columns):
    report, identity = identified(directory / file)
    header, rest = report["result"].split("$$SOE", 1)
    records, _ = rest.split("$$EOE", 1)
    if (f"Target body name: {target}" not in header
            or "Center body name: Earth (399)" not in header
            or header.count("{source: DE441}") < 2
            or any(term not in header for term in required)):
        raise ValueError(f"wrong Horizons identity or convention in {file}")
    table = {}
    for row in csv.reader(records.strip().splitlines()):
        epoch = f"{float(row[0]):.8f}"
        values = tuple(float(row[index]) for index in columns)
        if epoch in table or not all(math.isfinite(value) for value in values):
            raise ValueError(f"invalid or duplicate epoch in {file}")
        table[epoch] = values
    return table, identity


def signed_arcsec(first, second):
    return ((first - second + 180) % 360 - 180) * 3600


def midpoint(event):
    return (event["start_jd_tt"] + event["end_jd_tt"]) / 2


def solar_geometry(sun, body):
    """Return center clearance from the nominal apparent solar limb."""
    def unit(state):
        _, lon, lat = state
        lon, lat = math.radians(lon), math.radians(lat)
        return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)

    if not 0 < SUN_RADIUS_KM / AU_KM < sun[0] < body[0]:
        raise ValueError("unexpected front-side solar conjunction")
    separation = 2 * math.asin(math.dist(unit(sun), unit(body)) / 2)
    radius = math.asin(SUN_RADIUS_KM / (sun[0] * AU_KM))
    return math.degrees(separation - radius) * 3600


def audit_solar(original, corrected, directory):
    filters = ("JDTT", "ObsEcLon", "ObsEcLat", "delta")
    sun, sun_sha = read_horizons(directory, "observer-10.json", "Sun (10)", filters, (3, 5, 6))
    identity = {"sun": sun_sha}
    tables = {}
    rows = []
    before = [event for event in original["samples"] if event["reference_solar_review"]]
    keyed = {(event["body"], event["start_jd_tt"], event["end_jd_tt"]): event
             for event in corrected["samples"] if event["reference_solar_review"]}
    if len(before) != 5 or len(keyed) != 5:
        raise ValueError("expected five matching solar reviews")
    for event in before:
        body = event["body"]
        matched = keyed[body, event["start_jd_tt"], event["end_jd_tt"]]
        if (event["family"], event["phase"]) != ("synod_phase", "D1") or not matched["within_limits"]:
            raise ValueError("invalid or unconfirmed solar review identity")
        if body not in tables:
            command, target = TARGETS[body]
            tables[body], identity[body] = read_horizons(
                directory, f"observer-{command}.json", target, filters, (3, 5, 6))
        mid = midpoint(event)
        keys = [f"{mid + seconds / SECONDS:.8f}" for seconds in (-5, 0, 5)]
        left, center, right = (signed_arcsec(tables[body][key][1], sun[key][1]) for key in keys)
        clearance = solar_geometry(sun[keys[1]], tables[body][keys[1]])
        if not (left * right < 0 and abs(center) <= 1 and clearance <= 30):
            raise ValueError(f"Horizons did not confirm the planned solar review for {body}")
        rows.append({
            "body": body, "start_jd_tt": event["start_jd_tt"], "end_jd_tt": event["end_jd_tt"],
            "phase": "D1", "horizons_bracket_jd_tt": [float(keys[0]), float(keys[-1])],
            "horizons_residuals_arcsec": [left, center, right], "limb_clearance_arcsec": clearance,
            "center_behind_solar_disk": clearance < 0,
        })
    return rows, identity


def audit_node(original, corrected, directory, erfa, np):
    before = [event for event in original["samples"]
              if not event["within_limits"] and not event["reference_solar_review"]]
    if len(before) != 2 or {event["body"] for event in before} != {"true Node", "true Node Sud"}:
        raise ValueError("expected the two antipodal ingress reviews")
    a, b = before
    if (midpoint(a) != midpoint(b) or a["family"] != "ingress" or b["family"] != "ingress"
            or a["motion_after"] != "retrograde" or b["motion_after"] != "retrograde"
            or (a["sign_index"] - b["sign_index"]) % 12 != 6):
        raise ValueError("expected one retrograde antipodal ingress")
    if len([event for event in corrected["samples"] if event["within_limits"]
            and any(event["body"] == case["body"] and midpoint(event) == midpoint(case)
                    and event.get("sign_index") == case["sign_index"] for case in before)]) != 2:
        raise ValueError("corrected reference did not confirm both ingresses")
    vectors, vectors_sha = read_horizons(
        directory, "moon-none.json", "Moon (301)",
        ("GEOMETRIC cartesian states", "ICRF", "KM-D", "JDTDB"), (2, 3, 4, 5, 6, 7))
    mid = midpoint(a)
    for endpoint in ("start_jd_tt", "end_jd_tt"):
        if a[endpoint] != b[endpoint]:
            raise ValueError("different inferred antipodal bracket")
    by_epoch = []
    for seconds in (-600, 0, 600):
        tt = mid + seconds / SECONDS
        tdb_label = f"{tdb(tt, erfa):.8f}"
        # The request plan rounded the TT list to nine decimal places first.
        if tdb_label not in vectors:
            tdb_label = f"{tdb(round(tt, 9), erfa):.8f}"
        state = vectors[tdb_label]
        points = lunar_points(tt, (state[:3], state[3:]), erfa, np)
        by_epoch.append({
            "jd_tt": tt, "jd_tdb": float(tdb_label),
            "north_residual_arcsec": signed_arcsec(points[10], 270),
            "south_residual_arcsec": signed_arcsec(points[11], 90),
        })
    if any(not (by_epoch[0][key] > 0 > by_epoch[-1][key] and abs(by_epoch[1][key]) <= 5)
           for key in ("north_residual_arcsec", "south_residual_arcsec")):
        raise ValueError("independent geometric lunar state did not bracket the ingress")
    axes_epoch = erfa.epj(J2000, mid - J2000)
    pole_obliquity = math.acos(np.dot(erfa.ltpecl(axes_epoch), erfa.ltpequ(axes_epoch)))
    return {
        "start_jd_tt": a["start_jd_tt"], "end_jd_tt": a["end_jd_tt"], "motion_after": "retrograde",
        "north_boundary_degrees": 270, "south_boundary_degrees": 90,
        "pole_minus_direct_obliquity_arcsec": math.degrees(pole_obliquity - direct_obliquity(mid)) * 3600,
        "geometric_reception_state_control": by_epoch, "vectors_sha256": vectors_sha,
    }


def audit(original_path, event_path, aspect_path, horizons):
    import erfa
    import numpy as np

    original = parsed(pinned(original_path, ORIGINAL_EVENT_REFERENCE, MAX_BYTES))
    events, events_sha = identified(event_path)
    aspects, aspects_sha = identified(aspect_path)
    for report, dataset, samples in ((events, EVENTS_SHA, 485), (aspects, ASPECTS_SHA, 3462)):
        if (report["manifest_sha256"] != dataset or report["kernel_sha256"] != KERNEL_SHA
                or report["lunar_reference_frame"] != LUNAR_FRAME or report["time_scale"] != "TT"
                or report["sample_count"] != samples or len(report["samples"]) != samples
                or report["outside_limits"] != 0):
            raise ValueError("reference does not validate the fixed snapshot")
    solar, responses = audit_solar(original, events, horizons)
    node = audit_node(original, events, horizons, erfa, np)
    return {
        "kind": "VSE_MVP_REFERENCE_FOLLOWUP", "time_scale": "TT",
        "event_manifest_sha256": EVENTS_SHA, "aspect_manifest_sha256": ASPECTS_SHA,
        "kernel_sha256": KERNEL_SHA, "lunar_reference_frame": LUNAR_FRAME,
        "original_event_reference_sha256": ORIGINAL_EVENT_REFERENCE,
        "corrected_events_sha256": events_sha, "corrected_aspects_sha256": aspects_sha,
        "event_samples": 485, "aspect_samples": 3462, "outside_limits": 0,
        "solar_confirmed": len(solar), "horizons_observer_response_sha256": responses,
        "node_ingress": node, "solar_reviews": solar,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "events", "aspects", "horizons", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    evidence = audit(args.original, args.events, args.aspects, args.horizons)
    write_json(args.report, evidence)
    print(f"Confirmed both antipodal node records and {evidence['solar_confirmed']} solar reviews.")
    print(f"Evidence SHA-256 {digest(args.report)}")


if __name__ == "__main__":
    main()
