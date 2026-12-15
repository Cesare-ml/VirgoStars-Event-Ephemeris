# vs-event-ephemeris

Offline VirgoStars event ephemeris for Python. Version 1.4.0 provides the
precomputed TT catalog for astronomical years −5000–5000. It contains
20,025,615 aspects and 6,473,823 other events, including ingresses,
stations, lunar phases, synod phases, speed peaks and lunar-apsis series.
Two pinned data packages are installed as dependencies.

The catalog requires `allow_unreviewed=True`; its accuracy and complete
coverage have not been certified. Three sampled speed peaks close to the
solar disk fail the JPL Horizons comparison limits, so speed peaks in that
geometry need further review. Chiron is outside this catalog. The
[release review](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/main/docs/TT_RELEASE_1.1.0.md)
documents the values, method and remaining limitations.

Both readers support `next_tt_jd(at, **filters)` and `previous_tt_jd(at, **filters)`.
They use the same filters and response metadata as `between_tt_jd`. The
`events` list contains at most one bracket, strictly after or before `at` by
start time. An empty list means no matching recorded event was found in
that direction. Every speed peak carries `solar_review_status`. The three
known discrepancies are marked `horizons_outside_limits`. All remaining
peaks are `unreviewed`. The reader uses the unchanged 1.1.0 data wheels.

## Chiron, global eclipses and recovered lunar events

Download the [1.4.0 research supplement](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz)
once. The reader pins its SHA-256. It contains 36,914 Chiron records
(1900–2099) and 47,837 global eclipses (−5000–5000). Query in Julian Date TT.
The `reference_within_limits` filter selects rows that passed the specified
Swiss comparison. Use `original_reference_within_limits` set to false for
the 1,765 original exceptions and `kind_changed` set to true for 11 revised
solar eclipses. The updated Swiss screen flags 1,769 records. All original
exceptions have model-specific numerical checks. Scientific approval is
pending. The 1.4 reader also accepts the exact 1.3 supplement.

```python
from virgostars_events import TtSupplement, TtEventDataset

with TtSupplement.open("vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz", allow_unreviewed=True) as db:
    print(db.query(next=2460400, family="solar_eclipse")["events"])
    print(db.query(previous=2460400, body="Chiron", family="station")["events"])

with TtEventDataset.open_bundled(
    expected_sha256="793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377",
    allow_unreviewed=True,
) as base:
    print(base.moon_recovery(start_jd_tt=2458135, end_jd_tt=2458489, family="lunar_phase"))
```

See [coverage and tolerances](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/v1.4.0/docs/RELEASE_1.4.0.md).
The separate recovery view selects complete TT cycles and sign transitions
without assigning historical UTC timestamps or P0 identifiers.

## Base catalog

Use the catalog with Julian Date TT bounds and the published event
manifest digest. The Rust reader also supports caller-supplied VSEPH-P0
archives with the recorded UTC synod API.

```console
pip install vs-event-ephemeris==1.4.0
```

```python
from virgostars_events import TtEventDataset

with TtEventDataset.open_bundled(
    expected_sha256="793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377",
    allow_unreviewed=True,
) as catalog:
    phases = catalog.between_tt_jd(2460310.5, 2460676.5, family="lunar_phase")
    following = catalog.next_tt_jd(2460310.5, family="lunar_phase")["events"]
    with catalog.open_aspects() as aspects:
        prior = aspects.previous_tt_jd(2460310.5, body_a="Sun", body_b="Moon", target_degrees=0)
        conjunctions = aspects.between_tt_jd(
            2460310.5, 2460676.5, body_a="Sun", body_b="osc. Apogee", target_degrees=0
        )

```

```python
from virgostars_events import VirgoStarsEvents

# Supply a separately obtained VSEPH-P0 archive and its independently trusted
# SHA-256; these placeholders are not an archive or digest.
with VirgoStarsEvents.open("events.p0", expected_sha256="<64 hex digits>") as events:
    result = events.get_synods_at("2026-01-01T12:00:00Z")
```

The instant must include an explicit UTC offset. The returned times are UTC
ISO-8601 strings with microsecond precision and recorded source thresholds.
Missing events and phases remain unknown. The TT catalog is an offline
numerical model with explicit review and coverage flags.

In this source checkout and locally built candidates, `TtCandidateReport` reads
a caller-supplied Uranus–Neptune, Uranus–Pluto
or Neptune–Pluto research scan using Julian Date **TT** bounds. The returned
`pair` identifies the directed body order. A compact solar midpoint screen is
embedded for three exact daily scan digests; other scans explicitly return
`unavailable`. `solar_projection_needs_review` is a research flag, while
`unreviewed_no_solar_flag` does not certify visibility, event accuracy or
coverage. The full candidate scan is not bundled.

In this source checkout, `Chiron675Report` also reads either of two **caller-supplied**
research summaries for the first three days of 0675. It requires the exact
supported SHA-256 and explicit `allow_unreviewed=True`. These are mixed-model
three-hour candidate brackets in TT; they do not establish event accuracy,
physical visibility or coverage. The summaries are not bundled or downloaded.

```python
from virgostars_events import Chiron675Report
with Chiron675Report.open("local-refined-summary.json",
        expected_sha256="e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b",
        allow_unreviewed=True) as report:
    result = report.between_tt_jd(1967598.5, 1967601.5, model="MPCORB", body="Moon")
    print(result["candidates"], result["coverage_certified"])
```

```python
from virgostars_events import TtCandidateReport
with TtCandidateReport.open("local-report.json", expected_sha256="<64 hex digits>",
                            allow_unreviewed=True) as report:
    result = report.between_tt_jd(2033492.4, 2033492.5, target_degrees=120)
    print([candidate["solar_screen"] for candidate in result["candidates"]])
```

The published native wheel is for 64-bit Windows and Python 3.10 or newer;
other platforms may build from source with a supported Rust toolchain and
build dependencies. The release includes two platform-independent data wheels.
Only the Windows native wheel was verified for this release.

Local catalog files can be opened by path and SHA-256. A source build
uses the same pinned data dependencies as the Windows wheel. The two bundled catalogs use CC BY 4.0 with
attribution to VirgoStars. See the [TT catalog guide](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/main/docs/TT_EVENT_MVP.md)
and [dataset license](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/main/LICENSE-DATA.md).

Source and issue tracker: <https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris>.
The code is licensed under CPAL-1.0; see the bundled LICENSE, NOTICE, and Rust
dependency notices for applicable terms and attribution requirements.

Powered by VirgoStars — <https://www.virgostars.it/>
