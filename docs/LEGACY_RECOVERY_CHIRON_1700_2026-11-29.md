# Local Chiron recovery in 1700 and ancient time-model comparison

On 2026-11-29 the guarded local historical calculator described in the
[1919/0000 experiment](LEGACY_RECOVERY_1919_0000_2026-11-29.md) was run for
1700 in an isolated directory. This used the owner's local Swiss engine, did
not change the backend or an existing archive, and is not a release or a
scientifically validated dataset. The original 1700 six-degree file had no
Chiron events. The new source file SHA-256 is
`e3640451930d36a66dbcbebc317eaa2b4893865cf27813e12033b48f1cd44ecc`;
the local run wrapper SHA-256 is
`31d2998a4366ae8abefd74071bdb2ee22bfeafe13316139fc04cf06bd225986e`.

Staging that file alone produced 2,047 distinct requested exact-time
candidates inside 1700, including 160 involving Chiron. Its SHA-256 is
`291962cbaec1cb768ccb06321b188c84c9f14dffc34e52b754883026d7c23929`.
The installed local Python and Node source bindings returned identical
candidate records under an explicit UTC-POSIX interpretation. The staged
file does not include adjacent files, assert complete event coverage, or
automatically resolve continuous point relationships.

## Differences from the earlier local file

The earlier file SHA-256 is
`465e349bf7a0cf4c6dd2a08d7aefbd3774ed894d147621a3a2e2eb39a6f6e876`.
It contains 1,883 distinct selected identities whose numeric timestamps
fall in 1700. For **each** old identity, select the nearest new timestamp for
the same unordered body pair and aspect; no one-to-one constraint is applied:

| Distance to nearest new timestamp | Old identities |
|---|---:|
| Exactly equal | 632 |
| More than 0, at most 1 second | 57 |
| More than 1, at most 60 seconds | 681 |
| More than 60 seconds, at most one hour | 513 |
| More than one hour or no corresponding pair/aspect | 0 |

These are diagnostic nearest-neighbour counts, not confirmed matches. Model,
time, cadence, algorithm, provenance and source-setting differences have not
been fully reconciled. Do not merge near timestamps or choose one version as
more accurate merely from these counts. The previous file and staged
candidates remain untouched and separate.

## Horizons comparison

The newly computed Sun–Chiron conjunction has numeric time
`1700-09-30 15:46:56`. Separate NASA/JPL Horizons requests used UT JD
`2342245.157592593`, target IDs `10` and `2060;`, Earth-geocentric center
`500@399`, observer quantity 31, apparent airless positions, and the
IAU76/80 ecliptic of date. Horizons reported Sun longitude `187.4283024°`
and Chiron longitude `187.4269494°`: the signed Chiron−Sun residual at that
numeric time is **−4.8708 arcseconds**. This is not a time error or a
pass/fail result. Source settings and historical time models can differ,
the ephemerides may share inputs and no tolerance was predeclared.
Horizons identified Sun/Earth source DE441 and Chiron orbit solution JPL#171.
Horizons response hashes are Sun
`6b866810f9a631aabfac2eda8b95894ff8541289b9d45e4a52a15310c2cf3302`
and Chiron `1e516cbec2f138bf61764673184c57a1f9ad8587825f65f172b66b7db553414e`.

The offline tool pins the old file, staged file and both Horizons responses:

```powershell
python tools/audit_recovered_1700.py --old-source <original-1700.json> `
  --new-candidates <staged-1700.json> --horizons-sun <sun.json> `
  --horizons-chiron <chiron.json> --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_recovered_1700.py -v
```

## Ancient ΔT diagnostic

For the year-0000 January 3 Sun–Moon trine in the previous experiment, at
numeric UT JD `1721062.105300926`, the local Swiss `swe_deltat` returned
TT−UT = `10556.836635` seconds. Horizons quantity 30 returned
TDB−UT = `10481.573288` seconds; its manual says the TT/TDB distinction is
not maintained for epochs before 1962. The difference is approximately
`75.263347` seconds. These are model values, not measured historical UT.

For a diagnostic approximate dynamical-time alignment, Horizons was also
queried at UT JD `1721062.106172029` (about 75.263 seconds later). Its
Moon−Sun trine residual then changed from −73.9458″ to −31.6386″. At the
original numeric time, the local Swiss positions yielded −6.5560″; the
two residuals at approximately aligned dynamical instants differ by 25.0826″.
This is not a controlled proof of cause: the sources can differ in models,
frames, kernels and corrections, and the local kernel set has not been
fully pinned. It does show why treating numeric ancient timestamps as
interchangeable UTC/UT1 can be misleading. The Horizons quantity-30 response
SHA-256 is `fede3d452681b5d81aebfb5eb06afc4c41c980fcac3538307359d3b9bd818d63`;
the aligned Sun and Moon responses have hashes
`9a3e0d015eced0d5cb732b26ca0c834551dde6fadfa16c6651cecadb388ee474` and
`d1ae6fc86deffae02f8939f9737282d4d861a54aaa5bc7d25bd22b852763e762`.
See the [Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html) for
the Universal Time and time-scale conversion conventions.

The historical Chiron interval before the available local model, all
unreviewed event coverage, independent tolerances and dataset release remain
open. No Swiss source, ephemeris kernel or local output is distributed here.
