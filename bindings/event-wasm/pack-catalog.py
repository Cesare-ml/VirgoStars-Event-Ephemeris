# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Provided AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Pack only the CC-BY-4.0 TE02/TT01 pair pinned by the release."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

EVENTS = "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377"
ASPECTS = "49268c1a8dc8a2414c40628452eb84c5963c95af558564ac79f98b30abcd951b"


def checked_bytes(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")
    return data


def entries(root):
    license_path = Path(__file__).resolve().parents[2] / "LICENSE-DATA.md"
    license_data = license_path.read_bytes()
    if any(pin.encode() not in license_data for pin in (EVENTS, ASPECTS)):
        raise ValueError("Both trust anchors must be listed in LICENSE-DATA.md")
    yield "LICENSE-DATA.md", license_data
    for folder, pin, suffix, total in [
        ("event-mvp", EVENTS, "json.gz", 6_473_823),
        ("aspect-mvp", ASPECTS, "vst", 20_025_615),
    ]:
        src = root / folder
        data = checked_bytes(src / "manifest.json", pin)
        manifest = json.loads(data)
        years = manifest["years"]
        if [row["year"] for row in years] != list(range(-5000, 5001)):
            raise ValueError(f"Incorrect year coverage for {folder}")
        if sum(row["count"] for row in years) != total:
            raise ValueError(f"Incorrect record count for {folder}")
        yield f"data/{folder}/manifest.json", data
        if folder == "event-mvp":
            if manifest["aspects_sha256"] != ASPECTS:
                raise ValueError("Aspect catalog link mismatch")
        else:
            yield "data/aspect-mvp/run.json", checked_bytes(
                src / "run.json", manifest["run_sha256"]
            )
        for row in years:
            year = row["year"]
            stem = f"-{-year:04d}" if year < 0 else f"{year:04d}"
            name = f"{stem}.{suffix}"
            yield f"data/{folder}/{name}", checked_bytes(src / name, row["sha256"])


def pack(root, output):
    # Exclusive creation avoids replacing an existing release artifact.
    with output.open("xb") as stream:
        try:
            with zipfile.ZipFile(stream, "w") as archive:
                for name, data in entries(root):
                    info = zipfile.ZipInfo(name)
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, data, zipfile.ZIP_DEFLATED, compresslevel=6)
            stream.flush()
            with zipfile.ZipFile(output) as archive:
                if len(archive.namelist()) != 20_006 or archive.testzip() is not None:
                    raise ValueError("Archive verification failed")
        except Exception:
            stream.close()
            output.unlink()
            raise
    with output.open("rb") as stream:
        print(hashlib.file_digest(stream, "sha256").hexdigest(), output.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pack(args.root, args.output)
