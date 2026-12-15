# Release 1.3.0 · 15 December 2026

[Release files](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/tag/v1.3.0) ·
[Python](../PYPI_README.md) · [Node](../bindings/event-node/README.md) ·
[WebAssembly](WASM.md) · [Italiano](README.it.md)

The Rust library, Python, Node and the WebAssembly reader expose the same
two additions. Both require explicit consent to unreviewed astronomical
data. The base catalog and its two 1.1.0 data wheels remain byte-identical.
The [new supplement](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.3.0/vs-event-ephemeris-tt-supplement-1.3.0.jsonl.gz) is a
**separate experimental data file** under [CC BY 4.0](../LICENSE-DATA.md).
No private historical export, source kernel or external provider is bundled.

## Which files to install

| Consumer | Reader | Base annual files | Chiron and eclipses |
| --- | --- | --- | --- |
| Python | `python -m pip install vs-event-ephemeris==1.3.0` | Installed dependencies | Open the separate gzip with `TtSupplement.open` |
| Node 20+, Windows x64 | `npm install vs-event-ephemeris@1.3.0` or the release TGZ | Included | Pass gzip bytes to `new TtSupplement` |
| Browser worker | Extract the WASM tarball | Extract the catalog ZIP for `openEvents` and `openAspects` | Use `openSupplement` on gzip bytes |
| Rust | Use the tagged source under `crates/events-rust` | Extract the catalog ZIP | Call `tt_supplement::TtSupplement::open_bytes` |

The Windows x64 Python wheel supports Python 3.10+. An sdist with a locked
Rust dependency graph is included. Verify files against the release
`SHA256SUMS`. The catalog ZIP supplies the same 10,001 annual shards for
each of the event and aspect readers, plus manifests and provenance.

## Supplement contract

The [VSE-TS01 header](evidence/tt-supplement-1.3.0.json) includes the
counts, source hashes and year ranges. The on-disk stream is gzip JSONL
with one header followed by records sorted by start, family and partner.
The published header additionally lists the digest covering the entire
compressed file. The Rust reader pins that digest, caps input at 64 MiB
and decompression at 128 MiB, checks row order and indexes epochs in memory.

Use `info()` and `query()` in the bindings or `info_json()` and
`query_json()` in Rust. Python takes keyword arguments. JavaScript takes
one object with the same snake-case fields. Supply exactly one of the
following selections in Julian Date TT.

- `start_jd_tt` and `end_jd_tt` select starts in a half-open interval.
  At most 10,000 rows are returned. Narrow the interval on overflow.
- `next` selects the first strictly later start.
- `previous` selects the last strictly earlier start.

Navigation returns zero or one event. An interval query retrieves all ties.
Optional filters are `body`, `family`, `body_b`, `target_degrees`, `kind`
and `reference_within_limits`. The last flag is specific to the Swiss
comparison. It cannot resolve disagreements with other models or grids.

| Family | Scope | Count |
| --- | --- | ---: |
| [Chiron](CHIRON.md) | 1900–2099, 14 aspect partners, ingresses, stations, speed peaks, longitude and closed latitude cycles | 36,914 |
| [Global solar eclipse](ECLIPSES.md) | −5000–5000, greatest eclipse and global contacts | 23,752 |
| [Global lunar eclipse](ECLIPSES.md) | −5000–5000, greatest eclipse, global contacts and magnitudes | 24,085 |

Chiron-specific filters require dates in `[2415020.5, 2488069.5)`.
Mixed queries outside these bounds see only eclipses. A recorded aspect's
directed angle is the partner's longitude minus Chiron's modulo 360°.

## Historical reconstruction

The [VSE-MR01 recovery view](MOON_RECOVERY.md) uses the authenticated TE02
base alone. It supplies 25 absent lunar cycles and a continuous modelled
stream of 465,216 lunar ingresses through 4999. Existing P0 queries preserve
every original timestamp, warning and identifier. The view and the original
records have different clocks. Do not concatenate them as UTC observations.

## Scientific status

The [review report](evidence/tt-review-1.3.0.json) binds the evidence to
the data by SHA-256. The independent Moon implementation passed all
465,316 crossing tests with the same DE441 input. The supplementary
comparison matched 82,986 of 84,751 rows within the family-specific
limits. It flagged 1,562 Chiron rows and 203 global eclipses.
The [NASA comparison](ECLIPSES.md) spans five millennia, with 74 type
differences across matched events. One NASA solar event has no candidate
and six local events have no NASA counterpart. A finer Chiron scan changed
one latitude R2 selection by about 614 days. The three
[near-Sun speed-peak discrepancies](TT_SOLAR_REVIEW.md) in the base
remain unresolved.

**Scientific review is open.** No independent approval covers the physical
accuracy and completeness of the catalogs. A release approval, model
agreement or cryptographic digest cannot substitute for that review.
All three status flags remain false. A future review must identify the
exact data hashes, bodies, time ranges, tolerances, disagreements,
disposition and approving scientific reviewer before changing any claim.

## Reproduction

Follow [Chiron](CHIRON.md), [eclipses](ECLIPSES.md) and
[lunar recovery](MOON_RECOVERY.md) for generation and independent checks.
The packaging commands require Python 3.11+ and use the exact validated
generator outputs. The compressed pin applies to the release bytes.
A different zlib implementation can generate different compressed bytes.

```sh
python tools/build_tt_supplement.py generated supplement.jsonl.gz
python tools/verify_tt_supplement.py generated supplement.jsonl.gz node_modules/vs-event-ephemeris bindings/event-wasm/dist/package
python tools/review_tt_release.py supplement.jsonl.gz
python tools/review_tt_release.py supplement.jsonl.gz --require-certified
```

The parity check compares every generated field in Python, Node and WASM.
The review command checks the archived evidence and catalog identities.
Its strict mode exits with code 2 on 1.3.0 to prevent treating this
technical verification as scientific approval. See [local checks](WORK_LOG.md).
