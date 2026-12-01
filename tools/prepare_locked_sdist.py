#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Powered by VirgoStars — https://www.virgostars.it/
# Modification (2026-11-28): reconcile a maturin sdist lockfile offline.
"""Prepare a reproducible sdist lockfile without changing repository files.

Maturin may remove workspace members from an sdist while retaining their
workspace lockfile. Cargo then rejects that sdist under --locked. This tool
only permits Cargo to remove unused graph entries: every remaining registry
package must retain its exact version, source and checksum and add no new edges.
Python 3.12+ is required for the standard-library safe tar extraction filter.
"""
from __future__ import annotations

import copy
from email.parser import BytesParser
import gzip
import io
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
MAX_FILES = 10_000
MAX_BYTES = 128 * 1024 * 1024


def package_map(data: bytes) -> dict[tuple[str, str, str], tuple[str | None, set[str]]]:
    document = tomllib.loads(data.decode("utf-8"))
    packages = {}
    for package in document.get("package", []):
        source = package.get("source")
        if source is None:
            continue
        if not source.startswith("registry+") or not package.get("checksum"):
            raise ValueError("only checksummed registry dependencies are supported")
        key = (package["name"], package["version"], source)
        if key in packages:
            raise ValueError("duplicate dependency in lockfile")
        packages[key] = (package["checksum"], set(package.get("dependencies", [])))
    return packages


def validate_locks(original: bytes, reduced: bytes) -> None:
    before, after = package_map(original), package_map(reduced)
    if not after:
        raise ValueError("reduced lockfile has no registry dependencies")
    for key, (checksum, dependencies) in after.items():
        if key not in before or checksum != before[key][0] or not dependencies <= before[key][1]:
            raise ValueError(f"sdist introduced or changed a locked dependency: {key}")


def prepare(source: Path, output: Path) -> None:
    if sys.version_info < (3, 12):
        raise RuntimeError("Python 3.12 or newer is required for safe tar extraction")
    source, output = source.resolve(strict=True), output.absolute()
    if not source.name.startswith("vs_event_ephemeris-") or not source.name.endswith(".tar.gz"):
        raise ValueError("unexpected event sdist filename")
    if output.name != source.name or output.exists() or output.is_symlink():
        raise ValueError("output must be a new file with the original sdist filename")
    output.parent.mkdir(parents=True, exist_ok=True)
    root_name = source.name[:-7]
    lock_name = f"{root_name}/Cargo.lock"
    project_notice_name = f"{root_name}/NOTICE"
    notice_name = f"{root_name}/python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt"
    original = (ROOT / "Cargo.lock").read_bytes()
    notices = (ROOT / "python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt").read_bytes()
    project_notice = (ROOT / "NOTICE").read_bytes()
    with tarfile.open(source, "r:gz") as archive:
        members = archive.getmembers()
        if len(members) > MAX_FILES or sum(item.size for item in members) > MAX_BYTES:
            raise ValueError("sdist exceeds safe extraction bounds")
        names = set()
        for item in members:
            name = PurePosixPath(item.name)
            components = item.name.rstrip("/").split("/")
            if (item.name in names or not name.parts or name.parts[0] != root_name
                    or name.is_absolute() or any(part in ("", ".", "..") for part in components)
                    or "\\" in item.name or item.size < 0
                    or not (item.isfile() or item.isdir())):
                raise ValueError("unsafe or duplicate sdist member")
            names.add(item.name)
            lower = item.name.lower()
            if lower.endswith((".csv", ".p0", ".vseph", ".bsp", ".eph", ".sqlite", ".db")):
                raise ValueError("scientific data must not be bundled in the event sdist")
        metadata_name = f"{root_name}/PKG-INFO"
        if metadata_name in names:
            metadata = archive.getmember(metadata_name)
            if not metadata.isfile() or not 0 < metadata.size <= 512 * 1024:
                raise ValueError("invalid sdist package metadata")
            headers = BytesParser().parsebytes(archive.extractfile(metadata).read(), headersonly=True)
            for license_name in headers.get_all("License-File", []):
                path = f"{root_name}/{license_name}"
                if path not in names or not archive.getmember(path).isfile():
                    raise ValueError(f"sdist is missing declared license file: {license_name}")
        if lock_name not in names or notice_name not in names or project_notice_name not in names:
            raise ValueError("sdist lacks its workspace lockfile or required notices")
        if archive.extractfile(lock_name).read() != original:
            raise ValueError("sdist lockfile differs from the reviewed workspace lockfile")
        if archive.extractfile(notice_name).read() != notices:
            raise ValueError("sdist dependency notices differ from the reviewed source")
        if archive.extractfile(project_notice_name).read() != project_notice:
            raise ValueError("sdist project NOTICE differs from the reviewed source")
        with tempfile.TemporaryDirectory(prefix="vs-event-sdist-", dir=output.parent) as scratch:
            archive.extractall(scratch, members=members, filter="data")
            extracted = Path(scratch) / root_name
            subprocess.run(["cargo", "metadata", "--offline", "--format-version", "1"],
                           cwd=extracted, check=True, capture_output=True)
            reduced = (extracted / "Cargo.lock").read_bytes()
            validate_locks(original, reduced)
            subprocess.run(["cargo", "metadata", "--offline", "--locked", "--format-version", "1"],
                           cwd=extracted, check=True, capture_output=True)
            # Exclusive creation never overwrites an existing user file. If a
            # write fails, leave the partial file for explicit inspection.
            with output.open("xb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
                with tarfile.open(fileobj=zipped, mode="w") as result:
                    for member in members:
                        item = copy.copy(member)
                        if item.name == lock_name:
                            item.size = len(reduced)
                            result.addfile(item, io.BytesIO(reduced))
                        elif item.isfile():
                            result.addfile(item, archive.extractfile(member))
                        else:
                            result.addfile(item)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python tools/prepare_locked_sdist.py <raw-sdist.tar.gz> <new-output/same-filename.tar.gz>")
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
    print("Prepared local sdist with unchanged locked registry dependencies")


if __name__ == "__main__":
    main()
