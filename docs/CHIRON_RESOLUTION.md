# Chiron disagreement analysis for 1.4.0

All 1,562 Chiron rows that failed the [original Swiss comparison](CHIRON.md)
were solved again. Every refined primary root falls inside the published
bracket. Swiss Ephemeris yields a corresponding crossing or speed peak for
every row, at a different time. The evidence supports retaining the stated
JPL SPK model and preserving all 1,562 original Swiss failures. The model
choice matters for consumers who need to reproduce Swiss times.

The [offline summary](evidence/chiron-resolution-1.4.0.json) covers 1,485
aspects, 52 ingresses, 19 solar longitude crossings, five solar latitude
crossings and one speed peak. The [separate Horizons check](evidence/chiron-horizons-1.4.0.json)
reports 1,562 passes after frame alignment for JPL solution #171.
Agreement within a common orbit model cannot establish absolute timing
accuracy, completeness or independent scientific certification.

## Root matching and controls

The source index is zero-based in the original 36,914-row JSONL, identified
by its SHA-256. For each flagged index, the [solver](../tools/chiron_resolution.cjs)
reconstructs the directed residual and searches for the same sense of
crossing. It expands the bracket from the original midpoint in the expected
direction up to 48 hours, rejects angular wraps and bisects to a width
below 0.001 seconds. A direction check uses samples one second on either
side, or 900 seconds for the acceleration zero. The wider search only
identifies counterpart events. The original pass criteria still apply at
the original bracket, with the original five-point stencil for speed.

| Model at the original event | Rows passing | Median absolute time shift | Maximum absolute time shift |
| --- | ---: | ---: | ---: |
| VirgoStars DE441 and Chiron SPK | 1,562 | Within source bracket | Within source bracket |
| Swiss 2.09.03 with SWIEPH | 0 | 2.624 s | 12,106.186 s |
| Swiss with DE441 and Swiss asteroid | 17 | 2.604 s | 12,135.677 s |
| VirgoStars Chiron with Swiss DE441 partner | 1,562 | 0.042 s | 2.126 s |

The final row isolates the effect of replacing Chiron's apparent state.
It reuses the primary result for Chiron. Ingress and speed-peak equations
depend entirely on that body. This control provides no independent test
of those two families.

Of 1,561 angular cases, 190 lack a matching Swiss crossing in the original
window. That window extends 120 seconds on either side of the bracket,
or 600 seconds for lunar points. Midpoint limits remain 1″ and 5″
respectively. The largest time shift occurs at index 25683, a Saturn square.
A Swiss residual of just 0.411″ corresponds to a crossing 12,106 seconds
later because relative motion is slow. For the speed peak at index 36095,
the signed speed difference in magnitude is only 0.000000514 degrees/day,
below the limit of 0.0002. Swiss acceleration changes sign 9,513 seconds
later, outside the 1,800-second half-window.

## What changes with the orbit

The [geometry probe](../tools/chiron_resolution_state.rs) evaluates the
heliocentric SPK at the estimated emission TDB epoch using the primary
geocentric distance divided by the speed of light. Swiss supplies the
geometric ICRS heliocentric vector at that same numerical epoch (flags
139129). Both vectors receive the same DE441 Sun-at-emission minus
Earth-at-reception translation and ERFA `ecm06` mean ecliptic rotation
at reception TT. This measures a geometric offset. Aberration, deflection,
different light-time iterations and apparent-frame effects can contribute
to the remaining difference.

The heliocentric positions differ by up to 9,954 km. For the apparent
Chiron coordinate alone, Swiss DE441 minus primary has RMS 1.247478″.
After subtracting the matched geometric projection, the RMS remainder
is 0.000395″ and its maximum magnitude is 0.000846″. These are angular
diagnostics, including a longitude diagnostic for the peak. They do
not measure acceleration error or correct event times.

In the generated `chiron.jsonl`, `original_jd_tt` is the source midpoint.
Each `*_delta_seconds` is the named model's JD TT minus that midpoint
in seconds. `orbit_projection_arcsec` and `chiron_delta_arcsec` both use
Swiss minus primary, in latitude for latitude crossings and longitude
otherwise. The separation fields use the planar norm of wrapped longitude
and latitude differences, a proximity indicator near the Sun.

All decisions are `retain_primary_model`. A changed pass after the
planetary kernel switch gives `swiss_kernel_sensitive` (17). The failed
peak has `acceleration_model_sensitive` (one). The other 1,544 angular
cases pass after substituting the primary Chiron state and have
`chiron_state_sensitive`. These labels describe measured sensitivity.

## Latitude sampling and apparent turns inside the solar disk

