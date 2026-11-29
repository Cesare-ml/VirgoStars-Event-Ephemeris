# Historical aspect collection and exploratory Miriade Chiron comparison

For subsequent ΔT/DE441 reconciliation, additional Chiron epochs and a raw
package-size measurement, see [the follow-up diagnostic](HISTORICAL_TIMESCALE_AND_CHIRON_2026-11-29.md).

## Integrated local collection

On 2026-11-29 the owner-supplied six-degree historical inventory was combined
with the previously verified recovered collection. The **local collection**
now contains 2,198 historical files and 350 recovered files: 2,548 files in
total. It records **4,623,698 source occurrences** and **4,623,508 exact-key
groups**, preserving the separate source SHA-256 and row/occurrence of each
identical key. The 190-occurrence difference represents exact-key grouping,
not a physical-event deduplication or a judgment about nearby times.

`tools/verify_historical_collection.py` checks the two caller-pinned manifest
hashes; opens and authenticates every source with the Rust-backed Python
reader; checks every source's expected occurrence count; bins **actual event
timestamps** into years 0000–2200 plus intervals before and after; and checks
the combined collection's source-occurrence parity in all 2,203 intervals.
The historical files contain **2,356 occurrences outside their filename's
year** and the recovered files have none. Two historical occurrences fall
after 2200 and are retained in the `after` interval. No records occur before
0000 in this local input. Filename years are never used to exclude records.

A separate installed Node native reader opened the same 2,548 sources and
matched every interval's occurrence and exact-group count. The resulting
local manifest SHA-256 is
`e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb`.
It contains machine-specific absolute paths and must be supplied and
independently pinned by the user. The Rust-backed collection holds all
opened files in memory. The manifest and source datasets are not bundled in
packages or committed; their hash is an integrity check, not scientific
certification. Original source files remain unchanged.

The caller can pass the manifest's `sources` as `(path, sha256)` pairs to
Python `LegacyAspectCollection.open(..., assume_utc_posix=True)` or as
`{path, sha256}` objects to the Node constructor; each file is authenticated
again on open. The original timestamps lack a verified offset and time scale.
The explicit signed UTC/POSIX microsecond interpretation is a caller
assumption; year 0000 is astronomical numbering in the proleptic Gregorian
calendar. Absence of a record does not mean an astronomical event did not
occur. The Chiron gap before 675 and the partially recovered 675 remain.

```powershell
python tools/verify_historical_collection.py `
  --historical-inventory <local-historical-inventory.json> `
  --historical-sha256 4b624d793c1d0d3c036d9b67deabe8d8c1c3b7d54d75b96a9a03b99dc92d3aba `
  --historical-directory <absolute-historical-directory> `
  --recovered-manifest <local-recovered-manifest.json> `
  --recovered-sha256 7316f9177c43b2721bf2da17ff977b65cfae5dcab118da05fc8ba8d1c46a89a5 `
  --output <new-local-manifest.json>
python tools/test_verify_historical_collection.py
```

## Exploratory JPL samples across the requested period

Before obtaining the references, a local plan selected the first recorded
Sun–Moon conjunction within each named source file for years 0000, 0100,
0200, …, 2200. The plan contains 23 timestamps and source identities, and
has SHA-256 `69ce739c136aa5f5f4f1453d37924ac101b0f3abd67c38c66a51d4690bd918d4`.
No numerical acceptance threshold was predeclared. This sample does not
cover all bodies, aspect types, years or event detection completeness.

