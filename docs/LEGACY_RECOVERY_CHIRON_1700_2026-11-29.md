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

## Search-scope diagnostic

A second isolated run restricted the historical search to pairs involving
Chiron. Its output SHA-256 is
`612d213f467aecaf93aead1cb16bad2382b861116612666efae166eb123a6f77`.
Of the five requested types, it yielded 162 exact 1700 identities: all 160
Chiron identities from the full run plus two additional candidates. One is
Chiron–osculating perigee sextile at `1700-01-01 15:49:21`; the other is
Chiron–Uranus square at `1700-11-23 15:28:39`. The full run did not produce
those exact identities. These observations establish a scope dependency in
the legacy search, not which complete set is correct. The reason has not
been established. In particular, a full-run empty list is not evidence that
no crossing occurred.

For the second candidate, NASA/JPL Horizons apparent geocentric ecliptic
longitudes of Chiron (`2060;`, JPL#171) and the Uranus system barycenter
(`7`, DE441) produce the oriented residual `λChiron − λUranus − 90°`:

| Numeric UT, 1700-11-23 | Horizons residual |
|---|---:|
| 15:28:39, focused candidate time | −5.35896″ |
| 15:38:39 | −1.68696″ |
| 15:48:39 | +1.98468″ |

The sampled reference residual changes sign between the last two times; if
continuous, it brackets a crossing within that ten-minute interval. Model and
UT conventions may differ, and these samples do not establish a unique
crossing, accuracy of other candidates or a complete year. A provenance-
preserving union of both runs contains 2,049 unreviewed identities (162 with
Chiron), SHA-256
`9bc484f0eea60ab4cad928f6b7640fe2366ef2f0997caef648b6b39c8b76cc2c`.
This union is local and does not merge near timestamps or certify coverage.

```powershell
python tools/audit_1700_chiron_scope.py --full-source <full-source.json> `
  --focused-source <focused-source.json> --chiron <chiron.json> `
  --uranus <uranus.json> --chiron-later <chiron-later.json> `
  --uranus-later <uranus-later.json> --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_1700_chiron_scope.py -v
```

## Three further Chiron gap-year probes

The same isolated Chiron-only search was run for three years where the
original six-degree inventory contained no Chiron records. Each run was
staged separately; no other bodies' events or neighboring-year files were
included. Every number below is an unreviewed candidate count, not a
complete-year claim:

| Astronomical year | Candidates | Local source SHA-256 | Staged SHA-256 |
|---|---:|---|---|
| 0700 | 186 | `47da965a247cf27e7fb517d159f86f24b2b7f13d347e615558f8058a3fa012a3` | `f6d2561eedbc83293aaf4f4ecde3b5ed1d2dfbfe2dc8416abddc478076e5f721` |
| 1627 | 161 | `5511ba72a12794408d40f374d8dcf5f6cb90f3b8699e2fca1e0d3f1803ff9a4d` | `04c31d08bf8925ad345e451399cd1779f456d04f08889fed339a4b224a3b5ebb` |
| 1849 | 155 | `7c40a18332fb847355b10775b15d10a2527d5d122604ebf00ea0c68fcb25e97a` | `1bb232387f45239717dce14e78a7318b2cdb985fefe4c8c35d32df309ce1a49e` |

The local Python and Node source bindings returned the same records for all
three files with an explicit UTC-POSIX interpretation. These three years are
probes, not a backfill of the missing intervals. The focused search's
scope-dependency above remains unresolved.

Two Sun–Chiron conjunctions were compared with Horizons quantity 31 using
the same apparent, airless, geocentric ecliptic-of-date convention. At the
recorded numeric times the signed Chiron−Sun residuals are −0.62388″ for
`1627-03-19 20:00:42` and −0.73404″ for `1849-11-23 09:26:16`. Horizons
used Chiron solution JPL#171 and Sun/Earth DE441. These are two measurements,
not pass/fail results; settings and underlying ephemerides can overlap. No
independent Horizons Chiron sample was available for 0700. Its local numbers
have **not** been scientifically validated.

```powershell
python tools/audit_chiron_gap_years.py --year-0700 <0700-candidates.json> `
  --year-1627 <1627-candidates.json> --year-1849 <1849-candidates.json> `
  --horizons-sun <sun.json> --horizons-chiron <chiron.json> `
  --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_chiron_gap_years.py -v
```

The Horizons UT Julian dates were `2315387.333819444` and
`2396719.893240741`; response hashes and candidate-file hashes are pinned by
the audit tool. No local candidate file, kernel or third-party code is shipped.

## Experimental boundary correction

Inspection of the local legacy routine found a specific boundary dependency:
its first/last checks use the row's index in the *entire* sampled-aspect list,
instead of checking whether that pair's sample occurs at the beginning or
end of the search window. In the full 1700 scan the relevant Chiron–perigee
and Chiron–Uranus samples are at the boundary time but are not the first or
last list entries. In the Chiron-only scan they are first or last. This
explains why changing the list scope can change whether those two windows are
extended; it does not establish that every other discrepancy has this cause.

An experimental **local-only** adaptation compares the sample timestamps to
the first and last sample times rather than the list indices. It was run with
the same engine safeguards and Chiron-only scope. The following table compares
in-year exact identities before and after the adaptation; no prior candidate
was lost in these five trials:

| Year | Before | After | Added | Staged corrected SHA-256 |
|---|---:|---:|---:|---|
| 0700 | 186 | 194 | 8 | `99010ec2b0b1e9f208bd704240206206bdfe64635e83ea92c368ac80a1c1b5f9` |
| 1627 | 161 | 164 | 3 | `e098cc66a43235b579a8e2fff46ee933833f51b8ede56892d10765decb82198d` |
| 1700 | 162 | 165 | 3 | `65d0dc3f553476003e88d3881b34d7b39c4076729c5642fe7e82e0a1381ef70e` |
| 1849 | 155 | 159 | 4 | `f8f338f39d66830d588d19cfc05237b64ed5e2d2129de23e83a727539ef88a3c` |
| 1919 | 161 | 165 | 4 | `d88e0261fffeb4e2c13827dfd358c22a2e166f91227c1f91404553ccd2b0c5ab` |

The 1919 baseline is the prior full run; the other baselines are the
previous Chiron-only runs. All five corrected staged files produced identical
event records in the locally built Python and Node bindings. Their original
source files are retained separately. A later isolated runner fix also extends
an exit when a pair has just one sampled occurrence at the window's end;
synthetic tests exercise an unrelated row at the same timestamp, a nonterminal
singleton and a singleton at both boundaries. This is still a partial fix:
other singleton-window behavior, cadence, fast or multiple crossings,
timezone/model assumptions and long intervals require independent review.
It is not committed to the separately owned backend.

The adaptation was also tested in complete-pair scans for 1700 and 1919:

| Year | Full scan before | Full scan after | Added | Chiron full vs focused after |
|---|---:|---:|---:|---|
| 1700 | 2,047 | 2,079 | 32 | 165 vs 165, exact identities equal |
| 1919 | 2,202 | 2,229 | 27 | 165 vs 165, exact identities equal |

All earlier exact identities were present in each corrected full scan. The
corrected full source hashes are
`14af94fdda0cfa008916e6022952c3fd0f9a49c00acd6e844b0973bd89795d26`
and `66a6a5ce6dffaa73380a8bbe636fc1a73d8a8d7877a0b06cdac753c25a4c2fac`,
respectively. Staging both corrected scopes for 1700 gives 2,079 identities
with SHA-256 `350a51fc8433b839302610c84e3440ee97cae63b790abe726bdd7dfbeebd6fb3`.
Staging the corrected 1919 scopes together with the prior/next-year files
gives 2,229 identities with SHA-256
`b6b3f1c2a0bbee71c26e247960dcfb4e0df0a737dc4466f1d3ce7408b829412e`;
the adjacent recorded events were already present in the corrected full scan.
Python and Node returned identical records for both staged files. These two
trials support the boundary fix for the tested cases only and do not certify
the other years, source model, physical accuracy, or event completeness.

Two newly found 1700 Chiron–Mercury trines were also checked against Horizons
at the recorded numeric UT times, using geocentric apparent ecliptic-of-date
longitudes of Chiron (`2060;`, JPL#171) and Mercury (`199`, DE441). The
oriented `λChiron − λMercury − 240°` residuals are −5.56200″ at
`1700-01-02 09:58:49` and −5.76504″ at `1700-01-11 05:30:14`. The results
are individual measurements with no predeclared tolerance and may share
inputs; they do not certify these or other candidate times.

```powershell
python tools/audit_chiron_boundaries.py --year <year> --before <old-source.json> `
  --before-sha256 <old-sha256> --after <corrected-source.json> `
  --after-sha256 <corrected-sha256> --output <new-local-report.json>
python tools/audit_1700_chiron_recovered.py --prior <full-1700-source.json> `
  --corrected <focused-corrected-source.json> --chiron <chiron.json> `
  --mercury <mercury.json> --output <new-local-report.json>
```

The boundary audit defaults to Chiron pairs; `--all-bodies` compares all five
selected aspect types and all pairs. Compare the two corrected scope files
without that option to check Chiron identity equality.

## Reproducible local runner

`tools/legacy_aspect_local_runner.cjs` executes this experimental adaptation
for one year with an explicitly supplied local backend and ephemeris directory.
It requires the exact previously inspected calculator SHA-256, checks each
source transformation appears exactly once, sets UTC, suppresses the two
permanent-opposition pairs, limits boundary extension, and aborts on failed,
non-finite or non-Swiss speed-enabled position calls. `--scope chiron` limits
the run to Chiron pairs; `--scope all` scans all requested bodies. It creates
a **new** output directory outside both inputs and refuses to overwrite one.
The result and `local-run-manifest.json` remain unreviewed local artifacts.
The manifest records the calculator and result hashes but explicitly states
that dependencies and kernels were not pinned. It is not a trust anchor.

```powershell
node tools/legacy_aspect_local_runner.cjs --backend <absolute-backend-path> `
  --ephemeris <absolute-local-data-directory> --output <new-absolute-directory> `
  --year 1700 --scope chiron
node --test tools/test-legacy-aspect-local-runner.cjs
```

The caller must supply a separately licensed installation and data. The
runner supports years 0676–2200 only; extending a boundary outside the
installed ephemeris range fails rather than falling back. The exact legacy
calculator version, numerical models, remaining singleton-window cases, the
six-hour sampling cadence and unverified source/time provenance remain
important restrictions. No data or third-party code is included, and a
completed run does not certify that all requested events were found.

For a bounded multi-year run, `tools/run_legacy_aspect_batch.py` accepts an
explicit inclusive range, scope, worker count and per-year timeout. It creates
a new batch directory outside the input directories, saves a copy and SHA-256
of the runner, retains per-year source files and logs, verifies each local
run manifest and source hash, and stages successful years separately. Its
summary marks every successful year `unreviewed`, reports failures, and keeps
all coverage/accuracy/import flags false. The script exits nonzero if any
year fails. It does not download data or silently overwrite an earlier run;
use a new output directory when retrying. An interrupted process can leave
partial runs and logs without a final summary. The runner/source hashes are
local observations: dependencies and ephemeris kernels are not pinned.

### Long Uranus–Chiron conjunction window

The previous 20,000 six-hour boundary-step limit was insufficient for the
local Uranus–Chiron conjunction beginning in 1662. Annual local position
samples place the pair within six degrees from 1663 through 1689; this is
not an independent accuracy or continuity proof. The experimental runner
now permits at most 100,000 six-hour steps (about 68.4 years) per boundary
search, and fails with the pair, aspect, starting time and direction if the
limit is exceeded. No cadence, physical model or event tolerance is changed.
Very long windows can still fail and successful searches do not certify
unsampled crossings. The maximum runtime per year also remains bounded by
the batch timeout.

In an isolated 1662 Chiron-only diagnostic, the long-window runner produced
an unreviewed Uranus–Chiron conjunction window from `1662-01-03 01:37:04`
to `1689-06-22 17:51:44`, with three recorded exact times in 1665. The raw
file SHA-256 was
`4e2a09dec7e9457d5b4eb5237b75f97e95152076d45724a659da186507744da5`.
The file and external kernels are not included here. The same revised limit
reproduced the previous Chiron-only raw file hashes for 1700 and 1919.

For those three 1665 numeric source times, separate NASA/JPL Horizons
observer queries used Uranus center `799` (`ura184_merged`) and Chiron
`2060;` (solution `JPL#171`), Earth geocenter `500@399`, `TIME_TYPE=UT`,
`QUANTITIES=31` and `TLIST_TYPE=JD`. The responses specify no atmospheric
refraction. Horizons supplies apparent IAU76/80
ecliptic-of-date longitude, including light-time, aberration and deflection.
Interpreting the legacy times as UT for this diagnostic, the signed
Chiron-minus-Uranus longitude residuals were:

| Source time | UT Julian date | Residual |
|---|---:|---:|
| 1665-02-26 08:20:51 | 2329245.8478125 | −0.23112″ |
| 1665-08-28 16:08:29 | 2329429.1725578704 | −0.26532″ |
| 1665-12-21 04:59:04 | 2329543.707685185 | −0.21312″ |

The local Horizons JSON response SHA-256 hashes were
`b6131aa87eeae921fb7f52f981ddac46c923d0c1ea1b92dfeb88a32542a40d01`
(Uranus) and
`aed6e7e276dd617f474aa1883eceee5fb73d6cdc133df03a4a641035a7cb6c67`
(Chiron). The legacy time scale and corrections are not independently
established, a numerical tolerance was not declared beforehand, and the
providers can share source ephemerides. These three residuals are not proof
of independent physical accuracy, event-time error or completeness.
With those separately saved inputs, reproduce the comparison offline with
`python tools/audit_uranus_chiron_1665.py --candidate <1665.json>
--horizons-uranus <uranus.json> --horizons-chiron <chiron.json>
--output <new-report.json>`. The tool checks exact pinned input hashes,
sample identities and finite reference longitudes; it does not download data.

```powershell
python tools/run_legacy_aspect_batch.py --backend <absolute-backend-path> `
  --ephemeris <absolute-local-data-directory> --output <new-absolute-directory> `
  --first-year 1637 --last-year 1638 --scope chiron --workers 2 --timeout-seconds 600
python -m unittest discover -s tools -p test_run_legacy_aspect_batch.py -v
```

On the local Windows installation this command staged 178 candidates for
1637 and 201 for 1638. Both files produced identical records in the locally
built Python and Node readers. Reusing the output directory failed rather
than overwriting it, and a separate run against an empty ephemeris directory
recorded the year as failed with no staged result. The successful local
summary SHA-256 is
`1270a8e89774e93b26eed895afcd13e12ed549ae73d8bdeeb54993de7ed1a114`.
These are integration checks, not independent astronomy or coverage proof.

At the recorded numeric UT times, two Sun–Chiron conjunctions from that
batch were measured against NASA/JPL Horizons apparent geocentric ecliptic
longitude: residual Chiron−Sun −1.10088″ at `1637-04-29 04:04:27` and
−1.24704″ at `1638-05-04 09:27:21`. Request JDs were
`2319080.669756944` and `2319450.893993055`. These two samples have no
predeclared tolerance, can share ephemeris inputs, and do not establish
dataset accuracy or coverage. To reproduce them offline using the saved
responses, invoke `tools/audit_chiron_batch_samples.py` with
`--sample-set second`, `--staged-directory <batch-staged-dir>`, the two
response paths and a new `--output`. The original four-sample mode remains
the default (`--sample-set first`).

A separate local run using the same updated single-year runner generated
2,139 staged Chiron candidates for 12 further years: 0705–0708, 1633–1636
and 1841–1844. Python and Node returned identical events for every staged
file. Its local staging-summary SHA-256 is
`e5cc542ca3a2fa08e241de0caae02428f57c2382620a1404790bc11b08ad32a8`;
the summary itself is self-reported and is not an external trust anchor.

### Small local batch

The runner was used with Chiron-only scope for 0701–0704, 1628–1632 and
1845–1848. All 13 runs completed and were staged separately, producing
2,278 unreviewed in-year identities. Each file passed the staging parser and
the locally built Python and Node bindings returned identical event objects.
This is a structural and cross-binding check, not an astronomical accuracy or
coverage certification. Results remain local; no automatic download, source
DB mutation or data publication occurred. The local batch summary and
staging-summary SHA-256 values are respectively
`7876d9a48101920bcc19a63d96bff65fa7ef65c538429e035ff2ef5f1a04d88c` and
`ddcc4f250a207990aa47520201a4aff7dbb76e99348475dfd75c2913c0e84063`.
The staging summary lists each source and candidate hash; it is a local
self-reported inventory, not an independently authenticated trust anchor.

Four batch Sun–Chiron conjunction times were compared with NASA/JPL Horizons
using Earth-geocentric apparent airless ecliptic-of-date longitudes. Their
signed Chiron−Sun residuals at the source numeric UT times are −0.74916″
(1628), −1.12248″ (1630), −0.86724″ (1845), and −0.92484″ (1847). These
measurements have no predeclared tolerance; source models and ephemerides may
overlap. They do not establish completeness or independent physical accuracy.

```powershell
python tools/audit_chiron_batch_samples.py --staged-directory <batch-staged-dir> `
  --horizons-sun <sun.json> --horizons-chiron <chiron.json> `
  --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_chiron_batch_samples.py -v
```

The four request UT Julian dates were `2315756.351388889`,
`2316494.442175926`, `2395191.625810185` and `2395958.331805556`.
The tool pins those four candidate files and both Horizons responses. The
years 0701–0704 lack a comparable Horizons Chiron reference and remain
especially uncertain.

The two Horizons UT Julian dates are `2341973.915844908` and
`2341982.729328704`. The comparison tool pins both original source hashes
and both reference-response hashes. The local backend and reference responses
are not distributed here.

## Mars–Pluto reference samples

Among the 513 old records whose nearest new same-pair/aspect candidate is
more than one minute away, 411 involve lunar apsides, 54 involve nodes but
not apsides, and 48 involve neither category. These are per-record diagnostic
categories, not confirmed one-to-one matches. Two Mars–Pluto quadratures
were checked at the old and new times against NASA/JPL Horizons using Earth
center `500@399` and the Mars and Pluto **system barycenters** (`4` and `9`,
both DE441). Horizons returned no Pluto center (`999`) ephemeris for 1700;
the Swiss documentation describes its standard planetary calculations in
terms of planetary-system barycenters. The old source settings and possible
shared ephemeris inputs are not independently verified.

| Numeric UT | Source | Horizons residual `λMars − λPluto − 90°` |
|---|---|---:|
| 1700-06-09 11:19:23 | New | +1.06704″ |
| 1700-06-09 11:35:41 | Old | −4.01220″ |
| 1700-06-28 03:42:53 | Old | −4.03632″ |
| 1700-06-28 03:59:45 | New | +1.00116″ |

These four measurements favour the new timestamps **for this reference and
these two samples only**. No tolerance was predeclared; they do not certify
the models, full datasets, other bodies or historical UT. The offline tool
checks the exact source identities and pins both reference responses:

```powershell
python tools/audit_1700_mars_pluto.py --old-source <old-1700.json> `
  --new-candidates <new-1700.json> --horizons-mars <mars.json> `
  --horizons-pluto <pluto.json> --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_1700_mars_pluto.py -v
```

Horizons request settings matched the comparison below, with UT JDs
`2342131.971793981`, `2342131.983113426`, `2342150.654780093`, and
`2342150.666493055`. See the [Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html)
and [Swiss Ephemeris planetary-center documentation](https://www.astro.com/swisseph/swisseph.htm)
for the model conventions.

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