The [six half-cycle checks](evidence/chiron-resolution-latitude-1.4.0.json)
are separate from the 1,562 failures. Starting at each original D1 or R3,
we searched for the first reported latitude-rate reversal at 15-minute
intervals, tightening to one minute within 1° of the Sun. Five original
rate brackets recur. Only index 27594 has an earlier sampled R2, consistent
with the 90-minute probe. The public selection follows the stated three-hour
rule. The evidence field `recommended` holds the finer-grid candidate
for comparison only. No duration filter was applied.

| Original index | Phase | Finer-grid primary rate root, JD TT | Primary positional extremum, JD TT | Swiss rate root, JD TT |
| ---: | --- | ---: | ---: | ---: |
| 23521 | D4 | 2461516.18514458 | 2461516.18513310 | 2461516.18841416 |
| 27594 | R2 | 2469007.30320085 | 2469007.30432175 | 2469007.24859454 |

At both turns the computed position extremum lies outside the rate bracket.
The local extremum search spans 900 seconds either side of the rate zero,
narrows to 0.02 seconds and checks the direction using positions 300 seconds
either side. A null Swiss extremum means that test did not confirm one
locally. A rate solver's numerical precision does not establish physical
timing precision. The original Swiss turn screen uses ten-minute position
slopes one hour either side, so its result can differ from a rate comparison.

The earlier R2 rate bracket is [2469007.3032007315, 2469007.3032009634]
JD TT, about 614 days before the catalog selection. The position maximum
follows by about 97 seconds. Swiss places the rate reversal around 4,718
seconds earlier and fails the original turn screen at both alternate epochs.
The D4 rate result retains its original bracket and passes the original
Swiss turn screen.

At these two rate roots Chiron is projected within 0.08° of the Sun.
In a separate one-minute scan extending one day either side, each provider
shows a pair of reversals in each window. Both pairs disappear in both
providers when solar deflection is disabled. The primary implementation
uses a denominator floor of 10⁻⁶ and a finite-difference half-step of
1/256 day for the deflection rate. An occulted direction is sensitive to
how that model extends inside the solar disk. Treat these turns as
model-dependent diagnostics. They establish neither a visible event nor
a physical limb contact. No finite grid excludes additional reversals.

## Horizons comparison

The [observer replay](../tools/check_chiron_horizons.py) queries the
[JPL file service](https://ssd-api.jpl.nasa.gov/doc/horizons_file.html)
at a geocentric origin (500@399) in TT. The [Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html)
describes the apparent ecliptic coordinates in quantity 31. For comparison
with the catalog, the replay undoes the nominal IAU 1976/1980 ecliptic
rotation and applies [ERFA IAU 2006](https://github.com/liberfa/erfa/blob/master/src/ecm06.c)
with 2000B nutation in longitude. This is a fixed transformation at each
date, with no residual fitting. Nine checks fail in the original frame.
The six true-node aspects use the lunar angular momentum from geocentric
ICRF vectors at the retarded TDB epoch. They have no unrotated comparison.

All 1,561 angular cases cross within the specified windows. The largest
absolute midpoint residual is 0.115064″. The remaining speed peak passes
the 0.0002°/day limit and acceleration reversal at ±1,800 s.
The 15-minute latitude diagnostics near occultation are sampling controls.
They cannot define the physical location of an extremum. The published
catalog and the replay share JPL solution #171 for Chiron. The response
hashes in the [receipt](evidence/chiron-horizons-1.4.0.json) identify the
archived run. Fresh server headers can change, so compare the canonical
table and findings hashes separately. Orbit revisions require a new review.

```sh
python tools/check_chiron_horizons.py generated/chiron.jsonl resolution/horizons resolution/horizons.jsonl resolution/horizons-report.json --fetch
```

Omit `--fetch` for offline replay from the local cache.

## Reproduction

Use the authorized local files and builds in [CHIRON.md](CHIRON.md),
Python 3.12 with NumPy and pyerfa 2.0.1.5, Node 22 and rustc 1.99.1.
Supply the matching VirgoStars-Ephemeris core rlib from the native
binding build with its adjacent dependencies. Input hashes are pinned
in the summary and probes. The Rust probe is built in a temporary
directory. External engines, kernels and raw coordinates stay local.

```sh
node --test tools/test_chiron_resolution.cjs tools/test_generate_chiron.cjs
python tools/chiron_resolution.py --source chiron.jsonl --engine "$VS_NODE" \
  --swiss "$SWISS_NODE" --kernel "$DE441" --spk "$CHIRON_SPK" \
  --core "$VS_CORE_RLIB" --out resolution
```

Use a fresh output directory. The [driver](../tools/chiron_resolution.py)
writes per-row `chiron.jsonl`, `chiron-resolution.json` and `latitude.json`.
The last two correspond to the linked summary and half-cycle checks.
The summary includes the SHA-256 of the per-row file before merging other
evidence. To run one investigation alone, append `--only-holdouts` or
`--only-latitude`.
