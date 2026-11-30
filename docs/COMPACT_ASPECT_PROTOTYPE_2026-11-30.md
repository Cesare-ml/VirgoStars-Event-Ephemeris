# Experimental compact recorded aspects: VSE-AS02

This is a **local research prototype**, not VSEPH v1, a stable data format,
or an astronomical certification. It stores previously recorded exact aspect
occurrences; it neither computes missing events nor validates their accuracy.
In particular Chiron coverage before 675 remains unresolved. The first three
days of 675 are also missing in the recovered Chiron data. See
[historical diagnostics](HISTORICAL_TIMESCALE_AND_CHIRON_2026-11-29.md).

The original offset-free timestamps have unknown historical time scales.
The caller must explicitly select an assumed UTC/POSIX interpretation; this
does not establish UTC, UT1, TT or TDB and does not handle leap seconds.
Events are conjunction, sextile, square, trine and opposition. No orbital
window, original file, generation settings, frame, corrections or independent
uncertainty estimate is stored. A record's source digest and row/occurrence
index are retained; they identify input bytes but do not prove the inputs'
scientific correctness. The data is not certified complete or accurate.

## Wire representation

Integers are little-endian. An eight-byte `VSE-AS02` magic is followed by a
32-bit JSON-header byte count, the UTF-8 JSON header and independently
compressed gzip chunks. The header identifies the format, the assumed time
interpretation, sorted body and source-digest catalogs, total record count and
an ordered index. Each chunk index entry gives the first and last timestamp,
record count, compressed byte length and SHA-256 of the uncompressed records.
Chunks have at most 2,048 records and their bytes are contiguous in index order.
Coverage, accuracy, orb-window and generation-metadata flags must all be false.
Each fixed-width 19-byte record contains:

| Offset | Type | Meaning |
| --- | --- | --- |
| 0 | i64 | assumed POSIX microseconds |
| 8 | u16 | source digest catalog index |
| 10 | u32 | source row index |
| 14 | u16 | occurrence index in source row |
| 16 | u8 | first body catalog index |
| 17 | u8 | second body catalog index |
| 18 | u8 | aspect: conjunction 0, sextile 1, square 2, trine 3, opposition 4 |

Records sort by timestamp, body IDs, aspect ID and source locator. The reader
requires an independently supplied SHA-256 of the entire file and snapshots
the full compressed bytes at open; it checks metadata and chunk boundaries,
then uses the time index to decompress only chunks overlapping a query. Each
accessed chunk is checked for gzip framing, digest, IDs, timestamps and strict
ordering. Corruption in an untouched chunk is detected when that chunk is
accessed, not at open. Authentication needs a trusted external digest; neither
an authenticated index nor byte parity certifies astronomical completeness.
VSE-AS01 was an unpublished experiment and is intentionally not accepted by
the VSE-AS02 reader. Current limits are 128 MiB compressed, 6 million
records, 4,096 sources, 255 bodies and 100,000 records per core time query.
Bindings impose an additional 10,000-result limit. Queries use half-open time
intervals and return occurrences, not deduplicated events.

## Local experiment and checks

The offline exporter requires a caller-supplied pinned manifest, authenticates
every source and count, and refuses to overwrite an output file:

```text
compact_aspects --manifest <manifest.json> --sha256 <trusted-manifest-sha256> --output <new-file.vsa>
```

On Windows, an owner-supplied historical and recovered collection of 2,548
sources produced 4,623,698 recorded occurrences in 39,125,355 bytes. The
manifest SHA-256 was
`e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb`;
the archive SHA-256 was
`727161904c2014c00e7d222225535b5fc6d51bc9ffbb797ecf7119d704179fee`.
An opt-in Rust test compared every occurrence and locator to authenticated
sources, and Python and Node consumers compared 2,203 time intervals,
4,623,698 occurrences and 4,623,508 exact-key groups against the same
inventory, including after installation of data-bearing prototypes. These are
byte/representation parity checks, not independent
astronomical validation or a coverage proof.
An additional independent full-byte and cross-source overlap audit is
documented in [the follow-up](COMPACT_INDEPENDENT_AUDIT_2026-11-30.md).

A single local Windows/Node release-build measurement using the same real data
and one 2026 day (four occurrences) compared the earlier whole-stream AS01
prototype and indexed AS02: open 261.6 vs 33.8 ms; first query 4.84 vs 5.04
ms; ten repeated queries 21.1 vs 21.5 ms total; process RSS after queries
161.6 vs 118.2 MB. This is an indicative, single-run measurement, not a
cross-platform benchmark or memory peak. AS02 still reads and hashes the full
39 MB snapshot at open. Reproduce with `tools/profile_compact_reader.cjs`
using explicit module, local archive and trusted hash arguments.

Separate temporary Windows wheel and npm tarball prototypes included the
archive and an explicitly unreviewed manifest. Both were installed offline in
isolated environments and passed the Python/Node interval parity checks. They
reuse local version 0.1.0 and are **not releases and must not be published**;
the existing public wheel policy deliberately rejects included dataset files.
The regular source distribution does not include this archive. These local
prototypes do not yet provide a reproducible release packaging pipeline.

Pending work includes scientific review and an authenticated, scientifically
defensible solution for missing Chiron dates,
source time-scale/geometry provenance and historical residuals. Data-bearing
release policy and reproducible cross-platform packaging must then be
reviewed before publishing a new dataset.
