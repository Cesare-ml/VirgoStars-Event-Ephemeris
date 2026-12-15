# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
# See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
"""Export one authorized, private PostgreSQL snapshot as verified CSV and VSEPH-P0."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import tempfile
import zipfile
import zlib

from audit_p0_bytes import MAX_COUNT, MAX_FILE, MAX_HEADER
from verify_csv_p0 import HEADERS, normalized_row, verify

QUERIES = {
    "ingress": """SELECT id, segno, dataora, elemento_celeste
        FROM public.ingresso_segni ORDER BY elemento_celeste COLLATE "C", dataora, id""",
    "motion": """SELECT id, moto, segno, dataora, elemento_celeste
        FROM public.moto_pianeti ORDER BY elemento_celeste COLLATE "C", dataora, id""",
    "synod": """SELECT id, elemento, dataora, dataora_extra
        FROM public.sinodi ORDER BY elemento COLLATE "C", dataora, id""",
}
ARCHIVE = "events.vseph-p0"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def timestamp(value, *, aware):
    if not isinstance(value, dt.datetime) or (value.utcoffset() is not None) != aware:
        raise ValueError("unexpected timestamp type")
    if aware:
        value = value.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return value.isoformat(sep=" ", timespec="microseconds") + "+00"


def normalize(family, row):
    if type(row[0]) is not int:
        raise ValueError("invalid source identifier")
    if family == "synod":
        ident, body, at, phases = row
        if phases is not None and (not isinstance(phases, list) or len(phases) > 1023):
            raise ValueError("invalid phase array")
        extras = "" if phases is None else canonical([timestamp(p, aware=True) for p in phases])
        values = [str(ident), body, timestamp(at, aware=True), extras]
    else:
        ident, *directions, sign, at, body = row
        if type(sign) is not int:
            raise ValueError("invalid sign")
        values = [str(ident), *directions, str(sign), timestamp(at, aware=False), body]
    parsed = normalized_row(family, dict(zip(HEADERS[family][1], values, strict=True)))
    return values, parsed


def varint(number):
    if number < 0:
        raise ValueError("negative delta")
    data = bytearray()
    while number >= 128:
        data.append((number & 127) | 128)
        number >>= 7
    data.append(number)
    return data


def write_block(stream, family, body, rows):
    previous = rows[0][1][0]
    raw = bytearray(struct.pack("<q", previous))
    for ident, fields in rows:
        at, *rest = fields
        raw += varint(ident) + varint(at - previous)
        previous = at
        if family == "synod":
            phases = rest[0]
            raw += varint(0 if phases is None else 1 + len(phases))
            for phase in phases or ():
                raw += varint(phase - at)
                at = phase
        else:
            raw.append(rest[0])
            if family == "motion":
                raw.append(int(rest[1] == "r"))
    compressed = zlib.compress(raw, 9)
    offset = stream.tell()
    if offset + len(compressed) > MAX_FILE:
        raise ValueError("P0 file too large")
    stream.write(compressed)
    return dict(body=body, family=family, count=len(rows), start=offset,
                min_us=str(rows[0][1][0]), max_us=str(previous), length=len(compressed),
                raw_length=len(raw), raw_sha256=hashlib.sha256(raw).hexdigest())


def stream_family(directory, stream, toc, family, cursor):
    name, columns = HEADERS[family]
    rows = []
    previous_body = None
    last = None
    count = 0
    with (directory / name).open("x", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(columns)
        for row in cursor:
            values, (body, ident, fields) = normalize(family, row)
            if previous_body == body and fields[0] <= last:
                raise ValueError("duplicate or unordered body instant")
            if rows and (body != previous_body or len(rows) == MAX_COUNT):
                toc.append(write_block(stream, family, previous_body, rows))
                rows.clear()
            writer.writerow(values)
            rows.append((ident, fields))
            previous_body, last = body, fields[0]
            count += 1
    if not rows:
        raise ValueError("empty source family")
    toc.append(write_block(stream, family, previous_body, rows))
    return count


def snapshot(conn, directory):
    toc, sections = [], {}
    with tempfile.TemporaryFile(dir=directory) as stream:
        with conn.transaction(force_rollback=True):
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            conn.execute("SET LOCAL search_path = pg_catalog")
            conn.execute("SET LOCAL TIME ZONE 'UTC'")
            modes = conn.execute("SELECT current_setting('transaction_isolation'), "
                                 "current_setting('transaction_read_only')").fetchone()
            if modes != ("repeatable read", "on"):
                raise ValueError("unsafe snapshot")
            for family, sql in QUERIES.items():
                with conn.cursor(name="vseph_" + family) as cursor:
                    cursor.itersize = MAX_COUNT
                    cursor.execute(sql)
                    sections[family] = stream_family(directory, stream, toc, family, cursor)
        header = canonical(dict(format="VSEPH-P0-EXPERIMENTAL", format_version=[0, 0, 1],
                                codec="zlib", block_records_max=MAX_COUNT,
                                sections=sections, table_of_contents=toc)).encode()
        if len(header) > MAX_HEADER or stream.tell() + len(header) + 12 > MAX_FILE:
            raise ValueError("P0 bounds exceeded")
        stream.seek(0)
        with (directory / ARCHIVE).open("xb") as target:
            target.write(b"VSEPH-P0" + struct.pack("<I", len(header)) + header)
            shutil.copyfileobj(stream, target)


def publish(bundle, destination):
    # Windows rename fails if the destination exists. POSIX rename replaces it.
    if os.name == "nt":
        os.rename(bundle, destination)
    else:
        os.link(bundle, destination)


def export(conn, destination: Path, *, confirm_naive_utc: bool):
    if confirm_naive_utc is not True:
        raise ValueError("explicit UTC convention confirmation required")
    if os.path.lexists(destination):
        raise FileExistsError("destination exists")
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        directory = Path(temp)
        snapshot(conn, directory)
        archive = directory / ARCHIVE
        parity = verify(directory, archive, digest(archive))
        manifest = directory / "manifest.json"
        manifest.write_bytes((canonical({
            "format": "VSEPH-P0-EXPERIMENTAL", "parity": parity,
            "time_scale": "UTC/POSIX microseconds",
            "naive_timestamp_assumption": "UTC confirmed by operator",
            "source": "PostgreSQL repeatable read, read only",
            "coverage_certified": False, "accuracy_verified": False, "safe_to_import": False,
            "dataset_license": None, "release_approved": False,
        }) + "\n").encode())
        checksum = digest(manifest)
        (directory / "manifest.sha256").write_bytes((checksum + "  manifest.json\n").encode())
        bundle = directory / "bundle.zip"
        names = [name for name, _ in HEADERS.values()] + [ARCHIVE, "manifest.json", "manifest.sha256"]
        with bundle.open("xb") as output:
            os.chmod(bundle, 0o600)
            with zipfile.ZipFile(output, "w") as package:
                for name in sorted(names):
                    entry = zipfile.ZipInfo(name)
                    entry.create_system = 3
                    entry.external_attr = 0o100600 << 16
                    with (directory / name).open("rb") as src, package.open(entry, "w") as out:
                        shutil.copyfileobj(src, out)
            output.flush()
            os.fsync(output.fileno())
        result = {"manifest_sha256": checksum, "bundle_sha256": digest(bundle)}
        publish(bundle, destination)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--service", required=True, help="authorized libpq service name only")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--confirm-naive-utc", action="store_true", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,63}", args.service):
        parser.error("supply a service name, never a connection string")
    try:
        import psycopg
    except ImportError:
        parser.exit(2, "Install psycopg 3 in the development environment.\n")
    try:
        with psycopg.connect(service=args.service, autocommit=True) as conn:
            result = export(conn, args.output, confirm_naive_utc=args.confirm_naive_utc)
    except Exception:
        parser.exit(1, "Export failed. Check source, service, permissions and destination privately.\n")
    print(canonical(result))


if __name__ == "__main__":
    main()
