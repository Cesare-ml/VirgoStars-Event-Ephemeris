# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Generate and cross-check global TT eclipse candidates offline."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

from verify_aspect_mvp_dataset import january1

KERNEL_SHA = "476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da"
CORE_TREE = "d53067d7cdbf441e7f06b556c8d9c00e3498c487"
TOOLS = Path(__file__).resolve().parent
PHASES = {"solar": ("partial", "umbral", "central"), "lunar": ("penumbral", "partial", "total")}
KINDS = {"solar": {"partial", "total", "annular", "hybrid"}, "lunar": {"penumbral", "partial", "total"}}


def event(row):
    family, kind = row[:2]
    kind = kind.lower()
    if len(row) != 11 or family not in PHASES or kind not in KINDS[family]:
        raise ValueError("unexpected eclipse family, kind or fields")
    maximum = float(row[2])
    if not january1(-5000) <= maximum < january1(5001):
        raise ValueError("eclipse outside requested TT years")
    contacts = {}
    outer = None
    for i, phase in enumerate(PHASES[family]):
        a, b = row[3 + 2*i:5 + 2*i]
        if not a and not b:
            continue
        begin, end = float(a), float(b)
        if not maximum - 1 < begin < maximum < end < maximum + 1:
            raise ValueError("invalid contact or maximum")
        # Nearly simultaneous umbral and central solutions can be reversed
        # within a solver bracket. Preserve both roots without rounding.
        if outer and (begin < outer[0] - 2e-9 or end > outer[1] + 2e-9):
            raise ValueError("non-nested contacts")
        contacts[phase + "_begin"] = begin
        contacts[phase + "_end"] = end
        outer = (begin, end)
    present = tuple(phase + "_begin" in contacts for phase in PHASES[family])
    solar = family == "solar"
    if not present[0] or present[1] != (kind != ("partial" if solar else "penumbral")):
        raise ValueError("wrong outer or inner contact count")
    result = dict(family=family + "_eclipse", body="Sun" if solar else "Moon",
                  start_jd_tt=maximum, end_jd_tt=maximum, kind=kind, contacts_jd_tt=contacts)
    if solar:
        if row[9:] != ["", ""] or (kind == "hybrid" and not present[2]) or (kind == "partial" and present[2]):
            raise ValueError("inconsistent solar eclipse")
        result["central"] = present[2]
    else:
        umbral, penumbral = map(float, row[9:])
        if (present[2] != (kind == "total") or not 0 <= umbral < penumbral < 5
                or (umbral >= 1) != present[2] or (umbral > 0) != present[1]):
            raise ValueError("inconsistent lunar magnitude or contacts")
        result.update(umbral_magnitude=umbral, penumbral_magnitude=penumbral)
    return result


def parse(raw):
    rows = sorted((event(r) for r in csv.reader(io.StringIO(raw))), key=lambda r: r["start_jd_tt"])
    for family in PHASES:
        times = [r["start_jd_tt"] for r in rows if r["family"] == family + "_eclipse"]
        if (not times or times[0] - january1(-5000) > 400 or january1(5001) - times[-1] > 400
                or any(not 20 < b - a < 400 for a, b in zip(times, times[1:]))):
            raise ValueError("duplicate or anomalous interval in eclipse output")
    return rows


