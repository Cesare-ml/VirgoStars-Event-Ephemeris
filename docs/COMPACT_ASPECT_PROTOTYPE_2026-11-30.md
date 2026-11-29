# Experimental compact recorded aspects: VSE-AS01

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

Integers are little-endian. An eight-byte `VSE-AS01` magic is followed by a
32-bit JSON-header byte count, the UTF-8 JSON header and one gzip member. The
header identifies the format, the assumed time interpretation, sorted body
and source-digest catalogs, record count and SHA-256 of the decompressed
records. Its coverage, accuracy, orb-window and generation-metadata flags must
all be false. Each fixed-width 19-byte record contains:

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
requires an independently supplied SHA-256 of the entire file, validates
metadata, gzip boundaries, payload digest, IDs and strict record ordering, and
rejects malformed inputs. It snapshots and **decompresses the entire file at
open**. This does **not** meet the repository requirement to decode only
requested indexed chunks; a chunked/indexed redesign and performance profile
are required before merge. Current limits are 128 MiB compressed, 6 million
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
sources produced 4,623,698 recorded occurrences in 37,809,278 bytes. The
manifest SHA-256 was
`e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb`;
the archive SHA-256 was
`94891ccf380c6200759f2db686f279fe9bb96a7e6238a93686f5bec6a267c7e0`.
An opt-in Rust test compared every occurrence and locator to authenticated
sources, and Python and Node consumers compared 2,203 time intervals,
4,623,698 occurrences and 4,623,508 exact-key groups against the same
inventory. These are byte/representation parity checks, not independent
astronomical validation or a coverage proof.

Separate temporary Windows wheel and npm tarball prototypes included the
archive and an explicitly unreviewed manifest. Both were installed offline in
isolated environments and passed the Python/Node interval parity checks. They
reuse local version 0.1.0 and are **not releases and must not be published**;
the existing public wheel policy deliberately rejects included dataset files.
The regular source distribution does not include this archive. These local
prototypes do not yet provide a reproducible release packaging pipeline.

Pending work includes indexed block access, scientific review and an
authenticated, scientifically defensible solution for missing Chiron dates,
source time-scale/geometry provenance and historical residuals. Data-bearing
release policy and reproducible cross-platform packaging must then be
reviewed before publishing a new dataset.
