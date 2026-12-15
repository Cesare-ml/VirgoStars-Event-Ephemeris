# Solar deflection at three TE02 speed peaks

The three [original Horizons discrepancies](TT_RELEASE_1.1.0.md) have a
reproducible model explanation. They concern the annual TE02 catalog and
are separate from the Chiron and eclipse supplement. **Keep the three
TE02 rows, their signed speeds and `horizons_outside_limits` flags.**
The unmodified Horizons comparisons still fail. The [new diagnostic
report](evidence/solar-peak-resolution-te02.json) records the positive
and negative controls for each row.

## Results

The speed is a numerical derivative of geocentric apparent ecliptic
longitude. Each estimate uses five positions spaced 12 hours apart.
Even when the target center is clear of the Sun at the peak, some of the
other four positions can fall behind the solar disk. The peak then
depends on how the model extends apparent coordinates into an occultation.

| Target and astronomical year | Catalog midpoint, JD TT | Occulted points out of 15 | Independent peak offset, s | Independent absolute speed difference, °/TT day | Raw Horizons absolute difference, °/TT day |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uranus barycenter −3000 | 625475.6425361112 | 3 | +120 to +180 | 0.000009016 | 0.000363764 |
| Mars barycenter −1000 | 1355917.8736608217 | 9 | −600 to −540 | 0.000009740 | 0.000241369 |
| Uranus barycenter 5000 | 3547613.8225059025 | 3 | 0 to +60 | 0.000001602 | 0.000325944 |

The independent implementation passes the original ±1,800 s and
0.0002°/TT day limits in all three cases. Its peak offsets are the
one-minute intervals where the sampled acceleration changes from positive
to negative. This grid is coarser than the subsecond numerical resolution
of the original root search. No physical timing uncertainty can be inferred from these
intervals. In each raw Horizons comparison the acceleration is negative
at both ends of the ±1,800 s window and the speed difference exceeds
the original limit.

## Experiment

1. **Reproduce the original events.** Verify the TE02 manifest and three
   annual shard digests. Match a unique event by target, family and exact
   TT midpoint. Use the original Swiss Ephemeris 2.09.03 wrapper and
   native addon, checking both hashes and returned JPL flags. With the
   original [five-point formula](../tools/event_mvp_scan.cjs), the signed
   speed agrees to within half the stored unit of 10⁻⁹°/TT day. The
   acceleration changes from positive to negative across each stored
   bracket and passes the generator's separate ±12 h sign check.
2. **Reproduce the comparison.** Read the [pinned Earth-center Horizons
   tables](evidence/tt-release-solar-horizons-1.1.0.json) at the three
   midpoints and at ±1,800 s, each with its five-point stencil. Use the
   same airless TT observations of targets 4, 7 and 10. Recompute the
   original speeds, accelerations and error decisions exactly.
   [Horizons quantity 31](https://ssd.jpl.nasa.gov/horizons/manual.html)
   gives apparent ecliptic-of-date longitude and latitude.
3. **Isolate the deflection term.** For each epoch compare the angular
   separation of target and Sun with the angular solar radius, using
   695,700 km and the Horizons Earth–Sun distance. Require the target
   to be farther away than the Sun. The closest sample lies 133″ from
   the limb. Repeat the Swiss calculation with
   [`SEFLG_NOGDEFL`](https://www.astro.com/swisseph/swephprg.htm)
   only at the 15 occulted target positions. Keep the 30 exterior
   positions unchanged. Use absolute target longitudes for derivatives.
   The switched calculation reproduces all three failures, with speed
   differing from Horizons by at most 0.000000346°/TT day.
4. **Control for the frame.** Compare target longitude minus solar
   longitude within each system, wrapping differences at 180°. This
   removes a common longitude offset between the two frames for this
   diagnostic. At the occulted points the absolute residual is at least
   0.4879″ before the switch. Across all 45 points it is at most 0.00817″
   after the switch. This isolates a sensitivity to the treatment of
   occulted rays. The experiment cannot establish the internal algorithm
   used by Horizons.
5. **Check a separate implementation.** Convert TT to geocentric TDB with
   ERFA. Evaluate each stencil at 61 one-minute grid centers with the
   [VirgoStars-Ephemeris apparent direct-obliquity model](https://github.com/Cesare-ml/VirgoStars-Ephemeris/blob/543f33c372fe63b372eb7b18e982b8ce1bec622a/crates/ephemeris-core/src/apparent_ecliptic_of_date.rs).
   Use the same signed longitude differences and the unchanged
   [reference tolerances](../tools/check_event_mvp_reference.py).
   All three calculations share DE441-family data. The independent
   [deflection model](https://github.com/Cesare-ml/VirgoStars-Ephemeris/blob/543f33c372fe63b372eb7b18e982b8ce1bec622a/crates/ephemeris-core/src/light_deflection.rs)
   documents limits near the Sun.

## Replay

The public regression suite uses Python 3.11+ and the checked-in reports.

```sh
python -m unittest discover -s tools -p test_solar_peak_resolution.py -v
```

For the full replay provide the released TE02 directory, the original
development Swiss installation, a local classic DE441 file, the
VirgoStars-Ephemeris Node module with its native addon and the original
Horizons response directory. Use Python with PyERFA 2.0.1.5 and Node.
The command checks the Swiss binaries and kernel file against published
digests and reports the reference module hashes. Returned JPL flags
and file hashes do not independently trace the kernel opened by Swiss.

```sh
python tools/audit_solar_peak_resolution.py \
  --dataset data/event-mvp --kernel /path/to/de441.eph \
  --swiss /path/to/node_modules/swisseph \
  --reference-module /path/to/VirgoStars-Ephemeris/bindings/node/index.js \
  --horizons /path/to/solar-review-1.1.0 --output diagnostic.json
```

The default is offline and requires the original 14 response digests.
For a public replay without the old cache, supply an empty response
directory and add `--refresh-horizons`. This explicitly enables serial
requests to JPL for the same epochs. Response timestamps can change.
The tool records the observed payload hashes and requires the exact digest
of all 153 parsed rows across the three targets, including the original
comparison's conjunction samples. A changed numerical table stops the
replay. The release check used the original cached replies in both modes.

Successful replay establishes the stated numerical classification only
for these three events. The other 372,414 speed peaks are outside this
experiment. The broader [scientific review](RELEASE_1.3.0.md) remains
open, including coverage and physical accuracy. No catalog bytes or
approval flags change.