Separate [NASA/JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
requests used Sun `10`, Moon `301`, Earth geocenter `500@399`, observer
quantity 31, airless apparent ecliptic-of-date longitude, explicit `UT` JD
epochs, Gregorian calendar and degree output. The source timestamps were
assumed UT only for this comparison. Horizons identifies the planetary
source as DE441. Source ephemeris inputs may overlap; the original source
frame, corrections, ΔT and historical time scale are not established.

The largest absolute circular residual at a **recorded timestamp** is
**108.60768 arcseconds**, for `0900-01-09 05:11:46` (Moon minus Sun); the
year-0000 sample has residual −61.6788 arcseconds. These are angular
measurements, not event-time errors, independent uncertainty estimates or
proof of a cause. They underscore that timestamp interpretation and
correction conventions must be reconciled before release acceptance.
The 23-sample offline report SHA-256 is
`cf08d5babc25e042309c94fe33139d1529723ceef08027aac950023af675dd1b`;
the Sun and Moon response hashes are
`ceaa8ec1a21d317bd5bc3c32bb21e43fc9635c004d31860d86d4051136d07ec2` and
`1aeb395f4bcabd78ca391f3d940025d3d413cf9d7f99ae368d0c4695604d39e1`.
The pinned plan and responses remain local. The offline tool checks each
selected source hash and occurrence, response target, center and epochs:

```powershell
python tools/audit_stratified_sun_moon.py --plan <pinned-plan.json> `
  --sun <pinned-sun.json> --moon <pinned-moon.json> --output <new-report.json>
python tools/test_audit_stratified_sun_moon.py
```

## Miriade: a pre-675 numerical source, not an accepted solution

[IMCCE Miriade ephemcc](https://ssp.imcce.fr/webservices/miriade/api/ephemcc/)
returned numeric Chiron positions for both astronomical year 0000 and 0674,
using the requested ASTORB and MPCORB orbital inputs. Requests explicitly
used TT Julian dates 1721059.5 and 1967233.5, DE431, observer `500` (Earth
geocenter), apparent ecliptic coordinates of date, and relativistic
perturbations. The returned longitudes are degrees, minutes and seconds.
The service also supplies `coosys` metadata labelled J2000; that field's
relationship to the apparent-of-date description needs reconciliation.

The small exploratory comparison produced the following signed longitude
differences:

| TT instant | Comparison | Difference |
| --- | --- | ---: |
| JD 1721059.5, year 0000 | Miriade ASTORB − MPCORB | +36.546804° |
| JD 1967233.5, year 0674 | Miriade ASTORB − MPCORB | +10.517353° |
| JD 1967607.5, year 0675 | Miriade ASTORB − local Swiss Chiron | +10.793336° |
| JD 2451544.5, year 2000 | Miriade ASTORB − MPCORB | +0.64856″ |
| JD 2451544.5, year 2000 | Miriade ASTORB − local Swiss Chiron | +0.27820″ |
| JD 1967607.5, year 0675 | Miriade Sun − local Swiss Sun | +2.00892″ |

The local Swiss control used installed engine 2.09.03 `swe_calc` at the
same TT JDs with `SWIEPH | SPEED` flags and checked that SWIEPH was returned.
The Sun control suggests the large Chiron difference cannot be understood
as a simple common longitude offset, but it does **not** prove equivalent
frames or corrections for all bodies. Different planetary kernels,
orbit solutions and correction conventions remain possible causes.

The two Miriade selections are not independent observations and may share
astrometry and modelling. Its `ceu` field is a **current** orbit uncertainty,
not an uncertainty propagated to year 0000 or 0674. Moreover, the MPCORB
response reported an `orbital_period` of 322.7068 with unit `day`, whereas
the ASTORB response reported about 18,475 days; this metadata discrepancy
requires investigation and does not by itself identify the erroneous model.
The numerical differences above are diagnostics, not a defensible confidence
interval, and no choice between solutions has been scientifically justified.
No old Chiron event is imported or marked valid based on these numbers.

`tools/audit_miriade_chiron.py` replays the nine locally saved, SHA-pinned
responses and controls with strict target, time, model and frame checks. The
offline comparison report SHA-256 is
`1fcf5ab471d7d209c106202492e362318d1e0ea282414edde62a53933c9e6a2a`.
The input digests and required argument names are in the script; it performs
no network requests. Run `python tools/test_audit_miriade_chiron.py` for the
synthetic tests. No external source code, kernel or response is redistributed.
