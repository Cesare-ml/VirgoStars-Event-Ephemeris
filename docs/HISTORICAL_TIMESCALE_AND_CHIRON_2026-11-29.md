# Historical time-scale and Chiron model diagnostics

For a later conditional 1970–2025 wall-clock investigation and a post-hoc
Horizons control, see [the Rome fold diagnostic](HISTORICAL_WALL_TIME_FOLDS_2026-12-01.md).

## Reproducing the Sun–Moon discrepancies

The 23 first-of-century conjunction samples and source hashes from
[the historical comparison](HISTORICAL_COLLECTION_AND_MIRIADE_2026-11-29.md)
were investigated using the local, separately installed Swiss Ephemeris
2.09.03 and the owner's classic `de441.eph` file. The installed engine's
`SWIEPH | SPEED` output was checked against explicit `swe_calc` replay at
the same local model's TT; the 23 Sun–Moon residuals matched exactly at the
printed calculation precision. This is a local same-engine replay, not proof
that every historical file used that engine, its current files or its ΔT.

At the same numerical sample epoch, JPL Horizons quantity 30 reports TDB−UT
and quantity 31 reports airless apparent geocentric ecliptic-of-date
longitude. For historical epochs JPL's UT is UT1; for modern/future epochs
its documented output uses UTC or an extrapolation. Swiss `swe_deltat`
reports TT−UT under its local model. The computation below uses Horizons'
TDB−UT value as an **approximation** to TT−UT; TDB−TT has not been removed.
For dates before 1962, Horizons says its historical model does not maintain
the sub-0.002-second periodic TT/TDB distinction. The UTC/UT1 distinction,
future leap-second assumptions, and the source dates' actual meaning remain
part of the uncertainty. See [JPL's time-scale description](https://ssd.jpl.nasa.gov/horizons/manual.html#longterm).

| Sample year | Horizons minus Swiss ΔT | Horizons residual | Swiss, own ΔT | Swiss, Horizons ΔT | DE441, Horizons ΔT |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0000 | −75.284 s | −61.679″ | −1.873″ | −38.162″ | −61.675″ |
| 0900 | +196.281 s | +108.608″ | −1.280″ | +112.730″ | +108.608″ |
| 2200 | −93.854 s | −56.470″ | −0.418″ | −56.530″ | −56.469″ |

Each residual is Moon longitude minus Sun longitude at the **recorded**
numeric timestamp, not an event-time error. The `DE441` column uses
`JPLEPH | SPEED` in the same Swiss binding with the local classic DE441
file, checking that JPLEPH was returned; it is not a separate implementation
of the original event generator. At year 0900, changing the time offset
from Swiss's to Horizons' changes the local Swiss residual by about +114.011″;
changing its selected ephemeris to DE441 then changes it by about −4.122″.
The resulting residual and Horizons differ by approximately −0.00046″.

Across all 23 selected samples, the maximum absolute difference between
Horizons and the local DE441 comparison is **0.005719″** after the stated
time alignment. This helps explain the observed sample differences; it does
not validate all timestamps, bodies, aspects or data coverage. Both sides
use DE441, so this comparison is not independent confirmation of DE441.
The SWIEPH source files' exact historical identity is not authenticated, so
the model-dependent difference is **not** assigned to a particular kernel.
No dates are silently shifted and no mass correction is inferred from these
23 samples.

The plan, Sun response and new Moon/ΔT response hashes are pinned in
`tools/compare_historical_ephemerides.cjs`; the Moon response SHA-256 is
`225e664d02317751ec2a1bf39f521a9965b07b8a717c6d21c2012b228d042fef`.
The local DE441 file has SHA-256
`476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da`.
The reproducible diagnostic report SHA-256 is
`6c0b5df1e5a37fc0868deec3f22529733cee6a6e12654aa53856c47a943b86e4`.
It includes the per-sample values and remains local. The tool authenticates
the supplied DE441 bytes, requires the installed binding to report the
requested ephemeris flags, and makes no network requests:

```powershell
node tools/compare_historical_ephemerides.cjs `
  --plan <pinned-plan.json> --sun <pinned-sun.json> --moon <pinned-moon-deltat.json> `
  --backend <absolute-backend-module-path> --ephe-dir <absolute-ephemeris-directory> `
  --jpl-sha256 <trusted-de441-sha256> --output <new-report.json>
node --test tools/test_compare_historical_ephemerides.cjs
```

## Additional Chiron checks

Using the same Miriade request settings and local Swiss TT controls described
in the [earlier investigation](HISTORICAL_COLLECTION_AND_MIRIADE_2026-11-29.md),
additional point comparisons yield:

| TT year | Miriade ASTORB − MPCORB | Miriade ASTORB − Swiss |
| --- | ---: | ---: |
| 0700 | +2.278448° | +2.588482° |
| 1000 | −40.74774″ | −43.60791″ |
| 1700 | −9.76063″ | −8.91216″ |

At 1700-01-01 TT, separate JPL Horizons `2060;` solution JPL#171 returned an
airless apparent ecliptic-of-date longitude. Miriade ASTORB, MPCORB and
Swiss differed from it by −2.52292″, +7.23771″ and +6.38924″ respectively.
JPL reported a formal 3-sigma **sky-plane ellipse semimajor axis** of
3.652″; that quantity is not directly an ecliptic-longitude or event-time
uncertainty. The fits share observations and may share model inputs; the
different ephemeris, frame and correction conventions still need review.
These single-epoch diagnostics show increasing model disagreement toward
the ancient era but do not identify a correct trajectory or give a
probabilistic confidence interval. The service's MPCORB orbital-period
metadata discrepancy recorded previously remains unresolved.

The eight locally retained inputs and hashes are pinned in
`tools/audit_miriade_chiron_epochs.py`; its offline output SHA-256 is
`637b7598f25011719ba364234d385ca14bd03c4eeb0ad4e274400df79f8bec73`.
The output is explicitly unreviewed and no pre-675 Chiron events were created.

## Package feasibility

An offline streaming ZIP/DEFLATE level-6 measurement read and rehashed all
2,548 local sources against the pinned manifest; it retained no archive or
event data. Their total was **2,913,874,409 bytes uncompressed** and the
resulting ZIP stream was **369,826,506 bytes**, excluding package code and
metadata. This measures a straightforward raw-file representation, not a
compact purpose-built format or the actual size of a future wheel/tarball.

The existing wheel policy has a 128 MiB uncompressed-total ceiling and
deliberately excludes datasets. [PyPI's default individual file limit](https://docs.pypi.org/project-management/storage-limits/)
is 100 MB for a personal project unless a project has a higher limit. A
compact, independently validated aspect format or appropriately designed
shards, provenance/coverage metadata, platform packaging and installed
consumer tests are needed before data can be integrated into distributable
packages. No dataset was included in a package or published by this work.

### Compact projection feasibility — 2026-11-30

As a size experiment, `tools/estimate_compact_aspects.py` authenticated all
2,548 sources again through the Rust-backed Python reader and streamed each
record as a 19-byte little-endian tuple: signed microsecond timestamp,
16-bit source ordinal, 32-bit source row, 16-bit source occurrence, and
8-bit identifiers for each body and aspect. The explicit 15-body and five-
aspect codebooks are in the tool; out-of-range or unknown values fail.
The tool discards the compressed bytes and writes only a size report.

All **4,623,698 source occurrences** occupied **87,850,262 projected bytes**
and **37,426,808 gzip bytes** in this experiment. The projected raw stream
SHA-256 was `548a83d83d493d749ba6da2e3b26d961b39ff0ae608939b57faf79983ec4ce13`;
the local size-report SHA-256 was
`0fb59209f752abf395de87c815fefec06c56682dbf158958f8402edaaec4dc9b`.
This is encouraging for packaging but is **not a dataset format or a
wheel-size claim**: it excludes a header, body catalog, source hash table,
orb windows, provenance sidecar, coverage metadata, query index, native
bindings and package overhead. The source ordinal and occurrence alone do
not make original source rows available to an installed consumer. A defined
format, safe reader, round-trip tests and scientific review are still needed.

```powershell
python tools/estimate_compact_aspects.py --manifest <pinned-local-manifest.json> `
  --sha256 e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb `
  --output <new-local-size-report.json>
python tools/test_estimate_compact_aspects.py
```
