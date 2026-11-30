# Uranus–Neptune 1993: bounded recovery candidates

This experiment recovers **three locally stored candidate brackets**, not
release-ready exact events. The [preceding occurrence audit](HISTORICAL_ASPECT_MATRIX_AND_REFERENCES_2026-11-30.md)
found no Uranus–Neptune conjunction occurrences in the owner's 0000–2200
compact collection. No existing source, archive or package was changed.

## Search and reference contract

[JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html) was queried
for Earth-geocentric, airless apparent ecliptic longitude of date using
Uranus `799` and Neptune `899`, Gregorian dates and `TIME_TYPE=UT`. For 1993,
Horizons describes this UT as UTC. A daily grid from 1993-01-01 through
1994-01-01 gave three strict sign-changing brackets; targeted 15-minute,
one-minute, ten-second and one-second samples narrowed them. Printed equality
of longitudes is not treated as an exact root: the output retains the nearest
**strictly opposite** signs, spanning one to three seconds. The absolute
longitudes are printed to 0.0000001°, so these bounds reflect the sampled
and rounded reference, not a physical uncertainty bound. A daily grid can miss
two crossings between samples or a tangency; three observed brackets do not
prove that no other events exist.

The center responses identify their target sources as `ura184_merged` and
`nep098_merged`. A separate request for system barycenters `7` and `8` reports
DE441; these are distinct targets from the centers. Each bracket below is a
pair of sampled endpoints with opposite residual signs, reported as UTC labels.

| Date in 1993 | Horizons planetary-center bracket (UTC) | Horizons system-barycenter bracket (UTC) |
| --- | --- | --- |
| February 2 | 08:06:22–08:06:24 | 08:06:11–08:06:13 |
| August 20 | 07:53:49–07:53:52 | 07:54:16–07:54:19 |
| October 24 | 20:08:14–20:08:15 | 20:07:50–20:07:52 |

At the six center-bracket endpoints, the system-barycenter residual minus
the planetary-center residual ranged approximately **+0.0090″ to +0.00972″**.
Because the relative longitudes change slowly, this small angular shift moves
the root by several to tens of seconds. The target identity must therefore
be specified when comparing or publishing events.

## Local model and time controls

Separately installed Swiss Ephemeris 2.09.03 was run with its `swe_calc_ut`
interface and Earth-geocentric apparent ecliptic longitude. The process
received numeric UTC calendar fields as UT; this is an explicit assumption,
not an exact identification of UTC with UT1. Its standard Swiss-ephemeris
mode and a mode selecting the owner's classic DE441 file returned the
requested `SWIEPH` and `JPLEPH` flags respectively. The observed local file
hashes were `0b7e416e3c1be9e6a0dd1d711dae7f7685793a0e7df13f76363a493dc27b6ea1`
for `sepl_18.se1` and
`476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da` for
`de441.eph`. The selected flag and a file hash do not independently prove
which native bytes were opened. Neither file nor the external binding is
included or redistributed.

| Date in 1993 | Local Swiss/DE441 bracket | Local Swiss-ephemeris bracket |
| --- | --- | --- |
| February 2 | 08:06:11–08:06:12 | 08:06:07–08:06:08 |
| August 20 | 07:54:17–07:54:18 | 07:54:29–07:54:30 |
| October 24 | 20:07:51–20:07:52 | 20:07:41–20:07:42 |

The local Swiss/DE441 brackets overlap the corresponding Horizons DE441
**barycenter** brackets. This is a useful implementation/time-scale check,
but both use DE441 and it is not an independent verification of that kernel.
The local Swiss-ephemeris result differs by seconds; exact native inputs,
frame conventions, UT1–UTC and remaining model differences are not fully
resolved. The code used by the historic files is not authenticated as either
current run. Horizons' reported TDB−UTC was about 59.184850 seconds at the
February sample, 60.182806 seconds in August and 60.182437 seconds in October;
this includes the 1993-07-01 UTC leap-second change and the varying TDB−TT
term. These are not corrections to apply blindly to the original files.

Requests for the **planetary centers** at a selection of dates including
year 0000 returned no table; the responses reported starting limits around
1600-01-04 for Uranus and 1800-01-01 for Neptune.
This does not establish that barycentric data, another solution or another
epoch is unavailable, and the 1993 findings do not establish coverage for
0000–2200. Chiron is a separate small-body problem: the existing 13 directed
covariance probes and disagreeing historical models in
[the prior diagnostic](CHIRON_ADAPTIVE_CONVERGENCE_2026-11-30.md) do not
support a validated pre-675 trajectory.

## Local artifacts and verification

`tools/recover_outer_swiss_1993.cjs` accepts explicit local paths, requires a
caller-pinned data-file SHA-256, rejects returned ephemeris fallback flags,
and produces one-second sign brackets. The data file and separately installed
binding remain external. `tools/audit_outer_1993_recovery.py` verifies pinned
local JPL response and local model-report hashes, verifies sample dates,
target centers, grid continuity and signs, and emits all three paired model
brackets with `safe_to_import: false`. It does not choose an exact timestamp,
infer continuous completeness, or write a package dataset. The reproducible
local candidate-report SHA-256 is
`b459f3986e982a9faa2895af710df08aabd048093dbea64ed85001d4f3193eb6`.
Input response files and candidate output remain local; their hashes and
target identities are pinned in the auditor.

```text
node tools/recover_outer_swiss_1993.cjs --backend <absolute-backend-package.json> --ephe-dir <absolute-ephemeris-directory> --mode <swiss-or-de441> --data-sha256 <trusted-sha256> --output <new-report.json>
python tools/audit_outer_1993_recovery.py --help
node --test tools/test_recover_outer_swiss_1993.cjs
python -m unittest discover -s tools -p test_audit_outer_1993_recovery.py -v
```

To integrate these occurrences into npm or PyPI, a release policy must first
choose centers versus barycenters, a time scale, correction conventions and
error/acceptance limits; preserve source and uncertainty metadata; resolve
the remaining historical sources and Chiron gap; and undergo the repository's
scientific review. The current compact event format records exact instants and
does not represent these model-dependent intervals as approved events.
