# Eclipse reconciliation for the TT supplement

The [reconciliation receipt](evidence/eclipse-resolution-v1.json) binds the
[original eclipse supplement](ECLIPSES.md) to a record-level review. The
review retains all **47,837** maxima and all source identifiers. It
recalculates the solar contacts and changes 11 solar classifications.
The original file and its original Swiss comparison remain unchanged.

## Verdict and scope

The numerical test covers the specified geometry at every **listed**
eclipse. The two implementations must agree on every type, solar
centrality and contact key. Their time differences must be at most
30 seconds for maximum and 180 seconds for every contact, as in the
original comparison. A failed check stops ledger generation.

| Family | Rows checked | Contact instants | Largest maximum difference | Largest contact difference |
| --- | ---: | ---: | ---: | ---: |
| Solar | 23,752 | 108,632 | 0.938 s | 0.01725 s |
| Lunar | 24,085 | 92,920 | 0.886 s | 0.01010 s |

Values above are rounded upward. All listed records pass these limits
under direct recomputation. All 203 original exceptions have individual
decisions. A complete repeat with 14 workers reproduced the ledger and
receipt byte for byte. The shared DE441 kernel, prescribed radii and
atmospheric convention limit this result. A test of two implementations
cannot certify absolute astronomical accuracy or the absence of other
eclipses. Physical limb relief, atmosphere, Earth orientation at remote
epochs, surface visibility and civil time are outside the test.

## Independent inventory search

The [second receipt](evidence/eclipse-resolution-inventory-v1.json)
records a blind test over the full TT interval, astronomical years
−5000 through 5000. The [search worker](../tools/eclipse_resolution_inventory.cjs)
receives the provider and time boundaries only. The
[driver](../tools/eclipse_resolution_inventory.py) loads the original
eclipse times only after both searches have finished.

The worker samples the absolute cosine of the Sun–Moon angle at one-day
intervals. A repeat uses half-day intervals offset by a quarter of a
day. Each local peak starts six progressively narrower parabolic fits
to squared shadow-axis distance. The search rejects lost brackets,
non-convex fits and broken alternation between conjunction and opposition.
The two grids found the same 247,391 successive approaches, spaced
13.89 to 15.62 days apart. Their refined times differed by less than
0.000041 s.

With the checked solar distances above 130 million km and lunar distances
below 500,000 km, the outer shadow radius plus the target radius is
below 11,500 km for both families. At closer approaches the worker
tests outer shadow overlap. A non-positive value at closest approach
triggers a second optimization over ±0.4 day to catch displaced tangencies.

| Family | Approaches | Wide misses | Close misses | Eclipses found on each grid | Largest difference from supplied maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Solar | 123,696 | 95,858 | 4,086 | 23,752 | 0.03475 s |
| Lunar | 123,695 | 95,757 | 3,853 | 24,085 | 0.03863 s |

Both searches independently recovered each listed maximum exactly once.
The closest excluded approaches missed by about 0.831 km for the Sun
and 0.254 km for the Moon. The inventory test uses a different peak
estimator from the record-level test, explaining the different residuals.
This is numerical evidence of inventory completeness under the chosen
model. Both grids share the same position provider and geometric tests.

## Why the solar results changed

The old contact solver iterated surface points. When the umbral radius
was small, the surface normal could overshoot the tangent point. In that
case the best point visited could leave a positive gap even at a genuine
intersection. The new [Rust solver](../tools/eclipse_resolution.rs)
works with projected normals. It uses the original pinned VirgoStars
provider for the revised times. The independent [JavaScript solver](../tools/eclipse_resolution.cjs)
uses direct apparent Sun and Moon vectors at JD TT through a local
Swiss JPL adapter. It checks the provider flags on each position and
does not call an eclipse search routine.

Both use the WGS84 ellipsoid and the original radii. Let `u` be the
unit vector from Moon to Sun, `w` the closest point of the axis to
the geocentre and `r − k z` a cone radius at axial coordinate `z`.
For a unit transverse normal `n`, the support distance on the ellipsoid
in direction `g = n − k u` is
`h(g) = sqrt(a² |g|² − (a² − b²) g_z²)`.
An outside axis is at contact when the maximum over `n` of
`n · w − h(g) − r` reaches zero. The two inner cones are considered
separately. Rust removes the isotropic part of the projected support
point before iterating the normal. It checks convergence and intersects
the central line with the ellipsoid by solving a quadratic.
JavaScript brackets the angular derivative of the support gap about
`w` and independently finds the central tangencies. Near the limb
the support derivative is bounded by 44 km, placing the maximizing
angle within 0.1 radian for axis offsets above 500 km.

The earlier hybrid test sampled the central line 0.1728 s inside each
endpoint and at maximum. Four brief annular phases ended within that
boundary offset. Another total phase occurred between samples. The new
test evaluates the signed distance from the apex at each exact limb and
searches the maximum distance on the sunward branch between them.
A sign change identifies a hybrid.

