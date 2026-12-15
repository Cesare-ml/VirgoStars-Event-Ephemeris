# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Developer-only timestamp benchmark. Builds no distributable event files."""

import argparse
from bisect import bisect_right
from collections import defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import random
import statistics
import struct
from time import perf_counter_ns
import tracemalloc
import zlib

from verify_csv_p0 import HEADERS, utc_microseconds, uvar

BLOCK = 256
ENTRY = struct.Struct("<HHqqIII")
SEED = 20261215
FILES = {  # PR #6 normalized 2026-11-10 snapshot
    "sinodi.csv": (7985997, "ff0f2b5ea64b8d3028b87d2eec3e136e7bf2b6e1ae08939c8ca1aa30707fa670"),
    "moto_pianeti.csv": (11663091, "6a6cb6caf4099c3bc9dc1f28f23058e25c0c5b1253f7253b139d187fbec530fd"),
    "ingresso_segni.csv": (1585011, "47a8ba35c82ad97a3da00eae698344d57938662e624067dfee3b432bd38a6569"),
}


def source(directory):
    groups = defaultdict(list)
    for name, fields in HEADERS.values():
        size, digest = FILES[name]
        with (directory / name).open("rb") as file:
            raw = file.read(size + 1)
        if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"unknown source: {name}")
        for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
            body = row["elemento" if "elemento" in fields else "elemento_celeste"]
            groups[name, body].append(utc_microseconds(row["dataora_utc"]))
    return [sorted(groups[key]) for key in sorted(groups)]


def synthetic():
    rng = random.Random(SEED)
    groups = []
    for period in (3600, 86400, 2360591, 29500000):
        values = [-100_000_000_000_000]
        for _ in range(4096):
            values.append(values[-1] + rng.randint(period, 2 * period) * 1_000_000)
        groups.append(values)
    return groups


def payload(times, kind, compressor):
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("timestamps must strictly increase")
    if kind == "fixed":
        return struct.pack(f"<{len(times)}q", *times)
    data = bytearray(struct.pack("<q", times[0]))
    for a, b in zip(times, times[1:]):
        n = b - a
        while n >= 128:
            data.append(128 | (n & 127))
            n >>= 7
        data.append(n)
    return compressor.compress(data) if kind == "zstd" else bytes(data)


def encode(groups, kind):
    compressor = None
    if kind == "zstd":
        import zstandard
        compressor = zstandard.ZstdCompressor(level=3)
    index, data = bytearray(), bytearray()
    for group, values in enumerate(groups):
        for i in range(0, len(values), BLOCK):
            times = values[i:i + BLOCK]
            if i and times[0] <= values[i - 1]:
                raise ValueError("overlapping blocks")
            raw = payload(times, kind, compressor)
            index.extend(ENTRY.pack(group, len(times), times[0], times[-1], len(data),
                                    len(raw), zlib.crc32(raw)))
            data.extend(raw)
    return bytes(index), bytes(data)


class Reader:
    """Only consumes internal benchmark buffers, with a cold decode per query."""

    def __init__(self, kind, index, data):
        self.kind = kind
        self.entries = list(ENTRY.iter_unpack(index))
        self.keys = [(item[0], item[2]) for item in self.entries]
        self.data = data
        self.decoder = None
        if kind == "zstd":
            import zstandard
            self.decoder = zstandard.ZstdDecompressor()

    def block(self, i):
        _, count, first, last, offset, length, crc = self.entries[i]
        raw = self.data[offset:offset + length]
        if zlib.crc32(raw) != crc:
            raise ValueError("CRC mismatch")
        if self.kind == "fixed":
            return struct.unpack(f"<{count}q", raw)
        if self.decoder is not None:
            raw = self.decoder.decompress(raw)
        times = [struct.unpack_from("<q", raw)[0]]
        pos = 8
        for _ in range(1, count):
            delta, pos = uvar(raw, pos)
            times.append(times[-1] + delta)
        if pos != len(raw) or times[0] != first or times[-1] != last:
            raise ValueError("incorrect block")
        return times

    def lookup(self, group, at):
        i = bisect_right(self.keys, (group, at)) - 1
        if i < 0 or self.keys[i][0] != group:
            return None
        values = self.block(i)
        return values[bisect_right(values, at) - 1]


def measure(groups, kind, probes):
    index, data = encode(groups, kind)
    opens = []
    for _ in range(7):
        start = perf_counter_ns()
        reader = Reader(kind, index, data)
        opens.append(perf_counter_ns() - start)
        del reader
    tracemalloc.start()
    try:
        reader = Reader(kind, index, data)
        for group, at, _ in probes[:64]:
            reader.lookup(group, at)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    timings = []
    for group, at, expected in probes:
        start = perf_counter_ns()
        actual = reader.lookup(group, at)
        timings.append(perf_counter_ns() - start)
        if actual != expected:
            raise ValueError("lookup mismatch")
    start = perf_counter_ns()
    rows = sum(len(reader.block(i)) for i in range(len(reader.keys)))
    scan_ms = (perf_counter_ns() - start) / 1e6
    if rows != sum(map(len, groups)):
        raise ValueError("wrong record count")
    for i, (group, count, first, *_rest) in enumerate(reader.entries):
        times = groups[group]
        j = bisect_right(times, first) - 1
        if list(reader.block(i)) != times[j:j + count]:
            raise ValueError("round trip failed")
    return dict(blocks=len(reader.keys), index_bytes=len(index), payload_bytes=len(data),
                total_bytes=len(index) + len(data), reader_python_peak_bytes=peak,
                zstd_decoder_bytes=reader.decoder.memory_size() if reader.decoder else 0,
                median_open_us=statistics.median(opens) / 1000,
                lookup_p50_us=statistics.median(timings) / 1000,
                lookup_p95_us=sorted(timings)[(95 * len(timings) - 1) // 100] / 1000,
                scan_ms=scan_ms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="authorized normalized snapshot directory")
    args = parser.parse_args()
    import zstandard
    groups = source(args.csv) if args.csv else synthetic()
    queries = []
    rng = random.Random(SEED)
    for _ in range(4096):
        group = rng.randrange(len(groups))
        times = groups[group]
        at = rng.randint(times[0], times[-1])
        queries.append((group, at, times[bisect_right(times, at) - 1]))
    report = dict(source="2026-11-10" if args.csv else "synthetic", seed=SEED,
                  probes=len(queries), records=sum(map(len, groups)), groups=len(groups),
                  python=platform.python_version(), system=platform.platform(),
                  processor=platform.processor(), zstandard=zstandard.__version__,
                  codecs={k: measure(groups, k, queries) for k in ("fixed", "varint", "zstd")})
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
