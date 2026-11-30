#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Independent offline VSE-AS02 byte audit and exploratory source overlaps.

Only the standard library is used. This is not an ephemeris calculation, a
physical-event deduplicator, or scientific validation.
"""
import argparse
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import re
import struct
import zlib

MAX_FILE = 128 * 1024 * 1024
MAX_HEADER = 1024 * 1024
MAX_CHUNKS = (6_000_000 + 2047) // 2048
MAX_WINDOW_COMPARISONS = 20_000_000
RECORD = struct.Struct("<qHIHBBB")
KINDS = ("conjunction", "sextile", "square", "trine", "opposition")
HEX = re.compile(r"[0-9a-f]{64}\Z")


def strict_pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result


def parsed(data):
    return json.loads(data, object_pairs_hook=strict_pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def pinned(path, expected, limit):
    if not isinstance(expected, str) or not HEX.fullmatch(expected):
        raise ValueError("expected a lowercase SHA-256")
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("input size or SHA-256 mismatch")
    return data


def audit(archive, manifest, archive_sha, manifest_sha):
    data = pinned(archive, archive_sha, MAX_FILE)
    m = parsed(pinned(manifest, manifest_sha, 16 * 1024 * 1024))
    if (m.get("kind") != "LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE"
            or m.get("coverage_certified") is not False or m.get("accuracy_verified") is not False
            or m.get("safe_to_import") is not False or not isinstance(m.get("sources"), list)):
        raise ValueError("invalid unreviewed manifest")
    sources = {}
    for src in m["sources"]:
        digest, origin, count = src["sha256"], src["origin"], src["expected_count"]
        if (not isinstance(digest, str) or not HEX.fullmatch(digest) or digest in sources
                or origin not in ("historical", "recovered") or type(count) is not int or count < 0):
            raise ValueError("invalid source inventory")
        sources[digest] = (origin, count)
    if (type(m.get("source_count")) is not int or m["source_count"] != len(sources)
            or type(m.get("source_occurrences")) is not int
            or type(m.get("exact_grouped_records")) is not int
            or not 1 <= len(sources) <= 4096):
        raise ValueError("source inventory count mismatch")
    if len(data) < 12 or data[:8] != b"VSE-AS02":
        raise ValueError("invalid compact magic")
    length = struct.unpack_from("<I", data, 8)[0]
    end = 12 + length
    if not 0 < length <= MAX_HEADER or end > len(data):
        raise ValueError("invalid header size")
    h = parsed(data[12:end])
    expected_fields = {"format", "time_interpretation", "coverage_certified", "accuracy_verified",
                       "orb_windows_included", "source_generation_metadata_included", "bodies",
                       "sources", "record_count", "chunks"}
    if (set(h) != expected_fields or h["format"] != "VSE-AS02"
            or h["time_interpretation"] != "assumed_utc_posix"
            or any(h[k] is not False for k in ("coverage_certified", "accuracy_verified",
                       "orb_windows_included", "source_generation_metadata_included"))
            or h["sources"] != sorted(sources)):
        raise ValueError("invalid archive metadata")
    bodies = h["bodies"]
    if (not isinstance(bodies, list) or len(bodies) > 255 or any(
            not isinstance(s, str) or not s or len(s.encode("utf-8")) > 128
            or s.strip() != s or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in s)
            for s in bodies) or bodies != sorted(set(bodies))):
        raise ValueError("invalid body catalog")
    chunks = h["chunks"]
    if (type(h["record_count"]) is not int or not 0 <= h["record_count"] <= 6_000_000
            or not isinstance(chunks, list) or len(chunks) > MAX_CHUNKS):
        raise ValueError("invalid chunk count")
    offset = end
    previous = None
    previous_for_key = {}
    window_for_key = {}
    source_counts = Counter()
    bucket_counts = Counter()
    window_counts = Counter()
    comparisons = 0
    grouped = 0
    records = 0
    samples = []
    last_key = None
    for chunk in chunks:
        if (not isinstance(chunk, dict) or set(chunk) != {"first_us", "last_us", "count",
                "compressed_len", "record_sha256"}):
            raise ValueError("invalid chunk metadata")
        first, last, count, size, checksum = (chunk[k] for k in
                ("first_us", "last_us", "count", "compressed_len", "record_sha256"))
        if (any(type(v) is not int for v in (first, last, count, size))
                or not -(1 << 63) <= first <= last < (1 << 63)
                or not 1 <= count <= 2048 or not 1 <= size <= MAX_FILE
                or not isinstance(checksum, str) or not HEX.fullmatch(checksum)
                or offset + size > len(data)):
            raise ValueError("invalid chunk bounds")
        payload = data[offset:offset + size]
        offset += size
        dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
        raw = dec.decompress(payload, count * RECORD.size + 1)
        if (len(raw) != count * RECORD.size or not dec.eof or dec.unused_data
                or dec.unconsumed_tail or hashlib.sha256(raw).hexdigest() != checksum):
            raise ValueError("invalid compressed chunk")
        chunk_first = chunk_last = None
        for t, src, row, occurrence, a, b, aspect in RECORD.iter_unpack(raw):
            if src >= len(h["sources"]) or not a < b < len(bodies) or aspect >= len(KINDS):
                raise ValueError("invalid record identifiers")
            order = (t, a, b, aspect, src, row, occurrence)
            if previous is not None and order <= previous:
                raise ValueError("records not in strict global order")
            previous = order
            chunk_first = t if chunk_first is None else chunk_first
            chunk_last = t
            source_counts[h["sources"][src]] += 1
            key = (a, b, aspect)
            exact_key = (t, *key)
            if exact_key != last_key:
                grouped += 1
                last_key = exact_key
            old = previous_for_key.get(key)
            if old is not None and old[1] != src:
                delta = t - old[0]
                bucket = ("0" if delta == 0 else "1-30s" if delta <= 30_000_000
                          else "30s-5m" if delta <= 300_000_000
                          else "5m-1h" if delta <= 3_600_000_000 else ">1h")
                origin = "+".join(sorted((sources[h["sources"][old[1]]][0],
                                          sources[h["sources"][src]][0])))
                bucket_counts[(origin, bucket)] += 1
            window = window_for_key.setdefault(key, deque())
            while window and t - window[0][0] > 3_600_000_000:
                window.popleft()
            comparisons += len(window)
            if comparisons > MAX_WINDOW_COMPARISONS:
                raise ValueError("overlap comparison limit exceeded")
            for earlier_t, earlier_src in window:
                if earlier_src == src:
                    continue
                delta = t - earlier_t
                bucket = ("0" if delta == 0 else "1-30s" if delta <= 30_000_000
                          else "30s-5m" if delta <= 300_000_000 else "5m-1h")
                origin = "+".join(sorted((sources[h["sources"][earlier_src]][0],
                                          sources[h["sources"][src]][0])))
                window_counts[(origin, bucket)] += 1
                if 0 < delta and len(samples) < 12:
                    samples.append({"timestamp_us": t, "previous_timestamp_us": earlier_t,
                        "body_a": bodies[a], "body_b": bodies[b], "aspect": KINDS[aspect],
                        "source_sha256": h["sources"][src],
                        "previous_source_sha256": h["sources"][earlier_src]})
            window.append((t, src))
            previous_for_key[key] = (t, src)
            records += 1
        if (chunk_first, chunk_last) != (first, last):
            raise ValueError("chunk time index does not match records")
    if (offset != len(data) or records != h["record_count"] or records != m.get("source_occurrences")
            or grouped != m.get("exact_grouped_records")
            or any(source_counts[d] != count for d, (_, count) in sources.items())):
        raise ValueError("archive and inventory counts disagree")
    return {"kind": "LOCAL_UNREVIEWED_COMPACT_OVERLAP_AUDIT_NOT_SCIENTIFIC_VALIDATION",
            "archive_sha256": archive_sha, "manifest_sha256": manifest_sha,
            "coverage_certified": False, "accuracy_verified": False,
            "time_interpretation": "assumed_utc_posix",
            "method": "all pairs within one hour and adjacent pairs per body pair/aspect from different sources; not physical deduplication",
            "chunks": len(chunks), "sources": len(sources), "occurrences": records,
            "exact_key_groups": grouped,
            "adjacent_cross_source_counts": {f"{a}:{b}": n for (a, b), n in sorted(bucket_counts.items())},
            "within_hour_cross_source_counts": {f"{a}:{b}": n for (a, b), n in sorted(window_counts.items())},
            "first_near_samples": samples}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "manifest", "output"):
        p.add_argument("--" + arg, type=Path, required=True)
    p.add_argument("--sha256", required=True)
    p.add_argument("--manifest-sha256", required=True)
    args = p.parse_args()
    report = audit(args.archive, args.manifest, args.sha256, args.manifest_sha256)
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
