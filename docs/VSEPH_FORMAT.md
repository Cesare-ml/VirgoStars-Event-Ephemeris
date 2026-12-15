# VSEPH file format — design specification

**Candidate 1.0, experimental.** The [Rust parser](../crates/events-format/src/v1.rs)
and [hand-authored golden bytes](../crates/events-format/tests/v1.rs) implement
the candidate below for synthetic tests. The final format freeze in
[issue 3](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/3)
awaits review. The published TT catalogs and the historical VSEPH-P0 archive
keep their existing formats. No real data were converted to this prototype.

## Goals

A deterministic immutable compact file for ~380,844 baseline events in three families; constant-time index lookup by family/body and logarithmic time-block selection; no DB or astronomy computation at runtime; language-neutral parsing; truncated/corrupt input rejected without arbitrary allocations.

## Candidate 1.0 wire contract

All offsets count bytes from zero. All fixed-width integers are little
endian. Signed integers use two's complement. The file consists of a header,
a flat index and contiguous uncompressed blocks. Metadata and coverage
belong in a sidecar manifest. Only the exact version, flags and sizes below
are accepted. This excludes every unknown codec and optional extension.

### Header

| Offset | Type | Field |
| --- | --- | --- |
| 0 | 5 bytes | ASCII `VSEPH` |
| 5 | u8 | Major version 1 |
| 6 | u8 | Minor version 0 |
| 7 | u8 | Flags 0 |
| 8 | u16 | Header size 32 |
| 10 | u16 | Index entry size 32 |
| 12 | u32 | Block count N, 0 to 65,536 |
| 16 | u64 | Exact file length, at most 536,870,912 bytes |
| 24 | u32 | Sum of all record counts |
| 28 | u32 | CRC of header bytes [0,28) followed by the entire index [32,32+32N) |

The empty archive has exactly 32 bytes and zero records. CRC fields use
CRC-32/ISO-HDLC, reflected polynomial `0xedb88320`, initial value and final
XOR `0xffffffff`. The CRC field in the header is skipped, with no placeholder
bytes. These checks detect corruption. Authentication for distribution
requires an independently trusted SHA-256 over the entire immutable file.

### Index entry i at byte 32 + 32i

| Relative offset | Type | Field |
| --- | --- | --- |
| 0 | u8 | Family ID 0 synod, 1 motion, 2 ingress |
| 1 | u8 | Body ID from the registry below |
| 2 | u16 | Record count C, 1 to 256 |
| 4 | i64 | First record timestamp, signed POSIX UTC microseconds |
| 12 | i64 | Last record timestamp, excluding phase extras |
| 20 | u32 | Absolute byte offset of the block |
| 24 | u32 | Payload length, 2C−1 to 65,536 bytes |
| 28 | u32 | CRC of exactly those payload bytes |

Body IDs follow the same ordering as the current TT catalog. The wire
registry for this candidate is fixed independently of display names.

| ID | Body | ID | Body |
| --- | --- | --- | --- |
| 0 | Sun | 7 | Uranus |
| 1 | Moon | 8 | Neptune |
| 2 | Mercury | 9 | Pluto |
| 3 | Venus | 10 | true Node |
| 4 | Mars | 11 | true Node Sud |
| 5 | Jupiter | 12 | osc. Apogee |
| 6 | Saturn | 13 | osc. Perigee |

Each entry's (family, body, first) must sort strictly after the previous
entry's (family, body, last). A singleton requires equal bounds. Other blocks
need at least C−1 microseconds between first and last. The first payload
starts at 32+32N. Each subsequent payload starts exactly at the previous
end. The last payload ends at file length. Overlap, gaps, unreferenced
trailers and out-of-range data fail validation.

### Block records

The first timestamp comes from the index. Every later record starts with
a positive unsigned LEB128 microsecond delta from the previous **record**
timestamp. Each byte contributes its low seven bits, least significant
group first. Bit 7 means another byte follows. Use the shortest encoding,
at most ten bytes, with a tenth byte of 1 if present. Reject zero,
unterminated values, redundant final zero groups and any addition exceeding
i64::MAX. Only the signed base can be negative, so no zigzag is needed.
After exactly C records, the final timestamp must match the index and
the payload must be exhausted.

Each record then has a one-byte code interpreted by family.

* **Ingress** records the entered sign 0–11, Aries through Pisces.
* **Motion** stores the sign in bits 0–3 and direction after the station
  in bit 4, zero for direct and one for retrograde. Bits 5–7 must be zero.
* **Synod** uses 0 for missing phase data or 1 for an explicitly empty
  list. Values 2–17 introduce code−1 additional phases. Each phase has
  a u8 byte length 1–63, a UTF-8 name with no control characters or
  surrounding whitespace, and a positive LEB128 microsecond delta from
  the preceding phase or, for the first, the anchor. Each phase must
  strictly precede the next anchor in the series, including across blocks.

