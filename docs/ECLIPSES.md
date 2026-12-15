# Global eclipse supplement

The supplement contains **23,752 solar** and **24,085 lunar** eclipse
candidates with maxima in astronomical years −5000 through 5000. It uses
Julian Date TT. The [comparison receipt](evidence/eclipse-global-tt-v1.json)
records inputs and aggregate checks. Accuracy, completeness and suitability
for direct import remain unverified. For even sample sizes, the receipt
uses the upper median. The 95th percentile uses the nearest-rank method.

## Reading an event

The bracket fields `start_jd_tt` and `end_jd_tt` both contain the estimated
instant of greatest eclipse. Equal endpoints denote a point estimate with
unknown physical error. Each key in `contacts_jd_tt` has the suffix
`_begin` or `_end`. Absent phases omit both fields. Times refer to the
entire Earth. They give no local visibility or safety guidance.

| Family | Kind | Contacts | Other fields |
| --- | --- | --- | --- |
| `solar_eclipse` (Sun) | `partial`, `annular`, `total`, `hybrid` | `partial` for the outer penumbra, `umbral` for the umbra or antumbra, `central` for the axis | `central` is true if the axis meets Earth. No solar magnitude is supplied. |
| `lunar_eclipse` (Moon) | `penumbral`, `partial`, `total` | `penumbral`, `partial`, `total` | `penumbral_magnitude` and `umbral_magnitude` are fractions of a lunar diameter. Umbral magnitude is clipped at zero. Values above one are possible. |

The Boolean `reference_within_limits` reports a specific Swiss comparison.
A true result requires a unique match within one day, the same kind,
solar centrality if applicable, the same contact keys, a maximum within
30 seconds and all common contacts within 180 seconds. These are comparison
thresholds for this release. They do not bound physical errors. The solver
preserves the original values even when the comparison fails.

## Calculation

[The development scanner](../tools/eclipse_scan.rs) uses the pure geometry
routines in [VirgoStars-Ephemeris at a874eab](https://github.com/Cesare-ml/VirgoStars-Ephemeris/tree/a874eab967aa50b63879397c2212d330b60c855b/crates/ephemeris-core/src).
It drives the independent time variable of those routines directly in
TT, including the fields named `*_ut` internally. It does not call the
civil-time or UT facade. The provider converts TT to approximate TDB
by inverting its leading periodic term and uses the pinned classic DE441
kernel. Geocentric apparent vectors include light time, solar deflection
where applicable, annual aberration, IAU frame bias, long-term Vondrák
precession and extrapolated nutation. The orientation model has limited
validation at remote dates.

The solar solver uses WGS84 and minimizes shadow-axis distance to Earth's
center. Hybrid classification samples the central line, so a short change
of phase can be ambiguous. The lunar solver minimizes distance to Earth's
shadow axis with a spherical Earth radius of 6378.14 / 0.99 km, lunar
radius 1738.15 km and solar radius 696000 km. A different atmospheric or
limb convention can change marginal events and contact times. Near coincident
solar roots are preserved even when adjacent contacts differ in reverse
order by a fraction of a millisecond. Validation allows 2×10⁻⁹ day for
numerical nesting while requiring each pair to enclose the maximum.

The main search works in 50-year partitions and keeps maxima in half-open
intervals. The final partition runs backward to stay inside the provider's
orientation range. A second backward scan agreed in kinds and counts, with
a maximum time difference below 0.053 s. That last partition has the same
direction on both passes. Both runs share the same algorithms and kernel.

## Comparison results

[Swiss Ephemeris comparison](../tools/eclipse_reference.cjs) used local
version 2.09.03, requested JPL data, and converted each returned UT instant
with the reference's own ΔT. Direct Sun and Moon calls at every reference
maximum returned JPL flags. The global search functions themselves expose
eclipse types, so kernel use on every internal call is not independently
verified. Both calculations use DE441.

| Family | Local | Swiss | Matched maxima | Within limits | Flagged local |
| --- | ---: | ---: | ---: | ---: | ---: |
| Solar | 23,752 | 23,752 | 23,752 | 23,645 | 107 |
| Lunar | 24,085 | 24,013 | 24,011 | 23,989 | 96 |

All 74 unmatched local lunar eclipses were also absent in both directions
when Swiss searches began five days from their estimated maxima. Direct
Swiss JPL positions at these TT maxima yielded the local types under the
specified shadow convention. All 74 appear in the NASA catalog with the
same types and absolute time differences below 3.252 s. The cause of
the search discrepancy remains unresolved. Another 19 lunar maxima
differ from Swiss by over 30 s, with a largest difference of 8166.74 s.
All 19 agree with NASA in type and to within 3.254 s of maximum.
The two Swiss-only penumbral
cases fall outside that NASA catalog. At their reported maxima the direct
Swiss positions imply misses of 0.536 and 0.408 km under the local shadow
model. No events were inserted from the reference.

### Independent NASA comparison

Eclipse Predictions by Fred Espenak and Jean Meeus (NASA's GSFC).
The [solar](https://eclipse.gsfc.nasa.gov/SEcat5/SEcatalog.html) and
[lunar](https://eclipse.gsfc.nasa.gov/LEcat5/LEcatalog.html) catalogs use
VSOP87 and ELP-2000/82. The comparison checks all 100 century tables,
using astronomical year numbering, Julian dates before 1582-10-15 and
Gregorian dates thereafter. It matches dynamical-time maxima within one
day for years −1999 through 3000. No NASA rows are distributed.

| Family | NASA | Local | Matched | Different type among matches | Largest absolute difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Solar | 11,898 | 11,898 | 11,897 | 69 | 358.47 s |
| Lunar | 12,064 | 12,069 | 12,064 | 5 | 353.59 s |

The unmatched solar events are partial eclipses, one per catalog. Of 69
solar type differences, 62 involve hybrid classifications. The five
additional local lunar records are penumbral. These comparisons concern
maxima and kinds only. They leave the contact and magnitude models open
for further review. The NASA results do not alter the Swiss-specific flag.

## Reproduce

Use Python 3.12+, Rust and Node with locally authorized development inputs.
The first command optionally caches public GSFC tables in a separate
directory. Omit it and the `--nasa` argument for an offline run without
the additional NASA comparison. The generator needs a new output directory
outside Git, a clean pinned engine source tree, classic `de441.eph`, and
an absolute path to the development backend package.json resolving the
installed Swiss binding.

```powershell
python tools/eclipse_nasa.py $nasaCache
python tools/generate_eclipses.py --engine $localEngine --kernel $kernel --backend $backend --jobs 14 --output $newOutput --nasa $nasaCache
python -m unittest discover -s tools -p test_generate_eclipses.py -v
rustfmt --edition 2021 --check tools/eclipse_scan.rs
node --check tools/eclipse_reference.cjs
```

The [generator](../tools/generate_eclipses.py) checks the source tree ID
and kernel SHA-256, compiles in a temporary directory, validates both scans
and writes `eclipses.jsonl` plus `eclipse-audit.json`. Compare the hashes in
the receipt. Each NASA pages digest is SHA-256 over the concatenated raw
SHA-256 digests of the 50 HTML documents in century order. Provider
binaries, the kernel, raw reference data and comparison tools are outside
the offline reader.
