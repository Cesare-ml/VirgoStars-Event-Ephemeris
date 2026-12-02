#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Build and authenticate the two data wheels for the 1.1.0 TT release."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from wheel.wheelfile import WheelFile

from assemble_event_mvp import shard_name
from run_aspect_mvp import REPO, digest
from verify_aspect_mvp_dataset import Dataset, MAX_MANIFEST, pinned, year_label
from verify_event_mvp_packages import catalog, read_year

VERSION = "1.1.0"
ASPECTS_SHA = "49268c1a8dc8a2414c40628452eb84c5963c95af558564ac79f98b30abcd951b"
EVENTS_SHA = "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377"
DATA_ROOT = "virgostars_events/data/"
PARTS = ("ancient", "modern")
MAX_WHEEL = 100_000_000


def wheel_filename(part):
    if part not in PARTS:
        raise ValueError("unknown dataset partition")
    return f"vs_event_ephemeris_data_{part}-{VERSION}-py3-none-any.whl"


def metadata(part):
    return (
        "Metadata-Version: 2.4\n"
        f"Name: vs-event-ephemeris-data-{part}\n"
        f"Version: {VERSION}\n"
        f"Summary: VirgoStars TT event and aspect data, {part} partition\n"
        "Requires-Python: >=3.10\n"
        "License-Expression: CC-BY-4.0\n"
        "License-File: LICENSE-DATA.md\n"
        "Project-URL: Source, https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris\n"
        "Description-Content-Type: text/plain\n"
        "\nGenerated TT event data. Attribution: VirgoStars, https://www.virgostars.it/.\n"
    )


def shard_paths(aspects, events, part):
    for aspect, event in zip(aspects.manifest["years"], events["years"], strict=True):
        year = aspect["year"]
        if year != event["year"]:
            raise ValueError("aspect and event years do not agree")
        if (year < 0) != (part == "ancient"):
            continue
        yield aspect, event


def build_one(output, part, aspects, events_dir, events_raw, events):
    target = output / wheel_filename(part)
    if target.exists():
        raise FileExistsError(target)
    license_data = (REPO / "LICENSE-DATA.md").read_bytes()
    with tempfile.TemporaryDirectory(prefix="data-wheel-", dir=output) as temp:
        scratch = Path(temp) / target.name
        with WheelFile(scratch, "w") as archive:
            info = archive.dist_info_path
            archive.writestr(info + "/METADATA", metadata(part))
            # Data are installed in platlib beside the compiled native reader,
            # including on systems where purelib and platlib differ.
            archive.writestr(info + "/WHEEL", "Wheel-Version: 1.0\nGenerator: VirgoStars\n"
                             "Root-Is-Purelib: false\nTag: py3-none-any\n")
            archive.writestr(info + "/licenses/LICENSE-DATA.md", license_data)
            if part == "modern":
                archive.writestr(DATA_ROOT + "LICENSE-DATA.md", license_data)
                archive.writestr(DATA_ROOT + "aspect-mvp/manifest.json", pinned(
                    aspects.directory / "manifest.json", ASPECTS_SHA, MAX_MANIFEST))
                archive.writestr(DATA_ROOT + "aspect-mvp/run.json", pinned(
                    aspects.directory / "run.json", aspects.manifest["run_sha256"], 16 * 1024))
                archive.writestr(DATA_ROOT + "event-mvp/manifest.json", events_raw)
            for aspect, event in shard_paths(aspects, events, part):
                year = aspect["year"]
                aspects.rows(aspect)
                event_data, _ = read_year(events_dir, event, events["format"], first_year=-5000)
                archive.writestr(DATA_ROOT + f"aspect-mvp/{year_label(year)}.vst", aspects.shard_bytes(aspect))
                archive.writestr(DATA_ROOT + "event-mvp/" + shard_name(year), event_data)
        if scratch.stat().st_size >= MAX_WHEEL:
            raise ValueError(f"{part} wheel exceeds the default PyPI file limit")
        verify_one(scratch, part, aspects, events)
        os.link(scratch, target)
    return {"file": str(target), "bytes": target.stat().st_size, "sha256": digest(target)}


def verify_one(path, part, aspects, events):
    expected = {}
    for aspect, event in shard_paths(aspects, events, part):
        year = aspect["year"]
        expected[DATA_ROOT + f"aspect-mvp/{year_label(year)}.vst"] = aspect["sha256"]
        expected[DATA_ROOT + "event-mvp/" + shard_name(year)] = event["sha256"]
    if part == "modern":
        expected[DATA_ROOT + "aspect-mvp/manifest.json"] = ASPECTS_SHA
        expected[DATA_ROOT + "aspect-mvp/run.json"] = aspects.manifest["run_sha256"]
        expected[DATA_ROOT + "event-mvp/manifest.json"] = EVENTS_SHA
        expected[DATA_ROOT + "LICENSE-DATA.md"] = hashlib.sha256((REPO / "LICENSE-DATA.md").read_bytes()).hexdigest()
    with WheelFile(path, "r") as archive:
        names = archive.namelist()
        info = archive.dist_info_path
        metadata_names = {info + "/METADATA", info + "/WHEEL", info + "/licenses/LICENSE-DATA.md", info + "/RECORD"}
        if len(names) != len(set(names)) or set(names) != expected.keys() | metadata_names:
            raise ValueError("unexpected data wheel member set")
        if archive.read(info + "/METADATA").decode() != metadata(part):
            raise ValueError("data wheel metadata differs")
        if archive.read(info + "/licenses/LICENSE-DATA.md") != (REPO / "LICENSE-DATA.md").read_bytes():
            raise ValueError("data wheel license differs")
        if b"Root-Is-Purelib: false\nTag: py3-none-any\n" not in archive.read(info + "/WHEEL"):
            raise ValueError("incorrect data wheel installation scheme")
        for name, expected_sha in expected.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != expected_sha:
                raise ValueError(f"data wheel member does not match manifest: {name}")


def build(aspects_dir, events_dir, output):
    aspects = Dataset.open(aspects_dir, ASPECTS_SHA)
    events_raw, events = catalog(events_dir, EVENTS_SHA, ASPECTS_SHA)
    if ((aspects.run["start_year"], aspects.run["end_year"]) != (-5000, 5000)
            or (events["start_year"], events["end_year"]) != (-5000, 5000)
            or events["format"] != "VSE-TE02"):
        raise ValueError("wrong TT release coverage or format")
    output.mkdir(parents=True, exist_ok=True)
    return {part: build_one(output, part, aspects, events_dir, events_raw, events) for part in PARTS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aspects", required=True, type=Path)
    parser.add_argument("--events", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.aspects.resolve(), args.events.resolve(), args.output.resolve()), indent=2))


if __name__ == "__main__":
    main()
