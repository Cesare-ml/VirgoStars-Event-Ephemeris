#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Powered by VirgoStars — https://www.virgostars.it/
# Modification (2026-11-28): check original ZIP names before host normalization.
# Modification (2026-11-28): require packaged Rust dependency notices.
"""Check ZIP safety and authenticate the approved TT MVP wheel assets."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import stat
import unicodedata
import zipfile

from audit_event_mvp_holdouts import ASPECTS_SHA, EVENTS_SHA
from wheel_identity import validate_wheel_identity

# These are all source/archive formats used by the project's owner dataset.
# A compressed archive with an unrelated extension cannot be classified by
# filename alone; a packaging review is still mandatory before any release.
DATA_SUFFIXES = (
    ".csv", ".vseph", ".vseph-p0", ".p0", ".vsa", ".vst", ".sqlite", ".sqlite3", ".db",
    ".csv.gz", ".csv.zst", ".p0.gz", ".p0.zst", ".vseph-p0.gz",
    ".vseph-p0.zst", ".vsa.gz", ".vsa.zst", ".sqlite.gz", ".sqlite3.zst", ".db.gz",
)
P0_MAGIC = b"VSEPH-P0"
COMPACT_MAGICS = (b"VSE-AS01", b"VSE-AS02")
MAX_MEMBERS = 4096
MAX_TT_MEMBERS = 2 * 2201 + 8
TT_PREFIX = "virgostars_events/data/"
MAX_EXPANSION_RATIO = 1000
MAX_UNCOMPRESSED_MEMBER = 64 * 1024 * 1024
MAX_UNCOMPRESSED_TOTAL = 128 * 1024 * 1024

# ZIP member names may be accepted on Linux but redirect or conflict with
# special Windows names when the same wheel is installed on Windows.
# Win32 additionally reserves COM¹/²/³ and LPT¹/²/³ (ISO-8859-1 superscripts).
_WINDOWS_INVALID = frozenset('<>:"|?*')
_WINDOWS_DEVICE = re.compile(
    r"(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\..*)?\Z",
    re.IGNORECASE,
)


def unsafe_windows_component(part: str) -> bool:
    """Reject Win32 forbidden components without consulting host OS rules."""
    return (
        not part or part[-1] in (".", " ")
        or any(ord(ch) < 32 or ch in _WINDOWS_INVALID for ch in part)
        or _WINDOWS_DEVICE.fullmatch(part) is not None
    )


def validate_tt_assets(archive: zipfile.ZipFile, names: set[str]) -> None:
    if not names:
        return
    expected = {}

    def read_bound(name: str, expected_hash: str | None = None) -> bytes:
        if name not in names or not 0 < archive.getinfo(name).file_size <= 512 * 1024:
            raise ValueError(f"missing or oversized TT release asset: {name!r}")
        data = archive.read(name)
        if expected_hash is not None and hashlib.sha256(data).hexdigest() != expected_hash:
            raise ValueError(f"unapproved TT release asset SHA-256: {name!r}")
        return data

    aspect_root = TT_PREFIX + "aspect-mvp/"
    event_root = TT_PREFIX + "event-mvp/"
    aspect_manifest = aspect_root + "manifest.json"
    event_manifest = event_root + "manifest.json"
    aspects = json.loads(read_bound(aspect_manifest, ASPECTS_SHA))
    events = json.loads(read_bound(event_manifest, EVENTS_SHA))
    expected[aspect_root + "run.json"] = aspects["run_sha256"]
    expected.update({aspect_root + f"{part['year']:04d}.vst": part["sha256"]
                     for part in aspects["years"]})
    expected.update({event_root + f"{part['year']:04d}.json.gz": part["sha256"]
                     for part in events["years"]})
    license_name = TT_PREFIX + "LICENSE-DATA.md"
    if names != expected.keys() | {aspect_manifest, event_manifest, license_name}:
        raise ValueError("unexpected TT release asset set")
    license_file = Path(__file__).resolve().parents[1] / "LICENSE-DATA.md"
    if read_bound(license_name) != license_file.read_bytes():
        raise ValueError("TT release dataset license differs from the reviewed source")
    for name, sha256 in expected.items():
        read_bound(name, sha256)


def inspect_wheel_contents(wheel: Path) -> None:
    """Reject unsafe ZIP members and data outside the approved snapshot.

    Do this before running pip, and never extract an untrusted wheel directly.
    """
    try:
        with zipfile.ZipFile(wheel) as archive:
            names: set[str] = set()
            # Windows wheels must also be safe on case-insensitive filesystems:
            # distinct ZIP names can otherwise extract over the same path.
            portable_paths: set[str] = set()
            # Track both explicit and implicit directories. A ZIP may contain
            # a regular file used as a parent directory of a later member,
            # which cannot be extracted consistently on any target OS.
            portable_files: set[str] = set()
            portable_directories: set[str] = set()
            total = 0
            infos = archive.infolist()
            tt_members = sum(info.filename.startswith(TT_PREFIX) for info in infos)
            if tt_members > MAX_TT_MEMBERS or len(infos) - tt_members > MAX_MEMBERS:
                raise ValueError("wheel contains too many ZIP members")
            tt_files = set()
            for info in infos:
                name = info.filename
                parts = name.split("/")
                if (
                    info.orig_filename != name or not name or name.startswith("/") or "\\" in name
                    or re.match(r"^[A-Za-z]:", name)
                    or any(part in ("", ".", "..") for part in parts[:-1])
                    or (not info.is_dir() and parts[-1] in ("", ".", ".."))
                    or any(unsafe_windows_component(part) for part in parts if part)
                ):
                    raise ValueError(f"unsafe wheel member path: {name!r}")
                if not info.is_dir() and (not parts[-1] or name in names):
                    raise ValueError(f"empty or duplicate wheel member: {name!r}")
                # ZIP entry names are case-sensitive, but the installed wheel
                # may land on a case-insensitive Windows filesystem. Reject a
                # second name resolving to an already seen destination, even
                # when both entries contain individually valid source files.
                # Filesystems may treat canonically equivalent Unicode
                # names as the same path (e.g. café vs cafe + combining
                # acute accent). Case-fold AND canonicalize ZIP member names
                # before checking exact and implicit-directory collisions.
                portable = unicodedata.normalize("NFC", name.rstrip("/").casefold())
                if portable in portable_paths:
                    raise ValueError(
                        f"case-insensitive wheel path collision: {name!r}"
                    )
                # A filename can be unique yet conflict with an implicit
                # directory created for another member. Check both orders
                # and use the same Windows case-folding as duplicate names.
                components = portable.split("/")
                parents = {"/".join(components[:i]) for i in range(1, len(components))}
                if parents & portable_files or (
                    not info.is_dir() and portable in portable_directories
                ):
                    raise ValueError(f"wheel file/directory path collision: {name!r}")
                portable_paths.add(portable)
                portable_directories.update(parents)
                if info.is_dir():
                    portable_directories.add(portable)
                else:
                    portable_files.add(portable)
                if (info.external_attr >> 16) & 0o170000 == stat.S_IFLNK:
                    raise ValueError(f"wheel contains a symbolic link: {name!r}")
                if info.file_size > MAX_UNCOMPRESSED_MEMBER:
                    raise ValueError(f"wheel member exceeds the safe size limit: {name!r}")
                # A small compressed ZIP payload that expands thousands of
                # times can consume large amounts of CPU/memory during pip
                # installation even when under the absolute size ceilings.
                if (info.file_size > 1024 * 1024 and
                        info.file_size > max(info.compress_size, 1) * MAX_EXPANSION_RATIO):
                    raise ValueError(f"wheel member has excessive ZIP expansion: {name!r}")
                total += info.file_size
                if total > MAX_UNCOMPRESSED_TOTAL:
                    raise ValueError("wheel uncompressed size exceeds the safe limit")
                if not info.is_dir():
                    names.add(name)
                    if name.startswith(TT_PREFIX):
                        tt_files.add(name)
                        continue
                    lower = name.lower()
                    if (any(part.lower() in {"dataset", "datasets"} for part in parts[:-1])
                            or lower.endswith(DATA_SUFFIXES)):
                        raise ValueError(f"wheel must not bundle scientific data: {name!r}")
                    # A renamed raw VSEPH-P0 archive is still owner data.
                    # Sniff the exact eight-byte framing magic, never unzip
                    # arbitrary nested archives or infer legal permission.
                    with archive.open(info) as member:
                        magic = member.read(len(P0_MAGIC))
                        if magic == P0_MAGIC:
                            raise ValueError(f"wheel contains renamed VSEPH-P0 data: {name!r}")
                        if magic in COMPACT_MAGICS:
                            raise ValueError(f"wheel contains renamed compact aspect data: {name!r}")

            validate_tt_assets(archive, tt_files)
            dist_info = {name.split("/", 1)[0] for name in names if ".dist-info/" in name}
            if len(dist_info) != 1:
                raise ValueError("wheel must contain exactly one .dist-info directory")
            metadata = next(iter(dist_info))
            if not {f"{metadata}/WHEEL", f"{metadata}/METADATA"}.issubset(names):
                raise ValueError("wheel lacks mandatory WHEEL or METADATA")
            notices = "virgostars_events/_licenses/THIRD_PARTY_RUST.txt"
            if notices not in names or archive.getinfo(notices).file_size == 0:
                raise ValueError("wheel lacks Rust dependency license notices")
            expected_notices = Path(__file__).resolve().parents[1] / "python" / notices
            if not expected_notices.is_file() or archive.read(notices) != expected_notices.read_bytes():
                raise ValueError("wheel Rust dependency license notices differ from reviewed source")
            # Verify that this is the *intended* VirgoStars distribution,
            # with matching PEP 427 filename and PEP 566 Name/Version headers.
            # This runs on the same private wheel snapshot pip will install.
            validate_wheel_identity(wheel, archive, metadata)
            bad_member = archive.testzip()
            if bad_member is not None:
                raise ValueError(f"wheel has a corrupt ZIP member: {bad_member!r}")
    except (zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
        raise ValueError(f"invalid Python wheel ZIP: {exc}") from exc