def encode(rows):
    return "".join(json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n" for r in rows).encode()

def summary(values):
    if not values:
        return None
    values = sorted(values)
    return dict(count=len(values), median=round(values[len(values)//2], 6),
                p95=round(values[math.ceil(0.95 * len(values)) - 1], 6),
                maximum=round(values[-1], 6))


def compare(rows, references, annotate=False):
    """Match by family and closest maximum in a one-day radius, never by ordinal."""
    from bisect import bisect_left
    report = {}
    for family in ("lunar_eclipse", "solar_eclipse"):
        local = [r for r in rows if r["family"] == family]
        reference = [r for r in references if r["family"] == family]
        keys = [r["start_jd_tt"] for r in reference]
        if not keys or any(b - a < 20 for a, b in zip(keys, keys[1:])):
            raise ValueError("unsorted or duplicate reference maxima")
        seen, failures, peak, contact, absent = set(), Counter(), [], [], []
        accepted = 0
        for row in local:
            when = row["start_jd_tt"]
            pos = bisect_left(keys, when - 1)
            if pos == len(keys) or keys[pos] > when + 1:
                absent.append(when)
                if annotate:
                    row["reference_within_limits"] = False
                continue
            if pos in seen:
                raise ValueError("two candidates match one reference")
            seen.add(pos)
            other = reference[pos]
            peak.append(abs(when - keys[pos]) * 86400)
            a, b = row["contacts_jd_tt"], other["contacts_jd_tt"]
            residuals = [abs(a[k] - b[k]) * 86400 for k in a.keys() & b.keys()]
            contact.extend(residuals)
            reasons = {
                "kind": row["kind"] != other["kind"],
                "central": row.get("central") != other.get("central"),
                "contacts": a.keys() != b.keys(),
                "maximum_over_30_seconds": peak[-1] > 30,
                "contact_over_180_seconds": max(residuals, default=0) > 180,
            }
            passed = not any(reasons.values())
            failures.update(k for k, v in reasons.items() if v)
            if annotate:
                row["reference_within_limits"] = passed
            accepted += passed
        report[family] = dict(
            records=len(local), kinds=dict(sorted(Counter(r["kind"] for r in local).items())),
            reference_records=len(keys), matched=len(seen), within_limits=accepted,
            unmatched_candidates=len(absent), unmatched_reference=len(keys)-len(seen),
            unmatched_candidate_jd_tt_extent=[min(absent), max(absent)] if absent else None,
            matched_failures_by_test=dict(sorted(failures.items())),
            maximum_difference_seconds=summary(peak),
            common_contact_difference_seconds=summary(contact))
    return report


def lunar_replay(rows, references, backend, kernel):
    from bisect import bisect_left
    def missing(left, right):
        times = [r["start_jd_tt"] for r in right if r["family"] == "lunar_eclipse"]
        result = []
        for row in left:
            if row["family"] != "lunar_eclipse":
                continue
            when = row["start_jd_tt"]
            i = bisect_left(times, when - 1)
            if i == len(times) or times[i] > when + 1:
                result.append(row)
        return result
    ours, theirs = missing(rows, references), missing(references, rows)
    dates = [r["start_jd_tt"] for r in ours + theirs]
    replay = json.loads(subprocess.check_output(
        ["node", TOOLS/"eclipse_reference.cjs", backend, kernel, "diagnose"],
        input=json.dumps(dates).encode()))
    if len(replay) != len(dates):
        raise ValueError("incomplete lunar replay")
    tests = replay[:len(ours)]
    return dict(local_only=len(ours),
                direct_positions_same_kind=sum(a["kind"] == b["kind"] for a,b in zip(ours, tests)),
                absent_in_both_search_directions=sum(not any(x["matches"]) for x in tests),
                reference_only=[dict(start_jd_tt=r["start_jd_tt"], **d)
                                for r,d in zip(theirs, replay[len(ours):])])


def run_scan(engine, kernel, backend, jobs):
    # Compile a caller-supplied, clean, exact checkout outside the reader workspace.
    source = "crates/ephemeris-core/src"
    def git(*args):
        return subprocess.check_output(["git", "-C", engine, *args], text=True).strip()
    if (git("rev-parse", "HEAD:" + source) != CORE_TREE
            or git("status", "--porcelain", "--", source)):
        raise ValueError("use the pinned unmodified VirgoStars-Ephemeris source")
    with kernel.open("rb") as file:
        digest = sha256()
        for block in iter(lambda: file.read(4 * 1024 * 1024), b""):
            digest.update(block)
    if kernel.name != "de441.eph" or digest.hexdigest() != KERNEL_SHA:
        raise ValueError("wrong classic DE441 file")

    with tempfile.TemporaryDirectory() as folder:
        library = Path(folder) / "libvirgostars_ephemeris_core.rlib"
        exe = Path(folder) / ("eclipse_scan.exe" if os.name == "nt" else "eclipse_scan")
        flags = ["rustc", "--edition", "2021", "-C", "opt-level=3"]
        subprocess.run([*flags, "--crate-name", "virgostars_ephemeris_core", "--crate-type",
                        "rlib", "-C", "codegen-units=8", "-o", library,
                        engine / source / "lib.rs"], check=True)
        subprocess.run([*flags, "--extern", f"virgostars_ephemeris_core={library}",
                        TOOLS / "eclipse_scan.rs", "-o", exe], check=True)

        def scan(direction):
            cmd = [exe, kernel, "-5000", "5001", str(jobs), direction]
            return parse(subprocess.check_output(cmd, text=True))

        forward, reverse = scan("forward"), scan("reverse")
    reference = json.loads(subprocess.check_output(
        ["node", TOOLS / "eclipse_reference.cjs", backend, kernel]))
    return forward, reverse, reference


def analyze(forward, reverse, reference, backend, kernel):
    control = compare(forward, reverse)
    for check in control.values():
        if (check["within_limits"] != check["records"] or check["unmatched_reference"]
                or check["maximum_difference_seconds"]["maximum"] > 1
                or check["common_contact_difference_seconds"]["maximum"] > 1):
            raise ValueError("search directions disagree")
    swiss = reference["events"]
    agreement = compare(forward, swiss, annotate=True)
    data = encode(forward)
    report = dict(
        profile="global_eclipse_tt_v1", time_scale="TT",
        accuracy_verified=False, coverage_certified=False, safe_to_import=False,
        kernel_sha256=KERNEL_SHA, ephemeris_core_git_tree=CORE_TREE,
        jsonl_sha256=sha256(data).hexdigest(),
        limits=dict(maximum_seconds=30, contact_seconds=180,
                    identical_kind_centrality_and_contacts=True),
        reverse_rescan=control,
        swiss={k: v for k, v in reference.items() if k != "events"},
        swiss_comparison=agreement,
        unmatched_lunar_replay=lunar_replay(forward, swiss, backend, kernel))
    return data, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--kernel", type=Path, required=True)
    parser.add_argument("--backend", type=Path, required=True, help="package.json resolving local swisseph")
    parser.add_argument("--output", type=Path, required=True, help="new directory outside Git")
    parser.add_argument("--jobs", type=int, default=8, choices=range(1, 65))
    parser.add_argument("--nasa", type=Path, help="directory with the optional 100 local GSFC pages")
    args = parser.parse_args()
    if args.output.exists() or args.output.resolve().is_relative_to(TOOLS.parent):
        parser.error("choose a new output directory outside this repository")
    kernel, backend = args.kernel.resolve(), args.backend.resolve()
    rows, reverse, reference = run_scan(args.engine.resolve(), kernel, backend, args.jobs)
    data, report = analyze(rows, reverse, reference, backend, kernel)
    if args.nasa:
        from eclipse_nasa import compare_nasa
        report["nasa"] = compare_nasa(rows, reference["events"], args.nasa)
    args.output.mkdir()
    (args.output / "eclipses.jsonl").write_bytes(data)
    (args.output / "eclipse-audit.json").write_bytes(
        (json.dumps(report, indent=2, allow_nan=False) + "\n").encode())
    print(report["jsonl_sha256"])


if __name__ == "__main__":
    main()
