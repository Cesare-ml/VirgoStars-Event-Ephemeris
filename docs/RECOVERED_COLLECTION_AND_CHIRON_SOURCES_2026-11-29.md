# Local recovered aspect collection and Chiron source search

## Recovered collection

On 2026-11-29 a local, offline integration combined the owner's 347-file
Chiron candidate inventory for 0676–0799 and 1627–1849 with separately
recovered multi-body candidate files for astronomical years 0000, 1919 and
2018. `tools/verify_recovered_collection.py` authenticates the inventory
against a separately supplied digest, opens every source through the existing
Rust-backed Python API with its expected SHA-256, checks the expected count
and half-open Gregorian year boundaries, and queries the combined collection
to compare every recorded source occurrence with the per-file totals.
It does not assume coverage from a filename or deduplicate near timestamps.

The local run checked **350 files and 67,448 recorded occurrences**; exact-key
grouping also returned 67,448 records. A separate Node native-binding pass
reopened the same 350 files and matched each of the 350 annual counts and
grouped totals. The three extra source counts were 2,016 (0000), 2,229 (1919)
and 2,191 (2018). The local manifest has SHA-256
`7316f9177c43b2721bf2da17ff977b65cfae5dcab118da05fc8ba8d1c46a89a5`.
It contains machine-specific absolute paths and observed hashes; the files
remain local, are not bundled in a package, and are not a release dataset.
The collection deliberately does not include the 2,198 historical annual
files and does not imply the remaining years have been integrated.

The original source timestamps have no verified time scale or offset. For
this structural test only, the caller explicitly assumes UTC/POSIX signed
microseconds; astronomical year 0000 uses the proleptic Gregorian calendar.
Each grouped event traces back to its staged source digest and row/occurrence;
the staged source retains its own prior provenance metadata. Generator
revisions differ, external kernel identity is not fully authenticated,
near-duplicates, missing roots, event-time uncertainty, point conventions,
and scientific completeness remain unresolved. Neither structural checks nor
the prior selected Horizons samples establish a usable accuracy bound.

To reproduce with the Rust-backed Python binding built and installed locally:

```powershell
python tools/verify_recovered_collection.py --inventory <inventory.json> `
  --inventory-sha256 <independently-recorded-sha256> `
  --extra 0 <year-0000.json> <sha256> 2016 `
  --extra 1919 <year-1919.json> <sha256> 2229 `
  --extra 2018 <year-2018.json> <sha256> 2191 `
  --output <new-local-manifest.json>
