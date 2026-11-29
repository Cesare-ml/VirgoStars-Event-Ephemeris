#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Powered by VirgoStars — https://www.virgostars.it/
# Modification (2026-11-28): adapt the VirgoStars-Ephemeris notice collector
# for the event-reader Cargo graph and four desktop distribution targets.
"""Collect upstream notices for locked desktop Rust dependency graphs.

This only covers the named targets. Other wheel targets require their own
review; the tool never downloads data or publishes a package.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt"
TARGETS = ("x86_64-pc-windows-msvc", "x86_64-unknown-linux-gnu",
           "x86_64-apple-darwin", "aarch64-apple-darwin")


def collect() -> bytes:
    packages = {}
    texts = {}
    for target in TARGETS:
        result = subprocess.run(
            ["cargo", "metadata", "--locked", "--offline", "--filter-platform", target,
             "--format-version", "1"], cwd=ROOT, check=True, text=True, capture_output=True,
        )
        for package in json.loads(result.stdout)["packages"]:
            if not package.get("source"):
                continue
            key = (package["name"], package["version"])
            root = Path(package["manifest_path"]).parent
            paths = sorted(path for path in root.iterdir() if path.is_file() and
                           path.name.upper().startswith(("LICENSE", "COPYING", "NOTICE")))
            if not paths:
                raise RuntimeError(f"Missing upstream license notice for {key}")
            references = []
            for path in paths:
                content = path.read_bytes()
                digest = hashlib.sha256(content).hexdigest()
                texts[digest] = content
                references.append((path.name, digest))
            value = (package.get("license") or "unspecified", references)
            if key in packages and packages[key] != value:
                raise RuntimeError(f"Conflicting license metadata for {key}")
            packages[key] = value
    lines = [b"Third-party Rust dependency license notices\n",
             f"Generated from the locked Cargo graphs for {', '.join(TARGETS)}.\n".encode(),
             b"Each SHA-256 identifies the exact upstream license file bytes below.\n\n"]
    for (name, version), (expression, refs) in sorted(packages.items()):
        lines.append(f"{name} {version} [{expression}]\n".encode())
        for filename, digest in refs:
            lines.append(f"  {filename}: sha256 {digest}\n".encode())
    for digest, content in sorted(texts.items()):
        lines.extend((f"\n--- BEGIN sha256 {digest} ---\n".encode(), content,
                      f"\n--- END sha256 {digest} ---\n".encode()))
    return b"".join(lines)


def main() -> None:
    data = collect()
    if sys.argv[1:] == ["--check"]:
        if not DEST.is_file() or DEST.read_bytes() != data:
            raise SystemExit("Rust dependency notices are missing or stale")
        print("Rust dependency notices match the four locked graphs")
    elif not sys.argv[1:]:
        DEST.parent.mkdir(parents=True, exist_ok=True)
        DEST.write_bytes(data)
        print(f"Wrote {DEST.relative_to(ROOT)} ({len(data)} bytes)")
    else:
        raise SystemExit("Usage: python tools/collect_rust_dependency_notices.py [--check]")


if __name__ == "__main__":
    main()
