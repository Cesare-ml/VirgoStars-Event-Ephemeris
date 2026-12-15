#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars. See LICENSE and NOTICE.
"""Replay the three TE02 solar peak holdouts offline, retaining the original failures."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

from audit_ancient_solar_holdouts import EVENTS_SHA, TARGETS, epochs, fetch, key
from audit_event_mvp_holdouts import KERNEL_SHA, read_horizons, signed_arcsec, solar_geometry
from check_aspect_mvp_reference import DIRECT_OBLIQUITY_FRAME, SECONDS, tdb
from check_event_mvp_reference import PEAK_SPEED_TOLERANCE, PEAK_WINDOW_SECONDS, reference_peak
from run_aspect_mvp import digest, write_json
from verify_aspect_mvp_dataset import STATUS
from verify_event_mvp_packages import catalog, project, read_year

REVIEW = Path(__file__).resolve().parents[1] / "docs/evidence/tt-release-solar-horizons-1.1.0.json"
REVIEW_SHA = "b81d0a3860fb3075d6011479575952bda9292aec43ec801ce73f1abb20f1ca6f"
# All returned Sun/Mars/Uranus data, excluding volatile request timestamps.
TABLE_SHA = "de1d90d9c58ce682a2c75e68f55af360f970a4d7ad1bd7f8073cd2a5d7f9f6f0"
CASES = ((-3000, "Uranus"), (-1000, "Mars"), (5000, "Uranus"))
GRID = range(-1800, 1801, 60)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dates_for(body, samples):
    dates = set()
    for row in samples:
        if body == "Sun" or body == row["body"]:
            mid = row["midpoint_jd_tt"]
            dates.update(key(tt) for tt in epochs(dict(row, start_jd_tt=mid, end_jd_tt=mid)))
    return sorted(dates, key=float)


def original(directory, refresh=False):
    require(digest(REVIEW) == REVIEW_SHA, "unexpected published review")
    review = json.loads(REVIEW.read_bytes())
    require(review["event_manifest_sha256"] == EVENTS_SHA and review["outside_limits"] == 3,
            "unexpected release")
    tables, hashes = {}, {}
    if refresh:
        directory.mkdir(parents=True, exist_ok=True)
    for body in ("Sun", "Mars", "Uranus"):
        dates = dates_for(body, review["samples"])
        if refresh:
            # The existing helper requests missing chunks serially. It also
            # checks DE441, center, target, quantities and exact returned epochs.
            tables[body], hashes[body] = fetch(directory, body, dates)
        else:
            tables[body], hashes[body] = {}, {}
            for file, expected in review["horizons_response_sha256"][body].items():
                values, sha = read_horizons(directory, file, TARGETS[body][1],
                                           ("JDTT", "ObsEcLon", "ObsEcLat", "delta"), (3, 5, 6))
                require(sha == expected and tables[body].keys().isdisjoint(values), "invalid Horizons input")
                tables[body].update(values)
                hashes[body][file] = sha
        require(set(dates) == set(tables[body]), "unexpected epoch coverage")
    canonical = json.dumps(tables, sort_keys=True, allow_nan=False).encode()
    require(hashlib.sha256(canonical).hexdigest() == TABLE_SHA, "Horizons numerical data changed")
    matched = all(hashes[b] == review["horizons_response_sha256"][b] for b in hashes)
    return tables, [row for row in review["samples"] if row["family"] == "speed_peak"], matched, hashes


def select(directory, manifest, year, name, sample):
    part = manifest["years"][year - manifest["start_year"]]
    require(part["year"] == year and sample["body"] == name, "wrong sample or year")
    _, rows = read_year(directory, part, manifest["format"], first_year=manifest["start_year"])
    events = (project(year, row) for row in rows)
    event, = (r for r in events if r["body"] == name and r["family"] == "speed_peak"
              and (r["start_jd_tt"] + r["end_jd_tt"]) / 2 == sample["midpoint_jd_tt"])
    require(event["direction"] == "direct", "unexpected peak direction")
    return event


def probe(helper, *paths, requests):
    cmd = ["node", str(Path(__file__).with_name(helper)), *(str(p.resolve()) for p in paths)]
    result = subprocess.run(cmd, input=json.dumps(requests, allow_nan=False), check=True,
                            timeout=120, text=True, capture_output=True, encoding="utf-8")
    return json.loads(result.stdout)


def measure(longitudes, speed):
    require(len(longitudes) == 15 and all(math.isfinite(x) and 0 <= x < 360 for x in longitudes),
            "expected three complete longitude stencils")
    stencils = [([(v,) for v in longitudes[i:i + 5]], False) for i in (0, 5, 10)]
    return reference_peak(stencils, speed, True, PEAK_WINDOW_SECONDS)


def acceleration(stencil):
    return measure(stencil * 3, 0.0)["reference_acceleration_degrees_per_day_squared"][0]


def maximum_interval(accelerations):
    require(len(accelerations) == len(GRID) and all(map(math.isfinite, accelerations)),
            "incomplete independent grid")
    require(accelerations[0] > 0 > accelerations[-1], "independent peak outside timing window")
    edges = [i for i in range(len(GRID) - 1) if accelerations[i] > 0 >= accelerations[i + 1]]
    require(len(edges) == 1, "expected one sampled maximum")
    index = edges[0]
    return [GRID[index], GRID[index + 1]]


def independent(requests, rows, speed):
    states = []
    for query, samples in zip(requests, rows, strict=True):
        positions = []
        for epoch, point in zip(query["tdb"], samples, strict=True):
            require(point["tdb"] == epoch and point["direct_obliquity"] is True,
                    "incompatible independent observation")
            positions.append(point["planets"][str(query["b"])])
        states.append(positions)
    bounds = maximum_interval([acceleration(state) for state in states])
    result = measure(states[0] + states[len(GRID) // 2] + states[-1], speed)
    require(result["within_limits"], "independent reference outside limits")
    return {**result, "sampled_maximum_offset_seconds": bounds}


def diagnostic(tables, sample, event, swiss, reference):
    speed = event["speed_degrees_per_day"]
    name = event["body"]
    actual, switched, offsets, inside_raw, clearance = [], [], [], [], []
    for tt, row in zip(epochs(event), swiss[:15], strict=True):
        body, sun = tables[name][key(tt)], tables["Sun"][key(tt)]
        limb = solar_geometry(sun, body)
        require(limb != 0, "ambiguous limb projection")
        clearance.append(limb)
        actual.append(body[1])
        switched.append(row["control"] if limb < 0 else row["target"])
        # Remove the large common ecliptic-of-date longitude offset before
        # comparing the model switch. Speeds always use absolute longitudes.
        elongation = body[1] - sun[1]
        offsets.append(abs(signed_arcsec(elongation, switched[-1] - row["sun"])))
        if limb < 0:
            inside_raw.append(abs(signed_arcsec(elongation, row["target"] - row["sun"])))
    horizons = measure(actual, speed)
    require(not horizons["within_limits"] and all(sample[k] == v for k, v in horizons.items()),
            "published Horizons result changed")
    apparent = [row["target"] for row in swiss]
    replay = measure(apparent[:15], speed)
    edges = [acceleration(apparent[i:i + 5]) for i in (15, 20, 25, 30)]
    require(replay["within_limits"] and replay["speed_error_degrees_per_day"] <= 0.5e-9
            and edges[0] > 0 > edges[1] and edges[2] > 0 > edges[3],
            "Swiss replay does not reproduce the archived root, guard or rounded speed")
    control = measure(switched, speed)
    # Check that the switched run reproduces both original failed criteria.
    # This is a diagnostic of model sensitivity, never a new acceptance gate.
    require(0 < len(inside_raw) < 15 and max(offsets) < min(inside_raw)
            and all(a < 0 for a in control["reference_acceleration_degrees_per_day_squared"])
            and control["speed_error_degrees_per_day"] > PEAK_SPEED_TOLERANCE
            and not control["within_limits"], "occultation control inconclusive")
    return {
        "body": name, "start_jd_tt": event["start_jd_tt"], "end_jd_tt": event["end_jd_tt"],
        "speed_degrees_per_day": speed, "midpoint_jd_tt": sample["midpoint_jd_tt"],
        "solar_review_status": "horizons_outside_limits",
        "classification": "occulted_stencil_deflection_sensitive",
        "horizons": horizons, "swiss_replay": replay, "independent": reference,
        "swiss_bracket_acceleration": edges[:2], "swiss_half_day_guard_acceleration": edges[2:],
        "swiss_no_deflection_inside_disk": control,
        "control_minus_horizons_speed_degrees_per_day":
            control["reference_speed_degrees_per_day"] - horizons["reference_speed_degrees_per_day"],
        "occulted_stencil_points": len(inside_raw),
        "nearest_limb_distance_arcsec": min(map(abs, clearance)),
        "min_abs_occulted_sun_relative_residual_arcsec": min(inside_raw),
        "max_abs_switched_sun_relative_residual_arcsec": max(offsets),
    }


def audit(args, erfa):
    tables, samples, exact_bytes, hashes = original(args.horizons, args.refresh_horizons)
    _, manifest = catalog(args.dataset, EVENTS_SHA)
    provider = manifest["provider"]
    require(digest(args.kernel) == provider["kernel_sha256"] == KERNEL_SHA, "DE441 mismatch")
    wrapper = args.swiss / "lib/swisseph.js"
    require(digest(wrapper) == provider["wrapper_sha256"]
            and digest(args.swiss / "build/Release/swisseph.node") == provider["addon_sha256"],
            "Swiss installation differs from release")
    events, requests, checks = [], [], []
    for (year, name), sample in zip(CASES, samples, strict=True):
        event = select(args.dataset, manifest, year, name, sample)
        events.append(event)
        mid = sample["midpoint_jd_tt"]
        body = int(TARGETS[name][0])
        times = epochs(event)
        for at in (event["start_jd_tt"], event["end_jd_tt"], mid - 0.5, mid + 0.5):
            times.extend(at + step / 2 for step in range(-2, 3))
        requests.extend([tt, body] for tt in times)
        for seconds in GRID:
            dates = [tdb(mid + seconds / SECONDS + step / 2, erfa) for step in range(-2, 3)]
            checks.append({"a": 0, "b": body, "tdb": dates, "direct_obliquity": True})

    swiss = probe("probe_solar_peak_resolution.cjs", wrapper, args.kernel, requests=requests)
    require(swiss["version"] == provider["version"], "Swiss version mismatch")
    for inputs, row in zip(requests, swiss["samples"], strict=True):
        require(inputs == [row["jd"], row["id"]], "Swiss request mismatch")
    other = probe("probe_aspect_mvp_reference.cjs", args.reference_module, args.kernel, requests=checks)
    require(len(other["samples"]) == len(checks), "independent sample count mismatch")
    cases = []
    for i, event in enumerate(events):
        span = slice(i * len(GRID), (i + 1) * len(GRID))
        result = independent(checks[span], other["samples"][span], event["speed_degrees_per_day"])
        cases.append(diagnostic(tables, samples[i], event, swiss["samples"][35*i:35*(i+1)], result))
    return {
        "kind": "VSE_TE02_SOLAR_PEAK_DIAGNOSTIC", "time_scale": "TT", **STATUS,
        "event_manifest_sha256": EVENTS_SHA, "original_review_sha256": REVIEW_SHA,
        "horizons_numeric_sha256": TABLE_SHA, "historical_response_bytes_match": exact_bytes,
        "horizons_response_sha256": hashes,
        "kernel_sha256": KERNEL_SHA, "shared_kernel": "DE441",
        "kernel_use_independently_traced": False,
        "swiss_version": swiss["version"], "swiss_addon_sha256": provider["addon_sha256"],
        "swiss_wrapper_sha256": provider["wrapper_sha256"],
        "reference_frame": DIRECT_OBLIQUITY_FRAME, "erfa_version": erfa.__version__,
        "reference_module_sha256": other["module_sha256"], "reference_native_sha256": other["native_sha256"],
        "window_seconds": PEAK_WINDOW_SECONDS, "speed_tolerance_degrees_per_day": PEAK_SPEED_TOLERANCE,
        "grid_seconds": GRID.step, "samples": cases,
        "raw_horizons_outside_limits": sum(not c["horizons"]["within_limits"] for c in cases),
        "independent_within_limits": sum(c["independent"]["within_limits"] for c in cases),
        "scientific_signoff": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dataset", "kernel", "swiss", "reference-module", "horizons", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--refresh-horizons", action="store_true",
                        help="Fetch missing responses from JPL serially and require identical numeric data")
    args = parser.parse_args()
    import erfa
    result = audit(args, erfa)
    write_json(args.output, result)
    print("Three occulted-stencil cases reproduced. All three raw Horizons failures retained.")


if __name__ == "__main__":
    main()
