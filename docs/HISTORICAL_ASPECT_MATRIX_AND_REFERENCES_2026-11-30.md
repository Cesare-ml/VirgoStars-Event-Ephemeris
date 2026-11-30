# Historical aspect occurrence matrix and reference samples

This is a local audit of recorded occurrences, not certification of an
astronomical dataset. An occurrence is a timestamp listed in a source row;
duplicate occurrences are retained. The source timestamps have no explicit
offset, and their generation settings and historical time scale are not
authenticated. No input file or event dataset was modified or distributed.

## Inventory by body, aspect and year

`tools/audit_aspect_observation_matrix.py` first runs the independent full
VSE-AS02 byte and source-count audit, then scans the same pinned bytes again.
It uses astronomical proleptic Gregorian years 0000–2200 and an **assumed**
UTC/POSIX interpretation only to assign each record to a year. Year 0000 is
1 BCE; two source occurrences after 2200 remain counted outside the range.

The 15-body catalog has 105 unordered distinct pairs and five requested
aspects, hence **525 pair/aspect combinations**. The audited local archive
contains 4,623,698 source occurrences, including two after the requested
interval. Thirty pair/aspect combinations have no recorded exact occurrence
at all in 0000–2200. For example, each of the five Sun–Moon aspects has at
least one recorded occurrence in every one of the 2,201 years; this does not
prove that every physical crossing was found or that its time is correct.

An empty year or pair is **not automatically a missing astronomical event**:
slow pairs need not cross a given angle every year; Sun–Mercury and Sun–Venus
cannot reach many requested elongations; and the project's explicitly
declared opposite-node and opposite-apsis conventions have continuous
oppositions rather than discrete crossings. Those conventions are not inferred
from an empty list. Conversely, the Uranus–Neptune example below demonstrates
that at least one zero-occurrence combination is a real coverage defect under
the reference convention.

The output contains all 525 counts, observed years and contiguous no-record
year ranges. It and its 90-sample plan are local, not a coverage manifest.
The full-byte audit does not replace the earlier source-occurrence parity
check or independently establish astronomical correctness.

## Independent Uranus–Neptune check

