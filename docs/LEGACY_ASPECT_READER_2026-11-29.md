# Experimental local reader for recorded legacy aspect times

An experimental compact representation and its remaining restrictions are
documented in [the compact prototype](COMPACT_ASPECT_PROTOTYPE_2026-11-30.md).

`virgostars_event_ephemeris::legacy_aspects` can inspect **one caller-supplied
legacy annual JSON file** as recorded events. The archive is held in memory,
is sorted by time and canonical body pair, and supports a half-open `[start,
end)` query in signed POSIX microseconds. The parser retains exact recorded
timestamps for conjunction, sextile, square, trine and opposition. It does not
perform astronomy, backfill missing years or derive a continuous state.

Files contain offset-free `YYYY-MM-DD HH:MM:SS` strings with astronomical
year numbering and a proleptic Gregorian calendar, including year 0000. A
negative astronomical year is supported as `-YYYY-MM-DD HH:MM:SS` (four
digits after the minus; `-0000` is invalid).
Their original time scale and historical UTC interpretation are **not
verified**. The caller must explicitly choose `AssumeUtcPosix`; this is an
assumption and is particularly consequential before the introduction of UTC.
There is no leap-second support and no conversion from UT1, TT or TDB. The
numeric timestamp precision of the source (one second) is not a guarantee of
astronomical event accuracy.

```rust
use virgostars_event_ephemeris::legacy_aspects::{
    LegacyAspectArchive, LegacyAspectKind, LegacyTimeInterpretation,
};

fn inspect(path: &str, trusted_sha256: &str) -> Result<(), Box<dyn std::error::Error>> {
    let archive = LegacyAspectArchive::open(
        path, trusted_sha256, LegacyTimeInterpretation::AssumeUtcPosix,
    )?;
    // 2026-01-01 and 2027-01-01 as POSIX UTC microseconds, inclusive/exclusive.
    for record in archive.between(1_767_225_600_000_000, 1_798_761_600_000_000)? {
        println!("{} {} {} {:?}", record.timestamp_us,
                 record.body_a, record.body_b, record.kind);
    }
    let mars_venus = archive.between_pair(
        "Mars", "Venus", Some(LegacyAspectKind::Trine),
        1_767_225_600_000_000, 1_798_761_600_000_000,
    )?;
    println!("{} recorded trines", mars_venus.count());
    Ok(())
}
```

The expected SHA-256 must be independently supplied, 64 lowercase hex digits.
The reader copies at most 64 MiB of bytes into memory, verifies the digest
before parsing and keeps only parsed records, so later changes to the source
file do not alter an opened archive. Wrong hashes, malformed selected rows,
invalid dates, reversed windows and repeated identical records in the same
file fail. Semisextiles and quincunxes are explicitly skipped; any other
unknown aspect type fails. Empty `dateEffettive` arrays produce no exact
event; source row/occurrence ordinals allow tracing, but are not database IDs.

Files can include dates outside their named year, and the same source event
can appear in adjacent files. The Rust `LegacyAspectCollection` takes 1–4096
individually opened archives and groups equal `(timestamp, unordered pair,
aspect)` keys, preserving each source SHA-256, row and occurrence. Sources
are sorted by digest and ordinal, independently of input order. Duplicate
file digests are rejected. Equal keys do not prove physical identity or that
different source conventions agree; nearby timestamps are never merged. The
caller selects all files, including boundary files. A half-open query rejects
more than 100,000 source occurrences rather than truncating. Archives are held
in memory and a query does not establish any coverage or absence of events.
The source bindings also expose this collection to Python and Node; the
already published packages do not contain the new collection API.

```rust
use virgostars_event_ephemeris::legacy_aspects::{LegacyAspectArchive, LegacyAspectCollection, LegacyTimeInterpretation};
fn inspect_two(a: (&str, &str), b: (&str, &str)) -> Result<(), Box<dyn std::error::Error>> {
    let mode = LegacyTimeInterpretation::AssumeUtcPosix;
    let collection = LegacyAspectCollection::new(vec![
        LegacyAspectArchive::open(a.0, a.1, mode)?,
        LegacyAspectArchive::open(b.0, b.1, mode)?,
    ])?;
    for event in collection.between(1_767_225_600_000_000, 1_798_761_600_000_000)? {
        println!("{} {:?} sources: {:?}", event.timestamp_us, event.kind, event.sources);
    }
    Ok(())
}
```

