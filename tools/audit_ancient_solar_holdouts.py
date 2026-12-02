#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Check the eight sampled solar cases using JPL Horizons observer tables."""

import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from audit_event_mvp_holdouts import read_horizons, signed_arcsec, solar_geometry
from check_event_mvp_reference import SECONDS, reference_peak
from run_aspect_mvp import digest, write_json

ENDPOINT = "https://ssd.jpl.nasa.gov/api/horizons.api"
EVENTS_SHA = "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377"
REFERENCE_SHA = "9065f48b93d43fc46d44bab90ab8542e1df9a22cf88c86450520d5c4adccd673"
TARGETS = {"Sun": ("10", "Sun (10)"), "Mars": ("4", "Mars Barycenter (4)"),
           "Uranus": ("7", "Uranus Barycenter (7)"), "Venus": ("299", "Venus (299)")}


def key(jd):
    return f"{jd:.8f}"


def epochs(event):
    mid = (event["start_jd_tt"] + event["end_jd_tt"]) / 2
    if event["family"] == "synod_phase":
        return [mid + seconds / SECONDS for seconds in (-120, -30, -5, 0, 5, 30, 120)]
    if event["family"] == "speed_peak":
        return [mid + seconds / SECONDS + halfday / 2
                for seconds in (-1800, 0, 1800) for halfday in (-2, -1, 0, 1, 2)]
    raise ValueError("unexpected solar review family")


def fetch(directory, name, dates):
    command, target = TARGETS[name]
    all_values, hashes = {}, {}
    # Keep request URLs short and issue only one request at a time.
    for offset in range(0, len(dates), 12):
        chunk = dates[offset:offset + 12]
        params = {
            "format": "json", "COMMAND": f"'{command}'", "MAKE_EPHEM": "'YES'",
            "EPHEM_TYPE": "'OBSERVER'", "CENTER": "'500@399'", "QUANTITIES": "'20,31'",
            "CSV_FORMAT": "'YES'", "TIME_TYPE": "'TT'", "TLIST_TYPE": "'JD'",
            "CAL_FORMAT": "'JD'", "ANG_FORMAT": "'DEG'", "APPARENT": "'AIRLESS'",
            "TLIST": " ".join(f"'{date}'" for date in chunk),
        }
        file = directory / f"observer-{command}-{offset // 12:02}.json"
        if not file.exists():
            url = ENDPOINT + "?" + urllib.parse.urlencode(params)
            with urllib.request.urlopen(url, timeout=90) as response:
                data = response.read(8 * 1024 * 1024 + 1)
            if len(data) > 8 * 1024 * 1024:
                raise ValueError("oversized Horizons response")
            with file.open("xb") as output:
                output.write(data)
            time.sleep(1)
        values, sha = read_horizons(
            directory, file.name, target, ("JDTT", "ObsEcLon", "ObsEcLat", "delta"), (3, 5, 6)
        )
        if set(values) != set(chunk):
            raise ValueError(f"Horizons response has different epochs for {name}")
        all_values.update(values)
        hashes[file.name] = sha
    return all_values, hashes


def audit(reference, directory):
    if digest(reference) != REFERENCE_SHA:
        raise ValueError("unexpected event reference report")
    report = json.loads(reference.read_bytes())
    if report["manifest_sha256"] != EVENTS_SHA or report["outside_limits"] != 0:
        raise ValueError("unexpected event snapshot or discrepancies")
    events = [row for row in report["samples"] if row["reference_solar_review"]]
    if len(events) != 8 or any(not row["within_limits"] for row in events):
        raise ValueError("expected eight independently screened solar cases")
    dates = {name: set() for name in TARGETS}
    for row in events:
        if row["body"] not in TARGETS or row["body"] == "Sun":
            raise ValueError("unexpected solar review body")
        labels = {key(jd) for jd in epochs(row)}
        dates[row["body"]].update(labels)
        dates["Sun"].update(labels)
    tables, hashes = {}, {}
    for name in TARGETS:
        if dates[name]:
            tables[name], hashes[name] = fetch(directory, name, sorted(dates[name], key=float))
    output = []
    for row in events:
        mid = (row["start_jd_tt"] + row["end_jd_tt"]) / 2
        body = tables[row["body"]]
        sun = tables["Sun"]
        if row["family"] == "synod_phase":
            labels = [key(jd) for jd in epochs(row)]
            residuals = [signed_arcsec(body[label][1], sun[label][1]) for label in labels]
            within = residuals[0] * residuals[-1] < 0 and abs(residuals[3]) <= 1
            data = {"horizons_residuals_arcsec": residuals, "within_limits": within}
        else:
            labels = [key(jd) for jd in epochs(row)]
            observations = [[(body[label][1], sun[label][1]) for label in labels[i:i + 5]]
                            for i in range(0, 15, 5)]
            data = reference_peak([(values, False) for values in observations],
                                  row["speed_degrees_per_day"], row["direction"] == "direct", 1800)
        data.update(body=row["body"], family=row["family"], midpoint_jd_tt=mid,
                    limb_clearance_arcsec=solar_geometry(sun[key(mid)], body[key(mid)]))
        output.append(data)
    return {
        "kind": "VSE_1_1_SOLAR_HORIZONS_REVIEW", "time_scale": "TT", "event_manifest_sha256": EVENTS_SHA,
        "event_reference_sha256": REFERENCE_SHA, "horizons_response_sha256": hashes,
        "samples": output, "outside_limits": sum(not row["within_limits"] for row in output),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = audit(args.reference, args.output_dir)
    output = args.output_dir / "review.json"
    write_json(output, report)
    print(f"Reviewed {len(report['samples'])} solar cases. Out of limits: {report['outside_limits']}.")
    print(f"Review SHA-256 {digest(output)}")
    return 2 if report["outside_limits"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
