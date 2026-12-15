# Versioned Moon recovery · VSE-MR01

The [2026-11-10 inventory](MOON_GAP_AUDIT.md) identifies two discontinuities
between consecutive recorded new moons and an incomplete ingress series.
The 1.3.0 correction is a separate, reversible **TT query view** over the
pinned TE02 data. It requires no network or private database. The original
P0 archive and the [guard for recorded phases](MOON_SYNOD_SOURCE_GAPS.md)
remain intact. No UTC event or historical identifier is manufactured.

| Query family | Included starts in JD TT | Reconstructed events |
| --- | --- | ---: |
| `lunar_phase` | [2421960, 2422344) | 13 complete lunar cycles, 52 phases |
| `lunar_phase` | [2458135, 2458489) | 12 complete lunar cycles, 48 phases |
| `ingress` | [2100-01-01 TT, 5000-01-01 TT) | 465,216 sign crossings |

The phase cut points lie between events. Each selection begins with the
first new moon absent from the source and stops before the next recorded
cycle. This excludes the three extra thresholds stored with each preceding
anchor, including two in January 2018. It includes the two remaining
thresholds of the last 1919 cycle in January 1920. Counting calendar-year
rows alone would misassign these events.

Use the entire replacement ingress stream in the affected period. It begins
with Libra after Virgo and cycles through all twelve signs. The tail has
2,181 Aries counterparts in order, each within one nominal calendar day of
a recorded Aries label. This comparison checks sequence alignment only.
The net increase is 463,035 sign transitions. Supplementing that stream with
the old Aries-only tail would count those transitions twice.

```python
from virgostars_events import TtEventDataset
digest = "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377"
with TtEventDataset.open_bundled(expected_sha256=digest, allow_unreviewed=True) as db:
    cycles = db.moon_recovery(family="lunar_phase", start_jd_tt=2421960, end_jd_tt=2422344)
    assert len(cycles["events"]) == 52
    signs = db.moon_recovery(family="ingress", start_jd_tt=2488069.5, end_jd_tt=2488079.5)
    assert [r["sign_index"] for r in signs["events"]] == [6, 7, 8, 9]
```

JavaScript uses `events.moonRecovery({family,start_jd_tt,end_jd_tt})`
in Node and WebAssembly. Rust accepts the same JSON object as a string
in `TtEventDataset::moon_recovery_json`. The output identifies the P0 and
TE02 SHA-256 values, replacement mode and intersected `windows_jd_tt`.
Queries entirely outside the repair windows yield empty arrays. Use
20-year chunks for the full sign series to stay below 10,000 rows per call.

## Numerical verification

[Recorded evidence](evidence/moon-recovery-1.3.0.json) covers all 465,316
selected brackets. A separate VirgoStars-Ephemeris apparent-position
calculation on DE441 checked the angle at the midpoint and a positive
crossing from 120 seconds before to 120 seconds after each bracket.
All angular residuals were within one arcsecond. The largest were 0.212″
for sign transitions and 0.189″ for phases, rounded upwards. The two
implementations share a kernel. The method cannot establish physical
accuracy in the distant future or determine civil time there.

The [US Naval Observatory](https://aa.usno.navy.mil/data/api) gives
minute-resolution Universal Time. The comparison uses the
[NASA historical ΔT approximation](https://eclipse.gsfc.nasa.gov/SEhelp/deltatpoly2004.html)
for 1919 and January 1920, and a 69.184-second TT offset for 2018,
approximating UT1 by UTC for this minute-resolution check. The offset uses
[TAI−UTC of 37 seconds](https://maia.usno.navy.mil/ser7/tai-utc.dat).
All recovered phases and all phases within calendar years 1919 and 2018
matched within 60 seconds. The largest difference was 33.26 seconds.
The original cause of the historical omissions remains unknown.

## Reproduction

Use an authorized assembled P0 and its two normalized CSVs, the release
TE02 directory and a locally provisioned DE441. Use the same
[provider revision and compilation](ECLIPSES.md) as the eclipse scanner.
Store the original USNO JSON responses from
`https://aa.usno.navy.mil/api/moon/phases/year?year=YYYY` in the USNO
directory as `usno-1919.json`, `usno-1920.json` and `usno-2018.json`.
The report records their digests. The following commands assume the 1.3.0
reader and Python 3.11+.

```sh
rustc --edition 2021 --crate-name virgostars_ephemeris_core --crate-type rlib -C opt-level=3 -o libvirgostars_ephemeris_core.rlib "$PROVIDER/crates/ephemeris-core/src/lib.rs"
rustc --edition 2021 -C opt-level=3 --extern virgostars_ephemeris_core=libvirgostars_ephemeris_core.rlib -o moon_reference tools/moon_recovery_reference.rs
python tools/check_moon_recovery.py "$P0_DIR" "$EVENT_MVP" "$USNO_DIR" "$PWD/moon_reference" "$DE441" result.json
```
