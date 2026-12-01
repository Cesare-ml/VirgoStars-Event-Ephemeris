# Partial local Chiron scan in astronomical year 0675

For a later model-dependent investigation of the first three days, see
[the 675 boundary comparison](CHIRON_675_FIRST_DAYS_2026-12-01.md). It does
not establish scientifically reviewed coverage or a stable correction.

The installed local Swiss Chiron data reports a lower boundary of Julian date
1967601.5, corresponding to 0675-01-04 00:00 under the proleptic Gregorian
convention. This is a local engine message, not a proof of historical orbit
accuracy. The separate owner backend also calculates Chiron latitude speed
from a position seven days earlier. In an actual local bridge request for
`0675-01-05 00:00:00` UTC, that auxiliary request used JD 1967595.5 and
failed; the same bridge returned a numeric Chiron position on January 12.
These are point probes, not evidence that every later date works.

Previously a fatal bridge error could leave Node waiting for the caller to
close stdin. The bridge now destroys its input stream after a fatal error,
exits with status 2 and ignores buffered requests. A synthetic open-stdin
regression reproduces the former hang and checks invalid requests, Swiss
errors and fallback responses. A local Rust process-provider request for the
unavailable January 5 position now terminates with an error. Other causes of
provider hangs still need their own timeout handling.

## Development-only candidate scan

A separate local scratch executable used the experimental aspect scanner in
draft PR #36, commit `fa7efb489db2b535584af5d61107fe6cf28448cd`, with the
separately supplied legacy Swiss position bridge. It searched Chiron against
the 14 other requested bodies/points from assumed UTC `0675-01-12T00:00:00Z`
through `0676-01-01T00:00:00Z` exclusive. For each pair it ran 6-hour and
3-hour sample grids and refined candidate brackets to at most one second of
numeric width. Both grids returned the same number and aspect orientations,
and corresponding bracket starts differed by at most two seconds, for all
14 pairs. The 3-hour scan produced 180 candidate brackets. The scan was
repeated with identical pair results. This was a local prototype, **not** a
shipped API, a complete 0675 dataset or independently verified coverage.

The scan and rescan JSON files have SHA-256 respectively
`7846670cf0f706835833ca7ff52915087b3094ce89b659edaa7dc557c12c0ef6`
and `4dd017a6341f0ec1e13ce64e790f5d1ce67d7e330129e7abd99d9e82fe1f75df`.
The local scratch program used for the rescan has SHA-256
`6dd86dd8a57f48698c2639412991ae9d0cdf52a1e0a14422cd14751fd0232159`;
it and the candidate JSON are not included in the repository. The bridge
self-reported backend function SHA-256
`3cd2a26503ce17710ac8adcb32fef915c205d86891b8aeb0332aa88092ba3126`;
the kernel and other dependencies were not independently authenticated.

As a same-provider diagnostic, the experimental scanner also examined 0676.
Both sample grids returned 203 candidates; the separately staged legacy
method also had 203 records. In each direction, every record's nearest
same-pair/same-aspect counterpart was within 30 seconds, with a maximum
14.670410 seconds. This nearest-neighbor comparison is not one-to-one and
uses the same provider, so it proves neither agreement of physical events nor
independent accuracy/completeness. The scanner and comparison report SHA-256
values are `62b6207954a11ea4d34e3626cc35f581c46c07627e0b7c2a951c4cd209477707`
and `a353ce1a5dae415efce406490457c4119dd59a52f77baecfa19f6b54d8304114`.

The provider reports geocentric tropical ecliptic longitudes in degrees;
source corrections and the historical time scale are not independently
established. Its inputs are assumed POSIX UTC and rounded down to seconds.
The bracket width is a numerical property, not an uncertainty estimate.
Both finite grids can miss tangencies or multiple crossings between samples;
an empty pair result is not proof of absence. The backend-only bridge did not
calculate the period before January 12; see the direct-mode experiment below.
No source data, kernels or candidate files are published by this change.

## Explicit direct Chiron mode

The development bridge accepts `VSEPH_LEGACY_CHIRON_DIRECT=1` as an explicit
opt-in. It calls the separately installed Swiss binding for Chiron alone using
Gregorian UTC seconds, `SEFLG_SWIEPH | SEFLG_SPEED`, and the caller-supplied
absolute `ASTRODIENST_EPHE_PATH`. It rejects Swiss errors, non-finite values
and ephemeris fallback. Other bodies still go through the owner backend. The
provider handshake identifies the direct mode; the default remains the
backend-only mode. No Swiss library or ephemeris file is bundled here.

On the local installation, direct Chiron requests returned numeric positions
on January 4, 5, 11 and 12, 0675, and the January 3 request failed. Over
1,000 selected post-January-12 samples in ten years between 0675 and 2200,
direct and backend modes returned exactly equal numeric Chiron longitude and
longitude speed. This is a same-library compatibility check, not independent
scientific validation. The local report SHA-256 is
`88408f56144adb26d21dc35b843b3331634ac7a6e1e7336c5bc3a1b472ca764e`.

The same development scanner was then run from assumed UTC
`0675-01-04T00:00:00Z` through `0676-01-01T00:00:00Z` exclusive using the
explicit direct mode. The 6-hour and 3-hour grids agreed under the same
comparison as above for all 14 pairs. The 3-hour scan produced 182 unreviewed
candidate brackets, including two Moon–Chiron candidates before January 12;
the remaining 180 brackets exactly matched the earlier backend-only scan.
The local output SHA-256 is
`e674193d6c6f0733ede6adaf4de54e861f51d90c44c46d04e5df643d1b8345bb`.
The scratch scanner source and provider file hashes observed locally were
`439da3777d4deff42533014d8927d06b568b5cd61deb1e8c2c92ba3baaa10dc1`
and `18f3a911f84c182c77a4c72d1fba44efb9875a2cc0a316c794a10d251400b3f7`.
These observed hashes and provider metadata do not authenticate the kernel,
dependencies or source astronomy.

The period before January 4, 0675 and all earlier years remain unresolved
for Chiron. The candidate brackets, UTC interpretation, finite-grid limits,
missing tangencies and absence of scientific coverage certification retain
the limitations stated above.

## Published source limitation

For a subsequent investigation of numerical Miriade positions before 675,
their model disagreement and remaining limitations, see
[the Miriade comparison](HISTORICAL_COLLECTION_AND_MIRIADE_2026-11-29.md).

The [Swiss Ephemeris documentation](https://www.astro.com/swisseph/swisseph.htm)
revision dated 2026-11-28 (version 2.10.04, sections 2.3.5 and 2.3.7)
describes Chiron's close encounters with Saturn around 720 and 4606 CE and
the sensitivity of extrapolated orbits beyond its stated 675–4650 CE range.
It also explains that uncertainty grows into the past. This is the source
provider's published assessment, not an independent proof that every
alternative orbit model is unusable. The local runtime checked here reported
Swiss engine 2.09.03 and the specific lower JD documented above; documentation
for a newer version does not itself authenticate the installed data.

Accordingly, the requested astronomical years 0000–0674 and the first three
days of 0675 remain without Chiron candidates from this local source. Earlier
positions should not be represented as accurate merely by extrapolating past
the boundary; a separately sourced model and explicit uncertainty assessment
would be needed before claiming coverage. Other bodies' recorded data and
their separate validation are unaffected by that source-specific limitation.
