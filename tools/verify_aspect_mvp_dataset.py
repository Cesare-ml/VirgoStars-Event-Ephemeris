#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Independently audit all annual TT files, compare grids and prepare integration inputs."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
import hashlib
import json
from pathlib import Path
import re
import struct
import zlib

from audit_compact_overlaps import parsed, pinned
from audit_outer_1993_c1 import utc_1993_to_jd_tt

FORMAT = "VSE-TT01"
TICKS = 8_640_000
TARGETS = (0, 60, 90, 120, 180, 240, 270, 300)
TYPES = ("conjunction", "sextile", "square", "trine", "opposition", "trine", "square", "sextile")
BODIES = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto",
          "true Node", "true Node Sud", "osc. Apogee", "osc. Perigee")
CONTINUOUS = ((10, 11), (12, 13))
STATUS = {"accuracy_verified": False, "coverage_certified": False, "safe_to_import": False}
SHA = re.compile(r"[a-f0-9]{64}\Z")
HEADER = struct.Struct("<8s32shH")
RECORD = struct.Struct("<IBBBB")
MAX_SHARD = 512 * 1024
MAX_MANIFEST = 2 * 1024 * 1024
FIRST_YEAR, LAST_YEAR = -5000, 5000
FULL_RANGES = {(0, 2200), (0, 5000), (FIRST_YEAR, LAST_YEAR)}
MAX_COUNT = 50_000


