# vs-event-ephemeris

An **experimental**, offline Python interface to the VirgoStars Rust
VSEPH-P0 event archive reader. It reads recorded synod anchors, stored phase
thresholds, and the previous recorded new moon from an archive supplied by the
caller. It does not calculate new events.

```console
pip install vs-event-ephemeris
```

```python
from virgostars_events import VirgoStarsEvents

# Supply a separately obtained VSEPH-P0 archive and its independently trusted
# SHA-256; these placeholders are not an archive or digest.
with VirgoStarsEvents.open("events.p0", expected_sha256="<64 hex digits>") as events:
    result = events.get_synods_at("2026-01-01T12:00:00Z")
```

The instant must include an explicit UTC offset. The returned times are UTC
ISO-8601 strings with microsecond precision and recorded source thresholds; coverage is explicitly marked
unreviewed. Missing events and phases remain unknown. This package does not
include, download, or certify a dataset and does not find conjunctions,
trines, or other newly calculated aspects.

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
build dependencies. Only the Windows wheel was verified for this release.

The source checkout also supplies `TtAspectDataset` for generated VSE-TT01
aspect files. `TtAspectDataset.open(directory, expected_sha256=...,
allow_unreviewed=True)` opens the local dataset. Local integration bundles
can include those same files and open them with `open_bundled`. The current
published 0.1.0 wheel predates this API. See the [generation and validation guide](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/main/docs/ASPECT_MVP_RUNBOOK.md).

Source and issue tracker: <https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris>.
The code is licensed under CPAL-1.0; see the bundled LICENSE, NOTICE, and Rust
dependency notices for applicable terms and attribution requirements.

Powered by VirgoStars — <https://www.virgostars.it/>