The matrix has **zero recorded Uranus–Neptune conjunction occurrences** in
0000–2200. For a separately requested [JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
observer ephemeris, Earth geocenter `500@399`, actual Uranus center `799` and
Neptune center `899`, apparent airless ecliptic longitude of date, the signed
longitude difference Uranus minus Neptune was:

| 1993-02-02 UTC | Difference |
| --- | ---: |
| 08:05:00 | −0.0000194° |
| 08:08:00 | +0.0000228° |

Subject to the documented coordinate convention and continuity, the sign
change brackets a conjunction in those three minutes. The exact physical
event time is not inferred from linear interpolation. The original local
1993 six-degree source was also inspected: its SHA-256 was
`82457881fbc77044bdcf435c5e8bf296ee5a63a1b161e470b42a0869e5e19100`;
the 1993 source contained no Uranus–Neptune row. The compact audit establishes
absence from this local collection, not absence from every possible source.
This corroborates a concrete missing event; it does not fill or certify it.

## Ninety selected JPL comparisons

Before requesting references, the matrix selected the first recorded exact
occurrence for each of five aspects, for the Moon paired with Sun, Mars,
Jupiter, Saturn, Neptune and Pluto, in each of years 0000, 0900 and 2000:
**90 of 90 planned samples**. This deliberately does not cover all bodies,
years, lunar points, Chiron, all crossings or missing-root detection.

Horizons returned Earth-geocentric, airless apparent ecliptic-of-date longitude
and TDB−UT at the **recorded numeric times assumed UT**. Its Sun and Moon are
centers (`10`, `301`); the other five requested targets are the planetary
**system barycenters** (`4`, `5`, `6`, `8`, `9`), while the legacy names do
not establish identical targets. Thus the results include possible
center/barycenter, frame, correction, time and input-model differences.
The two systems may share planetary ephemeris inputs. The service is an
independent implementation/reference, not an independent verification of
the DE441 data itself. Before 1962, Horizons identifies UT as UT1; for 2000
the output uses UTC. The unknown source scale is not resolved by assuming UT.

For each timestamp, the signed circular angular residual is the shortest
difference from either orientation of its requested aspect angle; it is an
angular residual **at the source time**, not an event-time error or a
confidence interval. No acceptance threshold was declared in advance.

| Astronomical year | Samples | Maximum absolute residual |
| ---: | ---: | ---: |
| 0000 | 30 | 79.978″ |
| 0900 | 30 | 119.992″ |
| 2000 | 30 | 0.387″ |

The result identifies substantial historical disagreement under these
assumptions; it neither assigns a unique cause nor justifies shifting or
regenerating all recorded timestamps.

## Time-scale evidence and limits

At those same 90 numeric instants, separately installed local Swiss Ephemeris
2.09.03 reported TT−UT using its current model. Horizons reports TDB−UT;
comparing the two **approximates** a ΔT comparison and does not remove TDB−TT.
The observed Horizons-minus-Swiss ranges were −75.288 to −75.261 seconds in
year 0000, +196.278 to +196.287 seconds in 0900, and +0.334 to +0.355 seconds
in 2000. In 2000, UT1 versus UTC and TDB−TT also contribute to the difference;
do not interpret it as a pure ΔT-model difference. These local Swiss settings
are not authenticated as the historical generator's settings.

The current local backend checkout's `services/astrology/func.js` parses its
input with Luxon `zone: 'utc'`, constructs a Gregorian Julian day and calls
`swe_calc_ut`. The current `routines/calcolo-aspetti-per-db.js` also uses
`moment(...)` without an explicit zone for date stepping. In a separate local
Node process, adding one hour to the offset-free `2026-03-29 01:30:00`
produced `02:30` with `TZ=UTC` but `03:30` with `TZ=Europe/Rome`, owing to the
clock transition. This is a demonstrated **current-code/environment risk**,
not evidence of the time zone, code revision or ΔT model that produced any
particular historical file. The two inspected file SHA-256 values were
`3cd2a26503ce17710ac8adcb32fef915c205d86891b8aeb0332aa88092ba3126` and
`333c2fa389d4edaf9c0f395a0f15cfc354e336494d08a44a1b757aa023fcaf03`;
the separate backend checkout was on `master`, eight commits behind its
remote, and was not modified.

## Reproduction and remaining work

The archive and source-manifest SHA-256 values are respectively
`727161904c2014c00e7d222225535b5fc6d51bc9ffbb797ecf7119d704179fee` and
`e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb`.
The locally generated matrix, JPL comparison and time-model comparison hashes
were respectively `91d6eb6c7fbb62241b1125482ce2b5aab4c78a612798a51b1953fc92503fc502`,
`9941a819e14baf34a7ae0d1d6d6a6af89555611ab9603855067dca2ce45422bc`, and
`89a571597968f7b96f11cffeb50d54dad48f12f96b6688e6c32d3c0af9b9894a`.
Individual JPL response hashes are pinned by the reference audit. Inputs and
reports remain local. The offline programs do not request external data:

```text
python tools/audit_aspect_observation_matrix.py --help
python tools/audit_historical_reference_matrix.py --help
node tools/compare_historical_delta_matrix.cjs --reference <comparison.json> --backend <absolute-backend-package.json> --ephe-dir <absolute-ephemeris-directory> --output <new-report.json>
python -m unittest discover -s tools -p 'test_audit_*matrix.py' -v
node --test tools/test_compare_historical_delta_matrix.cjs
```

The Node command requires explicit `--reference`, `--backend`, `--ephe-dir`
and `--output` paths; the external binding and kernel are not bundled. The
physical event completeness, historical time scales, source settings, lunar
points and Chiron still need matched-reference and uncertainty review. A
validated root-finding process and source-preserving correction policy are
needed before the independently indicated missing event can enter a release.
