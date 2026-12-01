#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare TT event candidates with a second implementation and optional USNO phases."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from assemble_event_mvp import APSIS, EXTENDED_FORMAT, INGRESS, LATITUDE_SYNOD, LUNAR, SPEED_PEAK, STATION, SYNOD
from check_aspect_mvp_reference import (
    DIRECT_OBLIQUITY_FRAME, LUNAR_FRAME, POLE_FIT_FRAME, SECONDS, lunar_points, measure, tdb,
)
from run_aspect_mvp import digest, write_json
from verify_aspect_mvp_dataset import BODIES, STATUS, parsed, pinned
from verify_event_mvp_packages import catalog, project, read_year

USNO = "https://aa.usno.navy.mil/api/moon/phases/year?year=2024"
MODERN_TT_MINUS_UTC_SECONDS = 69.184
USNO_TOLERANCE_SECONDS = 45
PEAK_WINDOW_SECONDS = 1800
PEAK_SPEED_TOLERANCE = 0.0002
SPEED_STEP_DAYS = 1 / 2
PHASE_NAMES = {"New Moon": "new_moon", "First Quarter": "first_quarter",
               "Full Moon": "full_moon", "Last Quarter": "last_quarter"}


def select(directory, manifest):
    first, last = manifest["start_year"], manifest["end_year"]
    years = {first + (last - first) * cell // 5 for cell in range(6)}
    if first <= 2024 <= last:
        years.add(2024)
    for part in manifest["years"]:
        year = part["year"]
        if year not in years:
            continue
        selected = {}
        for raw in read_year(directory, part, manifest["format"], first_year=first)[1]:
            body, family, code = raw[2:5]
            key = body, family, code if family in (STATION, SYNOD, LUNAR, SPEED_PEAK, LATITUDE_SYNOD) else 0
            selected.setdefault(key, raw)
        for raw in selected.values():
            yield project(year, raw), raw


def plan(directory, manifest, erfa):
    requests, tests = [], []
    direct_obliquity = manifest["format"] == EXTENDED_FORMAT

    def queue(epochs, body):
        pair = (0, body) if body != 0 else (0, 1)
        requests.append({"a": pair[0], "b": pair[1], "tdb": [tdb(jd, erfa) for jd in epochs],
                         "direct_obliquity": direct_obliquity})
        return len(requests) - 1, epochs

    for event, raw in select(directory, manifest):
        start, end = event["start_jd_tt"], event["end_jd_tt"]
        mid = (start + end) / 2
        body, family, code = raw[2:5]
        lunar_point = body >= 10
        limits = (5.0, 600) if lunar_point else (1.0, 120)
        if family == SPEED_PEAK:
            span = PEAK_WINDOW_SECONDS / SECONDS
            queries = [queue(tuple(at + n * SPEED_STEP_DAYS for n in range(-2, 3)), body)
                       for at in (mid - span, mid, mid + span)]
            tests.append((event, body, queries, "speed_peak", code == 0, PEAK_WINDOW_SECONDS))
        elif family == LATITUDE_SYNOD and code in (0, 2):
            margin = limits[1] / SECONDS
            queries = [queue((start - margin, mid, end + margin), body)]
            tests.append((event, body, queries, "latitude_crossing", code == 0, limits))
        elif family == STATION or family in (SYNOD, LATITUDE_SYNOD) and code in (1, 3):
            # Two centred 10-minute slope estimates, one on each side.
            span = (7200 if lunar_point else 3600) / SECONDS
            base = 300 / SECONDS
            latitude = family == LATITUDE_SYNOD
            queries = [queue((centre - base, centre, centre + base), body)
                       for centre in (mid - span, mid + span)]
            mode = "latitude_turn" if latitude else "station"
            tests.append((event, body, queries, mode, code == 1, span * SECONDS))
        else:
            if family == INGRESS:
                target = ((code % 12 + int(code >= 12)) % 12) * 30
            elif family == LUNAR:
                target = code * 90
            elif family == SYNOD:
                target = 180 if code == 2 and body >= 4 else 0
            elif family == APSIS:
                target = 0
            else:
                raise ValueError("unrecognized angular event")
            margin = limits[1] / SECONDS
            queries = [queue((start - margin, mid, end + margin), body)]
            tests.append((event, body, queries, "ingress" if family == INGRESS else "solar_angle", target, limits))
    return requests, tests


def signed(degrees):
    return (degrees + 180) % 360 - 180


def reference_peak(measurements, speed, direct, margin):
    def derivatives(positions):
        a, b, _, d, e = (signed(point[0] - positions[2][0]) for point in positions)
        return ((8 * (d - b) - (e - a)) / (12 * SPEED_STEP_DAYS),
                (16 * (b + d) - (a + e)) / (12 * SPEED_STEP_DAYS**2))

    left, centre, right = [derivatives(positions) for positions, _ in measurements]
    before, after = left[1], right[1]
    direction_ok = before > 0 > after if direct else before < 0 < after
    speed_sign = centre[0] > 0 if direct else centre[0] < 0
    speed_error = abs(centre[0] - speed)
    return {
        "reference_speed_degrees_per_day": centre[0],
        "speed_error_degrees_per_day": speed_error,
        "reference_acceleration_degrees_per_day_squared": [before, centre[1], after],
        "max_margin_seconds": margin,
        "within_limits": direction_ok and speed_sign and speed_error <= PEAK_SPEED_TOLERANCE,
    }


def compare(result, requests, tests, erfa, np):
    samples = result["samples"]
    if len(samples) != len(requests):
        raise ValueError("reference omitted planned epochs")

    def values(query, body, *, latitude=False):
        index, epochs = query
        points = []
        solar = False
        for tt, expected, observed in zip(epochs, requests[index]["tdb"], samples[index], strict=True):
            physical = {int(key): value for key, value in observed["latitudes" if latitude else "planets"].items()}
            minimum, maximum = (-90, 90) if latitude else (0, 360)
            requested = {key for key in (requests[index]["a"], requests[index]["b"]) if key < 10}
            if (observed["tdb"] != expected or set(physical) != requested
                    or observed["direct_obliquity"] is not requests[index]["direct_obliquity"]
                    or any(not minimum <= value <= maximum for value in physical.values()) or type(observed["solar"]) is not bool):
                raise ValueError("reference probe returned a different epoch or body")
            if body >= 10:
                physical.update(lunar_points(tt, observed["moon"], erfa, np))
            points.append((physical[body], physical[0]))
            solar |= body != 0 and observed["solar"]
        return points, solar

    results = []
    for event, body, queries, mode, target, limits in tests:
        latitude = mode in ("latitude_crossing", "latitude_turn")
        measurements = [values(q, body, latitude=latitude) for q in queries]
        if mode == "speed_peak":
            record = reference_peak(measurements, event["speed_degrees_per_day"], target, limits)
        elif mode == "latitude_crossing":
            before, centre, after = [(planet - sun) * 3600 for planet, sun in measurements[0][0]]
            direction_ok = before < 0 < after if target else before > 0 > after
            record = {"reference_centre_residual_arcsec": centre,
                      "reference_endpoint_residuals_arcsec": [before, after], "max_margin_seconds": limits[1],
                      "within_limits": direction_ok and abs(centre) <= limits[0]}
        elif mode in ("station", "latitude_turn"):
            slopes = [signed(positions[-1][0] - positions[0][0]) * SECONDS / 600
                      for positions, _ in measurements]
            direction_ok = slopes[0] > 0 > slopes[1] if target else slopes[0] < 0 < slopes[1]
            record = {"reference_speeds_degrees_per_day": slopes, "max_margin_seconds": limits,
                      "within_limits": direction_ok}
        else:
            positions = measurements[0][0]
            if mode == "ingress":
                positions = [(lon, 0) for lon, _ in positions]
            record = measure({"target_degrees": target}, limits, positions)
            if mode == "ingress":
                before, after = record["reference_endpoint_residuals_arcsec"]
                direction_ok = before < 0 < after if event["motion_after"] == "direct" else before > 0 > after
                record["within_limits"] &= direction_ok
        results.append({**event, **record, "reference_solar_review": any(solar for _, solar in measurements)})
    return results


def usno_phases(directory, manifest, source):
    if not manifest["start_year"] <= 2024 <= manifest["end_year"]:
        raise ValueError("the USNO comparison needs 2024 in the event catalog")
    identity = digest(source)
    raw = parsed(pinned(source, identity, 64 * 1024))
    if raw["numphases"] != 50 or len(raw["phasedata"]) != 50:
        raise ValueError("expected the complete 2024 USNO phase table")
    entry = manifest["years"][2024 - manifest["start_year"]]
    moon = [project(2024, row) for row in read_year(directory, entry, manifest["format"], first_year=manifest["start_year"])[1] if row[3] == LUNAR]
    matches = []
    for reference, observed in zip(raw["phasedata"], moon, strict=True):
        if reference["year"] != 2024:
            raise ValueError("USNO reference is from the wrong year")
        hour, minute = map(int, reference["time"].split(":"))
        utc = datetime(2024, reference["month"], reference["day"], hour, minute, tzinfo=timezone.utc)
        tt = 2440587.5 + (utc.timestamp() + MODERN_TT_MINUS_UTC_SECONDS) / SECONDS
        midpoint = (observed["start_jd_tt"] + observed["end_jd_tt"]) / 2
        delta = (midpoint - tt) * SECONDS
        matches.append({"phase": observed["phase"], "reference_utc": utc.isoformat(),
                        "offset_seconds": delta, "within_limits": abs(delta) <= USNO_TOLERANCE_SECONDS
                        and observed["phase"] == PHASE_NAMES[reference["phase"]]})
    return {"source": USNO, "sha256": identity, "samples": len(matches),
            "max_abs_seconds": max(abs(row["offset_seconds"]) for row in matches),
            "outside_limits": sum(not row["within_limits"] for row in matches), "details": matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dataset", "reference-module", "kernel", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--usno-2024", type=Path)
    args = parser.parse_args()
    import erfa
    import numpy as np

    _, manifest = catalog(args.dataset, args.sha256)
    kernel_sha = digest(args.kernel)
    if kernel_sha != manifest["provider"]["kernel_sha256"]:
        raise ValueError("reference and production DE441 identities differ")
    requests, tests = plan(args.dataset, manifest, erfa)
    helper = Path(__file__).with_name("probe_aspect_mvp_reference.cjs")
    proc = subprocess.run(["node", str(helper), str(args.reference_module.resolve()), str(args.kernel.resolve())],
                          input=json.dumps(requests, allow_nan=False), capture_output=True,
                          text=True, encoding="utf-8", check=False, timeout=300)
    if proc.returncode:
        raise RuntimeError(f"reference addon failed: {proc.stderr.strip()}")
    result = json.loads(proc.stdout)
    rows = compare(result, requests, tests, erfa, np)
    outside = sum(not row["within_limits"] and not row["reference_solar_review"] for row in rows)
    solar = sum(row["reference_solar_review"] for row in rows)
    usno = usno_phases(args.dataset, manifest, args.usno_2024) if args.usno_2024 else None
    report = {
        "kind": manifest["format"] + "_INDEPENDENT_SAMPLE", "time_scale": "TT", **STATUS,
        "manifest_sha256": args.sha256, "kernel_sha256": kernel_sha,
        "reference_module_sha256": result["module_sha256"], "reference_native_sha256": result["native_sha256"],
        "erfa_version": erfa.__version__, "sample_count": len(rows), "outside_limits": outside,
        "lunar_reference_frame": LUNAR_FRAME,
        "physical_reference_frame": (
            DIRECT_OBLIQUITY_FRAME if manifest["format"] == EXTENDED_FORMAT else POLE_FIT_FRAME
        ),
        "solar_review": solar, "usno": usno, "samples": rows,
    }
    write_json(args.report, report)
    print(f"{len(rows)} reference events; {outside} discrepancies; {solar} solar reviews.")
    if usno:
        print(f"{usno['samples']} USNO 2024 phases; max absolute offset {usno['max_abs_seconds']:.2f}s.")
    return 2 if outside or solar or usno and usno["outside_limits"] else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Reference comparison failed: {error}")
