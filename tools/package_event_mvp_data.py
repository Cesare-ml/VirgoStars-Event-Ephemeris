#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Create the checksummed data-only archive for the reviewed TT MVP snapshot."""

import argparse
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from audit_event_mvp_holdouts import ASPECTS_SHA, EVENTS_SHA
from assemble_event_mvp import shard_name
from run_aspect_mvp import REPO, digest
from verify_aspect_mvp_dataset import Dataset, pinned
from verify_event_mvp_packages import catalog, read_year

EVIDENCE = REPO / "docs" / "evidence" / "tt-mvp-reference-followup-2026-12-01.json"


def store(archive, name, data):
    entry = ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0))
    entry.compress_type = ZIP_STORED
    entry.external_attr = 0o100644 << 16
    archive.writestr(entry, data)


def package(archive, aspects_dir, events_dir):
    aspects = Dataset.open(aspects_dir, ASPECTS_SHA)
    raw, events = catalog(events_dir, EVENTS_SHA, ASPECTS_SHA)
    if (events["start_year"], events["end_year"]) != (0, 2200):
        raise ValueError("the release requires the complete reviewed year range")
    if len(aspects.manifest["years"]) != len(events["years"]):
        raise ValueError("the catalog and aspect coverage differ")
    store(archive, "LICENSE-DATA.md", (REPO / "LICENSE-DATA.md").read_bytes())
    store(archive, "reference-followup.json", EVIDENCE.read_bytes())
    store(archive, "event-mvp/manifest.json", raw)
    for part in events["years"]:
        data, _ = read_year(events_dir, part)
        store(archive, f"event-mvp/{shard_name(part['year'])}", data)
    store(archive, "aspect-mvp/manifest.json", pinned(
        aspects_dir / "manifest.json", ASPECTS_SHA, 512 * 1024))
    store(archive, "aspect-mvp/run.json", pinned(
        aspects_dir / "run.json", aspects.manifest["run_sha256"], 16 * 1024))
    for part in aspects.manifest["years"]:
        store(archive, f"aspect-mvp/{part['year']:04d}.vst", aspects.shard_bytes(part))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aspects", type=Path, required=True)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with ZipFile(args.output, "x") as archive:
        package(archive, args.aspects, args.events)
    with ZipFile(args.output) as archive:
        corrupt = archive.testzip()
        if corrupt is not None:
            raise OSError(f"archive failed to read back {corrupt}")
        print(f"Verified {len(archive.infolist())} archive members. SHA-256 {digest(args.output)}")


if __name__ == "__main__":
    main()
