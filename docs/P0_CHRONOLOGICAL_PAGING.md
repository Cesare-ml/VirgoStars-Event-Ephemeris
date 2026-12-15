# Chronological event pages — experimental P0

**2026-12-15 status.** Both chronological readers passed the Windows synthetic suites and the full 380,844-record comparison below. The experimental P0 snapshot is staged separately in [PR #6](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/6). The result applies to that snapshot and the P0 paging contract only.

## APIs and semantics

Two Rust entry points share the same contract:

- `virgostars_events_core::EventIndex::chronological_between(start, end, limit, after)`: merges immutable in-memory recorded events and returns a page of borrowed `&Event` values.
- `virgostars_events_p0::P0Archive::chronological_between(start, end, limit, after)`: merges *on-demand decoded* experimental compressed P0 records, returning owned `P0Record` values and their original positive PostgreSQL source IDs.

Order is ascending **signed UTC/POSIX microseconds**, then `EventFamily` (Synod, Motion, Ingress), then lexicographically ordered exact `BodyId`. Both methods use a **start-inclusive / end-exclusive** range `[start, end)`, including pre-1970 instants. No extrapolation, timezone conversion or astronomical state certification is performed.

Page limits are `1..=MAX_CHRONOLOGICAL_PAGE_SIZE` (10,000); zero and larger pages are rejected. The optional `next_cursor` appears only when more recorded events remain in this range. With P0, active work consists of at most **one decoded block of at most 512 records per family/body series** plus the current output page, not the complete 380,844-event archive.

## Cursor contract

- Always use the cursor returned by the previous page of **the same live index/archive instance** and the **exact same start/end interval**. Cursors retain a process-local reader identity and the original interval bounds: an independently created index with identical events, or a reopened P0 file containing identical bytes, is **not** permitted to reuse another reader's cursor. Clones of the same immutable in-memory index retain the same logical identity.
- The file-backed P0 cursor retains the original source ID; each continuation verifies that its recorded event still exists at the expected instant.
- Identity tokens are process-local monotonically assigned values, **not** persisted cryptographic dataset hashes and not a security boundary. Cursors are not serialized or cryptographically version-bound. Keep the dataset file immutable between pages. Verify its full SHA-256 against the separately trusted manifest using `P0Archive::verify_archive_sha256()` when authenticity matters. A matching hash is not evidence that missing historical events were calculated.
- `next_cursor = None` means no further *recorded* events inside the requested interval.

## Minimal file-backed usage

```rust
use virgostars_events_core::TimestampMicros;
use virgostars_events_p0::P0Archive;

fn example(path: &std::path::Path) -> Result<(), Box<dyn std::error::Error>> {
    let archive = P0Archive::open(path)?;
    let start = TimestampMicros::new(0);
    let end = TimestampMicros::new(1_000_000_000_000);
    let mut cursor = None;
    loop {
        let page = archive.chronological_between(start, end, 200, cursor.as_ref())?;
        for record in &page.events {
            println!("{}: {} (source {})",
                record.at().as_i64(), record.event.body(), record.source_id);
        }
        cursor = page.next_cursor;
        if cursor.is_none() {
            break;
        }
    }
    Ok(())
}
```

## Test contract and validation status

Run the local Rust gates on Windows.

```powershell
cargo fmt --all --check
py -3 tools/validate_rust.py
```

The two synthetic suites run without an external archive.
```powershell
cargo test --locked -p virgostars-events-core --test chronological_public_api
cargo test --locked -p virgostars-events-p0 --test chronological_p0
```

- **7 in-memory integration tests**: tie ordering, stable cursor paging, historical and half-open boundaries, invalid limits, invalid/changed-interval or foreign-index cursor, legal same-data clone, sparse-gapped data.
- **8 P0 file-backed integration tests**: sorted exact IDs for the independent synthetic golden file, page sizes 1/2/3/5/7/8, in-memory parity, boundaries/gaps, invalid limits/cursors including a reopened identical file, correct final-page detection, and two separate compressed blocks with an interleaved motion event.
- **Local results on Windows** — 7/7 in-memory and 8/8 file-backed synthetic tests passed on 2026-12-15.

## Full snapshot comparison

The [opt-in integration test](../crates/events-p0/tests/chronological_owner_parity.rs)
requires a local immutable copy of the authorized 2026-11-10 snapshot.
Set the environment variable to its absolute path.

```powershell
$env:VSEPH_P0_PATH = (Resolve-Path 'datasets/2026-11-10/_assembled/virgostars-events-20261110.vseph-p0').Path
cargo test --locked -p virgostars-events-p0 --test chronological_owner_parity -- --ignored --nocapture
```

The test checks the [pinned SHA-256](CSV_P0_FIELD_PARITY.md) before and after
the comparison and runs `verify_all()` over all 761 blocks. It reads the
series names from the authenticated header, collects each series with
`between` and independently sorts all rows by timestamp, explicit family
rank and body name. Only this test builds a complete reference vector.

On Windows, all **380,844 records matched across 107 pages per reader**
with page limits alternating between 1, 513, 4,093 and 10,000. The comparison
checks every event field in both readers, each file-backed source ID, cursor
continuation and termination. Both paths use the same P0 decoder. The test
isolates paging and ordering errors and leaves independent CSV verification,
astronomical coverage and data distribution rights as separate questions.

**Powered by VirgoStars — https://www.virgostars.it/** (source code CPAL-1.0; dataset reuse license separately pending).