def new_json(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as file:
        file.write(raw)
    return hashlib.sha256(raw).hexdigest()


def january1(year):
    """Julian Date of the proleptic Gregorian year's first midnight."""
    return 1721059.5 + 365 * year + (year + 3) // 4 - (year + 99) // 100 + (year + 399) // 400


def year_label(year):
    return f"{'-' if year < 0 else ''}{abs(year):04d}"


@dataclass(frozen=True)
class Dataset:
    directory: Path
    digest: str
    run: dict
    manifest: dict

    @classmethod
    def open(cls, directory, digest, allow_partial=False):
        manifest = parsed(pinned(directory / "manifest.json", digest, MAX_MANIFEST))
        if set(manifest) != {"format", "run_sha256", "years"} or manifest["format"] != FORMAT:
            raise ValueError("invalid manifest")
        run = parsed(pinned(directory / "run.json", manifest["run_sha256"], 16 * 1024))
        first, last = run["start_year"], run["end_year"]
        if (type(first) is not int or type(last) is not int or not FIRST_YEAR <= first <= last <= LAST_YEAR
                or not allow_partial and (first, last) not in FULL_RANGES
                or run["format"] != FORMAT or run["time_scale"] != "TT"
                or run["bodies"] != list(BODIES) or run["targets_degrees"] != list(TARGETS)
                or run["continuous_oppositions"] != [list(pair) for pair in CONTINUOUS]
                or run["step_centiseconds"] not in (TICKS // 8, TICKS // 16)
                or any(run.get(key) is not False for key in STATUS)
                or run["provider"]["engine"] != "Swiss Ephemeris"
                or run["provider"]["kernel_use_independently_traced"] is not False
                or any(not SHA.fullmatch(run["provider"][key]) for key in (
                    "kernel_sha256", "addon_sha256", "wrapper_sha256"
                ))):
            raise ValueError("invalid run metadata or incomplete years (use --allow-partial for a smoke run)")
        if [entry["year"] for entry in manifest["years"]] != list(range(first, last + 1)):
            raise ValueError("missing, duplicate or out-of-order year")
        for entry in manifest["years"]:
            if (set(entry) != {"year", "sha256", "count"} or type(entry["year"]) is not int
                    or type(entry["count"]) is not int or not 1 <= entry["count"] <= MAX_COUNT
                    or not SHA.fullmatch(entry["sha256"])):
                raise ValueError("invalid annual manifest entry")
        return cls(directory, digest, run, manifest)

    def shard_bytes(self, entry):
        return pinned(self.directory / f"{year_label(entry['year'])}.vst", entry["sha256"], MAX_SHARD)

    def rows(self, entry):
        year, count = entry["year"], entry["count"]
        source = self.shard_bytes(entry)
        if len(source) <= HEADER.size:
            raise ValueError(f"{year}: short annual file")
        magic, run, stored_year, stored_count = HEADER.unpack_from(source)
        if (magic, run.hex(), stored_year, stored_count) != (FORMAT.encode(), self.manifest["run_sha256"], year, count):
            raise ValueError(f"{year}: mismatched header")
        decoder = zlib.decompressobj(wbits=31)
        raw = decoder.decompress(source[HEADER.size:], RECORD.size * count + 1)
        if len(raw) != RECORD.size * count or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError(f"{year}: corrupt or trailing gzip payload")
        rows = list(RECORD.iter_unpack(raw))
        check_rows(year, rows)
        return rows


def check_rows(year, rows):
    limit = round((january1(year + 1) - january1(year)) * TICKS)
    previous = None
    expected_aliases = set()
    present = set(rows)
    bodies = set()
    for start, width, a, b, code in rows:
        key = start, a, b, code, width
        if (not 0 <= start < limit or width > 100 or start + width > limit or not 0 <= a < b < len(BODIES)
                or (a, b) in CONTINUOUS or code > 31 or previous is not None and key <= previous):
            raise ValueError(f"{year}: invalid, duplicate or unsorted record")
        previous = key
        if not code & 16:
            bodies.update((a, b))
        # Independently check the two legacy 180° derivations, preserving each
        # root and the exact numerical bracket of its source relation.
        shifted_code = (((code & 7) + 4) % 8) | (code & 24)
        if a >= 10:
            expected_aliases.add((start, width, a ^ 1, b, shifted_code))
        if b >= 10:
            expected_aliases.add((start, width, a, b ^ 1, shifted_code))
    if expected_aliases - present or bodies != set(range(len(BODIES))):
        raise ValueError(f"{year}: missing derived record or body")


def check_1993(rows):
    # Three independently sampled Horizons DE441 barycenter brackets.
    # Reference inputs and exact 1993 leap-second conversion are documented
    # in OUTER_CONJUNCTION_RECOVERY_1993_2026-11-30.md and audit_outer_1993_c1.py.
    utc_brackets = (
        ("1993-02-02T08:06:11Z", "1993-02-02T08:06:13Z"),
        ("1993-08-20T07:54:16Z", "1993-08-20T07:54:19Z"),
        ("1993-10-24T20:07:50Z", "1993-10-24T20:07:52Z"),
    )
    matching = [(s, w) for s, w, a, b, c in rows if (a, b) == (7, 8) and (c & 7) == 0 and not c & 16]
    if len(matching) != 3:
        raise ValueError("1993 must contain three discrete Uranus–Neptune conjunctions")
    output = []
    for (start, width), (lower, upper) in zip(matching, utc_brackets):
        ref_lo, ref_hi = map(float, (utc_1993_to_jd_tt(lower), utc_1993_to_jd_tt(upper)))
        lo = january1(1993) + start / TICKS
        hi = january1(1993) + (start + width) / TICKS
        if lo > ref_hi or hi < ref_lo:
            raise ValueError("1993 TT conjunction does not overlap its Horizons reference")
        output.append({"start_jd_tt": lo, "end_jd_tt": hi, "reference_utc": [lower, upper]})
    return output


def grid_disagreements(primary, fine):
    def crossings(rows):
        result = defaultdict(list)
        for start, width, a, b, code in rows:
            if not code & 16:
                result[(a, b, code & 7)].append((start, start + width))
        return result

    before, after = crossings(primary), crossings(fine)
    for key in sorted(before.keys() | after.keys()):
        left, right = before[key], after[key]
        i = j = 0
        while i < len(left) and j < len(right):
            a, b = left[i]
            c, d = right[j]
            if a <= d and c <= b:
                i += 1
                j += 1
            elif b < c:
                yield (*key, "primary_only", a, b)
                i += 1
            else:
                yield (*key, "fine_only", c, d)
                j += 1
        for label, remainder in (("primary_only", left[i:]), ("fine_only", right[j:])):
            for a, b in remainder:
                yield (*key, label, a, b)


def event(year, row):
    tick, width, a, b, code = row
    origin = january1(year)
    angle = code & 7
    return {"body_a": BODIES[a], "body_b": BODIES[b], "aspect": TYPES[angle],
            "target_degrees": TARGETS[angle], "start_jd_tt": origin + tick / TICKS,
            "end_jd_tt": origin + (tick + width) / TICKS,
            "solar_review": bool(code & 8), "near_tangency": bool(code & 16)}


def verify(dataset, fine=None):
    if fine:
        exclude_step = lambda run: {k: v for k, v in run.items() if k not in ("step_centiseconds", "reused_manifest_sha256")}
        if (dataset.run["step_centiseconds"] != TICKS // 8 or fine.run["step_centiseconds"] != TICKS // 16
                or exclude_step(dataset.run) != exclude_step(fine.run)):
            raise ValueError("grid comparison needs matching inputs with 3 h primary and 1.5 h fine cadence")
    counts = Counter()
    samples = {}
    queries = []
    reference_1993 = None
    mismatches = Counter()
    examples = []
    total = solar = tangencies = 0
    first, last = dataset.run["start_year"], dataset.run["end_year"]
    for index, entry in enumerate(dataset.manifest["years"]):
        year = entry["year"]
        rows = dataset.rows(entry)
        total += len(rows)
        if year == 1993:
            reference_1993 = check_1993(rows)
        if year in {first, (first + last) // 2, last, 1993}:
            queries.append({"start": january1(year), "end": january1(year + 1), "count": len(rows),
                            "first": event(year, rows[0]), "last": event(year, rows[-1])})
        for row in rows:
            _, _, a, b, code = row
            angle = code & 7
            solar += bool(code & 8)
            tangencies += bool(code & 16)
            if code & 16:
                continue
            counts[(a, b, TYPES[angle])] += 1
            # First unobscured crossing for each directed pair/angle in each
            # chronological fifth. Select before evaluating the reference.
            if not code & 8:
                key = min((year - first) * 5 // max(1, last - first), 4), a, b, angle
                if key not in samples:
                    samples[key] = {"year": year, **event(year, row)}
        if fine:
            for a, b, angle, category, lo, hi in grid_disagreements(rows, fine.rows(fine.manifest["years"][index])):
                mismatches[category] += 1
                if len(examples) < 100:
                    examples.append({"year": year, "bodies": [BODIES[a], BODIES[b]],
                                     "target_degrees": TARGETS[angle], "side": category,
                                     "start_jd_tt": january1(year) + lo / TICKS,
                                     "end_jd_tt": january1(year) + hi / TICKS})
    matrix = []
    for a, b in combinations(range(len(BODIES)), 2):
        for name in dict.fromkeys(TYPES):
            count = counts[a, b, name]
            if (a, b) in CONTINUOUS:
                state = "continuous_by_definition" if name == "opposition" else "excluded_by_definition"
            else:
                state = "sampled_crossings" if count else "no_crossings_observed"
            matrix.append({"bodies": [BODIES[a], BODIES[b]], "aspect": name, "count": count, "status": state})
    return {
        "kind": "VSE-TT01_STRUCTURAL_AUDIT",
        "manifest_sha256": dataset.digest, "time_scale": "TT", **STATUS,
        "kernel_sha256": dataset.run["provider"]["kernel_sha256"],
        "start_year": first, "end_year": last, "years": last - first + 1, "records": total,
        "solar_review": solar, "near_tangency": tangencies,
        "matrix": matrix, "horizons_1993": reference_1993,
        "grid_comparison": None if fine is None else {
            "fine_manifest_sha256": fine.digest, "mismatches": sum(mismatches.values()),
            "counts": dict(mismatches), "examples": examples,
        },
        "sample_plan": [samples[key] for key in sorted(samples)], "integration_queries": queries,
    }


def stage(dataset, output):
    # Only the bytes referenced by the trusted manifest become package data.
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir()
    for name, digest, limit in (
        ("manifest.json", dataset.digest, MAX_MANIFEST),
        ("run.json", dataset.manifest["run_sha256"], 16 * 1024),
    ):
        with (output / name).open("xb") as file:
            file.write(pinned(dataset.directory / name, digest, limit))
    for entry in dataset.manifest["years"]:
        with (output / f"{year_label(entry['year'])}.vst").open("xb") as file:
            file.write(dataset.shard_bytes(entry))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--sha256", required=True, help="trusted SHA-256 printed by the generator")
    parser.add_argument("--report", type=Path, required=True, help="new structural audit and reference plan")
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--fine-dataset", type=Path)
    parser.add_argument("--fine-sha256")
    parser.add_argument("--stage-to", type=Path, help="new local package data directory")
    args = parser.parse_args()
    if bool(args.fine_dataset) != bool(args.fine_sha256):
        parser.error("--fine-dataset and --fine-sha256 must be supplied together")
    dataset = Dataset.open(args.dataset, args.sha256, args.allow_partial)
    fine = Dataset.open(args.fine_dataset, args.fine_sha256, args.allow_partial) if args.fine_dataset else None
    report = verify(dataset, fine)
    digest = new_json(args.report, report)
    print(f"{report['years']} years, {report['records']} records. Audit SHA-256: {digest}")
    if fine and report["grid_comparison"]["mismatches"]:
        raise SystemExit(f"{report['grid_comparison']['mismatches']} grid differences require review")
    if args.stage_to:
        stage(dataset, args.stage_to)


if __name__ == "__main__":
    main()