The API does not assert a year's coverage, and an empty result is not evidence of absence.
Continuous oppositions such as north/south lunar nodes do not become a series
of invented discrete events. No file or dataset is bundled by this interface.

## Experimental Python source binding

The source tree exposes the same Rust reader as `LegacyAspectArchive` after
building and installing a compatible wheel. **The already published PyPI
0.1.0 does not include this new binding.**

```python
from virgostars_events import LegacyAspectArchive

with LegacyAspectArchive.open(
    "tabella_aspetti_2026.json",
    expected_sha256="<independently trusted 64-character SHA-256>",
    assume_utc_posix=True,
) as archive:
    result = archive.between(
        1_767_225_600_000_000, 1_798_761_600_000_000,
        body_a="Mars", body_b="Venus", aspect="trine",
    )
    print(result["events"], result["coverage_reviewed"])
```

Bounds and returned timestamps are signed integer microseconds. This also
supports year 0000, unlike Python's `datetime`. Pair names are optional only
as a pair; `aspect` may be `conjunction`, `sextile`, `square`, `trine` or
`opposition`. A query returning more than 10,000 records raises an error
instead of silently truncating; narrow the interval. The returned SHA and
`coverage_reviewed: false` apply to the one supplied source file. The binding
does not combine adjacent files or authenticate a coverage claim.

The source tree also offers `LegacyAspectCollection` after building a new
local wheel. Supply every file and its independently trusted digest:

```python
from virgostars_events import LegacyAspectCollection

with LegacyAspectCollection.open(
    [("first.json", "<first-sha256>"), ("second.json", "<second-sha256>")],
    assume_utc_posix=True,
) as collection:
    result = collection.between(1_767_225_600_000_000, 1_798_761_600_000_000,
                                body_a="Mars", body_b="Venus", aspect="trine")
    for event in result["events"]:
        print(event["timestamp_us"], event["sources"])
```

Each grouped event lists all matching source hashes and row/occurrence
ordinals. `source_sha256` lists the collection's hashes in sorted order.
Exact duplicate keys are grouped; different timestamps are not merged.
Limits are 4,096 archives, 100,000 source occurrences per Rust query before
filtering, and 10,000 grouped matches returned by the binding. Narrow the
time interval when a limit is reached. Opened archives remain in memory;
neither opening a collection nor an empty query certifies coverage.

## Experimental Node.js/TypeScript source binding

The local Windows x64 Node candidate offers the same Rust reader via
`LegacyAspectArchive`; see the [Node binding instructions](../bindings/event-node/README.md).
Its query bounds are `bigint`, event microseconds are decimal strings and
filter/result semantics match the Python binding. No updated npm package has
been published by this source change. Other operating systems and
architectures require separate native builds and validation.

```js
const { LegacyAspectCollection } = require('vs-event-ephemeris');
const collection = new LegacyAspectCollection([
  { path:'first.json', sha256:'<first-sha256>' },
  { path:'second.json', sha256:'<second-sha256>' },
], { assumeUtcPosix:true });
try {
  const result = collection.getAspectsBetweenMicros(1767225600000000n, 1798761600000000n);
  console.log(result.events, result.coverage_reviewed);
} finally { collection.close(); }
```

For the observed source files, missing years and the incomplete Chiron ranges,
see [the source inventory](LEGACY_ASPECT_INVENTORY_0000_2200_2026-11-29.md).
For a locally verified collection of recovered candidate files and the search
for earlier Chiron references, see [the collection and reference report](RECOVERED_COLLECTION_AND_CHIRON_SOURCES_2026-11-29.md).
The later [combined historical collection and Miriade report](HISTORICAL_COLLECTION_AND_MIRIADE_2026-11-29.md)
also includes the historical files, boundary-event checks and exploratory
ancient Chiron model comparisons.
The [small Horizons sample](LEGACY_ASPECT_HORIZONS_SAMPLES_2026-11-29.md)
also demonstrates that source timestamps need further scientific review.
Do not use this reader's existence as proof of event accuracy or readiness for
a stable published dataset.
