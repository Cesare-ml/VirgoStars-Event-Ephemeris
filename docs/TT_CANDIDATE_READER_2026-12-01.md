# Experimental TT candidate report reader

## Digest-bound solar midpoint screen

The compiled Rust reader embeds a small project-generated screening sidecar,
derived from the [660-candidate planetary cross-check](OUTER_TT_PLANETARY_CROSSCHECK_2026-12-01.md).
It applies **only** when the authenticated input bytes have SHA-256
`40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494`.
It records a midpoint screen, not an event dataset. Each candidate includes
its original `candidate_index` and `solar_screen`: candidate 261 receives
`solar_projection_needs_review`; the other 659 receive
`unreviewed_no_solar_flag`. The latter does not certify the full bracket,
visibility, timing accuracy or completeness. The 30″ limb band is heuristic.
`physical_occultation_verified` remains false. For any scan digest other than
the three specifically screened daily reports,
every annotation explicitly says `unavailable` and has no evidence hash or
scope; the screen must not be transferred to a similar or half-day scan.

The compact sidecar is generated from the pinned evidence by
`tools/export_tt_solar_screen.py`, has SHA-256
`f1f0e915f0672be97d9d2578dab89ab5eba1c6741aaaff0009b696c5aafcd626`, and is
included in source distributions and embedded in native bindings. It contains
no event dates, raw Horizons responses, ephemeris kernel or third-party code.
The full cross-check and its scientific limitations remain separately linked.

Two additional hash-bound midpoint sidecars cover the daily Uranus–Pluto
(634 candidates) and Neptune–Pluto (584 candidates) reports. Their independent
geometry audit and limitations are documented in the
[Pluto recovery report](OUTER_PLUTO_TT_RECOVERY_2026-12-01.md). None was
flagged at the midpoint; each receives `unreviewed_no_solar_flag`, still with
`physical_occultation_verified: false`. Other reports, including half-day
scans, remain `unavailable`. These screens do not validate event times or
coverage and do not establish a physical occultation or its absence.

This development API reads supported **unreviewed** Uranus–Neptune,
Uranus–Pluto and Neptune–Pluto scans described in the
[Uranus–Neptune report](OUTER_TT_RECOVERY_2026-12-01.md) and
[Pluto-pair report](OUTER_PLUTO_TT_RECOVERY_2026-12-01.md). It does
not include or download the report, ephemeris kernel or Swiss software. Supply
the local report and a separately trusted SHA-256. The SHA-256 verifies byte
identity, not accuracy, completeness or which kernel the producer used.
No candidates have been promoted to certified events or stable package data.

The numerical bounds are Julian Dates **TT**, not UTC or POSIX timestamps.
The producer states that longitudes are apparent, geocentric and in the true
ecliptic of date, for the named DE441 system barycenters. This
provenance is self-reported: the opened kernel was not independently traced.
The returned `pair` identifies the directed first-minus-second body order;
the accepted directed
angles are 0, 60, 90, 120, 180, 240, 270 and 300. Each result is a closed
sign-change bracket, not an exact time. A query `[start, end)` includes a
bracket if its start is before `end` and its end is at least `start`. The
scan interval is `[1721059.5, 2524958.5)` TT, Gregorian astronomical years
0000 through 2200; this is a search window, not certified coverage. Sampling
can miss crossings or tangencies and the intervals are not physical error bars.

Python, using a local source build:

```python
from virgostars_events import TtCandidateReport

with TtCandidateReport.open("local-report.json", expected_sha256="...64 hex digits...",
                            allow_unreviewed=True) as report:
    result = report.between_tt_jd(2449000.0, 2449400.0, target_degrees=0)
    print(result["candidates"])
```

Node.js, using a local build with its native module:

```js
const { TtCandidateReport } = require('vs-event-ephemeris');
const report = new TtCandidateReport('local-report.json', '...64 hex digits...',
                                     { allowUnreviewed: true });
const result = report.betweenTtJd(2449000, 2449400, 0);
report.close();
```

`accuracy_verified`, `coverage_certified` and `safe_to_import` remain false in
every response; the reader refuses reports that claim otherwise. It verifies
the bounded JSON schema and bracket consistency, then owns a memory snapshot.
Its 16 MiB input and 10,000-result response limits are resource guards. The
feature does not calculate new aspects or validate Chiron, other pairs,
physical uncertainties or historical time-scale provenance.

Local validation on Windows used `tools/validate_rust.py` with Cargo offline;
its formatting, workspace Clippy, tests and release build passed. Node's
separate crate also passed Clippy without suppressing warnings. Synthetic Python
and Node native tests passed in isolated directories. With `VSEPH_TT_CANDIDATES`
pointing to the owner-local report, the Rust, Python and Node tests each read
660 brackets and the three 1993 conjunction candidates. That earlier checkpoint
did not include a package install, independent kernel validation or scientific
review; later package checks do not certify the underlying data either.