| Original kind | Revised kind | Rows | Zero-based source indices |
| --- | --- | ---: | --- |
| Partial | Annular | 3 | 10543, 11326, 25603 |
| Partial | Total | 3 | 13131, 19518, 28193 |
| Total | Hybrid | 4 | 24217, 24306, 31011, 39342 |
| Annular | Hybrid | 1 | 33360 |

Six grazing non-central cases gain a pair of umbral contacts each.
Of 30,726 pre-existing umbral instants, 20,822 moved by over one second
and 195 by over 30 seconds. The largest change was 157.204 seconds.
Outer penumbral times moved by at most 5.284 seconds and central
contacts by less than 0.000041 seconds. Recomputing the full solar
population avoids selecting corrections by their agreement with a catalog.

## Separate comparisons

The global Swiss search is retained as a distinct check. Direct
recomputation resolves a record's geometry under the specified model.
A catalog discrepancy can still be present.

| Original Swiss search result | Revised Swiss search result | Rows |
| --- | --- | ---: |
| Within limits | Within limits | 47,626 |
| Outside limits | Within limits | 4 |
| Within limits | Outside limits | 8 |
| Outside limits | Outside limits | 199 |

There are now **207** Swiss search exceptions, 111 solar and 96 lunar.
This includes 74 lunar records absent from that search. The
[original replay](evidence/eclipse-global-tt-v1.json) found the same
omissions in both directions. All 74 agree in type with the
[NASA lunar catalog](https://eclipse.gsfc.nasa.gov/LEcat5/LEcatalog.html)
and the largest difference in maximum is below 3.252 seconds. The cause
of the search discrepancy is unresolved.

The additional independent catalog comparison uses all 100 century
tables by Fred Espenak and Jean Meeus (NASA GSFC) from astronomical
year −1999 through 3000. It compares dynamical-time peaks and kinds
using the [original matching rules](ECLIPSES.md#independent-nasa-comparison).

| Family | NASA | Local | Common | Different types | Largest difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Solar](https://eclipse.gsfc.nasa.gov/SEcat5/SEcatalog.html) | 11,898 | 11,898 | 11,897 | 66 | 358.47 s |
| [Lunar](https://eclipse.gsfc.nasa.gov/LEcat5/LEcatalog.html) | 12,064 | 12,069 | 12,064 | 5 | 353.59 s |

Seven of the eleven changed kinds have NASA matches. NASA agrees with
five revised kinds. It lists partial for index 19518 and annular for
33360. NASA has one solar entry missing locally. The Swiss search
has two lunar entries missing locally. Both direct position methods
optimized outer overlap near all three maxima. The solar case missed
by about 11.655 km and the lunar cases by 0.536 and 0.408 km. No
addition is supported by this geometry. The one local solar and five
local lunar events missing from NASA passed the same direct tests as
the other records.

## Evidence fields

Each line is keyed by the zero-based `source_index` in the exact source
file named by SHA-256. A `corrected` solar entry has a `replacement`
map with the complete revised contacts, kind and revised Swiss search
flag. A `confirmed` lunar entry retains all original values. Neither
decision changes a maximum. The original and revised search flags,
failure reasons and the nullable NASA type agreement remain separate.
A null NASA result includes absence from that catalog and dates outside
its span.

The timing residuals compare the selected version with the independent
direct solution. The original contact residual only covers common keys.
Missing keys are recorded separately. A positive `phase_margin_km`
indicates overlap. The signed value is evaluated at maximum or, within
50 km of a missed or grazing phase, after optimizing that phase. Deep
interior solar offsets below 500 km use a conservative bound for the
sign. The smallest absolute solar margin was about **2.67 metres**,
small enough for changes of physical convention to matter. The largest
unrounded lunar magnitude difference was below 4 × 10⁻⁸ lunar diameters.
It rounds to zero at the receipt's six decimal places. The magnitudes
are diagnostic and have no independent physical accuracy threshold.

## Reproduce

Use the development inputs listed in [ECLIPSES.md](ECLIPSES.md#reproduce),
including the pinned direct-position adapter and the complete local
GSFC cache. Use a new ledger path outside the repository and a new
report path. The Python entry point checks the source, engine, kernel,
provider and catalog digests. The tools require no network connection
during verification.

```powershell
python tools/eclipse_resolution.py --source $originalJsonl --engine $localEngine --kernel $kernel --backend $backend --jobs 14 --nasa $nasaCache --output $newLedger --report $newReport
python tools/eclipse_resolution_inventory.py --source $originalJsonl --kernel $kernel --backend $backend --jobs 14 --report $newInventoryReport
python -m unittest discover -s tools -p test_eclipse_resolution.py -v
node --test tools/test_eclipse_resolution.cjs tools/test_eclipse_resolution_inventory.cjs
rustfmt --edition 2021 --check tools/eclipse_resolution.rs
```

The [driver](../tools/eclipse_resolution.py) builds temporary development
executables. No kernels, raw reference files or scientific solver
dependencies enter the offline reader.
