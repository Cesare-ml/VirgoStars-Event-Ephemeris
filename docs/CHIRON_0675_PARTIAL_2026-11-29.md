# Partial local Chiron scan in astronomical year 0675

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
an empty pair result is not proof of absence. The period before January 12
and all earlier years remain unresolved for Chiron. No source data, kernels
or candidate files are published by this change.