## Types and precision

- Timestamp: signed `i64` number of **microseconds since 1970-01-01T00:00:00Z** in Unix/POSIX UTC convention. Historical instants before 1970 are negative. No floating-point storage, no loss of precision from JavaScript `Number`; expose ISO UTC text / BigInt or safe date conversions as appropriate.
- Synod records: one anchor timestamp plus 0..N ordered named phase offsets or absolute instants. For Moon 3 standard extras when present, but do not hardcode count for all bodies. Preserve null vs no phases as metadata/contract until source export rules are decided.
- Motion records: direction code + zodiac sign (0 Aries ... 11 Pisces) + timestamp, tied to a body.
- Ingress records: entered zodiac sign (0..11) + timestamp and body; retrograde re-entries are valid.
- Interpretation, Telegram notification IDs and source DB surrogate IDs are excluded from core scientific records. Optional legacy ID map belongs in a separately versioned adapter artifact if required.
- Scientific/temporal provenance: dataset catalog must declare time scale, assumption for timestamp-without-time-zone source, algorithm/method ID, and confidence/precision not greater than justified.

## Indexing, navigation and compatibility

Use `virgostars_events_format::v1::Archive::from_bytes`, `open` or
`from_reader` on immutable input. Opening validates the header and complete
index with a raw index limit of 2 MiB. `block_at_or_before` uses binary
search on (family, body, first). It selects a block even across a gap
after its last record. `read_block` verifies one payload and returns typed
records. Only `verify_all` validates every payload, one block at a time.

Distinct series may share an instant. Within a series, duplicate timestamps
are invalid. The older five-byte `probe_magic` remains a prefix test only.

Do not serialize file-system paths or live PostgreSQL identifiers into the file.

## Date and completeness caveats

`sinodi.dataora` is TIMESTAMPTZ (actual instant); `moto_pianeti.dataora` and `ingresso_segni.dataora` are TIMESTAMP WITHOUT TIME ZONE (conventionally UTC in current backend). Export must label and validate this assumption explicitly, with near-DST regression samples. Neither DB type proves subsecond precision or astronomical time scale. An index range alone does not prove there are no gaps; manifest must carry coverage quality/known gaps by body/family.

## Compression experiment

Benchmark at least:
1. Fixed-width timestamps (simple baseline).
2. Per-body delta + unsigned varints and packed enums.
3. Same delta encoding with optional per-block Zstd (only if WASM/wheel costs are acceptable).

Report compressed file bytes, peak memory, load/startup cost, random lookups (cold/warm), interval iteration and binary build sizes. Do not promise a specific dataset size before measuring a real authorized export.

## Manifest (proposed)

A standalone human-readable `dataset.manifest.json` should include: dataset ID/version, author statement, generator version, SHA-256 of VSEPH, source snapshot reference (non-secret), per-section/body count/min/max UTC, missing/gap reports, timestamp convention, known scientific method description, license identifier/URL and release approval. No author statement or placeholder licenses should be silently promoted to release-certified facts.

## Synthetic checkpoint

Run `cargo test --locked -p virgostars-events-format`. The 147-byte golden
archive contains six records across all three families, starting 128 µs
before the Unix epoch. Tests independently re-encode decoded payloads and
exercise file and byte readers, every prefix truncation and single-bit
mutation, checksum-valid structural errors, timestamp overflow and
phase boundaries. A production writer, authenticated manifest integration,
cross-language acceptance, compression benchmarks and final review remain open.

## Experimental P0 decoder is not the v1 specification

Draft PR #6 holds the 2026-11-10 VSEPH-P0 experimental zlib archive and Python reference packer. The separate **virgostars-events-p0** Rust decoder uses that framing and a Python-generated golden fixture.

P0 framing: the eight ASCII bytes VSEPH-P0; u32 little-endian JSON header length; JSON header containing sorted indexed block metadata; contiguous zlib-compressed blocks. Each block has SHA-256 over the uncompressed bytes.

**P0 header integrity rule (draft PR #5):** the Rust reader and independent Python byte auditor reject duplicate JSON object member names at any nesting level, including an escaped alias such as `"sections"` plus `"\\u0073ections"`. The check happens while decoding the header, before trusting offsets and block metadata; an ordinary JSON-to-map conversion that drops repeated keys is not sufficient. This is a provisional P0 rule, **not** a frozen VSEPH v1 specification. Rust unit/integration tests have been committed but still require a native Cargo run.
 The experimental reader caps headers to 5,000,000 bytes, compressed blocks to 5,000,000 bytes, raw blocks to 25,000,000 bytes and record counts to 512. The provisional body schema includes signed i64 base timestamps, unsigned varint IDs/deltas, synod extras and packed sign/direction bytes. This format should never be silently represented as the normative v1 header.
