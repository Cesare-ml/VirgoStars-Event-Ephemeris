#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Generate, review and package the expanded TT event catalog on Windows."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from assemble_event_mvp import EXTENDED_FORMAT, EXTENDED_RAW, FORMAT, LATITUDE_PAD, PAD, RAW, RawDataset
from run_aspect_mvp import (
    DEFAULT_BACKEND, DEFAULT_KERNEL, DEFAULT_KERNEL_SHA, DEFAULT_REFERENCE, TOOLS, Runner,
    checkpoint, checkout_identity, default_root, digest, make_bundles, prepare_python, reuse_arguments,
    review_aspects, scan, verify_report,
    workflow_lock, write_json,
)
from verify_aspect_mvp_dataset import FIRST_YEAR, FULL_RANGES, LAST_YEAR, SHA, TICKS
from verify_event_mvp_packages import catalog

GRIDS = (
    ("tt-events-3h", "3", "coarse", TICKS // 8),
    ("tt-events-90min", "1.5", "fine", TICKS // 16),
    ("tt-events-45min", "0.75", "confirmation", TICKS // 32),
    ("tt-events-22m30s", "0.375", "refined", TICKS // 64),
)
YEAR_FILE = re.compile(r"-?\d{4}\.json\.gz\Z", re.ASCII)


def grid_directory(root, name, extended):
    return root / (name.replace("tt-events-", "tt-events-v2-") if extended else name)


def progress(root, first, last, extended):
    pad = LATITUDE_PAD if extended else PAD
    for name, _, _, _ in GRIDS:
        directory = grid_directory(root, name, extended)
        count = 0
        if directory.is_dir():
            count = sum(YEAR_FILE.fullmatch(file.name) is not None
                        and first - pad <= int(file.name.split(".")[0]) <= last + pad
                        for file in directory.iterdir())
        state = "manifest complete" if (directory / "manifest.json").is_file() else "manifest pending"
        print(f"{directory.name}: {count}/{last - first + 1 + 2 * pad} checkpoint years, {state}")
    log = root / "event-workflow" / "run.log"
    if log.is_file():
        with log.open("rb") as file:
            file.seek(max(0, log.stat().st_size - 4096))
            lines = file.read().decode("utf-8", errors="replace").splitlines()
        if lines:
            print(f"Last workflow update: {lines[-1]}")


def scan_events(args, runner):
    result = []
    format_name = EXTENDED_RAW if args.extended else RAW
    options = ["--extended"] if args.extended else []
    for name, hours, _, ticks in GRIDS:
        directory = grid_directory(args.root, name, args.extended)
        path = directory / "manifest.json"
        if not path.is_file():
            runner.command(name, "node", TOOLS / "generate_event_mvp.cjs", "--backend", args.backend,
                           "--kernel", args.kernel, "--kernel-sha256", args.kernel_sha256,
                           "--output-dir", directory, f"--start-year={args.start_year}",
                           f"--end-year={args.end_year}", "--step-hours", hours, "--jobs", args.jobs,
                           *options, *reuse_arguments(args.reuse_root, directory.name))
        events = RawDataset.open(directory, digest(path), ticks)
        if (events.run["format"] != format_name
                or (events.run["start_year"], events.run["end_year"], events.run["provider"]["kernel_sha256"])
                != (args.start_year, args.end_year, args.kernel_sha256)):
            raise ValueError(f"Existing event scan has a different format, range or kernel: {directory}")
        runner.log(f"Found complete {directory.name}. Manifest SHA-256 {events.digest}")
        result.append(events)
    return result


def code_for(findings):
    return 2 if any(findings) else 0


def run(args, work, runner):
    aspect = scan(args, args.root, "tt-3h", "3", runner)
    fine = scan(args, args.root, "tt-90min", "1.5", runner) if args.extended else None
    events = scan_events(args, runner)
    shared = args.root / "workflow"
    shared.mkdir(exist_ok=True)
    python, packages = prepare_python(shared, args.review_python, runner)
    native = args.reference_module.parent / "native" / "virgostars_ephemeris.node"
    reference = {"reference_module_sha256": digest(args.reference_module), "reference_native_sha256": digest(native)}
    identity = {
        **checkout_identity(), **reference,
        "event_command_sha256": digest(Path(__file__)), "aspect_manifest_sha256": aspect.digest,
        "aspect_fine_manifest_sha256": fine.digest if fine else None,
        "grids": [item.digest for item in events], "review_versions": packages, "review_python": str(python),
        "usno_sha256": digest(args.usno_2024) if args.usno_2024 else None,
    }
    job = work / hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:20]
    job.mkdir(exist_ok=True)
    aspect_review = None
    if fine:
        aspect_job = job / "aspect-review"
        aspect_job.mkdir(exist_ok=True)
        aspect_review = review_aspects(args, aspect_job, runner, aspect, fine, python, reference)
    format_name = EXTENDED_FORMAT if args.extended else FORMAT
    assembly_expected = {
        "kind": format_name + "_ASSEMBLY", "time_scale": "TT", "aspects_sha256": aspect.digest,
        "start_year": args.start_year, "end_year": args.end_year, "event_grid_sha256": identity["grids"],
    }

    def assemble_step(attempt):
        report = attempt / "assembly.json"
        output = attempt / "event-mvp"
        inputs = []
        for (_, _, option, _), source in zip(GRIDS, events, strict=True):
            inputs.extend(("--" + option, source.directory, "--" + option + "-sha256", source.digest))
        if args.extended:
            inputs.extend(("--reference-module", args.reference_module, "--kernel", args.kernel))
        code = runner.command("TT event catalog", python, TOOLS / "assemble_event_mvp.py",
                              "--aspects", aspect.directory, "--aspects-sha256", aspect.digest,
                              "--output", output, "--report", report, *inputs, allowed=(0, 2))
        summary = verify_report(report, assembly_expected, lambda data: data["findings"].values())
        if code != code_for(summary["findings"].values()):
            raise ValueError("assembly exit status does not match the report")
        return {"report": report, "catalog": output / "manifest.json"}

    built = checkpoint(job, "assembly-checkpoint", assemble_step, runner)
    checked = verify_report(built["report"], assembly_expected, lambda data: data["findings"].values())
    output, manifest_sha = built["catalog"].parent, checked["manifest_sha256"]
    _, manifest = catalog(output, manifest_sha, aspect.digest)
    if manifest["event_grid_sha256"] != identity["grids"]:
        raise ValueError("catalog used a different grid result")

    reference_expected = {
        **reference, "kind": format_name + "_INDEPENDENT_SAMPLE", "time_scale": "TT",
        "manifest_sha256": manifest_sha, "kernel_sha256": args.kernel_sha256,
    }

    def discrepancies(data):
        usno = data["usno"]
        if (usno["sha256"] if usno else None) != identity["usno_sha256"]:
            raise ValueError("reference used a different USNO input")
        return data["outside_limits"], data["solar_review"], usno["outside_limits"] if usno else 0

    def reference_step(attempt):
        report = attempt / "reference.json"
        options = ["--usno-2024", args.usno_2024] if args.usno_2024 else []
        code = runner.command("independent TT event reference", python, TOOLS / "check_event_mvp_reference.py",
                              "--dataset", output, "--sha256", manifest_sha, "--kernel", args.kernel,
                              "--reference-module", args.reference_module, "--report", report, *options, allowed=(0, 2))
        compared = verify_report(report, reference_expected, discrepancies)
        if code != code_for(discrepancies(compared)):
            raise ValueError("reference exit status does not match the report")
        return {"report": report}

    reference_report = checkpoint(job, "reference-checkpoint", reference_step, runner)["report"]
    compared = verify_report(reference_report, reference_expected, discrepancies)
    target = Path(os.environ.get("CARGO_TARGET_DIR", shared / "cargo-target")).resolve()
    bundles = checkpoint(
        job, "packages-checkpoint",
        lambda attempt: make_bundles(attempt, aspect, python, target,
                                     (args.start_year, args.end_year) not in FULL_RANGES,
                                     runner, event_catalog=(output, manifest_sha)),
        runner,
    )
    aspect_findings = aspect_review["findings"].values() if aspect_review else ()
    pending = code_for((*checked["findings"].values(), *discrepancies(compared), *aspect_findings))
    summary = job / "summary.json"
    write_json(summary, {
        "state": "review_required" if pending else "checks_passed", "inputs": identity,
        "manifest_sha256": manifest_sha, "events": checked["records"], "families": checked["families"],
        "aspects": sum(part["count"] for part in aspect.manifest["years"]),
        "accuracy_verified": False, "coverage_certified": False, "safe_to_import": False,
        "findings": checked["findings"], "reference_discrepancies": compared["outside_limits"],
        "reference_solar_review": compared["solar_review"],
        "assembly": str(built["report"]), "reference": str(reference_report), "aspect_review": aspect_review,
        "local_bundles": {key: str(path) for key, path in bundles.items()},
    })
    runner.log(f"Extended dataset summary and package paths: {summary}")
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in (("root", None), ("reuse-root", None), ("backend", DEFAULT_BACKEND), ("kernel", DEFAULT_KERNEL),
                          ("reference-module", DEFAULT_REFERENCE), ("review-python", None), ("usno-2024", None)):
        parser.add_argument("--" + name, type=Path, default=default)
    parser.add_argument("--kernel-sha256", default=DEFAULT_KERNEL_SHA)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--start-year", type=int, default=0)
    parser.add_argument("--end-year", type=int, default=2200)
    parser.add_argument("--extended", action="store_true", help="include speed peaks and latitude synods")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if not FIRST_YEAR <= args.start_year <= args.end_year <= LAST_YEAR or not 1 <= args.jobs <= 16:
        parser.error("invalid year range or worker count")
    args.extended |= args.start_year < 0 or args.end_year > 2200
    if args.root is None:
        args.root = default_root(args.start_year, args.extended)
    for key in ("root", "reuse_root", "backend", "kernel", "reference_module", "review_python", "usno_2024"):
        if (path := getattr(args, key)) is not None:
            setattr(args, key, path.resolve())
    if args.status:
        progress(args.root, args.start_year, args.end_year, args.extended)
        return 0
    if os.name != "nt" or sys.version_info < (3, 12) or not SHA.fullmatch(args.kernel_sha256):
        parser.error("the workflow requires Windows, Python 3.12+ and a lowercase kernel SHA-256")
    work = args.root / "event-workflow"
    work.mkdir(parents=True, exist_ok=True)
    with workflow_lock(work):
        return run(args, work, Runner(work / "run.log"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit("Interrupted. Run the same command to reuse completed work.")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Event workflow stopped: {error}")
