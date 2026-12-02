# TT catalog 1.1.0: release review

## Scope and scientific status

The 1.1.0 candidate contains 20,025,615 aspects and 6,473,823 other
events in astronomical years −5000 through 5000 inclusive. It excludes
Chiron. The event manifest SHA-256 is
`793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377`;
its linked aspect manifest SHA-256 is
`49268c1a8dc8a2414c40628452eb84c5963c95af558564ac79f98b30abcd951b`.
The [machine-readable evidence](evidence/tt-release-ancient-1.1.0.json)
records counts, source hashes and review flags. The data are generated
with the development provider and DE441 under the conventions in the
[TT event guide](TT_EVENT_MVP.md). DE441 is not distributed in the packages.

All three manifest flags `accuracy_verified`, `coverage_certified` and
`safe_to_import` remain `false`. Opening the candidate requires an explicit
`allow_unreviewed=True` in Python or `allowUnreviewed: true` in Node.
The year interval describes included shards, not a certificate that every
physical event has been detected. Numerical and physical uncertainties
increase away from well-observed epochs. These files are model-derived TT
event brackets, not historical UTC or civil dates.

The generator defines longitudinal speed peaks using a five-point derivative
of geocentric apparent ecliptic-of-date longitude at 12-hour intervals.
Speeds are in degrees per TT day. The earlier stratified comparison passed
3,465 aspect and 680 other-event samples using independently implemented
calculations with the **same DE441 input**. Of the 680, eight carried a
solar-review flag. A separate 50-event USNO 2024 lunar-phase check had a
maximum difference of 39.83 seconds against minute-resolution times. These
checks do not establish precision for every body, year or event family.

## Additional JPL Horizons solar review

The eight flagged event samples were compared to JPL Horizons geocentric,
airless apparent observer longitudes and latitudes of date, at Julian Date
TT. Mars and Uranus use barycenter targets 4 and 7; Venus and the Sun use
targets 299 and 10. Five sampled solar conjunctions pass both the ±120 s
sign-crossing and the one-arcsecond midpoint checks. All three sampled speed
peaks fail at least one of the original limits of ±30 minutes for the peak
and 0.0002 degrees per day for the speed.

| Body | Midpoint JD TT | Absolute speed difference, degrees/TT day |
| --- | ---: | ---: |
| Uranus barycenter | 625475.6425361112 | 0.000363764 |
| Mars barycenter | 1355917.8736608217 | 0.000241369 |
| Uranus barycenter | 3547613.8225059025 | 0.000325944 |

The Horizons finite-difference acceleration at 30 minutes on both sides
has the same negative sign for each of these three cases and therefore does
not confirm a local maximum in that window. In each case at least one
12-hour stencil position projects inside the Sun's apparent disk. The
sampled longitude differences vary substantially across the solar limb;
the contribution of the different apparent-position models has not been
fully isolated. A near-solar difference is therefore an observed limitation,
not a validated correction. The event rows do not carry a per-row solar
flag for speed peaks, and other events of that family have not all been
checked against Horizons.

The [solar review evidence](evidence/tt-release-solar-horizons-1.1.0.json)
contains the sample results and SHA-256 digests of the Horizons responses.
`tools/audit_ancient_solar_holdouts.py` repeats the query from the pinned
event-reference report and exits with status 2 while discrepancies remain.
JPL Horizons is a separate calculation service; it and the original
comparison still share DE441-family model input and cannot independently
prove the historical physical positions.

## Packaging

The npm archive embeds the two linked datasets. Python installs the native
reader plus the exact 1.1.0 ancient and modern data-wheel dependencies.
These split the annual files at year zero and install into the same package
directory. They are authenticated against the manifests by the build
tool and by `verify_all()` in the installed reader. No network download or
external ephemeris kernel is needed at runtime. The published binary target
is Windows x64; other platforms can build the native Python extension from
source with a supported Rust toolchain. The datasets are licensed CC BY 4.0
with attribution to VirgoStars, as specified in [LICENSE-DATA.md](../LICENSE-DATA.md).