python tools/test_verify_recovered_collection.py
```

The inventory digest was `f9f5033f440b4b7ddf148b5c25bc59a3b2815452e33f342eef57bc59a8202140`;
the extra digests in the order shown were
`8ba605ddf5f4f800f21d8bbb1283b97db34d606d8aa8798e0244d4854c9dab33`,
`b6b3f1c2a0bbee71c26e247960dcfb4e0df0a737dc4466f1d3ce7408b829412e`, and
`fc4df2d3a70c45caa8d24a957d14c89a48753c169d9a15ef20b0649be40e9c7b`.
After independently checking the manifest's digest, its `sources` entries
can be passed as `(path, sha256)` pairs to `LegacyAspectCollection.open(...,
assume_utc_posix=True)` or as `{path, sha256}` objects to the corresponding
Node constructor. The collection checks each file again. An absent event
is not evidence that no event occurred.

## Search for a pre-675 Chiron source

NASA/JPL Horizons is a separately operated candidate reference. On 2026-11-29,
the Horizons API was queried for minor planet `2060;`, solution `JPL#171`,
at Julian dates corresponding to Gregorian January 1 in years 0000, 0001,
0200, 0400, 0600, 0674, 0675 and 0700. With `TIME_TYPE=UT`, `TLIST_TYPE=JD`,
`CENTER=500@399`, observer quantities `31,36,37`, Gregorian output and airless
apparent coordinates, each request returned **no ephemeris before
1599-DEC-10 23:58:09.4470 UT**. A control request at JD 2341972.5
(1700-01-01 UT) returned a table, so the negative results were not merely
the early-calendar input parser rejecting a date string. The reported limit
is specific to these requests and current service data. The [Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html#longterm)
states that normal asteroid integrations are restricted to 1600–2500.

For reproducibility, the year-0000 error response SHA-256 is
`4ca901a7404233bb28e0f0ddd22daaa0f86b9d40e2f5ec0a5ee4ebe559355f7a`,
the 0674 error is
`da281e6ec1711eaf80cd43c6e737add247b95a5817d404e6c7abb710959016a0`,
and the 1700 control is
`3301fe9f98e1fab77b37f8380935a96b21ef92519130d7c73e917cf6609f8492`.
The source responses were retained locally; no external ephemeris code or
kernels are distributed. Earlier ISO calendar requests were rejected by the
date parser and are **not** evidence of unavailable ephemerides.

An independent service, the [Paris Observatory NIMA Chiron orbit page](https://lesia.obspm.fr/lucky-star/obj.php?p=1075),
lists a fitted orbit, observations and a separate NIMAv16 SPK file. A local
download of the linked 128,000-byte file had SHA-256
`d6d70a06fa43ee615170fafd0cd7314f960428fbe6bb001929a19c61cd73be5e`.
`jplephem` 2.24 identified one SPK type-3 segment with center Sun `10`,
target `20002060`, and TDB JD 2456283.5–2463603.5 (2012-12-22 to
2033-01-06). The separately linked [NIMAv18](https://lesia.obspm.fr/lucky-star/obj.php?p=1459)
file, also 128,000 bytes, had SHA-256
`500dfcc5ade438eec7fb51f3f100a202b599c4d4eedc418b5e16912c642559e2`
and the same center, target and segment type over TDB JD 2457378.5–2464698.5
(2015-12-22 to 2036-01-06). Neither inspected file covers pre-675 dates;
other versions were not inspected. The SPKs were used only for local metadata
inspection and are not included or redistributed.
Swiss Ephemeris' own [documentation](https://www.astro.com/swisseph/swisseph.htm)
limits its published Chiron solution to 675–4650 and describes sensitivity
around a Saturn encounter near 720. This is not proof that every possible
alternative model fails. No suitable verified pre-675 reference was found,
so that gap remains explicit rather than being filled with extrapolated data.

## Exploratory JPL formal uncertainties for existing samples

A separate JPL request reused the 20 candidate timestamps and `JPL#171`
solution from [the previous exploratory comparison](CHIRON_HORIZONS_SAMPLES_2026-11-29.md),
adding observer quantities 36 and 37. The formal 3-sigma **sky-plane ellipse
semimajor axes** range from **0.367 to 1.781 arcseconds** at those 20 dates
in 1627–1849. These values are neither ecliptic-longitude errors nor event-time
uncertainties, and are not acceptance tolerances. JPL [warns](https://ssd.jpl.nasa.gov/horizons/manual.html#statistical)
that linearized formal uncertainty can be optimistic far from the orbit epoch
and near encounters. Shared model inputs, correction differences, unknown
source time scale and sample selection still limit the earlier residuals.

The pinned response SHA-256 is
`6ca70f43373019b2503eede5e006c49175566d4c1f6540db4f46ce694e5b5bae`;
the offline audit report SHA-256 is
`0a12bd09d0f89c4f82321d2c518838d5bdf410612a6f1171c07ccd9e9920278e`.
The tool accepts only the pinned plan and response, checks Earth center,
solution identity, columns and every selected instant, and rejects missing,
duplicate or non-finite data:

```powershell
python tools/audit_chiron_formal_uncertainty.py --plan <pinned-plan.json> `
  --response <pinned-jpl-response.json> --output <new-local-report.json>
python tools/test_audit_chiron_formal_uncertainty.py
```
