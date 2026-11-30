# Experimental TT candidate report reader

This development API reads the particular **unreviewed** Uranus–Neptune scan
described in [the research report](OUTER_TT_RECOVERY_2026-12-01.md). It does
not include or download the report, ephemeris kernel or Swiss software. Supply
the local report and a separately trusted SHA-256. The SHA-256 verifies byte
identity, not accuracy, completeness or which kernel the producer used.
No candidates have been promoted to certified events or stable package data.

The numerical bounds are Julian Dates **TT**, not UTC or POSIX timestamps.
The producer states that longitudes are apparent, geocentric and in the true
ecliptic of date, for the DE441 Uranus and Neptune system barycenters. This
provenance is self-reported: the opened kernel was not independently traced.
The oriented target is Uranus minus Neptune in degrees; the accepted directed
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
660 brackets and the three 1993 conjunction candidates. No package install,
publication, independent kernel validation or scientific review is implied.
