# Timestamp compression benchmark

On 2026-12-15 the developer benchmark decoded all 380,844 recorded UTC
timestamps in the authorized 2026-11-10 snapshot and compared 4,096 random
queries for each encoding. All three passed both the full block round trip
and the lookup comparison. The first delta encoding saved 22.1% over fixed
width including the index. Adding Zstd saved a further 287,510 bytes (11.9%)
over deltas alone. The extra decoder used 95,968 bytes and the observed
lookup latency increased. Keep the current runtime codecs unchanged.

## Reproduce

From the repository root in an isolated Python environment, install the
developer dependency and run the deterministic synthetic case. The final
command is optional and requires authorized normalized CSV files from
[PR 6](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/6).

```powershell
python -m pip install zstandard==0.26.0
python -m unittest discover -s tools -p test_benchmark_timestamps.py -v
python tools/benchmark_timestamps.py
python tools/benchmark_timestamps.py --csv $assembledCsvDirectory
```

[The benchmark](../tools/benchmark_timestamps.py) checks the three CSV files
against pinned sizes and SHA-256 values before processing. It sorts each
family and body separately and rejects duplicate timestamps within each
series. All buffers stay in memory. Output contains only aggregate statistics.
The optional Zstd package is confined to developer tooling.

## Observations

One Windows 11 x64 run, build 26300, AMD64 Family 26 Model 68 Stepping 0,
CPython 3.12.11, zstandard 0.26.0. The normalized input yielded 31 series,
1,504 blocks and 48,128 index bytes. Sizes include the index.

| Encoding | Total bytes | Open µs | Lookup p50 µs | Lookup p95 µs | Full scan ms | Python peak bytes | Zstd decoder bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed i64 | 3,094,880 | 265.7 | 6.2 | 20.6 | 17.75 | 265,003 | 0 |
| Delta ULEB128 | 2,411,074 | 194.9 | 364.3 | 1,055.2 | 820.00 | 265,846 | 0 |
| Delta ULEB128 + Zstd level 3 | 2,123,564 | 215.2 | 391.05 | 2,972.3 | 1,000.70 | 265,802 | 95,968 |

The synthetic control used four series, 16,388 timestamps and 68 blocks.
The three sizes in the same order were 133,280, 101,206 and 89,679 bytes.
Median lookup times were 3.1, 196.1 and 275.05 µs.

## Method and limits

* Each block holds up to 256 signed POSIX microsecond timestamps. Fixed
  width stores all values as little-endian i64. Delta stores an i64 base
  followed by positive ULEB128 differences. Zstd independently compresses
  each delta block. All variants use a 32-byte entry with series, count,
  first/last timestamp, offset, length and CRC-32 of the stored bytes.
* Open time is the median of seven fresh in-memory index constructions.
  For each probe seed 20261215 selects a series uniformly, then an integer
  timestamp uniformly from its first through last recorded instant. This
  samples gaps too. A warm index locates the block by binary search. Each
  query checks CRC, decodes the whole block without a cache, and selects
  the last timestamp at or before the probe. The oracle uses the original
  sorted series. A hit makes no assertion about continuous coverage.
* The scan decodes all blocks in order. Python peak is the incremental
  `tracemalloc` peak over reader construction and the first 64 lookups,
  excluding the prebuilt buffers, oracle and probes. The native Zstd
  context size comes from `memory_size()`. Neither measure represents
  total process memory.
* Only primary timestamps are included. Phase extras, IDs, event fields,
  manifests and source metadata are excluded. The buffers are private
  benchmark encodings, distinct from P0, TT and the [1.0 prototype](VSEPH_FORMAT.md).
  Fixed-width unpacking runs in native code while the varint loop runs
  in Python. Timings vary with machine load. Native Rust lookup, cold disk
  I/O, binary size and binding-specific costs require separate measurements
  before selecting a production codec.
