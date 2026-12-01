# TT MVP 1.0.0 reference follow-up

The reviewed snapshot joins 4,407,492 aspect brackets and 1,167,911 other
event brackets for astronomical Gregorian years 0000–2200. Both manifest
digests remain identical to those from the completed local generation.

## Antipodal node ingress

The two reported records have one TT bracket at JD
1721371.7077253473–1721371.7077329862, with retrograde crossings at 270°
and 90°. The first comparison used the physical ecliptic pole from the
long-term precession pole fit. The production convention builds the
ecliptic from the equator of date and the separate Vondrák obliquity
series. The obliquities differ by 0.20595 arcseconds near this event. The
angle between the two low-inclination orbital planes amplifies this
difference in the derived node longitude.

The reference now rotates the geocentric inertial lunar state with
Vondrák's equator and direct obliquity and applies the IAU 2006/2000A
longitude nutation. Evaluation at the retarded lunar epoch and all
acceptance tolerances are preserved. The midpoint residual is about
0.001 arcseconds for each of the two ingress records. Independently
returned Earth-centered geometric Horizons Moon states in ICRF also
bracket both nodes at reception within the original ±600-second window.
The geometric-state control differs from the retarded reference by
approximately the lunar light time. [Vondrák, Capitaine & Wallace (2011)](https://doi.org/10.1051/0004-6361/201117274)

With the corrected reference, all **485** sampled event records and
**3,462** sampled aspect records are within their original margins.
The five solar reviews are resolved below. The USNO check of 50 primary
lunar phases in 2024 again found a maximum absolute offset of 39.83
seconds against the minute-rounded table. [USNO phases](https://aa.usno.navy.mil/api/moon/phases/year?year=2024)

## Solar conjunctions

For the five D1 cases, Horizons observer-center longitudes confirm
a sign change between the two TT epochs five seconds either side of
the original bracket midpoint. The comparison uses the Earth
geocenter, airless apparent ecliptic of date, the Sun, DE441 Uranus
and Neptune barycenters and the Venus center. Clearance refers to
the target center and the nominal solar limb using 695,700 km.
[Horizons API conventions](https://ssd-api.jpl.nasa.gov/doc/horizons.html)

| Body | Bracket midpoint JD TT | Limb clearance | Center geometry |
| --- | ---: | ---: | --- |
| Uranus | 1881935.444583739 | −46.39″ | Behind the solar disk |
| Neptune | 1881967.218837616 | −744.40″ | Behind the solar disk |
| Uranus | 2460443.885127894 | +2.12″ | Outside the nominal limb |
| Venus | 2460466.149028588 | −732.93″ | Behind the solar disk |
| Uranus | 2524764.575450694 | −270.23″ | Behind the solar disk |

Each is an apparent-longitude equality. The geometric classification
documents the relation to the solar disk at that instant. The dataset
continues to expose its numerical review flags and keeps coverage
certification separate from archive integrity and release stability.
The [derived evidence](evidence/tt-mvp-reference-followup-2026-12-01.json)
identifies the exact manifest, reference reports and Horizons responses.

## Reproduce the review

Run the two existing reference checkers using the same datasets, DE441
file, VirgoStars reference binding and ERFA environment. For Horizons
observer tables use CENTER 500@399, QUANTITIES 20,31, TIME_TYPE TT,
TLIST_TYPE JD, CSV output and airless positions. Submit the five
midpoints and offsets −120, −30, −5, 0, 5, 30 and 120 seconds for targets
10, 7, 8 and 299 at their applicable epochs. For the lunar state
control use the same center, target 301, vectors in ICRF, KM-D, no
corrections and TDB epochs for the node samples. Keep one request at
a time under the Horizons fair-use terms. Run
tools/audit_event_mvp_holdouts.py with those response files and the
original and corrected reference reports to regenerate the evidence.
