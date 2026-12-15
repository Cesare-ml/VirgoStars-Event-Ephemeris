## 2026-12-15 — [1.4.0 numerical review](RELEASE_1.4.0.md)

Base `e9cd6ea`, branch `codex/scientific-reconciliation-20261215`.
The [verification receipt](evidence/tt-numerical-review-1.4.0.json)
covers all 1,765 original exceptions, all 47,837 eclipse geometries and
all 11 revised kinds. The strict scientific gate exited with status 2.
No external approval, database change or application activation.

Local Windows x64 checks used Rust 1.99.1, Python 3.12.11, Node 22.18.0
and Chromium 140.

- Rust locked workspace build, fmt, Clippy, 343 tests plus two explicit
  P0 tests. CSV and byte parity covered all 380,844 records and 761 blocks.
  Optional local research scans are separate.
- Python tooling passed 525 tests. Installed Python passed 70 tests with
  one optional skip. The wheel gate compared 5,115 body and instant pairs.
  Strict Twine, offline sdist rebuild and rebuilt wheel tests passed.
- Node passed 71 project tests, 17 native binding tests, 7 generator tests,
  13 additional numerical tests, TypeScript, Clippy and PGlite checks.
- Full installed Python, Node and WASM base audits, 332 Python/Node probes,
  7 WASM checks and browser worker checks on both supplement versions.
  All three bindings matched all 84,751 generated records per version
  with 24 queries each.
- Two eclipse discovery grids, direct geometry, all Chiron exceptions,
  offline Horizons replay, near-Sun controls and CSV verification. The
  1,769 current Swiss flags and other model limitations remain visible.

## 2026-12-15 — [1.3.0 release](RELEASE_1.3.0.md)

Base `58d0934`, branch `codex/tt-chiron-eclipses-wasm-20261215`.
The original P0 and 1.1.0 event and aspect files remain byte-identical.
The new [research supplement](evidence/tt-supplement-1.3.0.json) is a
separate opt-in gzip. No database or application activation.

Local Windows x64 checks with Rust 1.99.1, Python 3.12.11, Node 22.18.0
and Chromium 140 included the following.

- Locked Rust validation, fmt, Clippy, release build and 342 tests.
  Two additional opt-in P0 tests passed, including every cursor position.
  Six optional Rust tests require distinct research inputs. The CSV and
  byte audits covered 380,844 historical records across 761 blocks.
- 508 Python tooling tests, 70 installed tests with one optional local
  scan skipped, wheel gate with 5,115 body/instant comparisons and a
  separate offline sdist rebuild. Twine strict metadata checks passed.
- 71 Node tests, 17 native binding tests, 7 Chiron tests, 5 eclipse tests
  included in the tooling suite, TypeScript, addon Clippy and PGlite checks.
- Full installed Python, Node and WASM base audits, 332 Python/Node probes,
  7 WASM checks, browser worker smoke test and extraction of the ZIP and TAR.
  Supplement parity checked all 84,751 generated rows on three bindings.
- [Scientific checks](evidence/tt-review-1.3.0.json) include full Moon
  recovery validation, USNO, Swiss and NASA comparisons. The certification
  gate returned the expected exit code 2. External approval remains open.

## 2026-12-15 — [1.2.0 package release](RELEASE_1.2.0.md)

Base `main` at `5fd7842`, branch `codex/event-ephemeris-release-20261215`.
The release integrates generator code from #36 and #37 with additional
checks. See [candidate searches](GENERATOR_CANDIDATES.md) and the
[API changes](RELEASE_1.2.0.md). The source data and public manifest
hashes are unchanged. No production database or application was modified.

Local Windows x64 checks ran with Rust 1.99.1, Python 3.12.11 and Node 22.18.0.

- `python tools/validate_rust.py --archive <P0> --sha256 <digest>` passed
  locked metadata, fmt, Clippy, 340 workspace tests, release build and
  independent byte checks. Two additional opt-in P0 tests passed, including
  [paging parity](P0_CHRONOLOGICAL_PAGING.md). Six optional Rust tests
  requiring separate research inputs were excluded.
- `python tools/verify_csv_p0.py <csv> <P0> --sha256 <digest>` matched
  all 380,844 records in 761 blocks. The [Moon inventory](MOON_GAP_AUDIT.md)
  records the gaps that remain.
- `python -m unittest discover -s tools` passed 503 tests. With the wheel
  installed, discovery under `python/tests` passed 70 tests and skipped one
  optional local scan. Source, P0 and wheel preflight suites passed.
- `python tools/verify_python_wheel.py` passed with archive, digest and
  normalized synod CSV, including 5,115 body/instant comparisons. Rebuilding
  the prepared sdist offline in a separate Cargo target and running the
  mandatory wheel suite also passed. Twine strict metadata checks passed.
- `node --test test/*.test.mjs` passed 71 tests. The Node addon passed
  locked Clippy, release build, 17 binding tests and strict TypeScript checks.
  All three [SQL audits](../sql/audit/README.md) ran on synthetic PostgreSQL
  fixtures via PGlite. The exporter was tested with synthetic inputs only.
- Installed Python and npm artifacts verified all 10,001 annual shards in
  each catalog. [Cross-language probes](../tools/verify_tt_bindings.py)
  passed 332 cases including six expected rejections. Neither these checks
  nor the [benchmark](COMPRESSION_BENCHMARK.md) establishes physical accuracy.

The next scientific work is review of the near-solar speed model and
independent validation of candidate generation. No Chiron or eclipse
contacts are added to the TT data. No CI, live database or app rollout
was used.

## 2026-12-01 — Pluto-pair TT recovery candidates

Rebuilt the authenticated 4,623,698-occurrence local archive and reproduced
its 525-combination inventory. The local collection has no conjunction,
sextile or square occurrences for Uranus–Pluto and Neptune–Pluto. Daily and
half-day TT scans produced respectively 634 and 584 overlapping unreviewed
candidate brackets, including 577 in those six empty combinations. JPL
midpoint samples and six modern sign-change controls provide limited
cross-implementation checks; they do not establish completeness or physical
event-time uncertainty. The experimental Rust, Python and Node TT reader
accepts explicitly identified local reports, with no solar screen yet available
for either Pluto pair. An sdist rebuild using a shared Cargo target produced a
stale native module; a fresh isolated target and installed acceptance tests
passed. No candidate dataset was published. See
[the Pluto-pair report](OUTER_PLUTO_TT_RECOVERY_2026-12-01.md).

## 2026-12-01 — Digest-bound solar midpoint annotations

Embedded a compact project-generated midpoint screening sidecar in the shared
Rust reader. Python and Node expose its unreviewed status only for the exact
authenticated daily scan; other scans return `unavailable`. The solar-disk
candidate is flagged for review, not removed or certified. A fresh Windows
Python wheel and npm candidate were installed in isolated environments and
checked against the local 660-candidate report; no package was published.
See [TT reader notes](TT_CANDIDATE_READER_2026-12-01.md).

## 2026-12-01 — Planetary engine cross-check and solar quarantine

Locally rebuilt the Node planetary binding and compared all 660 TT candidates
with the Rust long-range v1 interface and existing Horizons evidence. Only
candidate 261 projected within the solar disk at its midpoint. Its VirgoStars
and Swiss brackets differ by 6.65–6.67 minutes even though the VirgoStars
midpoint residual is below 1″. Added a provisional C1 solar-disk/limb review
guard; no root or time-accuracy claim was certified. Details and build/input
hashes: [planetary cross-check](OUTER_TT_PLANETARY_CROSSCHECK_2026-12-01.md).

## 2026-12-01 — All outer TT midpoints and solar-disk discrepancy

Compared all 660 preselected Uranus–Neptune candidate midpoints against
Horizons barycenter longitudes in TT. One exceeds the 1″ triage threshold:
3.97944″ at JD 2033492.45911026, with Uranus projected on the solar disk.
Five-epoch paired checks associate the discrepancy with deflection handling;
post-hoc Horizons and Swiss sign brackets are separated by 22.83–22.92 minutes.
No model was selected as ground truth and no event was certified or packaged.
Evidence, hashes and limits: [full audit](OUTER_TT_ALL_HORIZONS_2026-12-01.md).

## 2026-12-01 — Experimental TT candidate reader

Added an explicit opt-in Rust reader for the caller-supplied Uranus–Neptune
research report, with thin Python and Node transports. It verifies a separately
supplied whole-file digest, bounds and schema and exposes closed TT brackets
without interpreting historical UTC or asserting scientific coverage. Local
synthetic integration and the 660-bracket report passed for all three runtimes;
the workspace Rust review gate passed. No dataset, wheel, npm package or
scientifically approved event was released. See [the reader notes](TT_CANDIDATE_READER_2026-12-01.md).

## 2026-12-01 — TT convention and outer-planet/Chiron experiments

Defined C1 development conventions: TT brackets, explicit DE441 system
barycenters for Mars through Pluto, Earth-geocentric apparent ecliptic-of-date
longitudes, target orientation, mathematical lunar points and explicit
unknown historical UTC/UT1 provenance. C1 is not an implemented or approved
package-data release. Local daily and half-day TT scans found the same 660
Uranus–Neptune candidate brackets, including 338 in three aspect categories
with no exact occurrences in the local archive. A preselected sample of 43
had maximum 0.00684″ residual against Horizons in TT with the same DE441;
this is not independent kernel validation or coverage certification. Three
1993 system-barycenter brackets also overlapped Horizons after explicit
UTC→TT conversion with the 1993 leap seconds.

Sixty-four reproducibly seeded Gaussian MPC-covariance draws of Chiron were
integrated with four PRS23 settings. At year 0000, the median absolute
heliocentric longitude spread from nominal was 47.435°, and a single matched
draw differed by 0.215° between the two tightest tolerances. The finite,
assumed Gaussian ensemble is not a physical confidence interval; some
trajectories have not converged numerically. No pre-675 Chiron event or
dataset was certified or packaged. See [the TT recovery](OUTER_TT_RECOVERY_2026-12-01.md)
and [the ensemble](CHIRON_GAUSSIAN_ENSEMBLE_2026-12-01.md).

## 2026-11-30 — Uranus–Neptune 1993 bounded recovery candidates

Daily JPL center samples revealed three sign-changing conjunction brackets;
finer samples narrowed them to 2, 3 and 1 seconds on February 2, August 20
and October 24. Separately requested DE441 system-barycenter brackets differ
by several to tens of seconds; Swiss/DE441 brackets overlap them, whereas
Swiss-ephemeris brackets differ by seconds. A small center/barycenter angular
offset is amplified by the slow relative motion. TDB−UTC and the UT1/UTC
assumption are documented. The daily scan cannot prove completeness, and
model intervals do not establish physical uncertainty. A local unreviewed
candidate report and scripts preserve provenance; no exact event was imported
or packaged. Details and tests: [the recovery report](OUTER_CONJUNCTION_RECOVERY_1993_2026-11-30.md).

## 2026-11-30 — Historical aspect matrix and reference samples

The authenticated local 4,623,698-occurrence compact collection was scanned
by all 525 pair/aspect combinations and astronomical years 0000–2200. Thirty
combinations have no recorded exact occurrence; this is not automatically a
physical gap. An independent JPL sign change brackets an Earth-geocentric
apparent Uranus–Neptune conjunction on 1993-02-02 between 08:05 and 08:08 UTC,
whereas the collection has none for that pair. Ninety preselected Moon-pair
timestamps across 0000, 0900 and 2000 yielded maximum reference angular
residuals of 79.978″, 119.992″ and 0.387″ respectively under assumed UT and
partly barycentric target conventions; no threshold or historical source scale
is established. Current backend code treats the calculation input as UTC but
also uses local-zone Moment stepping; a separate TZ probe demonstrates a DST
behavior difference without proving historical generation settings. See
[the audit](HISTORICAL_ASPECT_MATRIX_AND_REFERENCES_2026-11-30.md).
No missing event was added or coverage certified.

## 2026-11-30 — Chiron adaptive-step and convergence diagnostics

ASSIST selected IAS15 `global` on attachment. Choosing `prs23` afterwards
avoided the observed short-step stall in a controlled replay without a step
floor; its underlying cause remains unproven. Two stricter PRS23 settings
completed selected historical nominal and 13 directed covariance probes, with
maximum same-sample longitude differences of 1.914e-6° at 0674 and 0.0001513°
at 0000. The 13-point spreads were 5.588° and 114.332° respectively; they are
neither confidence intervals nor event-time errors. A light-time-only
heliocentric comparison with Miriade still differs by +6.201° and +60.000°.
No orbit or coverage is certified and no event data is imported. See
[the follow-up](CHIRON_ADAPTIVE_CONVERGENCE_2026-11-30.md).

## 2026-11-30 — Independent Chiron integration diagnostic

An isolated ASSIST/REBOUND integration of the MPC Cartesian orbit passed two
predeclared loose modern centering checks against JPL Horizons. At 1700,
IAS15 tolerance 1e-9 versus 1e-11 differed by 6.65e-12 au in barycentric
position. Exploratory comparisons against Miriade's same-fit initial elements
at TT years 0674 and 0000 differ by +6.20° and +60.00° in heliocentric
longitude, but compare different force models and geometric vs astrometric
observables. Tighter-tolerance historical runs were stopped before reaching
0674 because of severe slowdown; no historical convergence is established.
The new offline, hash-pinned audit and synthetic tests do not certify accuracy.
No third-party ephemerides or new events are distributed. See
[the diagnostic](CHIRON_INDEPENDENT_INTEGRATION_2026-11-30.md).

## 2026-11-30 — Chiron covariance-axis sensitivity

A pinned MPC covariance was factored into 12 directed ±3-standardized-unit
Cholesky probes plus the nominal orbit; this is not a Monte Carlo or a joint
confidence bound. Miriade/DE431 returned all 13 samples at each of the
preplanned year-0000 and 0674 TT instants, with maximum absolute circular
longitude differences from nominal of 178.0501° and 7.1780°. A post-hoc
year-2000 control has only 3/13 probes, maximum 0.01701″ among those three.
The year-0000 nominal and extreme requests were byte-identical when repeated;
two post-hoc DE406 controls differed from DE431. One service, finite directed
samples, differing planetary settings and unmodelled systematics cannot
establish a historical uncertainty or validate the orbit.

Fourteen synthetic tests passed for plan generation, partial-manifest
handling, hashing, response validation, repeat checks and model checks;
eight preceding MPC/Miriade tests passed. The full local report was reproduced
twice with identical hash. Details and hashes are in
[the sensitivity report](CHIRON_COVARIANCE_SENSITIVITY_2026-11-30.md).
No source responses or generated event dataset were committed or published.

## 2026-11-30 — MPC orbit and Miriade replay

The official MPC Orbits API supplied separately pinned Chiron and Ceres
snapshots. Their period / saved Miriade MPCORB period ratios agree closely
with 180/π (relative scaled differences about 1.11e-8 and 1.03e-9), without
proving an internal service cause. A custom Miriade replay of the current MPC
Chiron elements differs from Miriade's built-in MPCORB longitude by +27.509°
at year 0000, −1.094° at 0674, −0.02742″ at 2000 and −0.00554″ at 2026.
The exact built-in fit is not authenticated; these same-service samples are
not orbit validation or a historical uncertainty interval. The offline
period and replay reports reproduced their hashes, eight new tests and twelve
prior Miriade tests passed. No response or event dataset was committed.
See [the comparison](MPC_MIRIADE_CHIRON_COMPARISON_2026-11-30.md).

## 2026-11-30 — Miriade orbital-period metadata diagnostic

Locally saved Miriade heliocentric astrometric J2000 state responses for
Chiron and control Ceres, selecting both ASTORB and MPCORB at two TT epochs,
were checked against pinned hashes. At JD 2461400.5 TT, rough two-body
state-derived periods were approximately 18,475.04 days and 1,680.84 days
for both selections, whereas MPCORB period metadata reported 322.71 and
29.32 days. The `orbital_params` CSV was byte-identical between requested
source labels for each body. Explicitly supplying the CSV elements to Miriade
reproduced the ASTORB-labelled longitude, latitude and distance at three
TT epochs (0000, 0674 and 2000), while the MPCORB-labelled longitude differed.
These same-service observations do not identify the reason for the CSV
behavior, authenticate the MPCORB inputs or validate the ancient orbit.
Eight synthetic offline tests passed; acquired response inputs remain local.
Settings, unit caveats, input hashes and reproducible commands are in
[the diagnostic](MIRIADE_PERIOD_DIAGNOSTIC_2026-11-30.md).

## 2026-11-30 — Independent compact source-overlap audit

An offline standard-library Python decoder independently checked all 2,258
AS02 chunks and source counts against the pinned owner inventory, then
compared all different-source occurrences within one hour by body pair and
aspect. It found 187 exact-time historical/historical occurrence pairs and
three historical/recovered pairs, with no nonzero differences up to one hour.
This does not infer event completeness, scientific accuracy or deduplicate
data. Six synthetic tests passed, including rehashed corrupted chunks,
false index bounds, invalid IDs, overlap counting, comparison limits and
output preservation. Report and reference
hashes, reproducible commands and an additional Chiron metadata anomaly
comparison are in [the audit report](COMPACT_INDEPENDENT_AUDIT_2026-11-30.md).
No sources were modified, packaged or published. Chiron before 675 and the
historical time-scale and trajectory discrepancies remain unresolved.

## 2026-11-30 — Indexed compact aspect experiment

The VSE-AS01 experiment below was replaced by unpublished VSE-AS02, with
authenticated indexed gzip blocks of at most 2,048 occurrences and on-demand
decoding. The whole compressed snapshot is still read and hashed at open;
individual payloads are verified when queried. Boundary and independently
corrupted-block tests pass. On Windows, `python tools/validate_rust.py`
passed offline, the opt-in Rust owner parity test matched all 4,623,698
occurrences, and both Python and Node comparisons matched all 2,203 intervals
using locally installed unreviewed data-bearing prototypes. A data-free
installed wheel passed 65 mandatory tests without skips, the Node suite passed
12 tests and the strict TypeScript consumer compiled. A limited single-run
performance measurement and archive hashes are in the
[prototype report](COMPACT_ASPECT_PROTOTYPE_2026-11-30.md). Scientific
coverage, timestamps and Chiron before 675 remain unresolved. Neither local
prototype is an approved dataset release or has been published.

## 2026-11-30 — Unreviewed compact aspect experiment

An experimental VSE-AS01 encoder, authenticated reader and thin Rust-backed
Python and Node bindings preserve recorded aspect occurrences and their source
locators; see [the prototype report](COMPACT_ASPECT_PROTOTYPE_2026-11-30.md).
The present whole-stream gzip decoder does not meet the indexed-chunk
requirement and must be redesigned before merge. The format does not certify
astronomical accuracy, time scales, completeness or Chiron before 675.

On Windows, `python tools/validate_rust.py` passed offline, including locked
workspace tests, formatting, Clippy and release build. The ignored opt-in
`compact_owner_parity` test compared all 4,623,698 owner-source occurrences.
`python tools/verify_python_wheel.py --wheel <data-free-wheel>` passed 65
mandatory installed tests without skips; `node --test
bindings/event-node/test/*.test.cjs` passed 12 tests and the strict TypeScript
consumer compiled. Two temporary, explicitly unreviewed data-bearing prototype
packages were installed offline. Their readers each compared 2,203 intervals
and every occurrence against the pinned manifest. These parity checks do not
replace scientific validation, and the data-bearing wheel does not pass the
existing dataset-excluding release policy. Neither prototype was published.

## 2026-11-29 — Explicit local ephemeris path precedence

Swiss Ephemeris can prefer `SE_EPHE_PATH` over `swe_set_ephe_path`. The local
runner now sets both of its child-process path variables to the explicitly
selected `--ephemeris` directory. When the bridge receives an explicit
`ASTRODIENST_EPHE_PATH`, it likewise makes that choice take precedence inside
its own process and records whether the path was explicit in its handshake.
No caller environment or source data is modified; no kernel is authenticated.

With actual local data and a conflicting inherited variable, both the
backend-only and direct-Chiron bridge returned the expected 2026 position
when the selected directory was valid. With the selected directory empty and
the inherited variable pointing at valid data, both bridge modes failed instead
of silently using the inherited source. The local 1700 Chiron-only runner
with the conflicting inherited path reproduced the previous raw SHA-256;
selecting the empty directory failed without a candidate output. In the
current execution environment `SE_EPHE_PATH` was not pre-set, but historical
outputs still have no independently authenticated kernel identity.
On Windows, `node --test tools/providers/test-legacy-swiss-position.cjs
tools/test-legacy-aspect-local-runner.cjs` passed 16 tests;
`python -m unittest discover -s tools -p test_run_legacy_aspect_batch.py -q`
passed 7 tests. The offline `python tools/validate_rust.py` gate passed;
optional owner-data tests were ignored in the standard run.

The Swiss provider's published documentation also describes chaotic Chiron
orbit sensitivity around a Saturn encounter and its stated time limit; see
`CHIRON_0675_PARTIAL_2026-11-29.md`. This source-specific evidence reinforces
the unresolved early-Chiron gap; it does not certify an alternative model.

## 2026-11-29 — Exploratory Chiron–planet reference sample

A deterministic local plan selected 20 Chiron/planet candidate times before
the reference requests. Horizons supplied 17 planet-center comparisons; the
maximum absolute angular residual was 5.40396 arcseconds and none exceeded
the predeclared exploratory triage level of 30 arcseconds. Three early
planet centers were unavailable; separate barycenter measurements are
reported as different targets and do not count as center comparisons.
The threshold is not an accepted accuracy specification, some samples were
previously measured, and the reference and source can share ephemerides.
No scientific independence, event-time precision or coverage is certified.

`tools/audit_horizons_chiron_samples.py` reproduces these values offline
from pinned local sources and responses, explicitly preserving missing-center
status. Five synthetic tests cover missing centers, optional barycenters,
source corruption, target/coverage errors and missing references. Details, reference settings and
hashes are in `CHIRON_HORIZONS_SAMPLES_2026-11-29.md`; no event data or
external responses are included.
On Windows, `python -m unittest discover -s tools -p
test_audit_horizons_chiron_samples.py -v` passed 5/5 tests; replaying the
actual pinned local inputs reproduced the documented report hash. The offline
`python tools/validate_rust.py` gate passed with optional owner-data tests
ignored in its standard run.

## 2026-11-29 — Multi-file Python and Node source bindings

The existing Rust `LegacyAspectCollection` is now exposed in the Python and
Node source bindings. The caller supplies each file and SHA-256; exact
timestamp/pair/aspect keys are grouped with every source row and occurrence
retained. Near timestamps are not combined. Both bindings validate the native
result, require the UTC/POSIX assumption, retain unreviewed coverage status,
and fail rather than truncate oversized requests. No datasets are bundled.

On Windows, a local offline wheel installed in a clean environment passed 61
mandatory tests without skips, including four collection tests. Node's native
build passed eight tests, its separate Clippy and format checks passed, and a
TypeScript 5.8.3 consumer compiled under `--strict`. The Rust validation gate
passed offline with optional owner-data tests ignored in its standard run.
The locally installed Python and Node builds returned identical grouped
records and source provenance for 61,012 events in 347 local files, queried
in 14 bounded windows. These integration checks do not certify the underlying
astronomy or full coverage. No updated npm or PyPI package was published.

## 2026-11-29 — Optional direct Chiron boundary probe

The local Swiss bridge now offers explicitly selected direct Chiron positions
without the unrelated seven-day backend latitude-speed calculation. It keeps
the default backend-only behavior, reports the selected mode in its identity,
requires an absolute ephemeris directory and refuses source errors/fallbacks.
In 1,000 selected post-January-12 local probes, direct and backend Chiron
longitude/speed values were equal; this is same-library parity only.
On Windows, `node --test tools/providers/test-legacy-swiss-position.cjs
tools/test-legacy-aspect-local-runner.cjs` passed 14 tests;
`python -m unittest discover -s tools -p 'test_audit_aspect*' -q` passed
7 tests, and the offline `python tools/validate_rust.py` gate passed with
optional owner-data tests ignored in its standard run.

A separate draft-PR scanner experiment produced 182 unreviewed candidate
brackets for 0675-01-04 through year end: the 6-hour and 3-hour grids matched,
and 180 later brackets matched the earlier backend-only partial scan. Two
Moon–Chiron candidates were added before January 12. The engine rejected a
January 3 direct request. No independent accuracy, complete year, time-scale
or scientific coverage claim follows; the scanner and candidate data remain
local and unshipped. Details and hashes are in `CHIRON_0675_PARTIAL_2026-11-29.md`.

## 2026-11-29 — Fatal provider exit and partial 0675 probe

The local Swiss bridge now terminates on a fatal request even when its caller
keeps stdin open, and ignores any buffered request after the failure. A
synthetic test reproduced the previous hang; invalid input, source errors and
fallbacks now exit promptly. A real Rust process-provider request outside the
locally available range also returned an error. This is not a timeout for all
possible provider stalls.
On Windows, `node --test tools/providers/test-legacy-swiss-position.cjs
tools/test-legacy-aspect-local-runner.cjs` passed 12 tests, and
`python -m unittest discover -s tools -p test_audit_aspect_residuals.py -q`
passed 4 tests. The offline `python tools/validate_rust.py` gate passed;
optional owner-data tests were ignored in that standard run.

The backend's auxiliary seven-day Chiron latitude-speed lookup makes a local
January 5, 0675 request fail even though its current-time JD is after the
engine's nominal lower bound. A conservative, separately saved local scan
from January 12 to year end returned 180 unreviewed Chiron candidate brackets
across 14 pairs, with matching 6-hour and 3-hour grids. A separate 0676
same-provider nearest-neighbor comparison found all 203 candidates in both
directions within 30 seconds. Neither check certifies completeness, accuracy,
time scales or early-January events. Details and hashes are recorded in
`CHIRON_0675_PARTIAL_2026-11-29.md`.

Local Chiron-only recovery also completed 0741–0799 (10,374 candidates) and
1741–1840 (17,590 candidates); Python/Node and Rust structural parity passed.
The same-provider residual audits found maximum magnitudes 9.517814 and
9.072598 arcseconds respectively, without a predeclared acceptance criterion.
Combining these and earlier individually SHA-checked files yields an unreviewed
local inventory of 347 annual files for 0676–0799 and 1627–1849, containing
61,012 recorded candidate identities. Mixed generator revisions, unpinned
dependencies and unresolved scientific completeness preclude a coverage or
accuracy claim. Hashes and further caveats are in
`LEGACY_ASPECT_RESIDUAL_AUDIT_2026-11-29.md`.

## 2026-11-29 — Batch residual diagnostics

An explicit bounded multi-year wrapper verifies a pinned complete batch
summary and every staged source before calling the existing per-year audit.
It keeps distinct year reports, records failures, limits parallelism and
whole-year runtime, and checks self-reported provider metadata consistency.
It never asserts scientific coverage or accuracy. Synthetic tests exercise
the real process protocol, source corruption, output preservation,
inconsistent provider metadata and timeout handling.

Local Chiron-only batches for 0709–0740 and 1701–1740 staged 5,593 and
7,029 records. Rust retained all source occurrences, Python/Node matched all
records, and same-provider batch audits measured every candidate. Maximum
absolute residuals were respectively 9.199923 and 9.047725 arcseconds,
with none above 10 arcseconds; no tolerance was preapproved and no coverage
is certified. Input and output hashes are recorded in
`LEGACY_ASPECT_RESIDUAL_AUDIT_2026-11-29.md`. No data was published.

## 2026-11-29 — Aspect residual diagnostics

The local, explicit provider diagnostic now measures angular residuals for
each SHA-pinned Chiron candidate, validates responses and fails on timeouts or
wrong identities without overwriting an output. It forces UTC in the provider
process; the source time scale remains an assumption. All 15,307 candidates
from 0676–0700 and 1639–1700 were measured against the same local model:
5,842 exceeded 1 arcsecond, none exceeded 10, and the largest magnitude was
9.4288123 arcseconds. This is not independent scientific validation or an
acceptance tolerance. Three selected 1665 Moon–Chiron candidates were also
compared against separate Horizons responses and the measurements reproduced
offline. No coverage, accuracy, source independence or import is certified.

The new local batches 0676–0700 and 1679–1700 contain 4,407 and 3,886
unreviewed candidates respectively. Rust retained all source occurrences and
the local Python/Node readers returned identical records for each year.
Details, hashes, scientific conventions and commands are documented in
`LEGACY_ASPECT_RESIDUAL_AUDIT_2026-11-29.md`. No data or kernels are bundled.

## 2026-11-29 — Bounded long-window recovery

The experimental local runner's six-hour boundary search now permits 100,000
steps per direction (about 68.4 years), still fails closed on exhaustion,
and includes the failing pair/aspect/time/direction in the error. This fixes
the premature 20,000-step failure observed for Uranus–Chiron in 1662. A
synthetic test exercises both the former boundary and the new cap; the local
1662 diagnostic completed, and 1700/1919 raw hashes remained unchanged.
Three local 1665 source times were measured against Horizons, but no tolerance
was predeclared and the sample is not an accuracy or completeness certificate.
On Windows, `node --test tools/test-legacy-aspect-local-runner.cjs
tools/providers/test-legacy-swiss-position.cjs` passed 11 tests;
`python -m unittest discover -s tools -p test_run_legacy_aspect_batch.py -q`
passed 7 synthetic tests; and `python -m unittest discover -s tools -p
test_audit_uranus_chiron_1665.py -v` passed 2 synthetic tests. The offline
`tools/audit_uranus_chiron_1665.py` command reproduced the three reported
residuals from pinned local inputs. `python tools/validate_rust.py` passed
offline, including the release build; optional owner-data tests were ignored.
The corrected batch for 1662–1678 completed all 17 years and staged 2,995
unreviewed Chiron records. Python and Node agreed on every record, and the
Rust collection retained all source occurrences. Combined with the 1639–1654
batch and the seven successful 1655–1661 files from the initial partial run,
the local 1639–1678 span has 7,014 staged records. The earlier 1675 success
was counted only once. The corrected batch summary SHA-256 is
`0ab7e28788cbf3ab2a6073a97e4e324962b653d05e431b3cb0745fa4f83a092b`;
the partial 1655–1678 summary is
`5972409656f907f6696cd2195103d68940310482f1b8721af0e19225aa9fb94b`.
These are structural checks of unreviewed local output, not proof of coverage.
No dataset, kernels, package or release is published by this change.

## 2026-11-29 — Multi-file legacy aspect queries

An experimental Rust collection groups exact aspect keys across separately
authenticated caller-supplied archives and retains every source digest and
ordinal. It does not infer scientific identity, time provenance or coverage;
nearby timestamps remain distinct. Queries cap source occurrences and fail
without truncation. Python and Node remain single-file readers.

The local Chiron-only batch for 1639–1654 staged 2,793 unreviewed candidates
in 16 files. Its local summary SHA-256 is
`01675cc4136aead5eadb19acb5838101e058e6b63fc4e7879374857d307a8544`.
The collection retained every occurrence in those files; locally built Python
and Node single-file readers returned matching records for all 16 files.
Source hash checks and cross-file structural parity do not authenticate the
ephemeris inputs, establish completeness, or validate historical times. No
candidate data is included or published by this change.

## 2026-11-29 — Legacy terminal singleton boundary

The local development runner now extends an aspect interval when its only
sample occurs at the final sample time, including when another pair occupies
the last global list position. A synthetic behavioral regression checks the
terminal, nonterminal and both-boundary cases. This does not prove detection
of unsampled crossings, complete singleton handling, or physical accuracy.
Three real Chiron-only runs for 0700, 1700 and 1919 reproduced the prior
corrected source output hashes byte-for-byte; those were the only years used
for that particular before/after byte comparison.
The bounded local batch orchestrator now keeps per-year logs, raw and staged
files, and an explicit failure summary. Seven synthetic safety tests passed;
the real 1637–1638 run staged 379 unreviewed identities with Python/Node
parity. An empty ephemeris directory failed without producing a staged file,
and reusing an output directory was rejected. An additional 12-year run
staged 2,139 candidates with the same cross-binding parity. These checks do
not certify coverage or numerical accuracy.
Two Sun–Chiron samples from 1637/1638 were compared to Horizons and verified
offline against pinned response hashes; their residuals are measurements,
not acceptance tests.

## 2026-11-29 — Legacy provider lunar points and fallback handling

The separate local Swiss bridge now forwards the backend-defined true south
node and osculating perigee, and rejects failed/non-finite speed-enabled
calculations or SWIEPH fallback. Five synthetic provider tests passed. In a local
Windows smoke, both derived opposition pairs and Chiron returned numeric
samples in 0700, 1700 and 2026; a missing kernel directory and Chiron in year
0000 both failed without output samples. The bridge has not authenticated its
backend revision or kernels; no astronomy or coverage is certified.
The first `python tools/validate_rust.py` attempt ran out of space on D:;
after removing only build caches produced by these worktrees, the same
validator passed locked metadata, formatting, Clippy, workspace tests and
release build with `CARGO_TARGET_DIR` in a temporary directory on C:.
Three optional owner-data tests were ignored.

## 2026-11-29 — Scope-dependent Chiron and Mars–Pluto reference samples

An isolated Chiron-only 1700 run reproduced all 160 Chiron exact identities
from the full scan and found two further candidates. The focused
Chiron–Uranus square has an independent Horizons sign-change bracket, though
its timing and conventions remain unresolved. A local provenance-preserving
union has 2,049 unreviewed records. Four separate Horizons samples compare two
1700 Mars–Pluto candidate pairs; the newer timestamps have smaller residuals
in these samples only. Two synthetic audit tests and both pinned real-file
audits passed; no completeness or scientific accuracy is certified.
Additional local Chiron-only probes staged 186, 161 and 155 records for 0700,
1627 and 1849 respectively, with matching Python/Node reader results. Two
Sun–Chiron Horizons samples for 1627/1849 were reproduced by an offline
hash-pinned audit; 0700 has no corresponding Horizons Chiron reference.
An isolated experimental correction for global-index boundary checks yielded
194, 164, 165, 159 and 165 Chiron candidates in 0700, 1627, 1700, 1849 and
1919 respectively; every prior exact identity remained present. Python/Node
reader results matched, and a hash-pinned exact-set audit ran for each year.
Two newly found 1700 Chiron–Mercury trines were compared to Horizons; neither
their accuracy nor year coverage is certified.
Corrected complete-pair scans recovered 32 additional exact identities in
1700 and 27 in 1919, without losing previous identities. Corrected full and
focused scopes agreed on all 165 Chiron candidates in each year; local
Python/Node readers matched on the 2,079 and 2,229 staged records. Four
additional hash-bound exact-set audits reproduced these counts.
The local-only runner makes the observed boundary adaptation reproducible
against the exact inspected backend script, aborts on position errors or
fallback, and writes only to a new explicit directory; it does not pin
dependencies or kernels and does not claim accuracy or completeness.
Four synthetic Node runner tests passed, and a local 1700 Chiron-scope run
reproduced the corrected source SHA-256 byte-for-byte. A second attempt using
the same output directory failed with `EEXIST` without changing that file.
The runner completed a 13-year local Chiron-only batch (0701–0704,
1628–1632, 1845–1848); all 2,278 staged identities had Python/Node parity.
Four Sun–Chiron Horizons samples were reproduced by a hash-pinned audit;
this provides neither complete coverage nor a declared accuracy tolerance.

## 2026-11-29 — Chiron candidate and time-model diagnostics

An isolated 1700 run produced 2,047 candidate identities, including 160
Chiron records; 1,883 earlier identities have diagnostic nearest timestamps
in the new file, 513 more than a minute away. Local Python/Node results match.
One Sun–Chiron Horizons sample has −4.8708″ residual. An ancient-time probe
found a 75.263-second ΔT model difference, with further disagreement after
approximate dynamical-time alignment. Three synthetic audit tests passed and
the hash-pinned real-file audit completed. No accuracy or coverage is certified.

## 2026-11-29 — Local candidate recovery and reference samples

An isolated guarded legacy calculation and provenance-preserving staging
produced 2,204 local 1919 candidates including 161 involving Chiron, and
2,013 partial year-0000 candidates with Chiron excluded. Both local Python
and Node readers matched on the staged outputs. A separate negative-year
parser experiment recovered three first-day candidates, including a source
window beginning in year −0001; staging and the Rust reader now handle signed
four-digit years. The combined local year-0000 file contains 2,016 candidates.
Five
hash-pinned Horizons comparisons are reproducible offline; the January 3
sample differs by −73.9458 arcseconds under the chosen assumptions. First-day
coverage, historical Chiron, dataset completeness and scientific review
remain open. No owner data or ephemeris kernels are included in the repository.

Windows validation: `python tools/validate_rust.py` passed locked metadata,
fmt, Clippy, workspace tests and release build; three optional owner-data
tests were ignored. A freshly built local wheel passed all 57 installed
Python acceptance cases without skips; the local Windows Node binding passed
three aspect tests. Both bindings returned identical records from the full
2,016-candidate file and the three-record first-day source. The 15 synthetic
legacy-audit/staging tests and two reference-audit tests also passed.
Re-auditing all 2,198 original six-degree files after the timestamp change
produced the identical report SHA-256
`4b624d793c1d0d3c036d9b67deabe8d8c1c3b7d54d75b96a9a03b99dc92d3aba`;
this verifies report parity, not astronomical completeness.

## 2026-11-29 — Declared continuous point relationships

- The Rust core represents the historical convention's true-node and
  osculating-apsis opposition as a caller-declared half-open interval, never
  as a discrete crossing. Exact names match in either order; the caller must
  establish convention and point availability. It does not verify data or
  coverage and is not yet wired into the experimental candidate generator.
- Windows: `python tools/validate_rust.py` passed locked metadata, fmt,
  Clippy, workspace tests and release build. Three optional owner-data tests
  were ignored; the new pair and interval tests are synthetic. No astronomy
  or 0000–2200 coverage is certified.

## 2026-11-18 — Non-hour IANA fixture integration review

- Reconciled PR #26 with current main and preserved both historical log and
  validation entries. On Windows, 47 Node tests across IANA, Rome, UTC and
  Markdown fixtures passed; the link checker and Rust fmt gate passed.
- Node 22.18.0 / ICU 77.1 / tzdb 2025b independently checked all five
  local-date boundary pairs and durations, including Lord Howe's half-hour
  transitions. These are fixture checks, not a shipped `onDate` adapter.

## 2026-11-18 — Rome event-membership fixture integration review

- Reconciled PR #27 with main, preserving both historical log and validation
  entries. Its six UTC day boundaries match the date-only Rome fixture already
  on main. Synthetic event IDs test half-open membership at microsecond
  boundaries; they do not prove an actual `onDate` implementation exists.

## 2026-11-18 — Combined Python gate and Windows temporary-fixture audit

- Reconciled PR #14 and dependent PR #31 with main. Removed a duplicated Moon
  gap warning from a test fixture: main and the older PR had each added it.
  No phase, coverage or scientific data semantics were relaxed.
- The first full Windows Rust run exposed a pre-existing race: parallel
  `p0-verify` unit tests could obtain the same clock tick and silently
  overwrite each other's temporary file. Added an atomic suffix, exclusive
  file creation and a 64-live-archive isolation regression.
- Windows/Python 3.12: 42/42 source tests, 9 focused Unicode tests, 16
  synthetic CSV/P0 tests and runner regressions 11/11 and 14/14 passed.
  The official Rust validator passed fmt, locked Clippy, workspace tests
  (one separately handled optional snapshot test ignored) and release build.
  A freshly built Windows wheel installed offline in a clean venv passed
  51/51 mandatory cases and 3/3 snapshot smoke cases; 5,115 synod probes
  matched the reconstructed PR #6 CSV. Its manifest is not an independent
  trust anchor. No astronomical coverage was certified.

## 2026-11-18 — Windows Rust workspace formatting validation

- Applied `cargo fmt --all` to the existing workspace so the documented
  whole-workspace formatting gate passes with Rust 1.99.1 on Windows. This is
  a formatting-only change; no dataset or coverage policy was modified.
- `py -3.12 tools/validate_rust.py --archive <reconstructed-P0> --sha256
  c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`
  passed format, locked Clippy, workspace tests, release build, and
  Python/Rust P0 byte-audit parity (761 blocks, 380,844 records). The
  separately ignored real-snapshot test was not part of this invocation.
- The snapshot and hash derive from PR #6's manifest, not independently
  authenticated original exports. This result does not certify astronomy,
  source provenance, completeness, or data distribution rights.

## 2026-11-17 — Event-family audit: planet-pair aspects, stations and speed extrema (draft)

- Owner requests all pairwise exact conjunctions 0°, sextiles 60°, squares 90°, trines 120°; ingress into signs; station/return-to-direct moments; and maximum apparent longitude speed, with missing algorithms explicitly tracked.
- Inspected public Rust generator: `station_candidates` and `ingress_candidates` exist as unverified brackets; Moon phases 0°/90°/180°/270° are **not** generic planet-pair aspects. Inspected private legacy reference: `backend/routines/calcolo-aspetti-per-db.js` and `backend/services/astrology/aspetti-func.js` have an old aspect detector, **not ported/validated** in Rust. No speed-extrema Rust search found.
- Added [ASTRONOMICAL_EVENT_ALGORITHMS](ASTRONOMICAL_EVENT_ALGORITHMS.md), revised the G3A–G3D roadmap, proposed separate offline API and dataset families without changing P0. Distinguished one instantaneous velocity-zero station from optional conventional near-zero-speed intervals. Updated read-only coverage notes: entirely **unknown** for aspect pair/type and speed extremum body/type until independently reviewed.
- Documentation only: no Rust algorithm code written for new families, no new dataset generated, no astronomical golden-timestamp parity or release. Next: implement independent synthetic pairwise exact-aspect brackets first, then separately speed extrema, versioned schema and reviewer gates. No Actions or DB writes.

## 2026-11-17 — Contributor interval guide and readable missing-date inventory (draft)

- Added `docs/CONTRIBUTING_EVENT_RANGES.md` to distinguish independent code/provider contributions from owner-authorized P0 gap calculations; requires bounded UTC intervals, methodology, independent comparison, a draft PR and no dataset/credential sharing.
- Added `docs/COVERAGE_STATUS.md` as the public register: two verified **source-anchor anomalies** for Moon synods (1918–1920, 2017–2019), the broad 2099–4836 ingress **investigation range only**, and explicitly **unknown** coverage for other family/body pairs. No missing astronomical events or scientifically complete epochs are asserted.
- Added read-only `tools/report_missing_intervals.py` for plan/calculate staging files: makes UTC `[start,end)` ranges, source IDs, stage status, audited windows and unchecked gaps between supplied windows visible; rejects untrusted completion flags, inconsistent dataset/body/family/threshold and overlapping windows. Links from README, CONTRIBUTING and regeneration guide.
- Verified `python3 -m unittest tools/test_report_missing_intervals.py -v`: **7/7 pass**, all synthetic. No real P0 snapshot available/used, no scientific parity, release, import, GitHub Actions or merge. Next: authorized P0 interval-by-interval report, independent scientific review, explicit maintainer approval before any coverage manifest is marked complete.

## 2026-11-14 — Unicode normalization aliases in offline wheel ZIP preflight (draft PR #5)

- **Issue:** the pre-install wheel checker canonicalized paths using `str.casefold()` but did not consider canonically equivalent Unicode spellings, such as `café.py` versus `cafe\\u0301.py`. ZIP entries with distinct raw names can resolve to the same name on Unicode-normalizing filesystems.
- **Implementation:** `tools/wheel_contents_policy.py` now applies `unicodedata.normalize("NFC", name.rstrip("/").casefold())` before checking duplicate/case-insensitive entries and file-versus-implicit-directory conflicts. No wheel is installed or extracted by this gate. Existing path limits, dataset exclusions, ZIP CRC, identity metadata and symlink checks are unchanged.
- **Regression:** extended the existing `test_case_insensitive_windows_wheel_paths_must_not_collide` method in `tools/test_wheel_contents_policy.py` with composed/decomposed accented names, both traversal orders of a file/implicit-directory alias, and a safe distinct-name positive case. Test method count remains **16**; no change to the existing **54-test** packaging preflight minimum.
- **Actually checked:** 5/5 focused Python 3.13.5 ZIP cases **PASS** in a local isolated reproduction of the exact normalization and path-collision logic, with real `zipfile.ZipFile` member names. GitHub connector readback confirms the committed code and test additions. **Not run:** the full committed `tools/test_wheel_contents_policy.py` suite, all 54 packaging preflight tests, Python 42 source tests, 51 installed-wheel tests, Rust/Cargo/PyO3, or authorized owner-data parity.
- **Next:** on a full branch checkout run `python -m unittest discover -s tools -p test_wheel_contents_policy.py -v`, `python tools/validate_wheel_preflight.py`, then the locked Rust/wheel and independent original CSV/P0 gates. Keep PR **draft**; no GitHub Actions, release, merge, dataset edits or scientific-completeness claim.

## 2026-11-18 — Windows Python discovery roots

On Windows/Python 3.12, the source preflight stopped after 26 tests because
`unittest.defaultTestLoader` retained the first discovery root and refused
the separate `tools` directory. The wheel gate used the same shared loader.
Both now instantiate a fresh loader per suite; real sequential discovery in
distinct temporary directories is covered for each gate.

With the local fix, source preflight passed 42/42; gate regressions passed
11/11 and 14/14, and the synthetic CSV/P0 suite passed 16/16. The original
branch lockfile was stale; a Cargo-generated offline lockfile in the isolated
checkout allowed maturin 1.16.0 to build a Windows abi3 wheel. Offline
installation in a clean venv passed 51/51 mandatory tests, including 9
compiled-native fixture tests. The generated lockfile has not been reviewed
for integration. This does not establish real-source CSV/P0 parity or
astronomical coverage. The global Rust fmt gate remains outstanding.

## 2026-11-14 — Reject Win32 superscript COM/LPT device names in Python wheels (draft PR #5)

- **Confirmed portability gap:** the existing case-insensitive ZIP wheel path policy rejected ASCII device basenames `COM1`…`COM9` / `LPT1`…`LPT9`, but not `COM¹`, `COM²`, `COM³`, `LPT¹`, `LPT²`, `LPT³`. Microsoft officially documents that Windows treats the ISO-8859-1 superscript digits as reserved device-name suffixes, even in subdirectories and before filename extensions (`https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file`). Those ZIP members could therefore bypass the wheel preflight while being invalid/ambiguous on Windows.
- **Changes on PR #5:** extended `_WINDOWS_DEVICE` regex in `tools/wheel_contents_policy.py` to match `[1-9¹²³]` for COM/LPT, preserving existing ASCII behavior and allowed ordinary filenames. Expanded existing direct-regex and end-to-end ZIP wheel regressions in `tools/test_wheel_contents_policy.py` with mixed-case superscript basenames, extension variants and nested directory members. The method count stays **16** for this file, and the existing mandatory non-Rust wheel preflight remains **54** minimum tests with additional checked subcases.
- **Actually executed:** 3/3 targeted Python 3.13 tests in a standalone local script mirroring the exact updated regex and helper: six reserved names, five safe lookalikes, and real ZIP members with superscript path components. Also reran existing exact-blob local `test_wheel_identity` and `test_validate_wheel_preflight` suites: **17/17 PASS**. Total locally executed this increment: **20/20**. The targeted three did not execute the entire committed wheel policy module, so they are not a 54-test acceptance result.
- **Pending:** execute `python -m unittest discover -s tools -p test_wheel_contents_policy.py -v` and `python tools/validate_wheel_preflight.py` on a full checkout; review/regenerate stale `Cargo.lock` with real Cargo, run Rust/PyO3 build and 51 installed-native Python acceptance, and separately verify authorized original 380,844-event dataset parity. No dataset edits, Github Actions, merge, release, deployment or wheel distribution.

## 2026-11-14 — Source CSV/Python parity rejects JSON numeric type coercion (draft PR #5)

- **Verified defect:** the independent source-to-native `assert_parity` oracle used ordinary Python `==` for expected record and phase fields. Python considers `11 == 11.0` and `1 == True` true, despite original PostgreSQL source IDs being integers and the Rust JSON contract distinguishing integers, floats and booleans. A type-corrupted native source ID could therefore pass the oracle without being detected.
- **Code:** `tools/verify_python_synods.py` now requires the exact Python JSON-decoded type as well as the expected value for all mandatory row fields and phase fields. Existing explicit-null, field-presence, SHA-256, recorded-phase and unknown-coverage checks remain intact. No event computation or underlying scientific record changed.
- **Regressions:** extended the pre-existing `test_wrong_source_row_id_is_detected` method in `tools/test_verify_python_synods.py` with integer-to-float, integer-to-string, integer-to-boolean (original ID 1) rejection and a valid integer/null success case. The independent oracle module still has **16 test methods**, so the source-only **42** and installed-native **51** required counts are unchanged.
- **Verification performed:** 2/2 isolated CPython regression checks of type-exact equality PASS; the original `11 == 11.0` false-positive was reproduced. GitHub readback confirmed exact-type comparisons in both record and phase checks, the new test cases and the unchanged 16-method count. **The complete committed 16-case CSV-oracle suite was NOT executed in a checkout**, nor were the 42 source-only tests, 51 native wheel acceptance, Cargo/Rust build or authorized owner-archive parity.
- **Next gate:** in a complete checkout run `python -m unittest discover -s tools -p test_verify_python_synods.py -v` and `python tools/validate_python_sources.py`, then the remaining Cargo/PyO3, installed-wheel and trusted archive/CSV gates. Keep PR #5 **draft**; no main merge, release, GitHub Actions, dataset edits, backfill, production changes or claim of verified historical coverage.

## 2026-11-14 — Pre-Cargo wheel and build gate expanded from 37 to 54 mandatory tests (draft PR #5)

- **Gap:** the earlier 37-case pre-Cargo packaging gate did not run the 17 existing `test_build_python_mvp.py` orchestrator regressions. The latter verify actual build-gate order, no-clobber artifact publication, copy interruption, concurrent publication, changed source input, and failed-native checks never leaving a releasable wheel. A build could therefore reach Cargo without these safety tests being executed.
- **Code:** `tools/validate_wheel_preflight.py` now includes a fourth required test module, `test_build_python_mvp.py` (minimum 17), alongside ZIP path/dataset (16), wheel identity (9), and isolated installation (12). Minimum **54** discovered non-skipped tests, new methods run automatically; any failure/skip/expected failure/partial run aborts before Rust/Cargo/maturin. `tools/test_validate_wheel_preflight.py` now declares **8** tests and explicitly requires a failure of the new fourth suite to abort without continuing.
- **Actually executed against exact committed sources:** CPython 3.13.5 `python -m unittest -v test_validate_wheel_preflight test_wheel_identity` **17/17 PASS**. Local files were verified with `git hash-object` against source GitHub blob SHAs: `validate_wheel_preflight.py` `0c2f19330aea1836c9086db70915190b09537ff2`, `test_validate_wheel_preflight.py` `782be0c42d3264e9fafb275ee9bccb7d4caa659e`, `wheel_identity.py` `997d3109226ba9c8a0ff11e5150448a84768bd3a`, `test_wheel_identity.py` `c5fadaaa7c91456336b201ff8b3d58e130cb041f`. Full existing 9/9 wheel identity cases passed. Earlier 7-test preflight gate had been executed; 8/8 updated tests passed in this increment.
- **Not executed:** the complete 54-case preflight on the full checkout, the 16 wheel ZIP checks, 12 isolated-install policy checks, the 17 actual builder-orchestrator checks, locked Cargo/Rust/PyO3 compilation, the installed-wheel 51-test gate or original 380,844-event owner-data parity. A stale tracked Cargo.lock and missing Rust toolchain remain the native blockers.
- **Next:** on a complete checkout run `py -3 tools\validate_wheel_preflight.py`, then `py -3 tools\prepare_cargo_lock.py --apply` after reviewing git status with a genuine Cargo toolchain; build/install native wheel and execute all scientific parity gates. PR remains draft; no merge, GitHub Actions, publish, or owner-data mutation.

## 2026-11-14 — Mandatory non-Rust wheel-policy gate before Cargo and wheel publication (draft PR #5)

- **Motivation:** ZIP/path, metadata and installer-orchestration tests existed, but the actual `build_python_mvp.py` pipeline did not run them; failures such as the previously inert Windows device-name regex could therefore escape into a successful native build. The 42 Python source and 15 synthetic P0 gates do not cover those packaging checks.
- **Implementation:** added `tools/validate_wheel_preflight.py`: fail-closed unittest runner covering `test_wheel_contents_policy.py` (>=16), `test_wheel_identity.py` (>=9), `test_verify_python_wheel.py` (>=12), **37 minimum tests**. It discovers new test methods automatically, rejects missing sources/case-count drops, failures, skips, expected failures, unexpected successes and interrupted/partial runs. `tools/build_python_mvp.py` now runs it after the Python source/P0 gates and **before Rust/Cargo, maturin and wheel publication**.
- **Regression authored:** `tools/test_validate_wheel_preflight.py` (seven methods) covering a real passing unittest suite, missing modules, dropped test counts, actual skips/expected failures, real early-stop, and sequential main gating. Updated the existing `tools/test_build_python_mvp.py` orchestration suite (now 17 methods), shifting mocked command positions and requiring a new wheel-policy failure to prevent Cargo/maturin and leave `dist/` absent.
- **Actually executed:** on Python 3.13.5, the **exact GitHub-blob-identical** `validate_wheel_preflight.py` and `test_validate_wheel_preflight.py` were copied to a local isolated directory, verified by `git hash-object` (SHAs `eca88515b692fe10e410f78e920a886409d3eac6`, `ec06d3c5378c50849f94d5c02a58aeae33d9d5d1`), and ran `python -m unittest -v test_validate_wheel_preflight`: **7/7 PASS**, plus `python -m py_compile` PASS. A first mirror run revealed the test's reliance on full checkout files even while its runner was mocked; made that regression self-contained with temporary placeholder paths, and then all 7 tests passed. GitHub cross-file readback additionally verified test-module baselines (16, 9, 12) and builder gate order (source → P0 → wheel preflight → Rust → maturin → installed wheel verifier).
- **NOT executed:** the full 37 existing wheel-policy tests or changed 17-test build-orchestration module on a complete checkout; no Cargo/Rust/PyO3 compilation, installed native wheel, 42/51 primary acceptance, or original 380,844-event CSV/P0 parity. The tracked `Cargo.lock` remains stale. No GitHub Actions, main merge, release, deployment, or owner-data modification.
- **Next:** run `python tools/validate_wheel_preflight.py`, `python -m unittest discover -s tools -p test_validate_wheel_preflight.py -v` and `python -m unittest discover -s tools -p test_build_python_mvp.py -v` in a full checkout, then regenerate/review `Cargo.lock` with genuine Cargo and complete native/owner-parity gates.

## 2026-11-14 — Configurable fail-closed independent P0 audit timeout (draft PR #5)

- **Need:** the full owner 380,844-event P0 archive may take longer than the hard-coded 900 seconds on slower Windows/macOS/Linux hosts. The bounded subprocess helper supports custom deadlines, but the actual `tools/validate_rust.py` CLI and direct `run_gates()` interface could not pass one.
- **Implementation:** added optional `--audit-timeout-seconds N` / `run_gates(audit_timeout_seconds=N)`, forwarded to **both** real Python and Rust independent archive auditors. Default omitted argument retains existing 900 seconds and all byte limits. Values must be strictly positive and finite numeric scalars, checked before any Cargo command. Existing injected test seam, Cargo lockfile/fmt/Clippy/test/release sequence, digest and physical-byte parity and negative coverage-certification remain unmodified. No original dataset, Rust core, archival format, wheel or public API changes.
- **Tests:** new `tools/test_validate_audit_timeout.py` (5 unittest methods): custom timeout arrives at both auditors; omitted argument leaves old default; invalid values fail before Cargo; CLI passes provided option; CLI `NaN` fails before Cargo. Executed in Python 3.13.5 with existing `test_validate_preflight`, `test_p0_u64_report`, `test_validate_bounded_integration` and `test_bounded_audit`: **31/31 PASS**, plus `python -m py_compile validate_rust.py test_validate_audit_timeout.py` PASS. All tested source hashes match GitHub: updated validator **`8a04a9594e6762d9a480b58d8e1debd4ab96ae70`**, new tests **`82c8b0781abd2aef4fce564c866541d3fac9cf38`**.
- **Not executed:** separate original `tools/test_validate_rust.py` (17 tests), full checked-out Cargo fmt/Clippy/test/release build, 42 Python source and 51 compiled-wheel cases, scientific original-data audit or native Windows run. No GitHub Actions, main merge, release or deployment. A user-customizable timeout is not an integrity bypass.
- **Next:** run complete existing validator suite and native Rust/PyO3 acceptance on a clean checkout, using the new option only if the owner archive needs additional time; confirm original 380,844-event parity.

## 2026-11-14 — Repair an inert Windows reserved-device filename regex in wheel preflight (draft PR #5)

- **Confirmed functional bug:** the regex in `tools/wheel_contents_policy.py` was written as raw Python syntax with double escapes (`\\\\.` and `\\\\Z` in the source pattern): these represented literal backslashes, so `_WINDOWS_DEVICE.fullmatch('CON')`, `'CON.py'` and `'NUL.txt'` all returned `None`. The path preflight therefore failed to reject real Win32 reserved device basenames. Earlier broad wheel tests documented intended rejection but were not run against the committed full module.
- **Code fix:** corrected the optional dot+suffix and absolute end assertion to `r'(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\\..*)?\\Z'` **with single regex escapes**. The helper now rejects device basenames with or without extensions; other wheel/dataset and metadata validations remain intact.
- **Regression:** added `test_windows_device_name_regex_directly_matches_with_extensions` in `tools/test_wheel_contents_policy.py`, explicitly checking 9 reserved names and 7 valid near-matches at both regex and helper level. Current module has **15 test methods**. This directly catches the original double-escaping defect.
- **Actually executed:** `python` 3 isolated real unittest methods **3/3 PASS** on the exact old/fixed regex and helper logic: old-pattern defect reproduced, 9 reserved names rejected, 7 valid names permitted. GitHub source and test changes published in draft PR #5. **Not executed:** committed complete 15-case wheel policy suite, wheel installation, locked Cargo/Rust/PyO3 build, 42 source / 51 native acceptance and authorized 380,844-event archive parity.
- **Next:** run `py -3 -m unittest discover -s tools -p "test_wheel_contents_policy.py" -v` on a full PR checkout; regenerate/review stale Cargo.lock using real Cargo and run the complete installed-wheel and scientific parity gates. Do not merge, run GitHub Actions, release, publish, or change datasets/production.

## 2026-11-14 — Block inherited pip settings from redirecting isolated M0 wheel installation (draft PR #5)

- **Risk:** the offline prebuilt-wheel verifier sanitized inherited `PYTHONPATH`/`PYTHONHOME`/`PYTHONUSERBASE`, but still passed arbitrary `PIP_TARGET`, `PIP_PREFIX`, `PIP_USER`, `PIP_ROOT`, index and `PIP_CONFIG_FILE` settings to its pip subprocess. A developer's global pip configuration could silently redirect the claimed temporary-venv installation or alter its isolation.
- **Implementation:** `tools/verify_python_wheel.py::run_checked` strips all `PIP_*` variables for every subprocess in the verifier and sets `PIP_CONFIG_FILE=os.devnull` to disable inherited pip config files, in addition to the existing Python import environment sanitization and explicit `--no-index --no-deps` pip flags. No wheel, owner dataset, event record or Rust source changed.
- **Regression:** added `test_real_subprocess_strips_inherited_pip_target_and_config` to `tools/test_verify_python_wheel.py`; it actually launches CPython under injected hostile pip variables and checks child environment is exactly `{PIP_CONFIG_FILE: os.devnull}` for tracked pip/import keys. The committed module now declares 11 test methods.
- **Executed locally:** 2/2 real-subprocess tests on Python 3.13.5 using an isolated copy of the exact committed `run_checked` function: hostile PIP_* overrides are absent in the child, and a child exiting 7 fails closed with RuntimeError. **Not executed:** the entire committed 11-test module from a full checkout, actual pip wheel install, locked Cargo/Rust/PyO3 build, 42 source / 51 installed-native Python tests and authorized 380,844-event parity.
- **Next:** execute `python -m unittest discover -s tools -p test_verify_python_wheel.py -v` in the full branch checkout, regenerate/review the stale `Cargo.lock` with real Cargo, and prove native wheel install and owner-data parity. No main merge, Actions, release or production changes. PR #5 remains draft.

## 2026-11-14 — Guard direct `run_gates` invocations before Cargo (draft PR #5)

- **Problem:** the command-line entry point `validate_archive_options` checks trusted `--sha256` syntax and archive existence, but callers that invoke `run_gates` directly could bypass those checks. Missing independent `tools/audit_p0_bytes.py` was also detected *after* five potentially expensive Cargo gates.
- **Patch:** `tools/validate_rust.py` now fails **before Cargo** for missing/malformed SHA-256, a digest supplied without an archive, missing archive files or a missing independent auditor; retains the established `trusted --sha256` error. The five existing Cargo gates and Python/Rust archive parity remain unchanged. No data, format, scientific coverage or public release touched.
- **New regression:** `tools/test_validate_preflight.py` (5 methods) requires `invoke.assert_not_called()` for all invalid cases. Tests exercise actual `run_gates` from an exact blob-matching local copy, without running real Cargo.
- **Actually executed:** Python 3.13.5 combined `python -m unittest -q test_validate_preflight test_p0_u64_report test_validate_bounded_integration test_bounded_audit` → **26/26 PASS** (5 new + 21 existing). GitHub `validate_rust.py` blob `8f829c12430dc1b57f8e01abca9f438e16890499` and new tests `d9d94cf04acd17c0d3398728f58e5f0f72b8d244` exactly match executed local files. Cargo unavailable in the execution runtime and direct container access to GitHub is DNS-blocked; changes were pushed via authenticated GitHub integration.
- **Still not executed:** existing full 17-method `tools/test_validate_rust.py` module; locked Cargo fmt/Clippy/tests/release; Python 42 source / 51 native wheel cases and authorized 380,844-record original dataset parity. A source-only test pass does not establish Rust compilation, scientific completeness or packaging readiness.
- **Next:** execute all source validation suites on a clean checkout; regenerate/review `Cargo.lock` with real Cargo, build native wheel, verify installed wheel and original archive against its trusted manifest. No main merge, GitHub Actions, release or deployment.

## 2026-11-14 — Strict Rust-u64 limits on independent audit JSON counts (draft PR #5)

- **Issue:** the Python parser accepts integer JSON values with more than 64 bits, while the native Rust archive audit works with bounded integer counters. The existing shape checker ensured positivity and type but not the maximum representable unsigned 64-bit value, permitting impossible Python-side count/byte claims to pass that first gate.
- **Changes:** `tools/validate_rust.py` adds the type-exact `_is_u64` predicate and uses it for the physical byte length (strictly positive), block/record counters and each family count. Existing Rust/Python digest, format, independent parity and scientific coverage checks remain. Added `tools/test_p0_u64_report.py` (5 methods) covering maximum representable values, overflow, Python boolean/float coercion and per-family count rejection. No astronomical data, source tables, VSEPH-P0 archive, Rust reader or public API altered.
- **Executed against exact tracked source:** Python 3.13.5 `python -m unittest -q test_p0_u64_report test_validate_bounded_integration test_bounded_audit` **21/21 PASS** in a local directory. Exact committed `validate_rust.py`, bounded executor, strict JSON parser, existing 16-test integration/helper suite and new five-test file matched their GitHub blob hashes. New validator SHA `759f7d79c52f09d91225e5f56b4adda85a4fa10c`; test SHA `2b17ff2eaf617690dec10415748119d616bdd301`.
- **Not run:** full existing 17-test `test_validate_rust.py` module, Cargo fmt/Clippy/tests/release, source-only 42/native wheel 51 checks, trusted original 380,844-event CSV/P0 parity, Windows native execution. Tests prove parser/schema behavior only; do not claim scientific completeness or MVP readiness. No GitHub Actions, merges, releases or deployments.
- **Next:** run the full `test_validate_rust.py` module on a fresh checkout, then Cargo locked and installed-wheel acceptance and authorized dataset parity.

## 2026-11-14 — Fix real build-blocking 14/15 independent P0 synthetic audit count (draft PR #5)

- **Confirmed defect:** `tools/test_audit_p0_bytes.py` declares 16 unittest methods: **15 independent synthetic cases** (including `test_duplicate_header_keys_rejected_with_intact_compressed_blocks`) and one optional real owner-data case. `tools/validate_p0_synthetic.py` still had `REQUIRED_SYNTHETIC = 14`, so its deliberate fail-closed count check stopped `build_python_mvp.py` before reaching Cargo even when all synthetic cases were valid.
- **Implemented:** updated the gate to require **15**, updated its existing count/early-stop/skip expectations, added a fifth gate test explicitly requiring the duplicate-header method, and corrected `tools/build_python_mvp.py`'s count documentation. Added current-state notes to `docs/VALIDATION.md`, `docs/PYTHON_MVP_BUILD.md` and `docs/ROADMAP.md`; older 14-test run logs remain historical.
- **Verification actually performed:** read back the latest source from GitHub and ran a structured cross-file consistency check: actual P0 test methods = **16**, optional owner test = **1**, mandatory synthetic tests = **15**, duplicate-header regression included, `REQUIRED_SYNTHETIC = 15`, gate selects every method except the optional owner test, rejects count mismatches, skips and expected failures, and all five gate-regression methods are present. All asserted source invariants passed. **Did NOT execute the actual 15 test bodies or the five gate tests in a full checkout**.
- **Remaining blockers:** `Cargo.lock` is still missing PyO3/tempfile/bindings packages; Cargo and rustc are absent from this runtime. On a full checkout run `python tools/validate_p0_synthetic.py`, `python -m unittest discover -s tools -p test_validate_p0_synthetic.py -v`, then regenerate/review the lock with actual Cargo and run all locked Rust/PyO3, 42 Python source / 51 installed-native cases and authorized 380,844-event dataset parity before promotion.
- **Safety:** no original dataset changes, no scientific-coverage claim, no merge, publish, deployment or GitHub Actions; PR remains draft.

## 2026-11-14 — Early Python P0 audit identity/shape gate before Rust (draft PR #5)

- **Observed inefficiency / failure ordering:** `tools/validate_rust.py` used to start both independent P0 auditors before it even parsed the Python report. A malformed Python audit, wrong trusted SHA-256, or mismatched reported physical byte length could unnecessarily trigger the full Rust verifier.
- **Code:** validate and parse the Python JSON report immediately after the bounded subprocess completes. `validate_audit_shape`, trusted `--sha256` comparison, and actual archive size check now happen **before** `cargo run ... p0-verify`. When all these checks pass, Rust audit, JSON schema validation, family counts, cross-reader parity, digest, experimental format and false coverage-certification checks still run unchanged. No record, dataset, release, astronomical computation, public API or Rust implementation change.
- **Tests authored:** two new methods in `tools/test_validate_bounded_integration.py` (**8 total**), checking mocked wrong Python SHA, wrong file size and malformed section counts, plus malformed JSON generated by a real synthetic Python child process. All stop before the Rust audit. Existing helper test suite still has eight methods.
- **Executed:** `python -m unittest -q test_validate_bounded_integration test_bounded_audit` under Python **3.13.5**, **16/16 PASS**; `python -m py_compile audit_report_json.py bounded_audit.py test_bounded_audit.py test_validate_bounded_integration.py validate_rust.py` **PASS** in an **isolated mirror** of the orchestration path. Byte-identical locally executed helper `7835ade64f2e30d17fabf50a976bc82136d531a7`, JSON parser `beaf5800acc173c6da951bdfad01aab4ec4df749` and integration tests `2d9ee15a85b6d5bb9fda6dc26316d62edb3b2a15` verified against GitHub blob SHAs. **Limitation:** local `validate_rust.py` is a reconstruction, not the complete tracked module.
- **Unexecuted:** the full checked-out 17-method `test_validate_rust.py` suite, native Rust Cargo checks, 42 Python source and 51 compiled wheel cases, and owner 380,844-record CSV/P0 parity. `Cargo.lock` regeneration and platform build remain required. No main merge, GitHub Actions, public release, deploy or scientific completeness approval.
- **Next smallest task:** run the three source orchestration modules on a clean, full branch checkout and fix any discrepancies; then run locked Cargo/PyO3 wheel gates and trusted original-data parity.

## 2026-11-14 — Install the exact wheel bytes checked by the offline policy (draft PR #5)

- **Defect:** `tools/verify_python_wheel.py` previously inspected the caller-supplied wheel path, then later invoked pip on the same external path after creating its venv. An unrelated process could replace that file between ZIP/dataset validation and installation (TOCTOU).
- **Change:** stage the input wheel with `shutil.copyfile` inside the verifier's private temporary directory, apply `inspect_wheel_contents` to the staged copy, and pass **that exact copy** to `pip install --no-index --no-deps`. On error the temporary copy is removed automatically; the original owner file is not modified. Existing Python source isolation, CLI import check, compiled-extension check and native acceptance gate remain required.
- **Regression:** `tools/test_verify_python_wheel.py` now asserts pip receives a different path with the same wheel filename. A new test overwrites the input wheel during the mocked venv creation step and verifies pip's staged input still matches pre-mutation bytes. The suite now declares **10** methods.
- **Executed:** two synthetic CPython 3.13.5 tests locally on temp wheel ZIPs: copied/inspected wheel survives source replacement; malformed ZIP copy fails parsing. **Not executed:** complete 10-method committed suite, pip installation, PyO3/Cargo builds, 42 source tests, 51 native-wheel tests or original 380,844-event parity. GitHub readback to verify committed code required separately.
- **Next:** execute `py -3 -m unittest discover -s tools -p "test_verify_python_wheel.py" -v` on a full checkout, regenerate/review known-stale `Cargo.lock` using real Cargo, compile and install a native wheel, and validate authorized dataset parity. No merge, release, dataset changes, GitHub Actions or production deployment.

## 2026-11-14 — Bounded P0 subprocess route integration regressions (draft PR #5)

- **Gap:** the eight `bounded_audit.py` child-process tests proved limits and timeout inside the helper, but did not guard the default `validate_rust.run_gates` wiring. A future accidental return to `subprocess.run(capture_output=True)` for Python/Rust auditors would bypass those protections.
- **Change:** added `tools/test_validate_bounded_integration.py` (six standalone unittest methods). They assert that all **five** Cargo gates stay on their existing runner, two P0 auditors use `run_bounded_audit`, an over-limit Python audit stops before Rust, a Rust-side timeout fails closed, and archive-less validation never calls the auditor. Two methods spawn real synthetic Python auditor processes for output overrun and silence/timeouts; Cargo is mocked. The scientific dataset and parser were not changed.
- **Executed:** `python -m unittest -v test_validate_bounded_integration` in a deliberately isolated local mirror of the relevant `run_gates` branch, with the exact `bounded_audit.py` helper and test module, on Python 3.13.5: **6/6 PASS**; `python -m py_compile test_validate_bounded_integration.py` PASS. New test blob SHA-1 **`b7e3f9202adf8fdae05f19a763f1220a763b8322`**, byte-identical to GitHub readback. Existing exact helper tests additionally **8/8 PASS**. **Important limitation:** the mirror did not contain the full unmodified repository `validate_rust.py` and its complete test suite; therefore this is an isolated integration preflight, not full-checkout acceptance.
- **Remaining gates:** run `python -m unittest discover -s tools -p test_validate_bounded_integration.py -v` and `test_validate_rust.py` on a clean checkout; execute Cargo fmt/Clippy/test/release, installed PyO3 wheel tests, and original owner-data CSV/P0 parity. No merge, release, GitHub Actions or new scientific completeness claim.

## 2026-11-14 — Reject Windows device/ADS ZIP member names before wheel installation (draft PR #5)

- **Observed risk:** the existing wheel ZIP preflight rejected traversal, exact/case-folded duplicates, symlinks and bundled datasets but still accepted Windows reserved names (`CON.py`, `NUL.txt`, `COM1.pyd`), NTFS alternate data stream syntax (`name:stream`), forbidden Windows punctuation, control bytes and trailing spaces/dots. Such member paths can behave differently on Windows than in a ZIP read on Linux.
- **Change:** added `unsafe_windows_component` to `tools/wheel_contents_policy.py` and checked all nonempty member path segments before any pip installation. Rejects device names with extensions, control characters below U+0020, `<>:"|?*`, trailing periods and spaces. Preserves ordinary names such as `console.py` and `com10.py`. No runtime, dataset, P0 binary, Rust crate or scientific API changes.
- **Tests authored:** `test_windows_reserved_names_and_ntfs_stream_paths_rejected` added to `tools/test_wheel_contents_policy.py` with 11 invalid cases and two allowed names; total declared wheel-policy tests 14.
- **Actually executed:** three local Python 3.13.5 synthetic unittest methods PASS using the exact helper predicate and real ZIP creation (11 invalid path cases, 4 positive paths, and a ZIP with an unsafe member). These isolated tests are not a full checkout run. GitHub read-back verified implementation/test files. **Not run:** committed 14-test policy suite, all Cargo/Rust gates, 42 Python source tests, 51 installed-native wheel cases and authorized 380,844-event dataset parity.
- **Next:** run `py -3 -m unittest discover -s tools -p "test_wheel_contents_policy.py" -v` in a full checkout, regenerate/review the stale tracked Cargo.lock using real Cargo, then compile/install the wheel and run all parity checks. PR remains draft; no merge, Actions, release, publication or production changes.

## 2026-11-14 — Fail-closed case-insensitive wheel filename collisions (draft PR #5)

- **Problem:** Existing ZIP inspection rejected exact duplicate names but treated different-case members as distinct. On typical Windows case-insensitive filesystems, a wheel containing `virgostars_events/__init__.py` and `VirgoStars_Events/__INIT__.PY` may overwrite one installed path and invalidate the compiled/package provenance check.
- **Patch:** `tools/wheel_contents_policy.py` now records all ZIP member paths after `rstrip('/').casefold()` and rejects a second path with the same comparison key before any pip invocation. Existing exact duplicate, symlink, size, dataset, ZIP integrity and metadata checks remain unchanged; no published binary or source data altered.
- **Test authored:** `test_case_insensitive_windows_wheel_paths_must_not_collide` in `tools/test_wheel_contents_policy.py`; two case-ambiguous archive variants must fail, distinct README filename remains permitted. The module now declares 13 test methods.
- **Executed:** 6/6 Python stdlib synthetic ZIP smoke cases locally with the same `rstrip('/').casefold()` logic (uppercase package, uppercase filename, nested paths, file/directory collision, two positive controls). Read-back on GitHub verified exact source and regression additions. **Not executed:** the committed full 13-test wheel-policy suite, real Rust/PyO3 wheel, locked Cargo checks, 42 Python source cases, 51 native wheel cases, owner 380,844-record CSV/P0 parity.
- **Next:** run `py -3 -m unittest discover -s tools -p "test_wheel_contents_policy.py" -v` on a full checkout; regenerate/review stale Cargo.lock using Rust, then run all native acceptance gates. PR #5 remains draft. No merge, GitHub Actions, publishing, production or dataset mutation.

## 2026-11-14 — Silent auditor deadline and pipe-read deadline (draft PR #5)

- **Issue:** Memory budgets alone do not stop an auditor that hangs silently, and inherited stdout/stderr handles could keep pipe-reader threads waiting after the direct subprocess exits.
- **Small patch:** `tools/bounded_audit.py` now enforces a shared monotonic wall-time deadline of **900 seconds by default** on subprocess wait and pipe-reader joins; a timed-out direct child is killed and the integrity gate fails closed. Reject invalid/nonfinite/boolean deadlines before execution. Limits on stdout (65,536 bytes), stderr (8,192 bytes), JSON parsing, SHA-256, P0 format and source-data remain unchanged. The caller `validate_rust.py` already uses this helper for its real Python/Rust auditors; no Rust or dataset edits.
- **Tests actually executed:** exact locally edited GitHub-equivalent files under Python **3.13.5**: `python -m unittest -v test_bounded_audit` **8/8 PASS** (six retained real-process regressions plus two synthetic timeout/invalid-timeout methods); `python -m py_compile bounded_audit.py test_bounded_audit.py` **PASS**. GitHub returned expected identical Git object hashes: runner `7835ade64f2e30d17fabf50a976bc82136d531a7`, tests `9b6363a7f8993d22154d8a54d6079e3f5067006e`.
- **Not run:** full committed `tools/test_validate_rust.py`, Cargo fmt/Clippy/tests/release, source-only 42 / installed-wheel 51 gates, real 380,844-event owner archive CSV/P0 parity and native Windows run. A parent process timeout does not promise descendant process-tree cleanup; no merge, new PR, release, production change or GitHub Actions.
- **Next:** execute complete independent Python/Rust audit on a clean Rust-equipped checkout, then native Python wheel gate and original event parity.

## 2026-11-14 — Bound independent P0 auditor subprocess memory BEFORE JSON parsing (draft PR #5)

- **Defect:** the prior fail-closed JSON parser enforced 65,536 UTF-8 bytes only after `subprocess.run(capture_output=True)` accumulated the child stdout and stderr without limits; a malfunctioning auditor could consume excessive memory before the integrity comparison.
- **Implementation:** Added `tools/bounded_audit.py` (concurrent direct stdout/stderr pipe readers with **64 KiB / 8 KiB** memory ceilings, child termination on overrun, UTF-8 strict stdout, bounded error output and exit-code preservation). Changed only the *real* audit subprocess invocations in `tools/validate_rust.py`; existing injected `invoke` mock seam and five Cargo gates are preserved. No astronomical decoder, event record, coverage policy, CSV, archive, Rust core or dataset license changes.
- **Verification executed:** `python -m unittest -v test_bounded_audit` using six real Python child-process synthetic cases under Python 3.13.5 → **6/6 PASS**; `python -m py_compile bounded_audit.py test_bounded_audit.py` → PASS. GitHub blob SHA-1 matches byte-identical locally tested files: runner `39af7ed0340681e857b72ba724b1257f7cc7e048`, tests `3f4793e1e83c015552537832b744491d3444dece`. `docs/VALIDATION.md` updated.
- **Not executed / risk:** full 17-method `tools/test_validate_rust.py` integration suite, locked Cargo fmt/Clippy/tests/build, 42 Python source cases, 51 native wheel cases and owner 380,844-event parity. The default direct subprocess path is bounded; injected test doubles retain legacy capture semantics. Child process trees / elapsed-time bounds are outside scope.
- **Next:** run full independent P0 Python+Rust audit on a Cargo-equipped clean checkout; regenerate/review stale `Cargo.lock`, compile/install a native PyO3 wheel, and verify original dataset parity before considering a merge. **No merge, release, deploy or GitHub Actions.**

## 2026-11-14 — Reject duplicate JSON header keys in Rust P0 reader (draft PR #5)

- **Task:** Close the reader/auditor discrepancy identified in the previous P0 byte-audit change. The existing `serde_json::from_slice::<Value>` silently collapsed repeated JSON object keys in untrusted header metadata.
- **Implementation:** Added `crates/events-p0/src/strict_json.rs`, a recursive serde Visitor returning `serde_json::Value` but rejecting duplicate object member names (including Unicode-escaped aliases) before any index metadata is trusted. `P0Archive::open` uses this parser; no new crate dependencies, schema changes, astronomical computation or data modifications.
- **Tests authored:** 3 Rust unit methods (duplicates at root, nested object and object-in-array; normal scalar values; malformed/nonfinite/invalid UTF-8 JSON); 1 Rust integration method in `golden_p0.rs` tests top-level, nested and escaped alias duplicates against the independently encoded 1,470-byte golden archive, with all four zlib payloads untouched and a valid-file control.
- **Available verification:** Read back all four changed files directly from the draft GitHub branch and confirmed parser wiring, duplicate guards and test case presence. Decoded the exact existing golden fixture with a standalone JavaScript base64 decoder: 1,470 total bytes, 1,361-byte header, 4 indexed blocks and 8 events; all three mutated JSON headers are syntactically valid and alter only header bytes. Locally executed `python -m unittest -v p0_header_duplicate_smoke`: **6/6 PASS** for the earlier Python independent-auditor parser only, **not** for Rust. **Cargo/rustc unavailable** and GitHub DNS cloning blocked here; Rust unit/integration tests, fmt, Clippy, release build, full 42 source / 51 native Python acceptance and real owner snapshot parity **NOT RUN**.
- **Next step:** On a Cargo-equipped checkout run `cargo fmt --all -- --check`, `cargo clippy --locked --workspace --all-targets -- -D warnings`, `cargo test --locked --workspace`, then the complete standalone P0 auditor and real 380,844-record parity gate after reviewing/regenerating the known stale `Cargo.lock`. Keep PR #5 draft and do not merge/deploy/release or enable GitHub Actions without authorization.

## 2026-11-14 — Reject duplicate P0 JSON header fields during independent byte audit (draft PR #5)

- **Observed defect:** Python `json.loads` silently keeps the last repeated JSON object key, including equivalent escaped spellings such as `"sections"` and `"\\u0073ections"`. Previously `audit_p0_bytes.py` could accept ambiguous P0 header metadata even with valid compressed-block digests.
- **Change:** `parse_header_json` now rejects duplicate keys at every depth via `object_pairs_hook`. UTF-8, finite-number and existing metadata validations remain intact. Added `test_duplicate_header_keys_rejected_with_intact_compressed_blocks`: repeated top-level, nested and Unicode-escaped keys; a clean golden file remains the positive control. No event data, format version, source database, compiled Rust or scientific coverage modified.
- **Executed:** six isolated Python 3.13.5 tests on a local copy of the updated `parse_header_json` function: valid nested metadata, repeated top-level, repeated nested, escaped-alias duplicate, valid escaped-only spelling, and unchanged nonfinite-number rejection; **6/6 PASS**. Source/test changes read back from GitHub on PR #5. **Not run:** the complete committed 16-method synthetic audit module, owner-data audit, Cargo fmt/Clippy/test/release, 42 Python source cases or 51 native wheel cases.
- **Limitation / next step:** Rust's current `serde_json::Value` header decode may still accept duplicate keys on direct open; the independent auditor now refuses such inputs, but native strict-header parity remains a separate review task. Execute all gates on a full checkout and implement/test the equivalent native fail-closed rule before treating P0 header behavior as harmonized. No merge, Actions, release or deployment.

## 2026-11-14 — Bounded/Unicode-safe P0 audit report transport (draft PR #5)

- **Scope:** Hardened `tools/audit_report_json.py` before JSON schema/digest/count comparison, without changing original event records, CSV, VSEPH-P0 bytes, archive identity, Rust core, or public API.
- **Behavior:** Reject audit subprocess reports larger than **65,536 UTF-8 bytes**, nested more than **32 levels**, or containing unpaired Unicode surrogate code points in keys/values. Preserve valid escaped surrogate pairs and exact-boundary 65,536-byte reports; normalize malformed/deep JSON into a consistent `RuntimeError`. Existing duplicate-key, nonfinite-number and required-object checks remain.
- **Tests:** New isolated `tools/test_audit_report_limits.py` (3 methods) alongside existing `tools/test_audit_report_json.py` (5 methods). Executed on Python **3.13.5**: `python -m unittest -v test_audit_report_json test_audit_report_limits` from a local isolated `tools` copy: **8/8 PASS**; `python -m py_compile audit_report_json.py test_audit_report_json.py test_audit_report_limits.py` **PASS**. GitHub readback hashes match the exact locally executed helper **`beaf5800acc173c6da951bdfad01aab4ec4df749`** and new tests **`e1c0991cc4e9f2acfe4f6c369a516b7be8d7bfcf`**.
- **Limits:** This guards parsing after subprocess output has been captured; it is **not** a hard subprocess pipe/memory limit. Full `tools/test_validate_rust.py`, 42-source/51-wheel acceptance, Cargo fmt/Clippy/tests/release and owner CSV/P0 audit were **not run**. `Cargo.lock` review/build and science coverage certification remain blocked. Existing draft PR #5; no merge, release, publication, deployment or GitHub Actions.

## 2026-11-14 — Read-only M0 wheel prerequisites preflight (draft PR #5)

- **Need:** The first wheel build remains blocked by a tracked `Cargo.lock` lacking `pyo3`, `tempfile` and `virgostars-events-python`, and this authoring runtime has no Rust/Cargo/maturin toolchain or network-reachable Git checkout. Do not hand-author a lockfile or claim native acceptance.
- **Code:** Added `tools/check_m0_build_env.py`: one nonmutating CPython 3.10–3.13/workspace manifest/lockfile/toolchain diagnostic, using the existing `prepare_cargo_lock.missing_packages` helper. Reports all missing prerequisites, including symlinked lockfiles, with actionable commands, without installing dependencies or writing a dataset. The script does not call Cargo; a passing preflight cannot certify build/test success.
- **Regression:** Added `tools/test_check_m0_build_env.py` (4 tests) covering a ready synthetic checkout without source modification; stale lock and absent Rust/maturin; missing manifests/lock; unsupported interpreter and an unsafe symlink. Existing 42 Python source / 51 installed-wheel mandatory test counts are unchanged.
- **Actually executed:** `python -m unittest discover -s . -p test_check_m0_build_env.py -v` under Python 3.13.5 → **4/4 PASS** in an isolated directory using a minimal copied `missing_packages` predicate. The exact two test/script files match the branch's GitHub blobs `cb8ae1beed6f1bd22564a4e12c5838f9d1106ea2` / `0574ef8905a188abcfb34ae7fee165c72ed00e97`. **Not executed:** full committed test suite, real Cargo.lock regeneration, Rust/PyO3 compile, 42 Python source tests, 51 compiled native tests or owner dataset parity.
- **Coordination:** Continued existing draft PR #5; did not touch data PR #6, `main`, releases, GitHub Actions or production. Next: run the preflight on a clean Windows checkout, regenerate/review the tracked lockfile with real Cargo, then run full build and scientific parity gates.

## 2026-11-14 — Reject ambiguous JSON from independent P0 auditors (draft PR #5)

- **Coordination:** Continued [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`, checking the active branch, relevant validation scripts and existing tests first. PR #4 fixtures and PR #6 authorized owner dataset untouched; no main merge or deployment.
- **Bug:** `tools/validate_rust.py` previously used Python's permissive `json.loads` for independent Python/Rust audit subprocess output. Duplicate keys at any depth are silently overwritten, and nonstandard `NaN`/`Infinity` or exponent overflow can be accepted, allowing ambiguous transport before the strict schema checks.
- **Fix:** Added separate stdlib `tools/audit_report_json.py::decode_audit_report` enforcing recursively unique JSON keys, rejecting nonstandard and nonfinite numbers, and requiring a JSON object. Integrated it for **both** auditor outputs before report-shape, full-file hash, count parity, coverage and archive-size validation. No Rust or scientific-computation changes.
- **Tests committed:** New `tools/test_audit_report_json.py` with **5** unit tests covering valid nested reports, duplicate/escaped keys, nonfinite tokens and exponent overflow, nontext/nonobject/syntax errors, and valid nested arrays. Expanded `tools/test_validate_rust.py` **16 → 17** methods with mocked subprocess tests verifying that duplicate/nonfinite JSON from either Rust or Python fails before audit comparison.
- **Actually executed:** `python3 -m unittest discover -s /mnt/data/vseph_audit_json_check -p test_audit_report_json.py -v` → **5/5 PASS** on Python 3.13.5. The executed helper and its test module were byte-identical to committed branch blobs: `git hash-object` and subsequent GitHub fetch agree on `f0bda055dd1918f5093d62312d58221254477431` (helper) and `4c3a547e61c35869feb9504f4ad52c823f922ed1` (tests).
- **Not executed:** Complete committed 17-method `test_validate_rust.py` suite, 42 source-only Python acceptance, 14 synthetic P0 gate, 51-case native installed-wheel gate, real Rust cargo fmt/clippy/test/build or original authorized CSV/P0 parity. Runtime has Python 3.13.5 but no `cargo`/`rustc`/`maturin`, and `git ls-remote` cannot resolve github.com. No fake build/release claim.
- **Next:** Run both repository test modules on a full checkout with Cargo, review/regenerate the stale tracked `Cargo.lock`, then execute mandatory owner-data and installed-wheel parity. Do not merge draft #5 or publish binaries until native checks and data-licensing requirements pass.

## 2026-11-14 — Canonical block SHA-256 metadata in independent P0 audit (draft PR #5)

- **Issue:** Rust `P0Archive::open` already rejects malformed `raw_sha256` strings before block loads, but the independent Python byte auditor compared decoded digests without first validating length, lowercase ASCII hexadecimal syntax or metadata type. Malformed metadata could be processed during decompression, with inconsistent error behavior.
- **Code:** Added `canonical_lowercase_sha256` to `tools/audit_p0_bytes.py`, requiring a 64-character lowercase ASCII hexadecimal string; every TOC entry must satisfy it before decompression. Block SHA-256 equality is still checked after decompressing. No dataset/format/source-event changes.
- **Regression:** Extended `test_unsafe_header_size_and_noninteger_json_metadata_rejected` with eight malformed digest values plus a missing digest key, preserving 14 mandatory synthetic auditor methods and one optional owner snapshot. Updated CSV/P0 parity documentation.
- **Verification:** Local Python 3.13.5 isolated checks exercised the exact canonical string predicate with valid examples and invalid metadata types/lengths/characters. GitHub readback checked the committed source/test/docs. **Not executed:** complete repository P0/CSV test suites, locked Cargo tests/build, native wheel acceptance, authorized owner dataset parity. PR #5 remains draft: no merge, release, GitHub Actions or modifications to PR #6.

## 2026-11-14 — Route owner data through Rust/Python complete-file P0 audit before wheel creation (draft PR #5)

- **Problem:** `tools/build_python_mvp.py --archive ... --sha256 ...` previously forwarded the authorized archive only to the *installed Python wheel* verifier. The prior `tools/validate_rust.py` invocation never received the owner archive, so a supposedly owner-data-gated build skipped the independent Python/Rust full-file cross-audit that already exists in the Rust validator.
- **Fix:** In `tools/build_python_mvp.py`, pass the canonical lowercase digest and resolved original archive path to `validate_rust.py` **before** invoking maturin. The optional CSV remains forwarded to the installed Python parity verifier. The no-owner-data build path is preserved. Any Rust audit failure stops before wheel creation and `dist/` publication.
- **Regression:** Added `test_authorized_archive_runs_rust_and_wheel_audits_with_same_digest` and `test_failed_owner_rust_audit_prevents_wheel_build` in `tools/test_build_python_mvp.py`, raising builder-only orchestrator test methods from 14 to **16** (not changing mandatory 42 source / 51 installed-native / 14 synthetic audit counts).
- **Actually executed:** Python 3.13.5 **2/2 PASS** for the new real orchestration test methods using mocked external commands, against a byte-identical copy of the committed `tools/build_python_mvp.py` (Git SHA-1 blob `3dc240b1d1cf579d5cc02100414e4854f20056c4`). Actual Rust auditing, Cargo compilation, 42 Python source tests, 51 installed-wheel cases, owner CSV/P0 parity and the complete committed 16-method build test suite **remain unexecuted** in this runtime (GitHub clone/DNS and Cargo unavailable).
- **Coordination:** Continued existing draft PR #5; inspected open PRs #4/#5/#6. No edits to authorized owner data or PR #6, no GitHub Actions, merge, build release or deployment. Run a real Cargo-equipped clean checkout and review regenerated `Cargo.lock` for M0 acceptance.

## 2026-11-14 — Reject incomplete or type-coerced independent P0 audit reports (draft PR #5)

- **Scope:** Reused `feat/p0-2-rust-workspace` / [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), after checking PRs #4/#5/#6, the native validation script and tests. No action on `main`, data PR #6, deployment, GitHub Actions or licensed data.
- **Bug fixed:** Previous `validate_rust.run_gates` compared `sha256/bytes/blocks/records/sections` from Python and Rust by value, requiring only `bytes` to be a positive integer. Two reports with identical missing sections, bool/floating counts, inconsistent per-family sums, or jointly wrong physical byte length could escape the parity gate.
- **Implementation:** Added `validate_audit_shape` to reject noncanonical digests, noninteger/negative or contradictory block/record totals, unrecognized/bad section counts and section sum disagreements. Each report must pass independently before equality comparison. Then compares agreed reported file byte count against `archive.stat().st_size`. Added two tests to `tools/test_validate_rust.py` (14 -> **16 methods**) covering 12 matching malformed report variants and 2 same-wrong-size reports. Updated a pre-existing digest-only test fixture to have valid section counts so it reaches the intended digest verification assertion.
- **Actually executed:** Python 3.13.5 isolated predicate reproduction: `python -m unittest discover -v -s /mnt/data/vseph_audit_gate_preflight -p test_shape.py` -> **4/4 PASS**, including 12 malformed variants, positive and valid-empty cases. The reproduced predicate mirrors the new helper but this was **not** execution of the full committed `test_validate_rust.py` module. GitHub readback validated the changed source and regression test files.
- **Still not run:** Full committed 16-method test module, Cargo fmt/Clippy/tests/build, 42 source / 51 installed-wheel gates, real owner dataset parity. Rust/Cargo absent and direct GitHub clone DNS blocked in this runtime. The tracked Cargo.lock still needs a proper reviewed Cargo regeneration.
- **Next:** Execute the exact 16 orchestration tests from a full checkout, then Cargo-locked build/test + real Python and Rust full-archive parity before any PR merge or publication.

## 2026-11-14 — Strict UTF-8 and finite JSON P0 header parsing (draft PR #5)

- **Issue:** Python `json.loads(bytes)` auto-detects UTF-16/32 P0 headers and accepts `NaN`/`Infinity` or exponents overflowing to infinity, which Rust serde_json rejects even inside unused metadata.
- **Code:** Added shared `parse_header_json` in `tools/audit_p0_bytes.py`; `tools/verify_csv_p0.py` uses the same parser after independent audit. Only input validation changed, not astronomy, binary format, dataset PR #6 or main.
- **Tests:** Existing auditor metadata method gained 5 nonfinite-token/exponent and 4 UTF-16/32 encoding attacks with checksummed unchanged compressed blocks. Test method totals unchanged (14 mandatory P0 audit + 1 optional owner snapshot). Updated CSV/P0 documentation and roadmap.
- **Executed:** Python 3.13.5 standalone 4/4 parser cases PASS (good JSON, nonfinite tokens, four UTF-16/32 encodings, bad UTF-8/JSON); GitHub source/test file readback. **Not executed:** full repo Python audit/CSV suites, Rust/Cargo, native wheel, owner real dataset parity. No release, merge or GitHub Actions; PR stays draft.

## 2026-11-14 — Reject type-coerced Moon JSON aliases in Python (draft PR #5)

- **Scope:** Continued [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace` after checking PRs #4/#5/#6 and current Rust/Python tests. No database change, astronomical interpolation, format mutation, GitHub Actions, release or merge.
- **Fix:** Python `dict` equality used for the native `new_moon` alias mistakenly accepts JSON type drift (`11 == 11.0`, `1 == True`), potentially hiding a malformed Rust/native response when the wrapper later replaces the alias with `synods.Moon`. Implemented recursive `same_json_value` in `python/virgostars_events/_wire.py` with exact scalar type checks, preserving object/list contents; used it in `__init__.py` before the alias is projected. Expanded existing `test_response_is_json_serializable_and_new_moon_same_object` with float/bool ID and nested floating-point timestamp mismatch scenarios (18 API methods unchanged).
- **Actually executed:** An isolated Python 3.13.5 unittest module against the **exact committed** `_wire.py` helper: **4/4 PASS**, covering valid nested equality, float/int/bool ambiguity, altered nested values and object-key/list ordering. `git hash-object _wire.py` returned `f34f8c5ab8bf0b1de0cfe2489010f423eee09398`, exactly matching GitHub branch blob readback. Separately, 5 isolated phase-start identity tests passed on a local helper derived from an earlier branch snapshot; a concurrent contributor's stronger `_STAGE_START_EXTRA_INDEX` validation made that test patch redundant, so the redundant condition was removed while retaining their stronger check. Those 5 tests are **not** a current-branch integration result.
- **Not executed:** Exact full 42-case source-only Python suite, 14 synthetic P0 gate, 51-case installed native wheel, Cargo fmt/clippy/tests/release, authorized scientific CSV/P0 parity. No cargo/rustc in the container and GitHub clone failed DNS; `Cargo.lock` regeneration/review and full native acceptance remain outstanding.
- **Next:** Run full source Python gate and native Rust/PyO3 wheel on a clean Cargo-equipped checkout; check `new_moon` edge cases against the compiled Rust fixture, then review owner dataset licensing before releasing. This PR remains a draft.

## 2026-11-14 — Verify exact phase onset against its recorded source threshold (draft PR #5)

- **Code:** `python/virgostars_events/_phase_wire.py` now checks that known stage `D1`/`CRESC1` begins at its recorded cycle anchor, `R2`/`CRESC2` at extra #1, `R3`/`CAL1` at extra #2, and `D4`/`CAL2` at extra #3. This is a transport-consistency check; Rust remains the sole stage classifier. A concurrent change additionally rejects derived starts outside the known anchor/threshold set.
- **Tests:** Added six cases of a wrong start assigned to an otherwise valid code, inside the existing 18-method `python/tests/test_python_api.py` suite (42 source-only / 51 native cases unchanged).
- **Executed:** A four-method local Python 3.13.5 unit harness passed 4/4, covering all eight valid code/onset mappings, six wrong code/onset pairs, absent/unknown stages, and NULL/empty phase arrays. The tested helper's Git blob `7417afd7f7191064613563f03f51a6ff2c482e84` matches the current GitHub file. This does not prove the full source suite or native integration.
- **Outstanding:** Full 42-case source gate, synthetic P0 gate, Cargo/Rust compile, 51-case installed-wheel acceptance, owner CSV/P0 parity and dataset license. PR #5 stays draft; no main merge, GitHub Actions, deployment, or scientific source-data edits.

## 2026-11-14 — Rust BodyId parity for independent P0/CSV auditors (draft PR #5)

- **Issue:** Rust `BodyId::try_from` rejects empty, whitespace-trimmed, or control-containing names, while `tools/audit_p0_bytes.py` used to accept any nonempty TOC body and `tools/verify_csv_p0.py` did not reject embedded control characters. The independent byte/parity tools could therefore accept malformed input rejected by the real Rust reader.
- **Fix:** Shared `valid_body_id` in the stdlib auditor enforces nonempty/trimmed Unicode body names, rejects Unicode Cc controls and Cs surrogate codepoints (not valid in Rust String). CSV source-row verification now calls the same helper before building the comparison index.
- **Tests:** Extended existing `test_unsafe_header_size_and_noninteger_json_metadata_rejected` with 8 rejected-body header subcases (audit gate remains 14 mandatory synthetic methods + 1 optional owner test). Added `test_body_names_follow_rust_body_id_contract` to the independent CSV/P0 suite (now 16 methods), covering 4 valid and 8 invalid names.
- **Executed:** Python 3.13.5 isolated two-method contract tests PASS (actual shared predicate for valid/invalid names). GitHub connector readback verified source and tests. **Not executed:** whole 14-case audit suite, 16-case CSV/P0 suite, Cargo fmt/Clippy/test/build, wheel/native smoke, original owner dataset parity. The container lacks Cargo and cannot resolve github.com for cloning. Keep PR #5 draft; no merge, dataset changes, GitHub Actions or release.

## 2026-11-14 — Check native Rust synod phase status/code compatibility (draft PR #5)

- **Coordination:** Reviewed current [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), other open draft PRs #4/#6, and Rust `SynodStage`/`SynodStageStatus` enum variants. Used existing `feat/p0-2-rust-workspace`; no changes to owner dataset, `main` or deployment.
- **Problem/fix:** The Python facade already guarded native timestamps and threshold arrays but could accept a fabricated code/status pair (e.g., a code claimed as known under an unknown status, a lunar code on Mercury, or `derived_from_recorded_thresholds` with incomplete phase extras). Added `validate_native_stage` to `python/virgostars_events/_phase_wire.py`; invoked it after anchor/threshold checks. Validation is limited to the Rust wire contract, not scientific reclassification. Rust remains the sole phase classifier.
- **Regression:** Expanded the existing `test_empty_extra_array_not_confused_with_sql_null` API test method with invalid status, missing field, body/code and incomplete-three-phase scenarios, plus a valid synthetic Moon `CAL2` case with correctly aligned recorded thresholds. **18** Python API test methods retained; 42-source/51-wheel acceptance-count invariants unchanged.
- **Executed:** Python 3.13.5 isolated helper preflight `python -m unittest discover -v` in `/mnt/data/events_phase_review` **4/4 PASS** (valid Moon/planet/unsupported bodies; bad status/code combinations; bad arrays; valid future/NULL/empty). `git hash-object _phase_wire.py` returned `f0b5beebf439606803d7a792ebdac1b1bc13341e`, exactly matching the GitHub branch helper blob readback; the tested helper was byte-identical to the committed module. The isolated tests are not the committed full source suite.
- **Not run:** Full `python tools/validate_python_sources.py` (42 source cases), installed 51-case wheel, 14 synthetic archive tests, Cargo fmt/clippy/test/release and original owner-data parity. The authoring environment lacks Cargo/Rust and cannot clone GitHub by DNS. The tracked `Cargo.lock` still needs native regeneration/review; no GitHub Actions, merge or publication.
- **Next:** Execute actual Python source and native-wheel acceptance in a clean Cargo-equipped checkout; verify no Rust/Python enum mismatch on a real compiled P0 fixture and review dataset publication licensing before release.

## 2026-11-14 — Reject finite-looking JSON numbers that overflow to Infinity (draft PR #5)

- **Coordination:** Verified draft PR #5 HEAD and open draft PRs. A concurrent agent had already added a stage-code validator inside `_phase_wire.py`; deleted this session's newly authored duplicate `_stage_wire.py` immediately without integrating it. No staged redundant module remains.
- **Real bug:** Python's `json.loads` invokes `parse_constant` for literal `NaN`/`Infinity`, but `1e400` (perfectly valid JSON numeric syntax) becomes a non-finite `float("inf")` without invoking that callback. Such a value could slip into unrecognized fields of the Rust/Python response and later produce nonstandard JSON.
- **Fix:** `python/virgostars_events/_wire.py` now uses a `parse_float` callback that preserves ordinary finite floats and rejects overflowed non-finite values. The existing API test method now includes `1e400` and `-9.9e999` transport corruptions; still **18 Python API / 42 source / 51 installed-native** mandatory test methods, no altered astronomical results.
- **Actually executed:** Python 3.13.5 isolated four-method `unittest` harness: **4/4 PASS**, covering literal non-finite tokens, overflow exponents, normal finite floats/integers, duplicates/nontext, and reproduction of the original `json.loads` flaw. The exact tested `_wire.py` Git blob `51306c47d1a4bd15655035114cc34a5dcc7bfaca` was matched to GitHub readback. The isolated harness is **not** the full committed API suite.
- **Not run:** Full 42-case repository source gate, 14-case synthetic P0 audit, 51-case installed-native Rust/PyO3 wheel acceptance, original data CSV/P0 parity. PR remains draft; no merges, data edits, publishing or GitHub Actions.

## 2026-11-14 — Reject JSON null alias of SQL NULL synod phases (draft PR #5)

- **Scope:** Reused existing draft PR #5. Did not modify owner scientific dataset, PR #6, main, releases, GitHub Actions, or production.
- **Code:** `tools/verify_csv_p0.py` now distinguishes the normalized CSV blank field (original SQL NULL) from explicit JSON `null`. Before this change `json.loads('null') is None` caused both to compare identically. The valid JSON `[]` remains distinct.
- **Regression:** Added `test_literal_json_null_cannot_alias_sql_null`, raising the synthetic CSV/P0 test method count to **15**. Updated `docs/CSV_P0_FIELD_PARITY.md`.
- **Validation:** Standalone Python 3.13.5 checks of the parsing expression passed for blank, `[]` and rejection of JSON `null`; source and docs read back from GitHub. **Not run:** complete 15-method test suite on checkout, Cargo fmt/Clippy/tests/build, PyO3 wheel, owner CSV/P0 parity. PR must stay draft until actual gates pass.

## 2026-11-14 — Strict recorded synod phase-array transport (draft PR #5)

- **Scope:** Continued existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) (`feat/p0-2-rust-workspace`) after checking recent branch changes and PRs #4/#5/#6. No change to owner data PR #6, merged main, astronomical computation or P0 wire format.
- **Bug/contract:** Python's native synod facade previously converted `phase_thresholds_us` without proving it was a list of signed i64 integers strictly after the recorded cycle anchor and in increasing order. A bad/duplicated/boolean/float phase, absent property or phase array without a cycle anchor could produce obscure Python errors or expose impossible original source evidence. Rust `SynodEvent::new` already enforces phase ordering; the Python transport now rejects a mismatch.
- **Code:** Added `python/virgostars_events/_phase_wire.py` (`validate_recorded_thresholds`) and wired into `get_synods_at` **after existing anchor validation** and before the ISO projection. Preserves SQL NULL vs `[]`, original future thresholds, and Rust-only stage classification. Extended the existing `test_empty_extra_array_not_confused_with_sql_null` test method with malformed JSON/native-array cases (18 API methods unchanged).
- **Executed:** Python 3.13.5 `python -m unittest discover -s . -p test_phase_wire.py -v` from the isolated helper preflight under `/mnt/data/event_ephemeris_thresholds` → **4/4 PASS** (null/empty, negative and signed-i64 edges, invalid types/order/anchor, future source thresholds). `git hash-object _phase_wire.py` → **`928387e8905786da722be5d1f757bc52ebae356a`**, exactly matching the committed GitHub branch helper blob readback. The isolated preflight harness is not the committed full integration suite; equivalent cases were added to the existing API test method.
- **Not run:** `python tools/validate_python_sources.py` (42-case source acceptance), synthetic P0 audit, 51-case installed native wheel acceptance, real Cargo Rust fmt/clippy/tests/build, original CSV/P0 parity. No Rust/Cargo in current runtime; tracked lockfile still requires verified Cargo regeneration.
- **Next:** Execute mandatory source tests and compiled wheel acceptance on a complete Cargo-equipped checkout, checking both malformed and valid source phases. Keep draft until all quality gates and owner data/license review are satisfied; do not merge or release prematurely.

## 2026-11-14 — Native anchor checks now precede phase timestamp comparisons (draft PR #5)

- **Bug/coordination:** Continued the existing `feat/p0-2-rust-workspace` branch after inspecting draft PRs #4/#5/#6, the current Python facade and regression suite. Previously the newer phase-start guard ran *before* native cycle anchor validation. For example, a string `cycle_start_us` could cause an incidental `TypeError` during comparison; a future or boolean cycle anchor could instead be misreported as a phase error. Existing cycle-boundary tests therefore disagreed with error priority.
- **Fix:** In `python/virgostars_events/__init__.py`, verify the native cycle start/end types and requested-instant bounds **before** comparing phase start to the cycle. Preserve the Rust stage classifier, reader output shape and recorded data unchanged.
- **Regression:** Expanded the existing cycle-boundary API method with floating, list and object current-anchor corruptions. Corrected the one-microsecond boundary fixture to omit impossible phase thresholds and represent the unknown phase explicitly; still **18 API methods / 42 source-only / 51 installed-native** mandatory test methods.
- **Actually executed:** Python 3.13.5 isolated reproduction using the same extracted validation predicates: **4/4 unittest methods PASS**, including malformed current anchors, malformed next anchors, malformed phase starts, and inclusive/null valid cases (22 subcases). This is **not the full committed module**; the complete 42-case source gate, 14-case independent synthetic archive audit, Cargo/Rust/PyO3 build, 51-case native acceptance and original dataset parity remain **unexecuted** in this runtime (the GitHub checkout is inaccessible via DNS and Cargo is absent).
- **Handoff:** Run `py -3 tools\\validate_python_sources.py`, `py -3 tools\\validate_p0_synthetic.py` and (after clean Cargo regeneration/review of `Cargo.lock`) `py -3 tools\\build_python_mvp.py` on a developer checkout. Keep PR #5 draft; no merge, data edit, GitHub Actions, publish or deploy.

## 2026-11-14 — Reject Unicode CSV datetime digits and repeated P0 block source IDs (draft PR #5)

- **Code:** The independent CSV/P0 parity oracle now requires ASCII decimal digits for normalized UTC timestamps and explicitly rejects source row ID `0` and repeated source IDs within the same decoded P0 block, matching Rust's existing typed record restrictions. Original scientific records remain unchanged.
- **Regression:** Added 2 synthetic test methods (14 total) in `tools/test_verify_csv_p0.py`: valid year 0002 vs four non-ASCII numeral inputs, zero/repeated source IDs and a valid two-record synod block. Updated `docs/CSV_P0_FIELD_PARITY.md`.
- **Executed:** 2/2 standalone local Python regression tests PASS, using the same timestamp regex, unsigned varint and block source-ID checks; **NOT** the full committed repository unittest module. Published files were reread from GitHub after commit.
- **Not run:** Full 14-case synthetic CSV/P0 suite on checkout; Rust fmt/Clippy/tests/release, Python wheel/native tests, original authorized owner CSV/P0 parity. Keep PR #5 draft, no merges, releases, GitHub Actions, astronomical calculations or changes to PR #6.

## 2026-11-14 — Canonical unsigned varints in CSV/P0 parity oracle (draft PR #5)

- **Code:** `tools/verify_csv_p0.py::uvar` now rejects redundant terminal zero groups in unsigned LEB128, consistent with the Rust `take_varint` decoder and the existing independent P0 byte auditor. It does not change any archive or scientific record.
- **Regression:** one new `test_varint_canonical_encoding_matches_rust` method in `tools/test_verify_csv_p0.py`; test cases accept canonical 0/1/127/128/u64-max and reject overlong, truncated and overflowing encodings. Synthetic CSV/P0 test methods become **12**. Updated the associated CSV/P0 parity documentation.
- **Executed:** 2/2 local standalone Python 3.13.5 varint regression methods PASS, including the same 5 valid and 7 invalid byte strings. **Not executed:** full 12-method repository test suite, Rust fmt/Clippy/tests/build, PyO3 wheel, owner-authorized dataset parity. No merge, publishing, GitHub Actions or changes to PR #6.

## 2026-11-14 — Reject ambiguous native Python synod JSON (draft PR #5)

- **Issue/PR/branch:** Python-first M0 transport integrity, [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Inspected open PRs #4/#5/#6, issues and the current Python facade/tests before editing. No data, release, main or other PR modifications.
- **Fix:** Added `python/virgostars_events/_wire.py` with a strict `json.loads` object-pairs hook rejecting duplicate keys recursively (also equivalent escaped names), a `parse_constant` rejection of nonstandard `NaN` / `+/-Infinity`, and a text-only transport contract. Wired `VirgoStarsEvents.get_synods_at` through the decoder and added regression subcases inside the existing API test method (still 18 API test methods; no acceptance-count inflation). Documented source/native gate expectations.
- **Actually executed:** `python -m unittest discover -s /mnt/data/event_ephemeris_preflight -p test_wire.py -v` on Python 3.13.5 → **4/4 PASS** (valid nested JSON, recursive/root/escaped duplicate rejection, nonfinite JSON tokens, nontext inputs). `git hash-object /mnt/data/event_ephemeris_preflight/_wire.py` → `dc2d2c9f99d4d6c543013a60220519844650a63b`, exactly equal to the new GitHub branch blob hash: the locally executed helper code is byte-identical to the committed module. The local test harness itself was not committed; equivalent malformed transport subcases were added to the existing committed API test method.
- **Not executed:** Full committed 42-case source gate, 51-case installed-wheel/native gate, Cargo fmt/Clippy/test/build, owner real-dataset parity. Cargo/Rust/PyO3 are unavailable in the present runtime; `Cargo.lock` regeneration/verified native build remain prerequisites. No GitHub Actions, merges, publishing, or astronomy computation.
- **Next:** Execute the full committed source gate and native build from a clean Cargo-equipped checkout, then confirm the strict decoder is exercised in the installed wheel and review all exceptions. Do not mark M0 or any scientific coverage criteria complete.

## 2026-11-14 — Reject invalid native synod phase starts in Python (draft PR #5)

- **Coordination:** Reviewed repository, three open draft PRs (#4/#5/#6), open issues and Rust `SynodStageAssessment` semantics. Used the existing `feat/p0-2-rust-workspace` branch; did not touch scientific data PR #6 or merge any PR.
- **Code:** `python/virgostars_events/__init__.py` now refuses malformed native stage records whose `phase.started_at_us` is not a real integer between the original cycle anchor and requested X, or whose stage code/start presence disagrees. The guard is transport-only; no phase interpolation or scientific completeness claim.
- **Tests:** Expanded the existing Python API cycle-boundary test with future/pre-cycle, boolean/float/string, missing-code/start and missing-anchor corruptions, plus an exact-anchor start success. **13/13 standalone guard cases passed in Python 3.13.5** (5 valid + 8 invalid); this checks the predicate but is **not** execution of the complete committed test module. Mandatory source (42), synthetic P0 audit (14), installed native (51), Cargo and owner-data parity **not run**; `Cargo.lock` remains stale.
- **Handoff:** On a clean Rust-equipped Windows development checkout, regenerate/review tracked `Cargo.lock` and run `py -3 tools\\validate_python_sources.py`, `py -3 tools\\validate_p0_synthetic.py`, `py -3 tools\\build_python_mvp.py`. Keep PR #5 draft until real native gates pass. No GitHub Actions, data publication, production integration, merge or deploy.

## 2026-11-13 — Enforce Rust/Python u64 source IDs and strict P0 JSON integer metadata (draft PR #5)

- **Coordination:** Inspected latest draft PR #5 HEAD and all open PRs/issues before editing. Worked only on `feat/p0-2-rust-workspace`; left owner-authorized dataset PR #6, independent fixture PR #4 and `main` untouched. This runtime has Python 3.13.5 / Git 2.47.3 but no cargo, rustc or maturin; direct GitHub cloning DNS is unavailable.
- **Source-ID boundary fixed:** `python/virgostars_events/__init__.py` now rejects positive Python integers **above `u64::MAX`**, consistent with `crates/events-p0/src/lib.rs::P0Record.source_id: u64`. The existing strict type, positive-only and absent-cycle/null checks remain. Extended the already existing `test_native_body_and_source_id_match_recorded_cycle` regression with `2**64`, `2**128` invalid IDs and `2**64-1` valid boundary; **18 API methods remain**, so source/native gates stay at **42 / 51**. Added contract note in `docs/PYTHON_FIRST_MVP.md`.
- **Cross-language P0 header bug fixed:** Python's ordinary equality treats `[False,False,True] == [0,0,1]` and `{synod:3.0} == {synod:3}` as true, while Rust `serde_json` keeps boolean/float/integer distinct. `tools/audit_p0_bytes.py` now requires object-root JSON, exactly three *true* integer format-version elements, true integer `block_records_max`, and true nonnegative integer section counts. Missing/bad sections raise `ValueError` rather than permitting false-equality. An existing `tools/test_audit_p0_bytes.py` method was expanded with malformed JSON header cases that preserve the intact original compressed payload/TOC checksum, including boolean count in a one-event synthetic archive. **15 auditor methods / 14 synthetic mandatory unchanged**, no invented events or format change.
- **Executed:** `python /tmp/test_u64_native_boundary.py` under Python 3.13.5: **10/10 PASS**, verifying the exact new Rust-`u64` range predicate. `python /tmp/test_p0_json_metadata_types.py`: **8/8 PASS**, verifying the strict JSON-type predicate and explicitly reproducing the original Python false equalities. These are **standalone predicate reproductions**, not executions of the entire committed test modules. GitHub API readback confirms patched facade, API test, auditor, audit test and contract docs.
- **Not run:** Exact full 18-case API source module, all 42 Python source cases, current complete 14-case synthetic byte-audit gate, 51 installed-wheel/native cases, compiled Rust/PyO3, and owner original CSV/P0 parity. `Cargo.lock` is still stale (missing PyO3) and must be regenerated/reviewed using real Cargo in a clean checkout.
- **Docs/process:** Updated `docs/PYTHON_FIRST_MVP.md`, `docs/VALIDATION.md` and this log. No GitHub Actions, deploy, release, PyPI, merges or edits to source scientific data.

## 2026-11-12 — P0 Rust CLI checks trusted archive SHA before exhaustive block decoding (draft PR #5)

- **Coordination:** Continued existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace` after reviewing all open PRs/issues and current P0 Rust verifier, manifest, native fixture, Python wheel build and independent auditor. No changes to the separate PR #6 owner dataset, PR #4 fixtures, other branches, release or production.
- **Problem:** Standalone `p0-verify --sha256` previously performed `P0Archive::verify_all()` (decompress and validate every block) **before** `verify_archive_sha256()`. A wrong or tampered archive could expend full decoding effort or emit a codec/record error before reporting that it does not match the trusted complete-file SHA-256. This makes diagnosis and the offline audit slower on wrong snapshots.
- **Fix:** Extracted `verify_archive(path, expected)` from `crates/events-p0/src/bin/p0-verify.rs`, preserving its JSON response and command-line usage. It opens the bounded P0 header/index, computes and (when provided) checks the full-file trusted SHA-256 FIRST, then calls `verify_all()`, counts and reports the physical byte size. With no expected digest, it still computes the informational hash AND runs the complete block audit. It does not infer scientific event completeness or alter experimental P0 bytes.
- **Native regression source added:** Three Rust binary tests embedded in `p0-verify.rs`: intact independent golden fixture with trusted hash reports format/hash/bytes/block/record/sections/coverage; a one-byte payload mutation with the *old* trusted digest must fail with `whole-file archive SHA-256 mismatch` **before** a compressed-block error; no-trusted-hash corrupted input must still fail during full audit. Uses the existing `base64` dev dependency and temporary file cleanup.
- **Actually executed:** Python 3.13.5 standard-library direct read of the original 1,470-byte fixture, `/mnt/data/vseph_verification/fixture.p0`. **4/4 standalone precondition checks PASS:** original trusted digest, original header/sections (4 blocks / 8 records), full-file digest changes with one-byte corruption, and original block SHA passes while corrupted compressed bytes do not. These establish expected fixture integrity **but do not execute Rust**.
- **Unexecuted:** `cargo test --locked -p virgostars-events-p0 --bin p0-verify`, Rust fmt/Clippy, complete 42-source Python and 51 installed native/wheel tests, authorized original owner P0/CSV parity. This runtime lacks cargo/rustc/maturin; `Cargo.lock` still lacks PyO3 and must be regenerated by real Cargo. No GitHub Actions, merge, deployment, release or PyPI.
- **Documentation:** Updated `docs/VALIDATION.md` and ROADMAP with the trust-first audit contract and exact validation limits.

## 2026-11-12 — recursive strict coverage JSON parser in Rust (draft PR #5)

- **Scope:** existing `feat/p0-2-rust-workspace` / [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5); no competing PR, data changes, or new format version.
- **Problem:** `serde_json::Value` silently retained the last of duplicate JSON keys. The Python policy in draft PR #6 now rejects duplicates recursively, creating an integrity/parity mismatch.
- **Code:** a serde `Deserialize` visitor recursively converts accepted JSON into `Value`, rejecting duplicate keys in every object (including unknown metadata and escaped-equivalent names). The existing policy schema, archive digest binding, size limits, window semantics and recorded-event queries remain unchanged. Added direct `serde` dependency to events-p0.
- **Tests written:** two synthetic Rust integration tests in `crates/events-p0/tests/coverage_p0.rs`: five rejected duplicate variants and one accepted nested primitive/array/object structure. Rust tests are **NOT RUN** because `cargo`, `rustc`, `rustfmt` are unavailable in this environment; compile, clippy, tests and release build still required. No claim of Rust/Python runtime parity yet.
- **Executed reference check:** `python -m unittest discover -s . -p test_coverage_identity.py -v` in `/mnt/data/vseph-coverage-check` (Python 3.13) → **12/12 PASS**. This is the isolated Python reference, not the Rust suite.
- **Blocker:** tracked `Cargo.lock` was already stale for Python/PyO3 workspace additions; regeneration using real Cargo, review and commit are required. Do not hand-edit the lockfile or waive `--locked`.
- **Next:** run locked Cargo gates on a clean native checkout after lockfile regeneration, compare duplicate-policy error behavior with Python, then evaluate post-read archive-byte attestation. PR stays draft; no merge, deployment, GitHub Actions, or dataset licensing claim.

## 2026-11-12 — Executed exact GitHub synthetic P0 audit and made 14-test gate mandatory before Cargo (draft PR #5)

- **Coordination:** Continued existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), branch `feat/p0-2-rust-workspace`. Reviewed branch HEAD, open issues/PRs and the current Python byte auditor, fixture, source preflight and wheel builder. No changes to PR #4 fixtures, PR #6 owner dataset, main, production, GitHub Actions, release or PyPI.
- **Actual reproducible audit execution:** Reconstructed a minimal local checkout with **byte-for-byte GitHub-identical** `tools/audit_p0_bytes.py`, `tools/test_audit_p0_bytes.py`, and `crates/events-p0/tests/fixtures/synthetic.p0.base64`. Their exact `git hash-object` values were `77f8f963a2a40fa41faaf9ca49a49e7193d09c7f`, `53c03f9144534f706123a0e3b1c69f490640df0e` and `64f38ded0a336f0d2652e994bf87b8e16ce8d393`. Python 3.13.5 `python -m unittest discover -s tools -p test_audit_p0_bytes.py -v`: **15 run; 14 PASS; 1 intentional owner-data skip**. The real `audit_file` successfully exhaustively validated the golden archive: SHA-256 `4b7dbe3171633402b76565df79a31066f58913b52b2839c735ea3e68cb413499`, size 1470, four compressed blocks and eight total original events (synod 3, motion 2, ingress 3). No source-data assumptions or mocks in this audit.
- **Why an additional gate:** A simple discovery run reports green despite the optional owner snapshot test being skipped, which would be an unacceptable mandatory synthetic gate. The standard **42-case source-only** gate covers API/time, mocked CLI and CSV oracle, but did not require the 14 **binary byte-integrity** tests to pass before starting Cargo.
- **Code:** Created `tools/validate_p0_synthetic.py`, explicitly selecting the 14 synthetic test methods while **excluding only** `test_real_snapshot_full_block_audit`. Fails on missing golden fixture or owner-test method, changed synthetic count, failures, errors, skips, expected failures, unexpected successes or early stop. Created `tools/test_validate_p0_synthetic.py` with four regressions (real test execution, missing fixture, changed count and false green outcomes). Source blobs verified identical to local tested bytes: `894a22d2f645db27783a84ea527624243769e4e1` and `cc32c3e995f257371f1ace77d6dcffa9c12b709d`.
- **Builder integration:** `tools/build_python_mvp.py` now calls `tools/validate_p0_synthetic.py` **after the existing 42-source gate and before Cargo/rustc/maturin build**. A failure aborts wheel production. Updated `tools/test_build_python_mvp.py` to require correct five-step sequence and added a regression that simulated P0 gate failure prevents Cargo and final artefact production (now **14 authored builder orchestration methods**, not yet executed from exact full checkout).
- **Actually executed on exact files:** `python tools/validate_p0_synthetic.py` **14/14 PASS, zero skipped**; `python -m unittest discover -s tools -p test_validate_p0_synthetic.py -v` **4/4 PASS**. Combined `python -m unittest discover -s tools -p 'test_*.py' -q` in the minimal byte-matched local checkout: **19 run, 18 passed, 1 optional dataset test skipped**, and `python -m compileall -q tools` PASS. These are real Python runs, **not** Cargo/Rust native execution or the complete source checkout suites.
- **Remaining gates:** The mandatory **42 source-only** cases and **51 installed-wheel/native** cases still have not run together in a complete repo checkout; neither has the **14-case builder test module**, Rust fmt/Clippy/test/release or authorized original CSV/P0 parity. Cargo/rustc/maturin are unavailable in this runtime, and tracked Cargo.lock still lacks PyO3; regenerate with actual Cargo, review and commit before locked build. The new 14 P0 synthetic tests are an **additional** gate, not a change to the 42/51 baseline.
- **Docs:** Updated Windows M0 build instructions, VALIDATION and ROADMAP; no merge, Actions, deployment or data distribution.

## 2026-11-12 — Rust/Python P0 auditors reject redundant unsigned LEB128 encodings (draft PR #5)

- **Coordination:** Continued [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`. Read latest PR/issues, Rust P0 byte decoder, Python independent byte auditor, original synthetic validation tests and recent branch state. No edit to the owner 380,844-event snapshot, main or competing PRs.
- **Actual issue:** Rust `take_varint` and Python `_varint` accepted nonminimal unsigned LEB128 values like `80 00` (alternative encoding of zero), `81 00` (one) and `80 80 00` (zero) while the provisional P0 format is used as an integrity-checked and source-ID-bound archive. Different compressed bytes could express the same recorded values without a canonical representation. Source IDs, timestamp deltas, phase counts and phase offsets all use this decoder.
- **Fix:** Both Rust `crates/events-p0/src/lib.rs` and independent Python `tools/audit_p0_bytes.py` now reject multi-byte unsigned varints with a zero final payload group. Existing truncation and 64-bit overflow checks are unchanged. Canonical boundary values including 127, 128, 16,383 and `u64::MAX` remain supported. No second astronomy calculator, experimental-to-v1 format promotion or dataset changes.
- **Regression code:** Added **3 Rust `#[test]` methods** in `canonical_varint_tests` (valid encoding boundaries, malformed/truncated/overflow, and source-ID/delta full record decoder). Added **2 Python test methods** in `tools/test_audit_p0_bytes.py` (direct numeric decoding and complete checksum-valid synthetic P0 archives with redundant ID/delta/phase count/phase offset), increasing its authored methods from 13 to 15; one original optional snapshot test still intentionally skips when no owner archive is supplied. Existing correct synthetic single-event archives still pass.
- **Actual execution:** Python 3 stdlib standalone `python /tmp/check_p0_canonical_varint.py` **8/8 PASS, zero skips**. The executed code independently reproduces the exact new Python shortest-varint predicate and reconstructs valid JSON/zlib/SHA-256 archive structures containing invalid numeric payloads. This is **not** an execution of the committed 15-test auditor module or Rust compiled code. GitHub readback is required to verify exact committed source and test definitions.
- **Blockers:** Local machine has git/python, but no cargo/rustc/maturin; direct GitHub clone DNS fails. `Cargo.lock` still needs generation/review with real Cargo. Rust unit tests, source-only **42-case** gate, installed wheel **51-case** gate and original owner CSV/P0 comparison are **NOT RUN**. No GitHub Actions, merge, deployment, PyPI or dataset publication.
- **Docs:** Updated `docs/VALIDATION.md` and `docs/ROADMAP.md` for the provisional canonical-varint contract and exact testing limits.

## 2026-11-12 — P0 Rust parser rejects noncanonical TOC block SHA-256 at open (draft PR #5)

- **Coordination:** Continued existing `feat/p0-2-rust-workspace`, [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), after examining current PR/issue queue, P0 Rust parser, Cargo manifests, VSEPH experimental format and independent synthetic fixture. No original owner-data modifications, no additional branches.
- **Defect:** `P0Archive::open()` formerly validated each `raw_sha256` TOC entry with `is_ascii_hexdigit()`, which admits upper-case A–F. During later `load_block()`, SHA-256 is generated as lower-case hex, causing identical block bytes to be rejected only on query/audit. This created inconsistent header acceptance and unnecessary delayed failure.
- **Code:** Introduced shared `canonical_lowercase_sha256(&str)` (exactly 64 ASCII lower-case hex digits) in `crates/events-p0/src/lib.rs`. Both TOC `raw_sha256` validation during `open()` and the separately trusted full-archive expected digest now use it. Error reports at header open are explicit. No changes to binary format, data records, algorithmic astronomy or digest calculation.
- **Rust regressions written:** Added `sha256_syntax_tests::sha256_is_exactly_64_lowercase_ascii_hex_digits` with good/bad lengths, uppercase, non-hex and Unicode, plus `uppercase_digest_in_golden_p0_header_is_rejected_at_open` using the independently authored `synthetic.p0.base64`. The adversarial test alters only one original TOC checksum's casing and requires an early `P0Error::Invalid`; compressed bytes and header/file length remain unchanged. Uses existing dev dependency `base64`, no new crates.
- **Executed in this environment:** Python **3.13.5**, `python /tmp/vseph_p0_sha_case.py`: **4/4 isolated reference tests PASS**, no skips. Confirmed original fixture SHA `4b7dbe3171633402b76565df79a31066f58913b52b2839c735ea3e68cb413499`, size **1,470 bytes**, header **1,361 bytes**, all four TOC SHA digests canonical lower-case; uppercase-only header mutation leaves compressed block payload and total size unchanged. **These Python tests did not invoke the Rust parser**; no claim that the new Rust tests passed.
- **Unexecuted / restrictions:** `cargo`, `rustc`, `maturin` absent and direct GitHub clone is blocked by DNS; `Cargo.lock` still lacks PyO3 and must be regenerated with real Cargo on a clean checkout. Rust compile/Clippy/tests, full 42 source Python cases, 51 installed-wheel acceptance and owner CSV/P0 parity **NOT RUN**. Updated `docs/VALIDATION.md` and `docs/ROADMAP.md`. No merge, GitHub Actions, PyPI, release, deployment or owner-data distribution.

## 2026-11-12 — Reject malformed quoted fields in independent normalized synod CSV (draft PR #5)

- **Issue/PR/branch:** Continued existing draft PR #5, `feat/p0-2-rust-workspace`, after checking branch head and PR/issue coordination. Owner snapshot PR #6 and Rust reader unchanged.
- **Bug:** Python `csv.DictReader` defaults to permissive quoting: an unterminated quoted field can absorb subsequent normalized scientific source rows. The independent parity CSV oracle could consequently consume malformed input until later normalization, without an explicit CSV syntax failure.
- **Fix:** `tools/verify_python_synods.py::load_synod_csv` now uses `csv.DictReader(file, strict=True)` and catches `csv.Error`, raising `ValueError` with the input line number. Properly quoted multiline JSON phase arrays remain valid; source IDs, sorting and duplicates are still checked exactly as before.
- **Regression:** Extended existing `tools/test_verify_python_synods.py::test_csv_duplicate_source_ids_fail_closed` with unterminated-quote rejection and quoted multiline phase JSON acceptance, preserving **16** authored CSV-oracle test methods. Source-only requirement stays **42** (18 API + 8 CLI + 16 oracle); installed-wheel requirement stays **51** (+9 compiled native).
- **Validation actually run:** Python **3.13.5**, `python3 /tmp/vseph_strict_csv_validation.py` -> **5/5 PASS** for malformed quotation, valid multiline JSON, repeated IDs, malformed header and empty CSV; the full loader function body from GitHub was run with a **test-only normalization substitute**, not the complete repository suite, compiled PyO3 or original owner data. GitHub readback confirmed source blob `15f8191711bbed50783cf5ec1213037a155d4a0c`, regression blob `ee52d1c13059c13387e745cfd463c7bb53399e40`.
- **Remaining:** Reviewed Cargo.lock regeneration, real Rust compilation, complete 42 source-only / 51 installed native tests and owner-authorized CSV/P0 parity remain **NOT RUN** in this tool runtime (no Cargo/rustc/maturin; direct GitHub clone DNS blocked). PR #5 remains draft; no main merge, GitHub Actions, publishing or data redistribution.

## 2026-11-12 — P0 exhaustive Rust audit includes physical bytes and rejects wrong format (draft PR #5)

- **Scope/coordination:** Continued existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`; checked PRs/issues, current Rust `p0-verify`, full Python auditor and `tools/validate_rust.py`. No alterations to the owner's 380,844-event snapshot or other open PRs.
- **Problem:** The independent Python byte-auditor already reported `bytes` and the experimental P0 format was declared in the Rust CLI JSON, but the integrated `validate_rust.py` gate compared only SHA, blocks, record counts and per-family totals. Therefore a malformed/missing/mismatched Rust-reported physical length or a wrong Rust format claim could pass the structured audit comparison.
- **Implementation:** `crates/events-p0/src/bin/p0-verify.rs` now adds `"bytes": std::fs::metadata(Path::new(&path))?.len()` to its JSON after exhaustive block decode and trusted SHA validation. `tools/validate_rust.py` requires both Python and Rust `bytes` to be present as strictly positive integers (`bool`, float, strings, zero and missing fail closed), requires native `format == "VSEPH-P0-EXPERIMENTAL"`, and compares `sha256`, `bytes`, `blocks`, `records` and `sections`. Existing signed-archive trust and no-certified-coverage checks remain.
- **Regression:** Added three methods to `tools/test_validate_rust.py` for differing `bytes`, missing/nonpositive/boolean/noninteger `bytes` from either auditor and incorrect/missing Rust `format`. Updated existing mocked success and failure reports with the newly required values. Python Rust-validation orchestrator test methods now **14**; this tool-only test count is separate from the **42 Python source / 51 installed-wheel native** MVP tests.
- **Executed evidence:** Python 3.13.5 independent self-contained reproduction `/mnt/data/vseph_check/check_p0_audit_contract.py`: **9/9 PASS** (correct real synthetic P0 header, valid comparison, Rust/Python byte disagreements, missing/malformed lengths, bad formats, wrong record count, unverified digest). Reference fixture binary SHA-256 `4b7dbe3171633402b76565df79a31066f58913b52b2839c735ea3e68cb413499`, physical length **1470**, **4** blocks and **8** recorded events (synod=3, motion=2, ingress=3). Validated logic in a reproduction, **NOT** the full exact 14 committed tests.
- **Unexecuted blockers:** `cargo`, `rustc` and `maturin` absent, outbound GitHub clone DNS unavailable; real Rust CLI build, dual-auditor CLI parity, full Python source/native gates and original-data scientific parity **NOT RUN**. `Cargo.lock` still lacks PyO3 and must be regenerated/reviewed using real Cargo on Windows. No release, GitHub Actions, merge, deployment or source-data changes; PR remains draft.
- **Documentation:** README and `docs/VALIDATION.md` updated with exact expected format/bytes and acceptance caveats.

## 2026-11-12 — M0 independent source parity: explicit null fields must not be omitted (draft PR #5)

- **Context and coordination:** Continued existing `feat/p0-2-rust-workspace` draft PR #5 after checking head, open issues and PRs, Rust/Python API, independent source oracle and 42/51-test gates. No dataset, Rust astronomical algorithm, main, GitHub Actions, release or deployment modifications.
- **Bug:** `tools/verify_python_synods.py::assert_parity` used `row.get(key) != expected` and `phase.get(key) != expected`. When the source truth required `None` before any recorded event, a **missing mandatory JSON property** compared equal to `None` and could falsely pass. Likewise `result.get("new_moon") is None` accepted a response omitting the required `new_moon` key.
- **Fix:** Before comparing every expected row/phase field, require `key in row` or `key in phase`. Require `"new_moon" in result` for all queries; preserve the existing same-object alias check when a recorded Moon exists and explicit null when it does not. This is a schema/integrity change only; no event decoding or astronomical interpolation.
- **Regression:** Extended the existing `tools/test_verify_python_synods.py::test_complete_result_comparison_without_native_rust` with correct explicit-null results and malformed key-omission results for a pre-first-Moon query and a source containing no Moon family. New subcases also remove `source_id`, `cycle_start_utc`, `next_cycle_start_utc`, `phase_thresholds_utc`, `phase.code` and `phase.started_at_utc` when the expected source values are null. All must fail the independent oracle. Test-method count remains **16**; current requirements remain **42 source-only** (18 API + 8 CLI + 16 oracle) and **51 installed native** (42 + 9).
- **Actual tests performed:** Python **3.13.5** `python3 /mnt/data/vseph_parity_nullable/test_nullable.py` passed **12/12** non-skipped focused local `unittest` checks of the exact required-present comparison and Moon alias predicates (positive explicit-null and same-object cases, seven omitted-field/alias cases and wrong-value cases). **Isolated reproduction only:** the full GitHub source-oracle 16-test file and compiled PyO3/native wheel tests were NOT run. GitHub readback confirms changed source, authored regressions and acceptance minima. No direct GitHub clone/DNS or cargo/rustc/maturin available in the container.
- **Remaining blocker:** Review/generate/commit `Cargo.lock` with Cargo on a Windows checkout; run `py -3 tools\\validate_python_sources.py` (42 real source tests), then `py -3 tools\\build_python_mvp.py` (compiled Rust and 51 native installed-wheel acceptance). Separately validate the original owner-authorized P0/CSV source parity. Keep PR #5 draft; no merge, package release or owner data publication.

## 2026-11-12 — M0 source CSV parity: bound generated probes to Python UTC representable years (draft PR #5)

- **Scope / coordination:** Continued `feat/p0-2-rust-workspace` draft PR #5; checked current branch head, open PRs/issues, README/AGENTS/roadmap and independent Python source-oracle test coverage. Concurrent commits were preserved. No changes to main, Rust computations, experimental data format, owner snapshot PR #6, GitHub Actions, PyPI or deployment.
- **Bug fixed:** `tools/verify_python_synods.py::select_probes` samples each selected source anchor/threshold at `t-1`, `t` and `t+1` microsecond and probes before the first recorded Moon. Source CSV event timestamps in the earliest/latest Gregorian UTC year supported by Python (`0001-01-01T00:00:00Z` and `9999-12-31T23:59:59.999999Z`) are legitimate but their `-1`/`+1` probes leave the representable Python datetime range. A later `iso_utc(probe)` or public API call would fail before comparing legitimate boundary records, producing a false parity failure.
- **Change:** Preserve all source and historical sampling logic, including the lunar gap continuity checks, then filter generated probes to the inclusive range between the two strict `instant_us` UTC endpoints before sorting. This **does not mutate any original events**, fabricate missing data, or certify scientific completeness.
- **Tests authored:** Extended existing `tools/test_verify_python_synods.py::test_probes_include_non_moon_planets_and_reject_empty_series` with synthetic records exactly at both datetime endpoints, first valid neighbors, removal of year-0000/10000 neighbors, sorted/in-range preservation and `instant_us(iso_utc(probe)) == probe` for *every* selected boundary sample. Existing source-oracle test methods remain **16**.
- **Actually executed:** Python **3.13.5**, `python3 /mnt/data/check_parity_boundaries.py` passed **9/9** focused `unittest` cases, 0 skips, covering min/max anchors, valid adjacent instants, invalid generated neighbors, all-probe range, exact microsecond UTC round-trip and normal present-day probe sampling. This is an **isolated reconstruction of the current source selection logic with original datetime/bisect/gap semantics**, not full direct execution of the GitHub source-oracle module. GitHub readback confirmed committed source blob `260b1c3b3c991f31ddbc0d1b974a33b057744dff` and regression blob `006b8c1a6a9abcf80faf6d176a42d9ba78122c74`.
- **Acceptance status:** Current actual source runner minima still **42** non-skipped (18 API/time, 8 CLI, 16 independent source oracle); compiled installed-wheel gate **51** (42 + 9 native fixture) plus optional approved owner CSV/P0 parity. No direct clone or full native run available here: Cargo/rustc/maturin absent and GitHub DNS unreachable from local container. `Cargo.lock` still needs reviewed Cargo regeneration on Windows. Keep PR #5 draft and do not merge/release until true compiled/native and source checks pass.
- **Documentation:** README, VALIDATION and ROADMAP updated; existing AGENTS.md instructions respected, no need to modify it.

## 2026-11-12 — M0 real compiled PyO3 golden fixture: microsecond Moon boundaries and unknown final phase

- **Coordination:** Continued `feat/p0-2-rust-workspace`, existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5). Read Rust `assess_synod_stage`, Rust/P0 indexed `synods_at`, exact Python API and nine native golden tests. No new event calculation, source data edits or changes to other PRs.
- **Concrete improvement:** Existing `python/tests/test_native_fixture.py::test_source_threshold_equality_and_four_lunar_stages` previously checked only new Moon at 1.5 s and first phase threshold at 1.7 s. Replaced it with a table-driven **13-query** compiled Rust/PyO3 regression covering the preceding recorded Moon (ID 10 at -876544 μs), the next Moon (ID 12 at 1500000 μs), and -1/equal/+1 microsecond transitions around recorded thresholds 1700000, 1800000 and 1900000 μs. Assert exact phase codes, original IDs, started-at UTC, null vs present phase thresholds, next recorded anchor, and `new_moon is synods["Moon"]`. Because the final ID 12 has NO following recorded lunar anchor, the final CAL2 segment must remain **`unknown_open_ended_cycle`** rather than imply unlimited continuity. Method renamed to accurately represent this conservative rule.
- **Actual independent fixture validation:** Reconstructed **exact** `crates/events-p0/tests/fixtures/synthetic.p0.base64` from GitHub, `git hash-object` matched blob `64f38ded0a336f0d2652e994bf87b8e16ce8d393`; decoded binary full-file SHA-256 matched expected `4b7dbe3171633402b76565df79a31066f58913b52b2839c735ea3e68cb413499`. Standard-library base64/zlib/unsigned-varint decoder recovered the original Moon source rows exactly: `(-876544, 10, None)`, `(1500000, 12, [1700000, 1800000, 1900000])`. A standalone independent reference `unittest` sweep of the 13 expected boundary states ran **13/13 PASS**. This verifies test data and the stated reference expectations; **it is NOT proof that Rust/PyO3 integration passed**.
- **Verification required:** The edited native method is committed on PR #5; GitHub readback confirms **9 native test methods** (unchanged). Mandatory wheel gate stays **51 non-skipped** (18 API/time + 8 CLI + 16 original CSV oracle + 9 compiled native). Rust/Cargo/maturin unavailable in this runtime and `Cargo.lock` remains stale. Native compiled test, Windows wheel install, all 51 acceptance cases, authorized owner-data CSV/P0 parity **NOT RUN**. No GitHub Actions, merge, deploy, release or PyPI. Updated `docs/VALIDATION.md`.

## 2026-11-12 — M0 per-body native coverage cannot claim scientific review (draft PR #5)

- **Scope:** Continued `feat/p0-2-rust-workspace` draft PR #5 after checking branch HEAD, open issues/PRs and Python/Rust M0 code. Another developer simultaneously implemented **body identity/source ID** validation; I detected this via SHA conflict and did not overwrite their changes. Dataset PR #6, Rust astronomy, `main`, GitHub Actions and production remain unchanged.
- **Risk:** The Python API already checked the top-level `coverage_certified: false`, but could pass through individual native records whose `coverage.status` falsely claimed certification, whose warning list omitted the mandatory unreviewed-policy warning, or whose `phase` value was not an object. The separate source CSV parity oracle checked these when specifically invoked, but normal callers did not run that oracle.
- **Fix:** In `python/virgostars_events/__init__.py::get_synods_at`, each body record now requires object `coverage`, exactly `status == "unreviewed"`, list-valued `warnings` containing `no_reviewed_coverage_policy`, and object-valued `phase` BEFORE UTC projection. The existing body/ID/source-boundary validation from the concurrent agent is preserved; additional recorded gap warnings remain allowed. No event algorithm, dataset record or scientific coverage rule has been invented.
- **Regression:** Extended an existing `python/tests/test_python_api.py` method with six malformed native-transport subcases (missing/non-object coverage, false certification, missing/non-list warnings, malformed phase) and one allowed extra-warning case, without adding another method. Concurrent agent authored the 18th API test; current source gate requires **42 non-skipped** (18 API/time + 8 CLI + 16 independent CSV oracle), compiled PyO3/wheel gate **51** (42 + 9 native fixture).
- **Actual execution:** Python **3.13.5** `python3 /tmp/vseph_coverage_gate_local.py` ran **8/8 PASS** against an **isolated copy of the new coverage/phase predicate** using synthetic records (two positive, six negative). This is **not** the full GitHub `test_python_api.py` suite or a real Rust/PyO3 wheel run. GitHub readback confirms committed Python guard and existing regression additions. Build tools cargo/rustc/maturin unavailable; no complete 42-case source gate, 51-case installed wheel or authorized owner-data parity was run.
- **Docs / concurrency:** README, ROADMAP and VALIDATION were updated with the up-to-date 42/51 minima. An attempt to update `AGENTS.md` was blocked by tool security controls; it remains unchanged, and no bypass was attempted.
- **Remaining:** On a Cargo-equipped developer checkout, regenerate/review/commit `Cargo.lock`, run `py -3 tools\\validate_python_sources.py`, then `py -3 tools\\build_python_mvp.py` with real Rust/PyO3 wheel acceptance and separately authorized original CSV/P0 comparison. Keep PR #5 draft; no merge, release or original-data publication.

## 2026-11-12 — Python facade rejects mislabeled synod bodies and fabricated source IDs (draft PR #5)

- **Scope and coordination:** Continued existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`. Checked current PR/issues, Rust PyO3 response schema, Python facade and tests. No source data, Rust astronomy algorithm, release or production changes; concurrent agent commits were preserved.
- **Defect:** Rust already serializes each synod twice by body (map key and record's `body` field), plus original `source_id` when `cycle_start_us` exists. Python previously accepted contradictory values, potentially returning a Mercury-keyed result labeled as another planet or an apparent source record unrelated to a stored cycle.
- **Fix:** `python/virgostars_events/__init__.py` now requires native `record.body` to exactly match the body map key. It requires a **strict positive Python integer** `source_id` for a recorded cycle and `source_id is None` when `cycle_start_us is None`, explicitly rejecting bool/float/string and zero/negative IDs. It does not synthesize or infer scientific events.
- **Tests:** Added one `python/tests/test_python_api.py::test_native_body_and_source_id_match_recorded_cycle` with swapped body labels, malformed/missing IDs, no prior-cycle case and valid state. Repaired an existing no-previous-Moon fixture so its `source_id` is null. The new no-cycle Mercury test fixture uses null next anchor/phase thresholds and explicit no-preceding-cycle phase. Python API test methods **18**, CLI **8**, independent CSV oracle **16** = **42 source-only**; compiled native PyO3 fixture **9** => **51 wheel-acceptance cases**. Updated both validators and their orchestration test-count assertions, README, AGENTS, ROADMAP, Windows MVP guide and Python-first milestone.
- **Executed evidence:** Ran **5/5 standalone Python 3.13.5 unittest groups** for the exact new body/source-ID predicate (body mismatch, invalid ID values, a missing-cycle missing-ID success, ID with no cycle failure and an ordinary recorded cycle success). GitHub readback verified the committed wrapper, 18-method Python API test module and new minimum counts on both gate scripts. **The complete 18 actual API tests, 42 source-only tests and 51 installed-native/wheel acceptance cases have NOT RUN here.** Cargo/rustc/maturin absent; no full GitHub checkout accessible over direct network.
- **Next:** On a Rust-enabled full checkout, run `py -3 tools\\validate_python_sources.py`, regenerate and review `Cargo.lock` with real Cargo, then `py -3 tools\\build_python_mvp.py` and separately authorized `--archive --sha256 --synods-csv` parity. Keep PR draft; no GitHub Actions, merges, releases, dataset publishing or deployment.

## 2026-11-12 — M0 strict unittest acceptance: expected failures are NOT passes (draft PR #5)

- **Scope:** Continued `feat/p0-2-rust-workspace` draft PR #5 after reading current branch HEAD, open issues/PRs and both Python acceptance runners. No changes to owner scientific snapshot PR #6, Rust ephemeris algorithms, `Cargo.lock`, main, GitHub Actions, PyPI or deployment.
- **Reproduced bug:** Python 3.13.5's *real* `unittest` reports `OK (expected failures=1)` and `result.wasSuccessful() == True` when a failing test bears `@unittest.expectedFailure`. Both source-only and compiled-wheel validators previously checked `wasSuccessful`, skips, ordinary failures and counts but overlooked `expectedFailures`; an uncorrected known-failing test could therefore be counted toward M0 acceptance.
- **Code:** `tools/validate_python_sources.py::run_suite` and `tools/validate_python_mvp.py::run_tests` now additionally reject **any** `result.expectedFailures` or `result.unexpectedSuccesses` and include their counts in fail-closed diagnostics. Existing skipped/error/incomplete-case protection preserved; the 41 source-only and 50 compiled-wheel acceptance counts stay unchanged.
- **Regression:** `tools/test_validate_python_sources.py` now includes fake-TestResult negative cases and **real** temporary `@unittest.expectedFailure` unit tests. `tools/test_validate_python_mvp.py` adds two real temporary unittest-module regressions for an expected failure and an unexpected success, both required to be rejected by the native gate. The added methods are **orchestrator tests**, outside the mandatory scientific 41/50. Test files now contain 10 source-gate and 13 native-gate preflight methods.
- **Actual validation performed:** First ran an independent Python 3.13.5 `unittest` example showing `wasSuccessful=True` with an expected failure. Then ran 8/8 **isolated** acceptance-condition tests using real dynamically discovered unittest modules: for each of the two new gate predicates, a true pass is accepted, while expected failure, unexpected success and skip are all rejected. This was a local reproduction of the committed predicate logic with real unittest results, **NOT** an execution of the exact GitHub orchestration test modules. GitHub readback confirms both validators and regression modules contain new checks; exact current source and native test suites have NOT run in this container.
- **Current requirements / blocker:** Source-only 41 = 17 API/time + 8 CLI + 16 independent CSV oracle; installed PyO3/wheel 50 = source 41 + 9 compiled native fixture. Cargo/rustc/maturin still unavailable here, and existing Cargo.lock requires developer-reviewed regeneration. On a Windows checkout run `py -3 tools\\prepare_cargo_lock.py --apply`, review and commit the lockfile, then `py -3 tools\\validate_python_sources.py` and `py -3 tools\\build_python_mvp.py`; all native acceptance and authorized original P0/CSV parity must pass before release. Keep PR draft.

## 2026-11-12 — M0 opt-in Cargo.lock regeneration rejects external symlink (draft PR #5)

- **Coordination:** Continued existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`; verified latest GitHub source/PR state and available local tools. No edits to scientific data, other PRs, production or Rust scientific calculations.
- **Defect:** The previous guarded `tools/prepare_cargo_lock.py --apply` verified that `Cargo.lock` was tracked by Git and that Cargo workspace equaled Git root, but a *tracked symlink* pointing to a file outside the checkout could still pass those tests. Cargo operations might write outside the checkout and the Git diff would only track the link.
- **Fix:** Reject `Cargo.lock.is_symlink()` before running Git/Cargo mutating steps on `--apply`. The default read-only package report still works without Cargo. No commit, reset, staging or merge is performed.
- **Executed:** `python3 -m unittest discover -s /mnt/data/ve-lockprep/tools -p test_prepare_cargo_lock.py -v` on Python 3.13.5: **15/15 PASS**, no skips; `python3 -m compileall -q` both modules PASS. Added cross-platform mocked symlink test and a real Git repository with `Cargo.lock` symlinked to an outside file. The helper rejects it before any Git/Cargo command and leaves external file bytes unchanged. Local source/test Git blob SHA values match GitHub readback exactly: `b157f181c76f2a94f445b372cfea6b5e1ebd3046` and `0aee337d35dc016d177b9543ac367c3ebbb7c780`.
- **Still not executed:** Actual Cargo/rustc/maturin (not installed), full source 41-test suite on complete checkout, all **50** mandatory installed-wheel native cases, original owner CSV/P0 parity. Rejected attempts to clone public GitHub directly from this container because outbound DNS is unavailable; don't infer real integration success from local standalone runner tests. `Cargo.lock` still needs genuine Cargo regeneration, review and commit on Windows.
- **Docs/process:** Updated AGENTS, ROADMAP, Windows build guide; PR remains draft. No GitHub Actions, merge, deploy, release, dataset publication, PyPI.

## 2026-11-12 — M0 wheel builder: source tests before Cargo; repair missing-Moon regression fixture (draft PR #5)

- **Scope and coordination:** Continued the existing `feat/p0-2-rust-workspace` draft PR #5 after checking current GitHub commits, open PRs/issues, Python tests and build scripts. No changes to owner snapshot PR #6, scientific Rust computations, main, GitHub Actions or published artifacts.
- **Concrete regression fixed:** `python/tests/test_python_api.py::test_native_cycle_boundaries_must_enclose_the_requested_instant` created a synthetic *missing preceding Moon* by nulling `synods["Moon"].cycle_start_us` but left its raw `new_moon` as a record. The newer `VirgoStarsEvents.get_synods_at` native-transport consistency gate correctly rejects that contradictory payload. The test fixture now explicitly sets `missing["new_moon"] = None` to match the real Rust JSON contract, while retaining the intended no-fabricated-Moon assertion.
- **Faster build workflow:** `tools/build_python_mvp.py` now invokes `tools/validate_python_sources.py` (strict 41-case source-only gate: 17 Python API/time + 8 CLI + 16 independent source-oracle cases) BEFORE the much costlier `tools/validate_rust.py`, maturin build and the fresh-venv `tools/verify_python_wheel.py` test. This remains fail-closed: a failed Python or Rust gate prevents wheel creation, and only a wheel that passes the final real PyO3 50-case acceptance is atomically retained.
- **New regression tests:** Updated `tools/test_build_python_mvp.py` happy-path and failure-path orchestration to expect four commands instead of three; added `test_python_source_preflight_failure_prevents_cargo_and_wheel` and `test_cargo_failure_after_python_gate_prevents_wheel`, both verifying no `dist/` wheel on early failure. Total authored build-tool tests: **13** (not counted inside the mandatory 50 PyO3 installed-wheel cases).
- **Executed verification (limited):** Python **3.13.5** `python3 /tmp/test_virgostars_m0_gate_order.py` -> **4/4 isolated gate-order tests PASS** covering complete step order, failure at source validation, failure at Rust validation and failure at native wheel verification. This is a **minimal reproduction of control flow**, *not* execution of the exact GitHub `tools/test_build_python_mvp.py` module or the full source-only gate. GitHub file readback confirmed source-before-Rust order and test case presence. `cargo`, `rustc`, `maturin` are unavailable; GitHub clone/network DNS failed. Real Rust compilation, local wheel installation, all 50 mandatory tests and authorized source CSV/P0 parity **NOT RUN**. Do not claim MVP ready.
- **Source blobs verified by GitHub:** `tools/build_python_mvp.py` `fc07ce6c4c4dbd6214161afd548b5e2e14279828`; `tools/test_build_python_mvp.py` `6b65c958e4fd05b56ea69aa9f0c3b7e107b89c38`; `python/tests/test_python_api.py` `2f037a53678e6fe978c9bc5291c6623b85dcc826`. Docs in English updated: README, AGENTS, ROADMAP, PYTHON_MVP_BUILD, VALIDATION and WORK_LOG.
- **Next external gate:** On clean Windows checkout, run `py -3 tools\\prepare_cargo_lock.py --apply` (review and commit generated Cargo.lock), `py -3 tools\\validate_python_sources.py` then `py -3 tools\\build_python_mvp.py`. The build tool automatically repeats the source gate before any Rust build. Keep the draft PR unmerged until true native tests and original-data parity succeed.

## 2026-11-12 — Cargo.lock preflight refuses nested Git workspaces (draft PR #5)

- **Scope and coordination:** Continued existing `feat/p0-2-rust-workspace`, [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5). Confirmed latest PR/issue state and read current GitHub helper and tests. No competing branch or dataset changes.
- **Problem:** The previous `tools/prepare_cargo_lock.py --apply` checked tracked status and `git ls-files Cargo.lock`, but those commands can succeed when `Cargo.toml` is in a nested directory of a **different parent Git repository**. The resulting lockfile could be generated against a workspace that is not the intended repo root.
- **Fix:** After clean tracked-tree verification and before any Cargo invocation, require `git rev-parse --show-toplevel` resolved path to exactly match the Cargo workspace root. A nested parent-repository mismatch fails with a descriptive error and never runs Cargo. Existing zero-commit/no-reset/no-merge policy retained.
- **Regression:** `tools/test_prepare_cargo_lock.py` adds `test_nested_cargo_workspace_must_not_use_parent_repository` using **real temporary local Git**. Existing mocked command test is updated for the additional rev-parse call; successful lock preparation still checks the locked Cargo metadata step and leaves the lockfile unstaged.
- **Actually executed:** Python **3.13.5**, `python -m unittest discover -s tools -p test_prepare_cargo_lock.py -v`: **13/13 PASS**, zero skips. `python -m compileall -q` both files PASS. Exact source/test file content was verified by local `git hash-object` and GitHub API readback: `30fc704d10ef94a7aa6a79990b4c69722214d62a` (helper), `0fba026a7d3f60aa3280ba78e03038ed1b125914` (tests).
- **Not executed:** Rust Cargo/rustc/maturin not available; the complete 41 Python source tests could not be reconstructed in this isolated runtime, and the required **50 installed native tests**, actual Cargo.lock regeneration and owner CSV/P0 parity remain unrun. This is a genuine test of the helper + real Git, not a claim to have compiled the Rust extension.
- **Documentation:** Updated AGENTS, ROADMAP and Windows build guide. Kept PR draft; no merge, GitHub Actions, release, PyPI, deployment, or original scientific data edits.

## 2026-11-12 — Reject silent early-stop false positives in installed-wheel acceptance

- **Scope/coordination:** Continued the existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Reviewed latest PR/issue queue, the current M0 native acceptance driver, and source-only gate. No edits to Rust, Python scientific calculations, original dataset, or other PRs.
- **Confirmed defect:** The native `tools/validate_python_mvp.py::run_tests` previously accepted `unittest.TextTestRunner` output whenever `wasSuccessful()` was true and no cases were marked skipped, without verifying `testsRun == discovered count`. In real Python 3.13.5, calling `self._outcome.result.stop()` in the first of two discovered tests yields `OK`, `testsRun=1`, `discovered=2`, zero skips/failures. Such a partial suite could wrongly pass the Python/Rust wheel gate.
- **Fix:** Require `result.testsRun == count` in addition to the existing mandatory minimum and no failures/errors/skips. Failure output now prints discovered and executed totals; positive output prints the actual fraction. Source-only `validate_python_sources.py` already had the corresponding check and was unchanged.
- **Regression:** Added `test_real_unittest_early_stop_is_not_a_false_success` and `test_real_unittest_complete_suite_is_accepted` to `tools/test_validate_python_mvp.py`. The tests execute actual `unittest.defaultTestLoader.discover` and `TextTestRunner` on two differently named temporary modules, avoiding stale module-cache interference. Native orchestrator unit tests are now **11 authored tests**; installed-wheel mandatory suites remain **50** (17 API/time + 8 CLI + 16 independent CSV oracle + 9 compiled native).
- **Actually executed:** Python 3.13.5 reproduction of the exact amended `run_tests` logic, **5/5 unittest cases PASS**: early stop, full successful run, skipped test, missing test, assertion failure. Separately reproduced the original silent-success behavior with real `unittest`: discovered 2, ran 1, `wasSuccessful=True`, skipped 0. **Not executed:** all 11 committed orchestrator tests from a complete repository checkout, the 50-case compiled/PyO3 gate, real owner P0/CSV parity or any Cargo/rustc commands. This environment lacks Cargo/rustc/maturin and cannot download a full GitHub checkout.
- **Documentation and restrictions:** Updated `AGENTS.md` and `docs/PYTHON_MVP_BUILD.md`. Build remains blocked by a stale `Cargo.lock` missing PyO3/tempfile, which must be regenerated and verified with real Cargo on Windows. PR stays draft, no merge, GitHub Actions, publication, deploy or dataset modifications.

## 2026-11-12 — M0 bind Python native dataset identity to trusted open digest (draft PR #5)

- **Coordination / scope:** Advanced the existing `feat/p0-2-rust-workspace` draft PR #5 after inspecting current branch head, open PRs/issues, native binding and M0 build/validation tools. No changes to Rust event algorithms, experimental file format, authorized owner dataset PR #6, `main`, GitHub Actions, releases or deployment.
- **Defect / reason:** The Rust binding authenticated the private copied P0 archive with a separately supplied SHA, but the Python facade did not retain the trusted digest for its subsequent response checks. A contradictory native `dataset.sha256` or malformed P0 `dataset.format`/ID/coverage claim could be surfaced to callers without an explicit facade error, unless a separate CSV parity validation happened to run.
- **Code:** `python/virgostars_events/__init__.py` now stores the canonical digest supplied to `VirgoStarsEvents.open(..., expected_sha256=...)` in the wrapper. `get_synods_at` checks that native `dataset` is a dictionary with `format == "VSEPH-P0"`, an explicitly present `id is None`, `coverage_certified is False`, and a canonical 64-character lowercase SHA-256. If constructed via `open`, it also requires the native SHA to match the caller's independently trusted canonical digest before projecting any event. The Rust constructor remains the actual validator of the copied file bytes; this check is **cross-layer consistency**, not a new proof of astronomy or independent per-query file hashing. Direct test stubs that use `VirgoStarsEvents(native_reader)` continue to work but still require valid-format dataset metadata.
- **Regression:** Extended existing `python/tests/test_python_api.py` methods with missing/invalid `dataset`, missing/wrong format, missing/non-null dataset ID, false coverage certification, missing/uppercase/truncated/nonstring SHA, and an incorrect yet well-formed native digest vs the trusted `open` digest. Updated the existing native-`open` forwarding test to assert canonical trusted digest retention. **No new test methods:** installed M0 minimum **50 non-skipped** = 17 API/time + 8 CLI + 16 independent CSV oracle + 9 compiled native. The separate source-only minimum remains **41**.
- **Actual executed test evidence:** From a prior independently verified GitHub source tree copy, patched the isolated local wrapper and checked the modified file's SHA using `git hash-object`: `f985507f5a122d2bd48e72a35e7f6cbb4d5f7472`. The GitHub API returned that **exact same blob SHA** for the committed new wrapper. `python/virgostars_events/_time.py` likewise matches GitHub SHA `8ec15079c64f87a99c8b178f288a4a8feac0a5ba`. Executed `cd /mnt/data/vseph-identity-check && python3 -m unittest -v test_dataset_identity test_native_wire_alias` with Python **3.13.5**: **12/12 PASS**, no skips; `python3 -m compileall -q virgostars_events` PASS. Focused tests use a **test-only fake Rust reader** and are **not** the full exact in-repo API suite, native PyO3 wheel or original source-data parity.
- **Outstanding blocking acceptance:** Local tool runtime has no `cargo`, `rustc`, `maturin` and has no working direct GitHub/raw network download. Rust `Cargo.lock` remains incomplete for PyO3/`tempfile`; another agent has added an explicit safe lockfile-generation helper `tools/prepare_cargo_lock.py`. On a developer machine with Cargo, use `py -3 tools\\prepare_cargo_lock.py --apply` on a clean checkout, review/commit Cargo.lock, then `py -3 tools\\validate_python_sources.py` and `py -3 tools\\build_python_mvp.py`; run the full **50** non-skipped installed-wheel tests and separately authorized original P0/CSV parity. Keep PR draft without merge or publishing data.

## 2026-11-12 — Git-tracked Cargo.lock safeguard, tested against real Git (PR #5)

- **Task and coordination:** Continued existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`. Verified open PRs/issues, helper source, actual repository state and documented Rust build blocker. No source dataset or Rust calculations modified.
- **Bug:** In `tools/prepare_cargo_lock.py --apply`, a clean repository could contain an **untracked** `Cargo.lock` (the helper intentionally ignores untracked files during initial status). Cargo regeneration and `git diff --name-only` could then report success while the generated lockfile is invisible to the normal review diff and cannot be committed from that diff. This is a packaging reproducibility safety gap.
- **Fix:** Before invoking Cargo, require `git ls-files --error-unmatch -- Cargo.lock` to succeed. Existing dirty-tracked check runs first; normal tracked lock regeneration remains opt-in. No automatic `git add`, commit, reset or merge.
- **Tests executed:** `python -m unittest discover -s tools -p test_prepare_cargo_lock.py -v` with Python 3.13.5: **12/12 PASS**, zero skips, and `python -m compileall -q tools/prepare_cargo_lock.py tools/test_prepare_cargo_lock.py` PASS. Two new regression tests use actual temporary local Git repositories with real `git init/add/commit/status/diff`, verifying an untracked `Cargo.lock` is rejected before Cargo, and a tracked lock remains **unstaged** and is the only changed file after simulated Cargo regeneration. All prior tests continue to pass. The exact local source blobs `a8a4bff8dcfdce012aa91d16a6117cb4f2b43d0e` and `ecdc84d01926162bb62f342a7fbf72222e500c77` were confirmed identical to GitHub content blobs after commit.
- **Not executed / blockers:** Cargo itself is still absent; `git ls-remote` from the authoring container fails due to GitHub DNS and Rust dependency registry is not available. No actual Cargo lock regeneration, Rust fmt/Clippy/tests, compiled wheel, 50 required installed-native tests or original CSV/P0 parity. A read-only `prepare_cargo_lock.py` check can identify missing package names but is not compilation proof.
- **Documentation:** Updated AGENTS, docs/ROADMAP.md, docs/PYTHON_MVP_BUILD.md including safe opt-in commands, requirements and the current 50-case native gate. All changes retained on draft branch, no merges, GitHub Actions, deployment, PyPI or dataset redistribution.

## 2026-11-12 — Safe opt-in Cargo.lock regeneration for first Rust/PyO3 wheel (draft PR #5)

- **Coordination:** Continued existing `feat/p0-2-rust-workspace` PR #5, checked current open PRs/issues and source before selecting non-overlapping packaging work. The tracked `Cargo.lock` still omits `pyo3`, `tempfile` and the binding workspace crate, while `crates/python-bindings/Cargo.toml` requires them. No Cargo toolchain is installed in the authoring container and direct crates.io DNS fails; do not invent registry checksums or edit `Cargo.lock` by hand.
- **Implemented:** New `tools/prepare_cargo_lock.py`. Read-only default checks for actual package sections; opt-in `--apply` requires real Cargo and Git plus a clean tracked worktree, runs `cargo generate-lockfile`, rejects missing expected packages, executes `cargo metadata --locked --no-deps --format-version 1`, checks for unexpected tracked file changes, and never commits, resets or merges. It reports failures without destroying user edits or claiming that compilation passed.
- **Regression tests:** New `tools/test_prepare_cargo_lock.py` with **10 tests** covering parsing of actual `[[package]]` sections (not incidental dependency strings), read-only behavior, missing workspace, absent tools, dirty tracked changes, successful mocked generation and locked metadata, incomplete generated lock, metadata failure and unexpected tracked edits.
- **Actual executed verification:** Python **3.13.5** `python -m unittest discover -s tools -p test_prepare_cargo_lock.py -v` on exact helper/test files -> **10/10 PASS**, zero skips. `python -m py_compile` both files PASS. Git's `git hash-object` of the executed files exactly matched GitHub readback blobs `52a2c7423dc42cc5a9ae53c1f198339fb4bd5641` and `0a0505208f574db4d4d3987fe1bb11b351e206d9`.
- **Remaining blocker:** The ten executed tests exercise local Python code with simulated Git/Cargo results; **not run:** actual Cargo regeneration, Rust fmt/Clippy/tests/build, wheel installation, full currently required **50 installed native tests** or real owner CSV/P0 parity. With a clean tracked Windows checkout run `py -3 tools\\prepare_cargo_lock.py --apply`, inspect/commit `git diff -- Cargo.lock` on the development branch, then `py -3 tools\\validate_python_sources.py` and `py -3 tools\\build_python_mvp.py`.
- **Restrictions:** Kept PR draft, no merge, GitHub Actions, PyPI, data publishing, deploy or source dataset mutations. Updated build guide, ROADMAP and AGENTS.

## 2026-11-12 — M0 Rust/Python response integrity: validate native new_moon BEFORE projection (draft PR #5)

- **Coordination:** Continued existing `feat/p0-2-rust-workspace` draft PR #5; checked latest commits, open PRs/issues and source/native gates. Concurrent agents advanced timestamp-boundary tests and the Python API count from 16 to 17; preserved their changes and verified that the release and source-only runners require the current **50** and **41** cases respectively. No main merge, CI/GitHub Actions, scientific dataset change or deployment.
- **Defect fixed:** `VirgoStarsEvents.get_synods_at()` previously overwrote the raw `new_moon` field from Rust with a Python alias reconstructed from `synods["Moon"]` regardless of whether the raw Rust payload was contradictory or absent. This could hide a native transport regression even though the projected result looked valid.
- **Change:** `python/virgostars_events/__init__.py` now validates that `synods` is a dict of dict records; the native `new_moon` key is mandatory; and its raw value must equal the raw Moon record if `cycle_start_us` exists, or be JSON null if no preceding Moon anchor exists. Only then are timestamp fields projected to UTC and the public Python convenience alias replaced with the **same object** as `synods["Moon"]`. This adds no astronomical calculations and does not change the Rust decoder or stored P0 format.
- **Regression:** `python/tests/test_python_api.py::test_response_is_json_serializable_and_new_moon_same_object` gained subtests for missing, null, mismatched-ID and unrelated aliases, plus invalid `synods` map/member types. The test-only fake native response now emits value-equal raw Moon data like Rust; the no-previous-Moon case explicitly supplies native null. No extra methods were added by this work. Existing independent Python oracle still checks projected Moon same-object identity.
- **Actually executed:** Brought the **exact GitHub-committed** Python wrapper `__init__.py` and time helper `_time.py` into isolated local Python 3.13.5 testing, independently verified their `git hash-object` values against GitHub blobs `b019476fb225b9b91cd0188844e8b9cc0cdccf6b` and `8ec15079c64f87a99c8b178f288a4a8feac0a5ba`. Ran `PYTHONPATH=. python3 -m unittest -v test_native_wire_alias.py` on a focused test-only Rust stub: **9/9 PASS**, no skips (valid raw alias, missing/null/mismatched source/phase aliases, missing prior Moon, Moon absent, malformed map). `python3 -m compileall -q .` PASS. These nine focused tests run **actual committed wrapper code** but are NOT the full repository `test_python_api.py` suite or a compiled PyO3 integration.
- **Remaining acceptance:** `tools/validate_python_sources.py` requires **41** mocked-source cases (17 API/time + 8 CLI + 16 independent oracle); the full installed-wheel `tools/validate_python_mvp.py` requires **50 non-skipped** (17+8+16+9 compiled native). Cargo/rustc/maturin absent, current Cargo.lock still needs Cargo-generated/reviewed PyO3/tempfile dependencies. Rust format/Clippy/tests/release, real Windows wheel and separately authorized owner P0/CSV parity **NOT RUN** here. No scientific completeness claims.
- **Next:** On Windows checkout `cargo generate-lockfile` then review/commit `Cargo.lock`; `py -3 tools\\validate_python_sources.py`; `py -3 tools\\build_python_mvp.py` for complete locked Rust build and 50-case isolated installed-wheel acceptance. Owner-approved original source parity only after release/data rights review. Keep draft until real checks pass.

## 2026-11-12 — M0 native cycle interval integrity in Python (PR #5)

- **Branch and coordination:** existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Examined GitHub PR/issue state, current Python façade and source tests, and Rust `P0Archive::synods_at` semantics. No changes to another draft or production/data.
- **Defect addressed:** Before converting Rust/PyO3 timestamp integers to public UTC strings, the Python façade did not verify its native selected `cycle_start_us` was at-or-before the requested instant or that `next_cycle_start_us` was *strictly after* the request. A native regression could leak a future anchor as the current recorded cycle or an already expired next-cycle boundary.
- **Changes:** `python/virgostars_events/__init__.py` now validates each body's native current/next timestamp using strict Python integers (excluding `bool`); current start may equal X, next start must be > X, and `None` is accepted for missing anchors. Failures raise `ValueError` without outputting a mislabelled result. No new astronomy computation, interpolation or data formatting changes.
- **Tests:** A new `test_native_cycle_boundaries_must_enclose_the_requested_instant` in `python/tests/test_python_api.py` covers future/current, stale/next, malformed booleans/string, boundary equality and absence of a predecessor. Python API suite now **17** methods. Synchronised native `tools/validate_python_mvp.py`, source `tools/validate_python_sources.py` and both test-count orchestrator suites, plus README, AGENTS, ROADMAP, Python-first and Windows build docs. **41 source-only** tests (17 API/time + 8 CLI + 16 independent CSV oracle), **50 compiled-wheel acceptance** tests (41 + 9 native fixtures) are authored, not asserted to have passed.
- **Executed validation:** Python **3.13.5** standalone reproduction of the exact inserted current/next timestamp validation predicate, with **6/6 unittest groups PASS** and no skips (invalid current/next, exact inclusion, no predecessor and pre-epoch). GitHub readback verified changes. **The new committed repository test method has not been run from a complete checkout**; the standalone exercise is not PyO3/native integration.
- **Build blocker independently confirmed:** current `Cargo.lock` GitHub blob `84a8a29d7922c0d8173eb32e2359c0142fd15bf3` has **neither** `pyo3` nor `tempfile` packages, though `crates/python-bindings/Cargo.toml` requires both; no `cargo`/`rustc`/`maturin` installed here and GitHub outbound DNS fails. Do **not** hand-author Cargo checksums. Next Windows gate: reviewed `cargo generate-lockfile`, `py -3 tools\\validate_python_sources.py`, `py -3 tools\\build_python_mvp.py`, and authorized owner `--archive --sha256 --synods-csv` checks.
- **Restrictions:** No merge, deployment, GitHub Actions, PyPI publication or alteration of the original dataset; PR remains draft.

## 2026-11-12 — M0 source-oracle multi-era parity probes (PR #5)

- **Scope:** Existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) `feat/p0-2-rust-workspace`. Reviewed current branch and open PRs/issues. Another agent had already implemented direct Rust SHA format validation, so no duplicate Rust edits were made; this task touches only the independent original-source CSV validation oracle.
- **Problem:** `tools/verify_python_synods.py::select_probes` previously selected mostly the current/baseline-nearest synod per body, with a few fixed historical Moon gap dates. Regression in older or future recorded cycles could pass the sampled CSV↔native parity gate.
- **Implementation:** For **every indexed body** select at most four deduplicated anchors: first, median-indexed, last, and latest before the baseline (or first if none). For each selected anchor and up to three original phase thresholds, inspect timestamp minus 1, exactly equal and plus 1 **microsecond**. Preserve separate Moon gap midpoint, next-anchor-minus-one and historical 1919/2018 checks. No change to source records, astronomical calculations, coverage claims or runtime API. Workload is bounded by four sampled anchors per body even for large files.
- **Regression:** Strengthened existing `test_deterministic_probes_cover_all_bodies_and_adjacent_boundaries` in `tools/test_verify_python_synods.py`: 9 distinct Mars cycles with early, baseline-nearest, middle and late phases, sorted/unique probes, max 53 sample instants for one body. Oracle test **count remains 16**, source-only gate **40**, compiled/native M0 gate **49**. Updated Windows MVP build instructions (including stale 48-case count).
- **Executed:** On Python 3.13.5 isolated equivalent code-path reproduction `/tmp/vseph_parity_probe_verify.py`, four tests PASS: four historical eras/adjacent boundaries, 100,000-anchor bounded sample, two-anchor year-long Moon gap, rejection of empty body series. Verified source/test commits and GitHub readback. **Not run:** the full 16 source-oracle tests from a checked-out repository; actual Rust/PyO3 build, all 49 compiled/native gate cases, authorized source CSV/P0 parity. Current authoring environment has no Cargo/rustc/maturin or usable GitHub network cloning.
- **Next:** From a Rust-enabled Windows checkout execute `py -3 tools\\validate_python_sources.py`, regenerate/review `Cargo.lock` using Cargo, run `py -3 tools\\build_python_mvp.py` and independently authorized `--archive --sha256 --synods-csv` parity. Keep PR draft, no GitHub Actions, merge, PyPI, release or production changes.

## 2026-11-12 — M0 source-CSV oracle: require P0 identity and same-object Moon alias (draft PR #5)

- **Scope and coordination:** Continued existing `feat/p0-2-rust-workspace` draft PR #5 after checking head commits, open PRs/issues and source/native acceptance gates. Other agents updated adjacent API tests; retained their changes. No merge, GitHub Actions, PyPI publishing, deployment, Rust scientific algorithm or owner dataset edits.
- **Bug found:** `tools/verify_python_synods.py::assert_parity` compared source row IDs, timestamps, phase values, SHA-256 and coverage, but **did not inspect** the native response's `dataset.format` or `dataset.id`. An incorrectly labelled output (e.g. missing format or unexpected dataset identity) could pass. Its Moon convenience-field check used value-equality, so an accidental second Moon dictionary detached from `synods["Moon"]` could also pass despite the public same-object alias contract.
- **Fix:** The independent CSV/PyO3 oracle now requires `dataset.format == "VSEPH-P0"`, the `id` key present with `None` value, SHA equality and `coverage_certified is False`. It requires `result.get("new_moon") is synods["Moon"]` when a previous Moon exists; otherwise `new_moon is None`.
- **Regression coverage:** Added wrong format, missing format, unexpected ID, missing ID and value-equal detached Moon-alias subcases to **existing** `tools/test_verify_python_synods.py` methods, extending the test-only OracleReader's synthetic dataset envelope to faithfully match Rust (`id: null`, `format: "VSEPH-P0"`). The baseline remains **49 mandatory non-skipped tests**: 16 Python API/time + 8 CLI + 16 independent CSV oracle + 9 compiled native fixture. Optional owner smoke and approved source-CSV/P0 parity are additional.
- **Actually executed:** Python 3.13.5 standalone isolated predicate regression `/mnt/data/vseph-parity-identity-regression.py` **8/8 PASS** (valid identity, wrong/missing format, wrong/missing ID, wrong digest/coverage, same/detached Moon object, no earlier Moon). This is an **isolated reproduction**, not execution of the exact GitHub source-oracle test module. GitHub source readback confirmed the committed predicate and new mutation subcases; Rust/Cargo/maturin are unavailable in this execution environment.
- **Remaining gate:** Generate/review/commit the stale `Cargo.lock` (PyO3/tempfile) using Cargo on Windows; run real Rust fmt/Clippy/tests/release, build and install the PyO3 wheel, all 49 non-skipped tests, and read-only authorized original source CSV/P0 parity. Do not consider scientific completeness certified by source equality. Keep PR draft.

## 2026-11-12 — M0 Rust/Python requested-instant integrity (draft PR #5)

- **Problem:** The Python `VirgoStarsEvents.get_synods_at(X)` wrapper previously discarded the native Rust JSON `requested_at_us` and replaced it with an ISO value derived from the caller's X, without checking the native result. A native transport regression could therefore silently mislabel data from the wrong time.
- **Source fix:** `python/virgostars_events/__init__.py` now requires a JSON object response containing a **true integer** (not `bool`, string, float, or missing) `requested_at_us` equal to the precise UTC microseconds passed into `NativeReader.get_synods_at_us`. Mismatches/non-objects fail closed as `ValueError`; matching outputs retain the original public dictionary fields.
- **Tests:** `python/tests/test_python_api.py` adds a regression with time-zone offset equivalence, wrong/missing/boolean/string/float timestamps, malformed JSON shape, and valid microsecond-roundtrip. The count becomes **16 Python API/time cases**. Updated `tools/validate_python_mvp.py`, `tools/test_validate_python_mvp.py`, `tools/validate_python_sources.py`, `tools/test_validate_python_sources.py` to require this new test, keeping independent CSV tests at 16, CLI tests at 8, and native PyO3 fixture tests at 9. Totals **40 source-only** and **49 installed native acceptance**. Current-count instructions updated in AGENTS, Windows build guide, roadmap, and Python-first MVP.
- **Executed evidence:** Isolated Python 3.13 logic reproduction of new JSON-shape/timestamp checks: **14/14 cases PASS** (12 invalid payloads, one missing instant, one valid). GitHub API readback confirmed the actual committed wrapper, test and validator edits; all counts agree. **The new exact committed Python API test file has not been executed in a complete checkout**, and the logic reproduction is NOT a native integration test.
- **Still blocked:** Cargo/rustc/maturin unavailable in agent container, tracked `Cargo.lock` must be generated and reviewed using real Cargo, and compiled Rust/PyO3, Windows wheel isolation, 49 non-skipped installed tests, 3 owner-data native smoke tests and original CSV/P0 parity remain **NOT RUN**. No source dataset edits, GitHub Actions, merge, release, PyPI or deploy. On a Rust-enabled Windows checkout run `py -3 tools\\validate_python_sources.py`, regenerate and review `Cargo.lock`, then run `py -3 tools\\build_python_mvp.py` with separately authorized data inputs.

## 2026-11-12 — M0 PyO3 direct constructor: reject malformed digest before archive I/O (draft PR #5)

- **Scope:** Continued `feat/p0-2-rust-workspace` draft PR #5 after checking current head, open issues and PRs. Scientific source data, Rust P0 decoder logic, main, GitHub Actions and deployment remain unchanged.
- **Finding:** `VirgoStarsEvents.open()` validated SHA-256 early, but the independently importable `virgostars_events._native.NativeReader` accepted invalid digest text until after `P0Archive::open`, private tempfile allocation, and full source archive copy. Passing bad trust material could waste I/O/disk and report a misleading path error first.
- **Fix:** `crates/python-bindings/src/lib.rs` `NativeReader::new` now requires exactly 64 lowercase ASCII hex bytes at function entry, raising `PyValueError` before reading the file or allocating a snapshot. Existing canonical P0 SHA verification of the copied archive remains unchanged. `python/tests/test_native_fixture.py::test_offset_equivalence_and_digest_mismatch_fail_closed` now checks malformed digests against a missing source path (must yield `ValueError` first) and a syntactically valid SHA against the same missing path (must yield `OSError`), without adding test methods.
- **Validation actually run:** inspected the remote GitHub source, test and build configuration; structural readback confirmed the first operation is the native-format guard and all negative cases are authored. Python 3.13.5 available but **Rust/Cargo and maturin missing**; no Rust compile, native PyO3 smoke or source parity was executed. Nine native methods remain **NOT RUN**; concurrent Python API coverage raises the installed-wheel baseline to **49 non-skipped cases** (16 API + 8 CLI + 16 oracle + 9 native).
- **Blocker / next step:** on a Windows checkout with Cargo, regenerate and review/commit `Cargo.lock` (new PyO3/tempfile graph), run `py -3 tools\\build_python_mvp.py` to compile and run the 48 native+Python checks and independently authorized owner P0/CSV parity. Keep draft and no merge/release until those gates pass.

## 2026-11-12 — M0 source-only Python test gate with real isolated gate tests

- **Scope:** Extended existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), branch `feat/p0-2-rust-workspace`. Read AGENTS, ROADMAP, latest WORK_LOG, open PRs and M0 scripts before work. Did not edit scientific event data or Rust calculation logic.
- **Implemented:** `tools/validate_python_sources.py` offers a **no-Rust / no-pip / no-data** stdlib preflight that executes actual source-checkout tests (15 API/time, 8 mocked CLI, 16 synthetic CSV-oracle = 39), rejects missing/miscounted, failed or skipped suites, and verifies the imported `virgostars_events` package resolves under the current checkout's `python/` folder rather than a different installed version. It clearly disclaims native acceptance. New `tools/test_validate_python_sources.py` adds eight runner unit tests (count drift, skip and incomplete/failed execution, absent checkout, local import and stop-on-first-failure). Updated development guide, roadmap, AGENTS and this log.
- **Actual tests:** On Python **3.13.5**, copied exact contents of the two new GitHub files into an isolated local test tree; `git hash-object` produced **1d9441a44051c12601270635c6b42b4db0a10ca9** for the runner and **1964a6980592732ad99f20d2ad561331f7785316** for its tests, each matching GitHub's returned blob SHA. Ran `python -m unittest discover -s tools -p test_validate_python_sources.py -v` on that isolated tree: **8/8 PASS**, zero skips; `python -m py_compile tools/validate_python_sources.py` PASS.
- **Additional synthetic control-flow smoke:** Generated three test modules with 15, 8 and 16 trivial `unittest` cases, ran the **exact GitHub runner** `python tools/validate_python_sources.py` -> **39/39 PASS**. Modified one synthetic test to deliberately skip -> command returned **exit 1** with `skipped=1`. These are **synthetic cases, not the repository's genuine 39 source tests**.
- **Still NOT RUN:** The actual `python/tests` and `tools/test_verify_python_synods.py` repository suites from a full checkout; Cargo fmt/Clippy/test, the compiled PyO3 binding, the required **48 non-skipped installed-wheel acceptance cases** and independent original P0/CSV parity. Cargo/rustc/maturin not installed here; outbound Github cloning DNS unavailable. `Cargo.lock` still needs regeneration/review by Cargo on Windows.
- **Next:** On a complete local checkout run `py -3 tools\\validate_python_sources.py` and `py -3 -m unittest discover -s tools -p "test_validate_python_sources.py" -v`; then generate/review `Cargo.lock` and execute `py -3 tools\\build_python_mvp.py` with optional authorized archive and CSV inputs. No merge, deploy, release, GitHub Actions, PyPI or dataset changes.

## 2026-11-12 — M0 CLI malformed-native-output error boundary; safe temporary P0 cleanup (PR #5)

- **Coordination:** Reused existing draft PR #5 on `feat/p0-2-rust-workspace`, after checking the current head, open issues/PRs, Python CLI and Rust reader. Kept prior 48-case M0 acceptance baseline, no dataset/decoder changes, merge, release or GitHub Actions.
- **Bug fixed:** A corrupted/unexpected native JSON dictionary can trigger `KeyError` in `VirgoStarsEvents.get_synods_at` during projection. The offline CLI previously caught several expected errors but *not* this one, potentially printing a traceback to users. `python/virgostars_events/__main__.py` now also catches `KeyError`, emits a concise error on stderr, exits nonzero, and continues closing the native reader's verified temporary P0 snapshot via the established context manager.
- **Regression:** Extended an existing `python/tests/test_cli.py` case with three subtests: `ValueError` while querying, `KeyError("phase_thresholds_us")` for malformed native projection, and `TypeError` for a non-JSON-serializable result. Each requires nonzero exit, cleanup, empty stdout and no traceback. No extra test methods: CLI suite stays **8**; full installed M0 acceptance **48 non-skipped** = 15 API/time + 8 CLI + 16 independent CSV oracle + 9 compiled native P0 fixture.
- **Actually executed:** Wrote the **exact updated GitHub CLI source** to an isolated local Python 3.13.5 test tree; verified `git hash-object` == remote Git blob `a438eeb3738fc2396568af050456f60dff8f6a09`. Executed a 4-case focused `unittest` file with test-only fake native reader/time helper: query ValueError, missing-field KeyError, JSON serialization TypeError, successful JSON output. **4/4 PASS**, `compileall` PASS. These are tests of the exact CLI module against stub dependencies, **not** the unchanged 8-case exact repository test suite or a real PyO3 extension. The new remote test module's blob is `026e19b25d75f2de8f24f664ea055072d98514a9`.
- **Remaining gates:** Cargo/rustc/maturin absent in execution environment; tracked Cargo.lock still lacks reviewed PyO3/tempfile graph. Windows maintainer must `cargo generate-lockfile` on branch, review/commit, then `py -3 tools\build_python_mvp.py` and owner-authorized original P0/CSV parity. Full 48 non-skipped acceptance and scientific completeness certification remain **NOT RUN**. PR stays draft, no main merge, deploy or data publication.

## 2026-11-12 — M0 source-parity CLI: strict early preflight and SHA case equivalence (PR #5)

- **Scope / coordination:** Extended existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`. Reviewed current AGENTS/ROADMAP, live PRs/issues, source oracle and test modules. Kept the independent owner-data branch PR #6, backend, Rust decoder and `main` unchanged.
- **Bug:** The direct `tools/verify_python_synods.py` parity CLI passed uppercase SHA to the Python Rust reader (which normalizes it) but also used uppercase literal SHA for an independent JSON equality check, falsely reporting parity mismatch. The CLI also decoded the entire normalized CSV before discovering a malformed --instant; invalid --sha256 formatting was not rejected before expensive work. A missing native extension previously could produce an uncaught import traceback.
- **Implementation:** `tools/verify_python_synods.py::main(argv=None)` validates SHA against exactly 64 case-insensitive hex digits, lowercases this trusted identity **once for both** `VirgoStarsEvents.open` and `assert_parity`, validates canonical UTC instant via existing `instant_us` before calling `load_synod_csv`, and returns clean nonzero errors for `ImportError`/runtime failure in addition to existing parsing/IO failures. No original events, stored phase thresholds or astronomical calculations modified. This differs explicitly from the stricter `tools/validate_python_mvp.py` **release acceptance** CLI, which still intentionally requires lowercase owner --sha256 input.
- **Regression coverage:** `tools/test_verify_python_synods.py` adds two no-Rust cases: malformed digest and 7-digit microseconds rejected without touching source CSV, and uppercase trusted hash canonicalized through both the fake native reader and source oracle with context manager cleanup. The source-oracle test file now contains **16** cases; the installed-wheel validator's minimum was raised 14→16. The current independent validator-preflight tests `tools/test_validate_python_mvp.py` were also updated in two places to match the new source-oracle suite count and avoid false failures after concurrent changes. M0 mandatory gate is **48 non-skipped** = 15 API/time + 8 CLI + 16 CSV source oracle + 9 compiled native P0 fixture.
- **Validation really performed:** Python **3.13.5**, 2/2 standalone equivalent Python regression cases PASS in `/tmp/vseph_oracle_input_regression.py` (bad SHA / malformed instant skip CSV; uppercase accepted and normalized before both open and parity, context exit closes). This is an **isolated reproduction of input control flow**, not running the exact full GitHub oracle tests. GitHub source readback confirms code/test additions; Cargo/rustc/maturin unavailable here and direct raw-GitHub download DNS failed.
- **Not yet run / blocked:** Full 16-case exact-source oracle suite, Rust fmt/Clippy/tests/release, generated PyO3 binding, offline installed wheel + all 48 mandatory tests, and original separately authorized CSV/P0 parity **NOT RUN**. Existing `Cargo.lock` must still be generated/reviewed with Cargo for PyO3/tempfile in the developer's Windows checkout. No GitHub Actions, main merge, PyPI, dataset redistribution or deploy.
- **Next Windows gate:** safely sync PR #5 branch, regenerate/review/commit `Cargo.lock`, run `py -3 -m unittest discover -s tools -p test_verify_python_synods.py -v` and `py -3 -m unittest discover -s tools -p test_validate_python_mvp.py -v`, then `py -3 tools\\build_python_mvp.py` with an actual 48-case installed-wheel acceptance and separately authorized original P0+CSV parity.

## 2026-11-12 — M0 acceptance-gate test-count drift regression fixed

- **Scope / branch:** Existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Inspected current AGENTS, roadmap, recently updated WORK_LOG, validator, latest repository tests and source oracle; no competing PR.
- **Actual defect:** `tools/test_validate_python_mvp.py` still asserted a 12-case CSV oracle minimum after another agent legitimately increased `tools/test_verify_python_synods.py` and the real gate to 14 cases. The test would fail on a correct validator.
- **Fix:** Updated the stale assertion from 12 to **14**, and added `test_mandatory_minima_match_the_authored_repository_suites` to dynamically inspect the four tracked Python test modules using the standard-library `ast` parser and compare every authored `test_*` method count against the actual minimum required by `validator.main`. Future test additions/removals without updating the gate will fail this separate orchestration regression. Also clarified the historical count in `AGENTS.md`.
- **Evidence:** Current GitHub source of all four modules was checked: 15 API/time tests, 8 CLI tests, 14 independent source-oracle tests, 9 synthetic native fixture tests; **46 required cases in total**. Confirmed both patch commits and test source by GitHub readback. **NOT RUN:** full repository `python -m unittest discover -s tools -p "test_validate_python_mvp.py" -v`, the 46 installed native/PyO3 acceptance cases, Rust fmt/Clippy/tests, Windows wheel and authorized P0/CSV parity. `cargo`/`rustc`/`maturin` unavailable here and GitHub cannot be cloned from this container because external DNS/network is unavailable. Inspection of test declarations is not execution.
- **Next:** On the Windows development checkout run `py -3 -m unittest discover -s tools -p "test_validate_python_mvp.py" -v`; regenerate/review `Cargo.lock` with Cargo; then `py -3 tools\\build_python_mvp.py` and the owner-authorized dataset checks. Keep PR draft; no merge, Actions, release, or dataset/production changes.

## 2026-11-12 — M0 source CSV parity: logarithmic indexed lookups instead of repeated O(N) allocation (PR #5)

- **Scope / branch:** existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Checked recent commits, open PRs and issues, source oracle and full M0 acceptance workflow. No edits to original data in PR #6, Rust decoder, production backend or main.
- **Optimization:** `tools/verify_python_synods.py::expected_row` now uses Python 3.10+ `bisect_right(series, instant, key=attrgetter("at"))` against the already-sorted `SourceSynod` objects. The previous list comprehension allocated all timestamp values for each source body on every probe. New per-call complexity is O(log N) record lookups without a new O(N) list; the selected anchor remains start-inclusive and `following` preserves the same semantics. This is the **read-only independent testing oracle**, not a second scientific runtime.
- **Snapshot lifetime:** `tools/verify_python_synods.py::main` now uses `with VirgoStarsEvents.open(...)` while comparing expected CSV to native PyO3 output, releasing the verified temporary P0 copy after a successful report or failure. No change to the P0 format, source rows, hash policy or scientific phase calculations.
- **New regression tests:** `tools/test_verify_python_synods.py` adds two cases: (1) a 20,000-record list subclass forbids iteration/full timestamp-array construction while checking exact/equality/off-end semantics; (2) a virtual 1,000,000-event sequence counts indexed accesses and requires <=24 accesses per query, prohibiting O(N) scans. The file now contains **14** source-oracle tests. `tools/validate_python_mvp.py` has a 14-case minimum for this suite. Required complete M0 acceptance **46 non-skipped** = 15 Python API/time + 8 CLI + 14 independent source oracle + 9 compiled native fixture.
- **Actual validation performed:** A local Python **3.13.5** standalone reproduction of the same bisect implementation and two new synthetic test behaviors: **2/2 PASS** (`python /tmp/vseph_bisect_verify.py`). An additional illustrative local synthetic parity benchmark of **37,054** sorted anchors and **570** instant probes produced identical selected anchors: old list-copy approach **0.2400 s**, new direct-bisect approach **0.0003 s** on this container (not a controlled scientific/production benchmark). Remote GitHub source was read back; full on-repository Python unittest, authorized CSV/P0 parity, and compiled Rust/PyO3 gate were **NOT RUN** in this turn.
- **Remaining blocker:** Cargo/rustc/maturin unavailable in this container. The tracked `Cargo.lock` is stale for PyO3/tempfile and must be regenerated/reviewed with Cargo on the developer's Windows checkout, then the complete 46 non-skipped source/native tests and separately authorized original CSV/P0 parity must pass before an accepted wheel. No GitHub Actions, merge, dataset distribution, PyPI or deploy.

## 2026-11-12 — M0 fail-fast owner P0/CSV and trusted digest preflight

- **Task / PR:** Existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Reviewed current AGENTS/ROADMAP/WORK_LOG, issue queue, draft PRs, validator, packaging scripts and the concurrent Python CLI increment before editing. No competing PR.
- **Problem:** The installed native test orchestrator `tools/validate_python_mvp.py` previously validated the existence of a supplied archive *after* running the mandatory base suites, and did not reject malformed SHA-256 or a nonexistent source CSV at argument parsing time.
- **Implementation:** `main(argv=None)` now performs lower-case strict SHA-256 syntax, archive/CSV regular-file existence and option-pairing validation before importing native PyO3 or executing tests. Moved the late archive-path check to the shared preflight; scientific decoding and hash authentication remain strictly with Rust.
- **Files:** `tools/validate_python_mvp.py`, new `tools/test_validate_python_mvp.py` (eight authored orchestration unit tests), `docs/PYTHON_MVP_BUILD.md`, this work log. The existing required installed wheel suite remains **44 non-skipped** (15 Python API/time, 8 CLI, 12 CSV oracle, 9 native).
- **Executed:** `python3 /tmp/check_m0_preflight.py` on Python 3.13.5 from an isolated temporary reproduction of the exact new argparse/preflight predicates: **10/10 PASS**, followed by `python3 -m compileall -q /tmp/check_m0_preflight.py` PASS. This is a self-contained predicate exercise, **NOT** a full test of the committed repository test file. GitHub readback of the changed source/docs performed. **NOT RUN:** `py -3 -m unittest discover -s tools -p "test_validate_python_mvp.py" -v` in a complete checkout, Cargo fmt/Clippy/tests, maturin wheel, 44 compiled/native acceptance cases or original P0/CSV parity. Cargo/rustc unavailable in this authoring environment.
- **Blocker/next:** On Rust-equipped Windows checkout regenerate/review the stale `Cargo.lock` with Cargo, execute the above committed Python unit tests and then `py -3 tools\\build_python_mvp.py` with authorized original archive/CSV. Keep PR draft, no deployment, merge, GitHub Actions, PyPI publication or dataset change.

## 2026-11-12 — M0 CLI verified-snapshot cleanup + 23 executed repository Python tests (PR #5)

- **Scope/coordination:** Existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Inspected latest head, open PRs/issues and active branch sources. Concurrent work updated the independent source oracle to **12** tests; first write to the shared validator correctly failed with GitHub 409, so the current version was re-read and the intended change safely rebased (no overwrite of the oracle updates).
- **Python behavior:** `python/virgostars_events/__main__.py` now uses `with VirgoStarsEvents.open(...) as reader:` to release the authenticated temporary Rust/P0 snapshot on normal JSON output and on query/serialization errors, before writing stdout. Added `python/tests/test_cli.py` tests for cleanup on both success and lookup failure; fake reader implements context management, so existing six CLI cases continue to test real command behavior.
- **Additional cleanup:** `tools/validate_python_mvp.py` requires **8 CLI** cases, retains the concurrent **12 independent CSV oracle** minimum, and uses a context-managed reader around original-source CSV/P0 parity. `python/tests/test_native_smoke.py` likewise closes owner-data readers on normal/error paths. No scientific records, mathematical algorithms or on-disk formats changed.
- **Actual executed validation:** Retrieved exact current GitHub contents of `python/virgostars_events/{__main__.py,__init__.py,_time.py}` and `python/tests/{test_cli.py,test_python_api.py}`, wrote them into a local isolated test tree and compared each file's `git hash-object` with the corresponding GitHub blob SHA-1; all **five files match byte for byte**. Ran `PYTHONPATH=/mnt/data/ve-verify/python python3 -m unittest discover -s /mnt/data/ve-verify/python/tests -p 'test_*.py' -v` on **Python 3.13.5** → **23/23 PASS**, no skips (15 API/time, 8 CLI). `python3 -m compileall -q /mnt/data/ve-verify/python` → PASS. Native readers for these two suites are intentionally mocked; this is a **real execution of exact GitHub pure-Python tests**, not a native integration test.
- **New gate:** Minimum **44 non-skipped tests** (15 Python API/time + 8 CLI + 12 independent source oracle + 9 compiled native fixture). `Cargo.lock` remains stale for PyO3/`tempfile`; Cargo, rustc and maturin are not installed in the agent runtime. **NOT RUN:** all compiled Rust/PyO3, the 9 native tests, source CSV/owner archive parity, actual Windows wheel installation, full 44-test acceptance. Do not call M0 ready or merge based on 23 pure-Python test passes.
- **Next gate (Windows, user-controlled):** `cargo generate-lockfile` on development branch, review/commit `Cargo.lock`, then `py -3 tools\build_python_mvp.py` and re-run against independently authorized P0/CSV inputs. Keep draft; no automatic GitHub Actions, merges, PyPI, deploy or data redistribution.

## 2026-11-12 — M0 CSV-oracle strict UTC microsecond acceptance

- **Branch / PR:** Existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), feat/p0-2-rust-workspace. No additional PR or dataset changes.
- **Defect addressed:** The independent Python source-CSV oracle accepted any input containing T and ending in Z, passing it to datetime.fromisoformat. This Python parser may silently discard seventh-and-later fractional-second digits, undermining exact microsecond parity tests. Date formats with spaces or unvalidated suffixes could also pass.
- **Code:** tools/verify_python_synods.py now requires full canonical UTC YYYY-MM-DDTHH:MM:SS[.ffffff]Z matching before fromisoformat, with explicit calendar errors. It still converts integer seconds/days to microseconds without floating-point calculations.
- **Tests/gates:** Two new cases in tools/test_verify_python_synods.py cover pre-epoch/early-year microsecond precision and reject >6-digit fractions, missing seconds, numeric offsets, impossible dates and trailing newlines. tools/validate_python_mvp.py now requires **12 source-CSV oracle tests**; the complete mandatory installed-wheel suite becomes **42 non-skipped tests** (15 API/time + 6 CLI + 12 oracle + 9 native).
- **Evidence:** Three standalone Python 3 unittest groups on the exact new UTC-probe parsing routine PASS (valid instants, invalid/truncated instants, year-0002 round trip). GitHub source readback confirmed the strict literal-dot regex and updated minimum. **Full checkout unit tests, Cargo fmt/Clippy/tests, compiled PyO3 and Windows wheel acceptance NOT RUN**; Cargo/rustc and network cloning unavailable in the authoring environment. The checked-in Cargo.lock is still stale and must be regenerated by Cargo, not hand-authored.
- **Next:** On a Rust-enabled Windows checkout, run cargo generate-lockfile, review/commit the result, then py -3 -m unittest discover -s tools -p "test_verify_python_synods.py" -v followed by py -3 tools/build_python_mvp.py and the authorized P0/CSV smoke. Keep PR draft; no merge, release, GitHub Actions or production change.

## 2026-11-12 — M0 reproducible Rust + maturin build: fail closed on stale Cargo.lock

- **Scope/coordination:** Existing draft PR #5 (`feat/p0-2-rust-workspace`). Reviewed latest open PRs, issues, head commits and current build/test manifests; continued after another agent's atomic wheel-publication changes without overwriting them. No merge, release, scientific snapshot updates or GitHub Actions.
- **Confirmed blocker:** The checked-in `Cargo.lock` does not contain `virgostars-events-python`, `pyo3` or `tempfile` despite the current Cargo workspace and Python-binding manifest requiring them. The missing lock graph must be created by Cargo on the Windows developer machine. No manual package hashes or synthetic lockfile accepted.
- **Implementation:** `tools/validate_rust.py` now starts with `cargo metadata --locked --no-deps --format-version 1`, before rustfmt/Clippy/tests/build, then uses `--locked` for all Cargo compile/test gates and the optional original P0 CLI audit. `tools/build_python_mvp.py` invokes `maturin build --locked`, and `pyproject.toml` has `[tool.maturin] locked = true` to apply the same restriction to local PEP 517/pip source wheel builds. Reproducible resolution is mandatory for artifact promotion; `--locked` does not mean offline crates.io access.
- **Tests changed:** `tools/test_validate_rust.py` adds two cases (11 total) checking the first metadata gate, locked Clippy/test/build, and abort-before-format on stale-lock failure. The expected Rust P0 CLI arguments and existing mocked gate ordering were updated. `tools/test_build_python_mvp.py` checks `--locked` is forwarded to maturin. Added clear Windows instructions to README, AGENTS, LOCAL_RUST_CHECKS, PYTHON_MVP_BUILD, ROADMAP and VALIDATION.
- **Verification actually executed:** Python 3.13 local *standalone contract reproduction* of three metadata/lock-first invariants: **3/3 PASS**. Read back exact remote GitHub file blobs: all Rust gates, P0 CLI, maturin command and PEP517 locked configuration match the intended requirements; test file contains 11 Rust orchestration tests, including the two new checks; no invalid control characters in modified files. **This is NOT a run of the full GitHub unit-test suite.** `cargo`, `rustc` and `maturin` are unavailable in the authoring container, so **real lock resolution, cargo fmt/Clippy/tests/build, actual PyO3 wheel install, all 40 mandatory native acceptance cases and owner-data CSV parity NOT RUN**.
- **Windows maintainer gate:** On a safely synchronized development checkout, `cargo generate-lockfile`, inspect `git diff -- Cargo.lock`, check source/MSRV/license compatibility and commit the Cargo-generated lockfile to PR #5. Then `py -3 -m unittest discover -s tools -p test_validate_rust.py -v` and `py -3 tools\\build_python_mvp.py`; require 40 real non-skipped Python tests before accepting the first wheel, then source P0/CSV parity with separately authorized files. Leave PR draft until all real checks pass.

## 2026-11-12 — M0 verified wheel: atomic no-clobber local publication

- **Task / branch / PR:** Focused reliability gate for Python-first M0 build pipeline on existing draft PR #5: https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5 ; branch feat/p0-2-rust-workspace. No competing PR.
- **Observed issue:** build_python_mvp.py opened the final dist/*.whl name for direct exclusive writing; a power loss could leave a partial wheel under the distributable filename. The tracked Cargo.lock also lacks the newer PyO3/tempfile dependency graph; regenerate with Cargo on developer machine, never manually.
- **Implementation:** Stage as same-directory .part, flush/fsync, verify source and staged SHA-256, publish with atomic no-overwrite hard link. Reject changed sources, differing concurrent outputs, symlink outputs, and unsupported hard-link operations; always clean temporary stage after caught exceptions. Local packaging only; no reader or scientific algorithm changes.
- **Files:** tools/build_python_mvp.py, tools/test_build_python_mvp.py, docs/PYTHON_MVP_BUILD.md, docs/WORK_LOG.md.
- **Validation:** Six standalone Python 3 regression cases on equivalent atomic writer PASSED in isolated temporary reproduction (successful publication, idempotency, interruption, competing writer, source mutation, unsupported hard link). Five focused regression cases added to the tracked test module, replacing the old direct-write race case. **Full-checkout Python unittest, Rust fmt/Clippy/tests, maturin wheel, Windows NTFS build and full 40-test native installation gate NOT RUN**: no Cargo in this environment and no network clone.
- **Remaining blockers:** On Windows run cargo generate-lockfile, review/commit lockfile, then Python build script unit tests and py -3 tools/build_python_mvp.py, with authorized P0/CSV parity when available. The atomic publication requires a local hard-link-capable filesystem such as NTFS; unsupported filesystems fail closed. A sudden power loss can leave a .part file, never an incomplete final wheel from this operation.
- **Next:** Compile and verify an actual Windows wheel and non-skipped installed native tests; keep PR draft. No merges, Actions, deployments, PyPI release or dataset change.

## 2026-11-12 — Python reader lifecycle: close/context manager for private verified P0 snapshot

- **Branch/task:** Extended existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Current branch head, existing draft PRs/issues, Python API/tests/validator, Cargo.lock and native snapshot implementation inspected before modifying. The new feature is bounded to Python resource lifetime and the M0 acceptance gate.
- **Production code:** `python/virgostars_events/__init__.py` now exposes `VirgoStarsEvents.closed`, idempotent `close()`, and `__enter__`/`__exit__`. Closing sets `_reader=None`, dropping the wrapper's ownership of the Rust native reader and its `tempfile::TempDir` snapshot when there are no other owners. Invalid closed-state calls raise `RuntimeError("VirgoStarsEvents reader is closed")` before timestamp processing. `__exit__` closes both on normal and exceptional exit, never suppressing a user exception. The actual Rust event engine/query semantics are unchanged.
- **Usage and acceptance:** `examples/python_synods.py` now queries with `with VirgoStarsEvents.open(...) as reader:` to release the snapshot promptly. `python/tests/test_python_api.py` adds 3 no-Rust tests: context releases native object (`weakref` + GC), idempotent close and refused re-entry/query, and error propagation on exceptional context exit. The fail-closed `tools/validate_python_mvp.py` requires **15 API/time tests** rather than 12. M0 total now **40 mandatory non-skipped cases** = 15 API/time + 6 CLI + 10 independent CSV-oracle + 9 compiled native P0.
- **Tests actually run:** Python **3.13.5**, a self-contained **isolated reproduction of the three new lifecycle behaviors**, `python /mnt/data/ve-m0-close-check/check.py` → **3/3 PASS**; a separate pure-Python native-resource surrogate released its temporary directory immediately after the wrapper's last reference was dropped → **PASS**. These tests reproduce the same lifecycle methods but are **not an execution of the full exact GitHub package or real PyO3 native Rust extension**. Rust compilation, full 40-test gate, installed wheel and authorized P0/CSV parity **NOT RUN** here because Cargo/rustc/maturin are absent. GitHub source and test blobs read back separately for structural checks.
- **Limitations:** other holders of a native reader object may delay TempDir cleanup. `close()` is not a forced OS file deletion and it does not provide a security boundary against malicious code on the same host. The stale `Cargo.lock` still needs regeneration/commit using Cargo (now including PyO3 and tempfile). No dataset changes, GitHub Actions, merge, deploy or PyPI publishing; PR remains draft.
- **Windows next gate:** `cargo generate-lockfile` (review/commit), `py -3 tools\build_python_mvp.py`; require all 40 non-skipped real tests, then source P0/CSV parity under separately authorized inputs.

## 2026-11-12 — Python M0 private SHA-verified P0 snapshot; indexed reads without rehash (PR #5)

- **Branch / coordination:** extended the existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`; checked current head, live PRs/issues, README/AGENTS, Python-first API, native fixture tests, Rust P0 reader and previous post-open SHA mitigation. No changes to scientific dataset PR #6 or production code.
- **Problem & trade-off:** the P0 reader reopens a path for indexed block queries; the previous fix verified the full archive SHA-256 twice on **every query**, O(file size), and would fail after the source path was edited/replaced. Because a stable Python reader should reflect the same original verified event dataset for its lifetime, authenticating an owned private copy at `open()` is preferable for first M0.
- **Rust code:** `crates/python-bindings/src/lib.rs` `NativeReader::new` validates the original P0 framing; creates a secure `tempfile::TempDir` unique per reader; copies the original archive bytes to that private directory; opens the copy in the Rust `P0Archive` and verifies its **whole-file SHA-256** against the caller-supplied trusted checksum. The `TempDir` is held by `NativeReader` and automatically cleans up when dropped. `get_synods_at_us` performs Rust indexed queries against the authenticated private snapshot, with no full-file SHA pass per query. Added `tempfile = "3"` in the Rust PyO3 crate manifest. No independent Python scientific logic or archived record changes.
- **Regression tests:** rewrote two native fixture tests to assert that *in-place source modification* and *atomic source path replacement* cannot affect an already-open reader, even though opening a new reader from altered bytes with the old trusted digest must fail. Added a third native test for source-file **deletion** after opening. `python/tests/test_native_fixture.py` now has **9** native synthetic cases and `tools/validate_python_mvp.py` requires 9. Baseline = **37 required non-skipped cases** (12 API/time + 6 CLI + 10 CSV oracle + 9 compiled native). Read-only original P0/CSV parity remains an additional gate.
- **Actually checked in GitHub:** read back committed Rust binding source, nine native fixture test definitions, and validator; confirmed copy-to-temp and digest verification precede reader construction; no per-query `verify_archive_sha256` calls remain; SHA-256 is returned from the verified snapshot; tests cover source edit/replace/delete and the native gate requires nine. Native binding blob `0a5fb3860be07fde0f6f7ad9ba692d77d873c9bf`, native test blob `a15b56257bce113ad7f0d7f9bb846139f800d6f4`, validator blob `24de1853be925ae19e60503770443ab550d73fc0`. **These are structural source checks only; no compiled Rust/PyO3 test has been run.**
- **Mandatory unresolved toolchain/lockfile:** no `cargo`, `rustc` or `maturin` in the agent environment. Existing tracked `Cargo.lock` already did not contain the PyO3 binding crate/dependencies; the new `tempfile` dependency also requires a regenerated lockfile. **Do not hand-write crate checksums.** On Windows use `cargo generate-lockfile`, review/commit lockfile, `py -3 tools\\build_python_mvp.py`, then repeat the gate against owner-authorized P0 and source CSV; require **37 actual non-skipped test passes** and real wheel install.
- **Limitations and boundaries:** one-time O(file size) copy and digest at reader open, temporary disk space approximately equal to one archive **per live reader**, not a cross-process/adversarial immutable file lock; destination needs sufficient free space. Preserve CPAL/VirgoStars credits, no PyPI, GitHub Actions, merge to main, deployment or scientific record edits. PR remains draft/not release-ready.

## 2026-11-12 — Python native reader: enforce archive SHA-256 after open (PR #5)

- **Branch and scope:** existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Checked active PRs/issues and existing Python/Rust MVP code first. No changes to PR #6 scientific snapshot, no merge, release, deployment or GitHub Actions.
- **Reproducible risk:** `P0Archive::open` stores a file path; block lookup reopens that path. `NativeReader::new` previously verified whole-file SHA-256 only once. An archive edited/replaced after opening could therefore yield data under the originally trusted digest (unless a touched block checksum detected it).
- **Implementation:** `crates/python-bindings/src/lib.rs` `NativeReader::get_synods_at_us` now calls `P0Archive::verify_archive_sha256(&self.sha256)` immediately **before and after** Rust `synods_at`, mapping errors through the established `PyValueError/PyOSError` translation. This detects ordinary post-open changes anywhere in the file, including untouched block bytes. Original event data, IDs, phases, coverage and timestamp semantics are unchanged.
- **Regressions:** `python/tests/test_native_fixture.py` now has **8** tests, including post-open in-place mutation of a separate golden fixture copy and atomic path replacement, followed by restoration/re-query. `tools/validate_python_mvp.py` requires 8 non-skipped native fixture tests. Required gate: **36 total** = 12 API/time + 6 CLI + 10 source CSV oracle + 8 native fixture; optional real-owner snapshot and source parity remain additional.
- **What was verified:** remotely read back exact committed source files (binding SHA `3e8eef3bd11e1e5b98bb60aee65234420073e957`, test SHA `50ca36ffdc7ccc6fee0b579133a40a03da3572de`, gate SHA `be675267f1e669421215a1ae73ed06b5cf77ccc5`). Structural checks confirmed both hash calls bracket the query, their error mapping, exactly eight defined native test cases, and gate count 8. **This is source inspection, not Rust compilation or test execution**.
- **Blocked / performance:** Cargo, rustc and maturin are unavailable in this authoring environment, so **Rust fmt/Clippy/tests/build and all 8 PyO3 native tests NOT RUN**. The extra **two full-file SHA scans per query** cost I/O and do not create an OS-level immutable snapshot/lock; an adversarial concurrent rewrite between hash and block reads is outside the guarantee. Use an immutable read-only archive copy and benchmark before production. PR stays draft.
- **Next required real gate on Windows:** `py -3 tools\build_python_mvp.py` from the PR #5 checkout after installing Cargo/maturin, then repeat with `--archive <approved P0> --sha256 <trusted digest> --synods-csv <authorized CSV>`, explicitly recording **36 non-skipped** results. Consider a pinned immutable file snapshot architecture only after reviewing performance.

## 2026-11-12 — M0 build, verify and retain local Python wheel (PR #5)

- **Task / branch:** First installable Python user milestone M0.3/M0.4; existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace` (main unchanged). Before work inspected current head, open PRs/issues, repo guidance, Python package/gate source. No overlap with snapshot PR #6.
- **Implemented:** new `tools/build_python_mvp.py` executes `tools/validate_rust.py` first, builds into a new isolated temporary wheel directory using maturin for the current interpreter, requires exactly one wheel, invokes `tools/verify_python_wheel.py` (offline clean venv and 34 mandatory native/non-skipped checks), and copies a SHA-256-checked artifact to `dist/` **only after validation succeeds**. Optional `--archive`, trusted `--sha256` and `--synods-csv` forward through read-only owner-data comparison. Output collisions are fail-closed; an exclusive-create race does not delete the other build's artifact.
- **New regression tests:** `tools/test_build_python_mvp.py` (7 cases): missing maturin, malformed owner-data options, end-to-end required gate orchestration, gate failure not emitting a wheel, conflict-safe output, concurrent exclusive-copy race preservation, and sanitized Python subprocess environment.
- **Commands actually executed:** `PYTHONPATH=/mnt/data/veve_tools python -m unittest discover -s /mnt/data/veve_tools -p test_build_python_mvp.py -v` → **7/7 PASS** with mocked build/gate commands, Python **3.13.5**; `python -m compileall -q /mnt/data/veve_tools` → **PASS**. Exact committed Git object hashes match local tested sources: `tools/build_python_mvp.py` `957a4ea3b14cf7ac074cb65a94f4eca23f42cf8c`, `tools/test_build_python_mvp.py` `907bcfb814d8f96d5f05bfd20fea2de3d0d6f3b7`.
- **Not run / blockers:** no `cargo`, `rustc` or `maturin` installed in this agent container; direct git remote access DNS blocked. Full Rust fmt/Clippy/tests/release, actual PyO3 wheel, clean Windows console/ABI install, 34 native checks and authorized original-data CSV parity **NOT RUN**. There is no new production-ready wheel and no scientific completeness claim.
- **Next:** on Windows from PR #5 checkout with Rust and maturin installed run `py -3 tools\build_python_mvp.py` and record real output, then rerun with read-only owner-authorized P0/CSV source flags. Keep PR draft; no merging, releasing packages, deploying, GitHub Actions or changing immutable scientific data.

## 2026-11-12 — M0 isolation follow-up: contaminated developer PYTHONPATH

- **Existing PR:** [#5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), branch `feat/p0-2-rust-workspace`, no merge. The clean wheel check must test **only installed wheel code**, even if the developer launching it has set Python environment overrides.
- **Code:** `tools/verify_python_wheel.py::run_checked` now removes inherited `PYTHONPATH`, `PYTHONHOME`, `PYTHONUSERBASE` from the environment of all subprocesses. This matters for the pip-installed `virgostars-events` console script, which cannot use `python -I`. The isolated `python -I` native probe and 34-test gate remain mandatory. No scientific logic or dataset changed.
- **Executed:** `PYTHONPATH=/mnt/data/virgostars-mvp-gate/tools python -m unittest discover -s /mnt/data/virgostars-mvp-gate/tools -p test_verify_python_wheel.py -v` → **8/8 PASS** (Python 3.13); `python -m compileall -q /mnt/data/virgostars-mvp-gate/tools` → **PASS**. GitHub blob hashes match byte-for-byte the tested local files: `7949d47dda6930cccc34322c7a12990a38eefaeb` (verifier), `7928e88e0085952b0e58e00dd7d7a08bdda0a39a` (tests). One new mocked-subprocess regression asserts inherited Python overrides are absent, bringing the suite to eight.
- **Real offline negative smoke:** prior pass confirmed a fake `_native.py` wheel installs but is rejected by the binary module probe. **Not run:** full real PyO3 Rust wheel / Windows console launcher / 34 non-skipped native acceptance tests / authorized P0-CSV parity. No release or merge.

## 2026-11-12 — M0 wheel gate: verify compiled extension and installed CLI

- **Scope:** extended existing draft [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) on `feat/p0-2-rust-workspace`; checked latest branch, open PRs/issues and project guidance first. No changes to dataset PR #6, astronomy, output timestamps, production or packaging releases.
- **Code:** `tools/verify_python_wheel.py` now requires `virgostars_events._native` to resolve to an actual shared-library extension (filename in `importlib.machinery.EXTENSION_SUFFIXES`), checks both Python and native module files are under the *fresh* venv, verifies the pip-created `virgostars-events` console script (`.exe` on Windows), and catches errors from venv/ensurepip bootstrapping. It still installs offline using `--no-index --no-deps`, validates version and executes the full 34-test native gate.
- **Tests run with exact committed source:** `PYTHONPATH=/mnt/data/virgostars-mvp-gate/tools python -m unittest discover -s /mnt/data/virgostars-mvp-gate/tools -p test_verify_python_wheel.py -v` → **7/7 PASS** on Python 3.13; `python -m compileall -q /mnt/data/virgostars-mvp-gate/tools` → **PASS**. `git hash-object` matches the GitHub blob SHA for both files: verifier `6e97cd7bf2e4f7e07c1884fec7783738a115c7db`, tests `a44f901b7431080b749abb7c01a2f64f5280a0af`.
- **Real negative integration:** created a temporary *synthetic* `py3-none-any` wheel with a deliberately fake Python `_native.py` and standard wheel metadata. Ran the real verifier (actual `venv` and offline pip installation): pip install **succeeded**, native binary probe correctly **failed with exit 1** and message `_native is not a compiled extension`. Synthetic wheel is not in the repository. This does not certify a real Rust-built wheel.
- **Unverified:** Cargo, maturin, genuine PyO3 shared-library compilation/installation, Windows `.exe` console launcher, full 34 native tests and authorized owner P0/CSV parity **NOT RUN** in this environment. M0 remains draft/not merge-ready; keep no-deploy/no-GitHub-Actions/no-PyPI restrictions.
- **Next:** on Windows with Rust: `py -3 tools\\validate_rust.py`, `py -3 -m pip install .`, `py -3 tools\\validate_python_mvp.py`, `maturin build --release --out dist`, `py -3 tools\\verify_python_wheel.py --wheel <matching .whl>`, then add `--archive ... --sha256 ... --synods-csv ...` for owner-approved data parity.

## 2026-11-12 — M0 offline isolated wheel installation gate (PR #5)

- **Task/branch:** M0.3/M0.4 acceptance; `feat/p0-2-rust-workspace`, existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), based on `main`. No competing PR, merge, PyPI package publication, GitHub Actions or dataset changes.
- **Implementation:** new `tools/verify_python_wheel.py` accepts a caller-supplied matching prebuilt `.whl`, creates a temporary Python venv, installs offline with `pip install --no-index --no-deps`, validates installed module version and Rust `_native` import **from inside the venv**, checks module CLI `--version`, and runs the existing 34-case non-skipping native MVP validator. Optional `--archive / --sha256 / --synods-csv` forwards only explicitly authorized local files to the read-only parity gate. All subprocess failures return nonzero; no side-effect beyond a disposable temporary venv.
- **Tests:** new `tools/test_verify_python_wheel.py` covers invalid wheel paths, malformed/incomplete trusted checksum flags, mandatory offline pip switches and native gate, CSV/owner paths, and fail-closed subprocess behavior. Ran `PYTHONPATH=tools python -m unittest discover -s tools -p test_verify_python_wheel.py -v` under Python 3.13: **5/5 PASS**; `python -m compileall -q tools`: **PASS**. Exact committed Git SHA-1 blobs compared to locally tested files: `dcce4d181fe9daebaafd958d4e5e9238f58ce60b` (tool), `eed2c659bed0fe6242c1ce9339f7abd3db15e450` (tests).
- **Additional *real* offline rejection check:** constructed a tiny, intentionally invalid synthetic `.whl` with standard-library `zipfile`/wheel metadata and no `_native` extension; running the actual `tools/verify_python_wheel.py --wheel <synthetic-wheel>` created a new venv, successfully installed the wheel via `pip --no-index --no-deps`, then **correctly exited 1** at the real isolated native import check (`ModuleNotFoundError: virgostars_events._native`). This is an actual pip/venv failure-path check, **not** proof that the production Rust wheel installs or passes tests. No test wheel committed to Git.
- **Limits:** subprocess execution in these five unit tests is mocked. No Cargo, maturin, installed PyO3 wheel or owner-dataset parity was available in the execution environment. **Real wheel installation gate NOT RUN**, so M0.3/M0.4 stay in progress and this is not a user-ready release.
- **Next:** on Windows with Rust installed: `py -3 tools\validate_rust.py`; `py -3 -m pip install .`; `py -3 tools\validate_python_mvp.py`; `maturin build --release --out dist`; `py -3 tools\verify_python_wheel.py --wheel <matching wheel>`; optionally rerun with separately authorized P0/CSV. Report the actual 34 non-skipped native results before requesting merge/release.

## 2026-11-11 — M0: fail-fast input integrity in Python API and offline CLI

- **Branch / PR:** `feat/p0-2-rust-workspace` / [draft #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5); this is an atomic extension, with no changes to PR #6 and no merges or releases.
- **Implementation:** Python `VirgoStarsEvents.open` validates exact 64-digit hexadecimal trusted SHA-256 before loading the native extension or archive and normalizes upper-case hex; `_time.to_utc_microseconds` rejects nonexistent DST spring-forward aware wall times by UTC round-trip; the offline CLI validates its timestamp before opening/hashing the archive. Original no-float UTC-microseconds conversions and Rust-only event queries remain unchanged.
- **Regression tests added:** `test_python_api.py` adds simulated spring-forward valid/invalid cases and rejects malformed digest without constructing native reader; existing forwarding test now confirms uppercase normalization. `test_cli.py` checks invalid timestamps do not call `VirgoStarsEvents.open`. New base validator minimum **12 API/time + 6 CLI + 10 source oracle + 6 native synthetic = 34 non-skipped tests**.
- **Verification:** standalone Python 3.13 standard-library checks on the transition/validation rules demonstrated valid before/after transition round trips and rejection of the nonexistent hour; code committed via GitHub connector. **The committed tests are NOT YET EXECUTED as an installed package**; compiled PyO3 wheel, Rust fmt/Clippy/test/build and owner snapshot parity remain **NOT RUN** in this tool environment (Cargo/network unavailable).
- **Next:** local Windows checkout of current draft #5, run `py -3 tools\\validate_rust.py`, `py -3 -m pip install .`, `py -3 tools\\validate_python_mvp.py`; then separately assemble authorized PR #6 snapshot and run archive/CSV parity. Keep M0 open until non-skipped, real native validation passes.

## 2026-11-11 — M0: fail closed on missing 1919/2018 Moon cycles

- **Scientific data issue diagnosed, no data altered:** read-only inspection of original owner-authorized `sinodi.csv` (37,054 Moon rows / 37,053 consecutive intervals) found exactly two intervals longer than 45 days. Moon source ID **44934** at `1918-12-03 15:18:52 UTC` to 44935 at `1920-01-21 05:26:29 UTC` spans **413.5886 days**; ID **46146** at `2017-12-18 06:30:25 UTC` to 46147 at `2019-01-06 01:28:11 UTC` spans **383.7901 days**. All other observed adjacent Moon anchors are less than 30 days apart (largest ~29.8352 days). Last recorded phase extras end 1918-12-25 and 2018-01-08. Without guarding continuity, `CAL2` incorrectly persists through most of the missing years.
- **Rust core fixed:** `crates/events-core/src/synod_stage.rs` adds a conservative 45-day *source continuity detection threshold* `MAX_CONTIGUOUS_MOON_ANCHOR_SPAN_MICROS`, `SynodStageStatus::DiscontinuousMoonAnchors` / `unknown_discontinuous_moon_anchors`. For Moon only, if the next recorded start is more than 45 days away, the post-third-phase segment returns `phase.code=None` rather than year-long CAL2. Earlier recorded phases are left untouched, the actual last Moon anchor retained, and no missing events fabricated. The threshold is not a scientifically reviewed coverage window. One Rust regression test added; **not compiled/run**.
- **Python native warning:** `crates/python-bindings/src/lib.rs` adds `moon_recorded_cycle_gap_over_45_days` alongside `no_reviewed_coverage_policy` for affected Moon anchors, even when querying before the third stored phase threshold. Per-body coverage remains `unreviewed` and file metadata `coverage_certified=false`.
- **Independent source oracle and tests:** `tools/verify_python_synods.py` independently detects the same source-row gap and tests status, stage and explicit warning; its probes now include `1919-06-01`, `2018-06-01`, mid-gap and just before the next source Moon new moon. `tools/test_verify_python_synods.py` adds a source-gap regression (now **10** unit tests). `python/tests/test_native_smoke.py` adds a real P0 regression with original source IDs 44934 and 46146 at those two dates (owner smoke total **3 tests**). `tools/validate_python_mvp.py` requires **10 API + 5 CLI + 10 source-oracle + 6 native synthetic = 31 non-skipped base checks**, plus three owner P0 smoke tests if archive supplied.
- **Docs:** new `docs/MOON_SYNOD_SOURCE_GAPS.md` details the exact source evidence, provisional nature of the gap guard and pending scientific review in issue #7; ROADMAP, PYTHON_FIRST_MVP, PYTHON_MVP_BUILD and AGENTS updated. Existing PR #5 branch reused, PR #6 scientific CSV/P0 dataset remains untouched.
- **Observed verification:** original CSV records, source IDs, exact timestamps, two gaps and extra thresholds independently checked with Python in read-only local analysis. The newest Rust/PyO3 implementation and all added tests have **NOT** been compiled or executed in this environment (no Cargo/rustc). The data inspection and source-code review are not substitutes for a working pip wheel or a certified astronomical dataset. Do not merge, release, deploy, run GitHub Actions, fill missing lunar events or close coverage issue #7.
- **Next action:** validate the full PR branch on Windows (`cargo fmt --all` and `py -3 tools\\validate_rust.py`), install local PyO3 wheel, run `tools/validate_python_mvp.py --archive ... --sha256 ... --synods-csv ...`, and check all three owner snapshot smoke tests actually execute without skips.

## 2026-11-11 — M0 exact ISO microseconds and pip-installed CLI

- **Work on existing draft PR #5:** after inspecting AGENTS, M0 roadmap, current Python source/package metadata, issue/PR status, implemented `python -m virgostars_events` and PEP 621 `[project.scripts]` command `virgostars-events`. New `python/virgostars_events/__main__.py` uses the same Rust-backed `VirgoStarsEvents.open(path, expected_sha256=...).get_synods_at(instant)` API, prints human-readable JSON (or one line with `--compact`), requires a caller-provided file and trusted SHA-256, emits error messages on stderr and nonzero exit status. No dataset is bundled or downloaded.
- **Precision defect corrected:** `python/virgostars_events/_time.py` previously delegated arbitrary fractional-second strings to Python `datetime.fromisoformat`; supported Python versions can silently truncate decimal places beyond six. It now requires a strict `YYYY-MM-DDTHH:MM:SS[.1–6 digits](Z|±HH:MM)` shape for **string input**. Aware `datetime` inputs remain supported, and conversion still uses integer UTC microseconds, including negative timestamps. This prevents silent date shifts when querying a microsecond-indexed historical P0 archive.
- **New tests added, not run:** +2 `python/tests/test_python_api.py` tests for rejecting submicrosecond precision/noncanonical offsets while keeping valid UTC/offset representations; new `python/tests/test_cli.py` contains 5 CLI tests (JSON/alias, compact output, nonzero error handling, missing SHA/version, too-precise timestamp). `tools/validate_python_mvp.py` now requires **10 API/time + 5 CLI + 9 independent source-CSV oracle + 6 actual native-PyO3 golden tests = 30 non-skipped tests**, with optional real-data parity tests separately. Packaging metadata `pyproject.toml` adds the console script.
- **Sixth native fixture test added:** `python/tests/test_native_fixture.py::test_python_module_cli_queries_the_real_native_golden_reader` runs `python -m virgostars_events` as a subprocess against the independent 8-event synthetic fixture, verifies Moon record ID 12 and `CRESC2` at the exact phase threshold, and requires a nonzero exit with no JSON on a SHA-256 mismatch. This is a **real compiled-native acceptance test, not yet executed**.
- **Isolated parser behavior actually tested:** Python 3.13 standard-library run in the agent container checked the same strict ISO regex with **6 valid cases accepted and 8 invalid cases rejected (PASS)**, including microsecond-precision, ancient date, offset and trailing-newline cases. This isolated regex check is **not** the full package test suite, a GitHub-blob execution, a `pip` wheel test or an astronomical verification.
- **Docs:** README, AGENTS, ROADMAP, PYTHON_FIRST_MVP and PYTHON_MVP_BUILD updated; M0 still in progress, not finished. The local installation and wheel build described there must be executed on the user's Windows machine before calling the CLI available. PyPI publication remains a separate approval.
- **Observed validation:** changed files are committed to the existing PR branch and were re-fetched for source inspection. The container's Python runtime became available for the isolated 14-case parser check, but Cargo/rustc remain unavailable; **the committed Python unit suites were NOT executed and no compiled wheel has been installed**. Previously reported 8 Python mock tests passing refers to an older revision and does not count as verifying the 10 current tests. No public release/merges/deploys/GitHub Actions.
- **Next:** rerun Python test suites, then Windows `cargo fmt --all`, `py -3 tools\\validate_rust.py`, `py -3 -m pip install .`, and `py -3 tools\\validate_python_mvp.py`; verify console script is installed and the synthetic P0 integration gives real Rust results. PR #6 scientific dataset remains unchanged.

## 2026-11-11 — M0 source parity: all-body microsecond boundary probes

- **Concrete code change in existing draft PR #5:** `tools/verify_python_synods.py::select_probes` no longer samples only Moon/Mercury. From the independent CSV index it now selects the latest recorded anchor at the baseline instant for **each indexed source body**, probes timestamp `t-1µs`, `t`, `t+1µs` for the anchor and up to three stored phase boundaries, plus the instant preceding the first Moon record and `1919-01-01T00:00:00Z` / `2018-01-01T00:00:00Z` (known **candidate** lunar gaps). Queries remain deterministic and bounded to a small sample, not one Python call per 70,554 source row. The data are read-only; no astronomical completeness inferred.
- **Test changes:** `tools/test_verify_python_synods.py` now contains **9 tests**, including an explicit independently indexed **Mars** example (ensuring no implicit reliance on Moon/Mercury) and rejection of empty body series; the existing all-body test checks exact/adjacent boundaries, first-new-Moon predecessor and candidate lunar gap samples.
- **Acceptance gates:** `tools/validate_python_mvp.py` now requires three full, **non-skipped** test suites after wheel installation: 8 pure-Python API tests, **9 independent original-CSV oracle tests**, and 5 synthetic P0 real-native PyO3 tests. Optional real owner-file smoke + source CSV parity remain additional gates. `docs/PYTHON_MVP_BUILD.md`, `docs/ROADMAP.md`, `docs/PYTHON_FIRST_MVP.md` and `AGENTS.md` updated.
- **What was verified now:** all changed code and docs saved to the draft branch through GitHub. Python/Rust execution tooling in the current agent environment is unavailable (Python/container execution returned retriable service errors); **no new test suite was run**, and no native wheel/runtime parity can be claimed. Request a real Windows run with `py -3 -m unittest discover -s tools -p "test_verify_python_synods.py" -v` and then `py -3 tools\\validate_python_mvp.py` after pip wheel installation.
- **Unchanged:** draft PR #6 with the 380,844-record owner dataset; no branch merge, deploy, GitHub Actions, PyPI release or source changes.

## 2026-11-11 — M0: independent Python API ↔ original synod CSV parity

- **Existing work reviewed before changes:** read `AGENTS.md`, `docs/ROADMAP.md`, `docs/PYTHON_FIRST_MVP.md`, `docs/PYTHON_MVP_BUILD.md`; inspected current PyO3/native code, the source-CSV normalization helper, open issues and PRs #4/#5/#6. Continued **draft PR #5**, no new duplicate PR or production modification.
- **New executable development oracle:** `tools/verify_python_synods.py` reads independently normalized, owner-authorized `sinodi.csv` in read-only mode using existing `verify_csv_p0.normalized_row` (not a second P0 decoder). Requires a compiled/importable `VirgoStarsEvents` module, a separately supplied local VSEPH-P0 archive and trusted whole-file SHA-256. Loads and sorts ALL source synod rows by body, rejects bad headers and duplicate source IDs/timestamps, then performs bounded deterministic probes (2026-11-11, last Moon/Mercury anchors, microsecond neighbors, three phase thresholds, before first Moon). At every probe compares ALL available bodies' original source IDs, previous/next anchor, NULL/[]/phase extras, derived phase labels/status, `new_moon` alias and non-certified coverage against installed Rust-backed Python API; **fails on the first mismatch**. Source/original data are never committed to this code PR.
- **New pure-Python test source:** `tools/test_verify_python_synods.py`, eight tests written for source parsing (NULL vs [] and out-of-order rows), duplicate source IDs, inclusive anchor, exact Moon/planet boundary phase codes, complete expected response, detection of bad source ID, missing body/false coverage claim and deterministic probes. The test module has **not yet been executed** on the GitHub branch; do not mark green without a run.
- **Validator integration:** `tools/validate_python_mvp.py` gains optional `--synods-csv`, requiring `--archive` and `--sha256`. This runs owner-data parity *after* mandatory 8 Python mock, 5 native golden and 2 owner P0 tests and exits nonzero if parity fails. `docs/PYTHON_MVP_BUILD.md`, `docs/PYTHON_FIRST_MVP.md`, `docs/ROADMAP.md`, and `AGENTS.md` updated with reproducible commands and distinction between all CSV rows loaded vs bounded sampled API lookups.
- **Actual independent user-file inspection in this iteration:** inspected the owner-approved normalized CSV inside the existing publication-ready archive **in the local container**, no data written: **70,554 synod records**, **11 distinct bodies**, **70,554 unique source IDs**, **64,346 rows with exactly 3 ordered phase extras** and **6,208 rows with SQL NULL extras**; no malformed normalized headers/row shapes or phase order in the inspection. This independently establishes source fixture structure, **NOT** compiled native Python parity or astronomical completeness.
- **GitHub review:** new oracle, tests, validator and guide re-fetched from branch; **12/12 static consistency checks passed** (source ID/phase/next anchor/coverage/missing body/native hookup/guide), not executable Python test results.
- **Unavailable gates:** `cargo`, `rustc` and `maturin` absent in this agent environment; no pip wheel, compiled PyO3, real package/source parity execution or new Python test run in this turn. Existing 8 passing mock-Python tests were reported on an earlier iteration, not rerun on these new files. Requires actual Windows checkout and `python tools/validate_python_mvp.py --archive ... --sha256 ... --synods-csv ...`. No merge, GitHub Actions, release, archive modifications, or license/coverage certification.

## 2026-11-11 — M0: compulsory native Python golden fixture gate

- **Concrete additions on existing draft PR #5:** `python/tests/test_native_fixture.py` adds **5 genuine native-integration tests** using only the independently created synthetic 8-event VSEPH-P0 golden fixture, with the pre-existing trusted fixture SHA-256 `4b7dbe3171633402b76565df79a31066f58913b52b2839c735ea3e68cb413499`. The tests exercise Rust-backed `VirgoStarsEvents.open(...).get_synods_at(...)` for inclusive last new moon, before-first missing anchor, Moon phase boundary, Mercury with `[]` phase extras vs Moon `NULL`, UTC offset equivalence, JSON serializability and wrong SHA-256 rejection. **Compiled PyO3 wheel required; not yet executed.**
- **New compulsory validation tool:** `tools/validate_python_mvp.py` invokes the existing 8 pure-Python tests **and** the 5 golden native tests, and **returns exit code 1 on any skipped test**. Optional `--archive <path> --sha256 <trusted_digest>` runs the 2 already existing owner-data native smoke tests, also rejecting skips. This prevents accidental false positive `OK (skipped=5)` from vanilla unittest. No automatic dataset download and no source database access.
- **Actual execution in this authoring session:** `PYTHONPATH=/mnt/data/vseph_python_m0/python python -m unittest discover -s /mnt/data/vseph_python_m0/python/tests -p test_python_api.py -v` => **8/8 PASS**, with the previously source-verified Python files. This only tests Python input conversion and a mocked native transport. The new 5 native tests and validator's passing path remain **NOT RUN** because no Rust/maturin toolchain is installed here. The full authorized P0 archive's previously recorded SHA-256 is `c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`; it is not embedded in the package.
- **Docs:** `docs/PYTHON_MVP_BUILD.md` updated with the non-skipped native synthetic gate before real dataset testing; `AGENTS.md`, `docs/ROADMAP.md` and `docs/PYTHON_FIRST_MVP.md` now require this gate to mark M0.4 complete.
- **Next:** run `cargo fmt --all`, `py -3 tools\\validate_rust.py`, `pip install .`, then `.\\.venv\\Scripts\\python.exe tools\\validate_python_mvp.py` in a safe Windows clone. Fix actual build/test failures, then compare selected native results to the original SQL and verify real-dataset coverage; do not report a wheel built until observed.
- **Boundaries unchanged:** PR #5 draft, PR #6 data untouched, no merge, GitHub Actions, deploy, PyPI release, or invented astronomical completeness.

## 2026-11-11 — First Python MVP implementation on draft PR #5

- Fixed six accidentally committed Git conflict sections across four Rust files (`events-core/src/lib.rs`, `events-p0/src/lib.rs`, `events-p0/tests/{coverage_p0,golden_p0}.rs`), keeping chronology exports and unique Windows test filenames.
- Rust `events-core/src/synod_stage.rs`: source-threshold D1/R2/R3/D4 and Moon CRESC1/CRESC2/CAL1/CAL2, with conservative unknown statuses; **5 new Rust tests NOT RUN**.
- Rust `P0Archive::synods_at(X)`: latest recorded synod <= X across all indexed bodies with original PostgreSQL IDs, next anchor and assessed stage, without full-file materialization; **4 new Rust tests NOT RUN**.
- Rust-backed Python source: PyO3 `crates/python-bindings` crate, maturin `pyproject.toml`, UTC-safe `python/virgostars_events` package with `VirgoStarsEvents.open(path, expected_sha256).get_synods_at(X)`, JSON-compatible results and `new_moon` alias. `examples/python_synods.py` and two native smoke tests added; no dataset bundled or downloaded.
- **Actually verified: 8/8 Python unit tests PASS** on three files reconstructed exactly from their GitHub blobs: `_time.py` SHA-1 `8960ef96afd290553a5c3d635addb6e9aa95d1d5`, `__init__.py` `293c821936677cf0c133f16f7a5646de1a58afec`, `test_python_api.py` `4d463f6d0b44b7978d56c431067eda4ec48a1825`. Tests simulate the native reader; they do NOT prove the Rust/PyO3 extension works.
- **Not yet run:** Cargo fmt/Clippy/tests/release on new Rust commits, pip/maturin wheel build, installation in a fresh Windows venv, native smoke against the authorized immutable P0 file and SQL parity. The environment lacks Rust. Do not mark any M0 milestone as finished.
- README, ROADMAP, DELIVERY_MILESTONES, PYTHON_FIRST_MVP, AGENTS and new `docs/PYTHON_MVP_BUILD.md` describe current progress and PowerShell acceptance commands. Remains on draft PR #5; PR #6 data untouched. No merge, deploy, Actions or PyPI publication. Coverage windows unreviewed; Moon gaps (#7/#8) and dataset rights (#9) remain open.

## 2026-11-11 — Product priority revised: pip-installable Python synods + new-moon first

- **User requirement / first real deliverable:** install the standalone library easily from Python (initially local `pip install .` / built Windows wheel), give an offset-aware date-time X, receive a dictionary with the **latest recorded synod anchor <= X for every available body**, the **latest Moon new-moon anchor <= X**, and the cycle's phase from the real three thresholds when known. No query may manufacture an astronomical event, assume complete source coverage, or confuse a synodic D1/R2/R3/D4 phase with the separate retrograde-station table.
- **Authoritative new plan:** [docs/PYTHON_FIRST_MVP.md](PYTHON_FIRST_MVP.md) sets the proposed `virgostars_events.VirgoStarsEvents.open(path, expected_sha256=...).get_synods_at(X)` API, JSON-compatible output, exact time/phase/NULL semantics, security, PyO3/maturin packaging and M0.0–M0.5 acceptance gates. [docs/DELIVERY_MILESTONES.md](DELIVERY_MILESTONES.md) defines milestone progression M0 (Python) → M1 (backend queries) → M2 (reviewed scientific coverage) → M3 (VSEPH v1) → M4 (cross-language integration) → M5 (approved distribution). These are delivery priority labels; existing engineering P0–P3 roadmap items remain traceable.
- **Updated project navigation/policy:** docs/ROADMAP.md puts M0 at the top and Python before wasm-bindgen; docs/API_CONTRACTS.md spells out Python-first object semantics, docs/BACKEND_COMPATIBILITY.md maps M0 to actual legacy `getSinodiPerDataoraUtc` and `getMotiSinodiciPianetiPerDataoraUtc`; README features the intended (not yet runnable) Python example; AGENTS.md mandates the new priority for future agents and retains CPAL and dataset boundaries.
- **Technical approach / next sequence:** validate latest Rust draft plus owner snapshot with Cargo and Python/Rust integrity parity, then implement Rust `at_all_synods(X)` and deterministic synod phase calculation, then PyO3 binding and maturin `pyproject.toml`, local Windows wheel/pip installation and full Python/backend tests. Python uses Rust as sole parser; no second decoder, no PostgreSQL runtime dependency. The original snapshot remains untouched on draft PR #6.
- **What was actually done:** documentation edits and review of existing sources/PRs; **NO Python package, PyO3 binding, wheel, pip install test, Rust build or backend parity execution** occurred in this documentation-only increment. Do not mark M0 implemented or PyPI available.
- **Open gates:** latest Rust branch Cargo validation; original Moon phase source convention, incomplete Moon intervals in issues #7/#8 and lack of reviewed coverage; separate dataset reuse license #9. The proposed MVP can return *recorded evidence with explicit uncertainty* before full scientific coverage validation, but not claim certified state.
- **GitHub policy:** edits limited to the existing PR #5 branch; no branch merge, release, GitHub Actions, production DB write, PyPI publication or source scientific data change.

## 2026-11-11 — Chronological cursors bound to live reader identity (draft PR #5)

- **Reason:** previously the in-memory `ChronologicalCursor` and file-backed `P0ChronologicalCursor` validated range, timestamp, body and (for P0) source row ID, but **not the reader instance**. A cursor could therefore continue an independently opened archive or freshly built index containing the same records, in contradiction with the documented same-reader requirement.
- **Implemented:** `crates/events-core/src/indexed.rs` now uses a process-local monotonically allocated `AtomicU64` index identifier, stored in `EventIndex` and its cursors. New indices get a new identity, and `Clone` retains the logical immutable snapshot identity. `crates/events-p0/src/lib.rs` likewise allocates a distinct identity for each successful `P0Archive::open`; cursor continuation rejects any identity mismatch **before** checking event/range. No new dependencies, wire-format fields, on-disk changes or exposed serializable cursor token.
- **Two new Rust regression tests (written, NOT executed on this revision):** `cursor_cannot_cross_independent_indices_with_identical_events` shows a cursor from one independently built index cannot be reused by another even with exactly matching data, while a clone of the first index can continue. `cursor_from_reopened_identical_archive_is_rejected` confirms opening the same fixture bytes a second time does not inherit its cursor, while the original reader can continue. The experimental chronological test suite now defines **7 in-memory + 8 P0 tests**.
- **Read-only real-file integrity recheck actually run** in the agent container on the original dataset: SHA-256 `c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e` matches the trusted immutable snapshot; **761/761 compressed blocks pass their SHA-256 checks**, records ingress **43,774**, motion **266,516**, synod **70,554**, total **380,844**. This checks snapshot integrity, not the changed Rust cursor code, and does not certify astronomical completeness.
- **Docs:** `docs/P0_CHRONOLOGICAL_PAGING.md`, AGENTS, README, DEVELOPMENT and ROADMAP updated for process-local reader identity and 15 written tests. P0.7 remains `[~]` until the current Rust branch passes formatting, Clippy, tests, release build and (later) real-dataset parity.
- **Rust build status:** no local Cargo/rustc in this authoring environment; **this incremental Rust change NOT compiled, tested or run**. The user's earlier Windows green run applied to a previous revision. No merge, deploy, GitHub Actions or change to the separate draft dataset PR #6.
- **Next:** validate using the maintainer's Windows Cargo toolchain; then add explicit family/body filters and eventually safe version-bound persistent cursors only if needed after the stable VSEPH v1 design is reviewed.

## 2026-11-10 — P0.7 bounded file-backed chronological pagination (draft PR #5)

- **PR/branch:** Existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`. Following the contributor's confirmation that all local Rust gates passed on the previous checkout, work resumed on new commits. Do **not** treat the previous success as testing these new additions; no new `cargo` binary is available in the agent environment.
- **Rust implementation:** `crates/events-p0/src/lib.rs` now provides `P0Archive::chronological_between(start,end,limit,after)` returning owned `P0ChronologicalPage { events: Vec<P0Record>, next_cursor }` with original PostgreSQL source IDs. Stable ordering is signed UTC microsecond timestamp, then family (`Synod`, `Motion`, `Ingress`) and exact body ID. Per family/body series, select first relevant compressed block using the existing indexed `last` bound, decode at most one active 512-record block at a time, then merge ordered next-event heads; cap output at 10,000 and reject reversed ranges. Skip no recorded events and infer no scientific coverage.
- **Cursor hardening on both Rust readers:** `ChronologicalCursor` in events-core and `P0ChronologicalCursor` in P0 now retain the exact `[start,end)` query boundaries and reject continuation against a changed interval, even if the timestamp still falls inside it. P0 cursor also retains the source row ID and validates its event on every continuation. Cursors remain in-process and non-serialized; no cryptographic snapshot binding or promise of publication-stable API.
- **New tests, NOT COMPILED OR RUN with Rust after this increment:** `crates/events-p0/tests/chronological_p0.rs` includes **7 tests** for the independently encoded golden fixture's 8 exact source events, page sizes 1/2/3/5/7/8/10000 without skip/duplicate, cross-comparison to `EventIndex`, negative and half-open UTC boundaries, invalid cursor/limits including changed range, end-of-stream cursor, and advancement across **two separate compressed blocks** with an interleaved motion event. `crates/events-core/tests/chronological_public_api.rs` still includes 6 in-memory chronological tests, now strengthened for changed-interval cursors. **13 new chronological Rust tests total, status NOT RUN.**
- **Independent execution performed:** a Python decoder of the existing exact 1470-byte synthetic fixture reproduced all 8 expected events in stable timestamp/family/body order: Moon synod (ID 10) then Moon ingress (ID 41) at -876544, Mars motion ID 31 at 0, Moon synod ID 12 at 1500000, Mercury synod ID 21 at 2000000, Mars motion ID 32 at 2200000, Moon ingress ID 42 at 3000000, Moon ingress ID 43 at 5000000. **This checks test expectations, not Rust execution.**
- **Docs:** `docs/P0_CHRONOLOGICAL_PAGING.md`, README, DEVELOPMENT, AGENTS, ROADMAP (P0.7 stays `[~]`). The original 380844-event archive and draft PR #6 remain unchanged.
- **Next validation on a Rust-capable machine:** preserve any uncommitted rustfmt edits in the local checkout and deliberately synchronize new Rust files; run `cargo fmt --all` and `py -3 tools\\validate_rust.py`, plus `cargo test -p virgostars-events-core --test chronological_public_api` and `cargo test -p virgostars-events-p0 --test chronological_p0`. Test real 380844-event snapshot only after combined draft checkout and trusted SHA-256 audit. **No GitHub Actions, merge, deploy, release or new scientific data.**

## 2026-11-10 — P0.7 first unified chronological pages in Rust events-core (draft PR #5)

- **Previous Windows validation:** the maintainer reports that `py -3 tools\\validate_rust.py` now passes all four gates (format, Clippy, Rust workspace tests, release build) on the locally formatted and corrected preceding revision. The full passing log was **not supplied**, so record this as a maintainer report, not an independently reproduced result or verification of the new commits. The local formatted files / `Cargo.lock` may differ from GitHub until deliberately reviewed and pushed.
- **Existing PR/branch:** [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`; reused rather than opening a competing PR. PR #6 dataset untouched. No merge or deploy.
- **New implementation:** `crates/events-core/src/indexed.rs` adds public `EventIndex::chronological_between(start, end, limit, after)`, `ChronologicalCursor`, `ChronologicalPage`, `ChronologicalQueryError`, `MAX_CHRONOLOGICAL_PAGE_SIZE=10_000`; re-exported in `events-core/src/lib.rs`. Chronological merge keeps one next-record head per family/body series, emits stable tie order (timestamp, EventFamily, BodyId), supports strict half-open integer UTC ranges, and returns a cursor only if another page exists. Rejects stale/invalid cursors, invalid limits and reversed ranges. Only recorded events are returned; no astronomical completeness inference.
- **Tests added, NOT RUN on this revision:** `crates/events-core/tests/chronological_public_api.rs` with six tests: deterministic ties across families/bodies, exact cursor paging without duplicates/skips, pre-epoch and end-exclusive semantics, invalid limits/reversed ranges, foreign/out-of-range cursors, and sparse-gap fail-closed behavior.
- **Docs:** README, DEVELOPMENT, AGENTS and ROADMAP updated; P0.7 marked `[~]` (draft in progress), not completed. The file-backed P0 decoder still lacks unified chronology; public VSEPH v1 and astronomical coverage remain pending.
- **Next validation:** on Windows after safely aligning local changes with the remote PR branch, rerun `cargo fmt --all` then `py -3 tools\\validate_rust.py` and report exact results. Do not mark the new Rust tests passed until executed. Check PR branch formatting and `Cargo.lock` separately before considering merge. No GitHub Actions, package publication or changes to 380,844 original records.

## 2026-11-10 — First real Windows Rust unit-test run: parallel temporary-file collision fixed (draft PR #5)

- **Developer's real PowerShell output:** `py -3 tools\\validate_rust.py` passed **`cargo fmt --all -- --check`** and **`cargo clippy --workspace --all-targets -- -D warnings`** after prior fixes. `cargo test --workspace` compiled all three crates and ran their tests: **50 passed, 1 failed, 1 ignored**. Specifically, `strict_equality_and_repeated_signs_are_recorded_without_interpolation` in `crates/events-p0/tests/golden_p0.rs` failed with `Io(NotFound)` while making a later `P0Archive` lookup, even though earlier lookups on the same fixture succeeded. `cargo build --workspace --release` was **not reached**.
- **Likely cause (not yet independently reproduced):** test fixtures were named using only process ID and `SystemTime::now().as_nanos()`. On Windows the clock may return the same tick for parallel test threads, allowing an unrelated test to overwrite and delete a peer's still-open fixture via the `Drop` implementation.
- **Code fix on existing draft PR #5:** both `crates/events-p0/tests/golden_p0.rs` and `crates/events-p0/tests/coverage_p0.rs` now use a per-binary `AtomicU64` sequence in the filename and `OpenOptions::create_new(true)` for exclusive creation (never silently overwrite a live fixture); no changes to P0 decoding or public dataset.
- **Regression tests committed, Rust execution PENDING:** `parallel_test_fixtures_have_distinct_live_paths` (golden P0) and `policy_and_archive_fixtures_do_not_collide_under_parallel_allocation` (coverage P0) each create 64 live files, compare unique paths, verify file bytes and reopen each with the P0 decoder. The branch now defines **54 Rust tests** (one ignored real-snapshot test). These two new tests have not yet been run by the developer. Their presence on GitHub is **not** proof of passing.
- **Next:** rerun `cargo fmt --all` and `py -3 tools\\validate_rust.py` with the patch applied. A diagnostic `$env:RUST_TEST_THREADS = '1'` run can help distinguish concurrency flakiness, but serial execution alone is not a substitute for the permanent fix. Report precise new pass/fail counts and release build. Retain local rustfmt edits safely; no forced reset/pull.
- **No merge, deploy, GitHub Actions or scientific data changes.**

## 2026-11-10 — Second real Windows Cargo run: test fixture factory shadowing fixed (draft PR #5)

- **Real Windows 11 validation:** the contributor executed `cargo fmt --all`, then `py -3 tools\\validate_rust.py`. **Format gate PASSED**; Clippy proceeded to check `virgostars-events-p0`, but during compilation of the `coverage_p0` integration test it failed twice with **E0618** ("expected function, found `TestFile`").
- **Root cause and fix:** in `crates/events-p0/tests/coverage_p0.rs`, `unreviewed_or_overlapping_ranges_are_rejected` used `let policy_file = policy_file(GOLDEN_SHA256, bad)`, shadowing the `policy_file(...)` fixture factory needed by two subsequent calls. Renamed the local binding to `overlapping_policy` and adjusted its assertion; no change to the P0 decoder, algorithms or dataset. Commit `2e244db9d261e6a4a5aaf1694263a4331362df88`.
- **Actual validation:** user-visible `cargo fmt --all -- --check` **PASSED** locally. `cargo clippy --workspace --all-targets -- -D warnings` **FAILED before the fix** with E0618; the fix was committed to draft PR #5 but **the corrected Clippy check, Cargo test suite and release build have NOT yet been run**. No passing Rust suite is claimed.
- **Next on Windows:** preserve existing local `cargo fmt` changes, apply the two-line fixture-variable rename locally, run `cargo fmt --all` and `py -3 tools\\validate_rust.py` again; report the next actual result. Do not merge until all four gates are green and parity validation is performed.
- **No merge, deploy, Actions, package publication or source-data changes.**

## 2026-11-10 — First actual Windows Cargo run: formatting gate then Clippy fix (draft PR #5)

- **Real developer validation:** Windows 11 PowerShell, `D:\\GitHub\\VirgoStars-Event-Ephemeris`, executed `py -3 tools\\validate_rust.py`. The contributor had first run `cargo fmt --all` locally after the initial format gate showed many rustfmt diffs. On the next run **`cargo fmt --all -- --check` PASSED locally**.
- **Real Cargo/Clippy evidence:** Cargo fetched/locked dependencies and began checking all three crates; `cargo clippy --workspace --all-targets -- -D warnings` **FAILED** with `clippy::manual_range_contains` in `crates/events-p0/src/lib.rs`, `raw_len < 8 || raw_len > MAX_RAW`. This is a syntax/style diagnostic, not a reported astronomical discrepancy or confirmed passing Rust compilation.
- **Code correction committed:** replaced the condition with semantically equivalent `!(8..=MAX_RAW).contains(&raw_len)` (commit `b5832baa16ea411651fcdaa90561ff14df92ebe1`). Source branch remains `feat/p0-2-rust-workspace`, PR #5 remains **draft**; no merge.
- **Next:** on Windows, apply/sync the correction **without overwriting local rustfmt edits**, run `cargo fmt --all` then `py -3 tools\\validate_rust.py`. Share next failure, if any. `cargo test` and `cargo build --release` **NOT YET REACHED**. No assertion that Clippy now passes until Windows test is repeated.
- **No GitHub Actions, production deployment, release or dataset modifications.**

# Agent work log and handoffs

## 2026-11-18 — Apia skipped-date fixture integration review

- Reconciled this branch with main, preserving both conflicting work-log
  entries. The Apia and Markdown checker suites passed 25/25 on Windows; the
  repository link check and Rust formatting gate passed.
- Node 22.18.0 / ICU 77.1 / tzdb 2025b confirmed both neighboring date
  boundaries and the instant where Apia jumped from December 29 to 31.
  An hourly scan is a sampled check, not proof of continuous completeness.
  The typed error and the `onDate` API remain proposed.

## 2026-11-15 — Entirely skipped local calendar day: proposed API error contract

- **Issue / branch:** [#21](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/21); `agent/chat-45a0e580/21-skipped-local-day-contract`, agent `chat-45a0e580`. Draft PR will remain unmerged.
- **Observed fact:** Python 3 stdlib `zoneinfo` with system IANA tzdb **2025b** independently confirms that `Pacific/Apia` skipped `2011-12-30` entirely when its UTC offset shifted from −10 to +14 hours. Normal neighboring days have UTC ranges `[2011-12-29T10:00Z, 2011-12-30T10:00Z)` and `[2011-12-30T10:00Z, 2011-12-31T10:00Z)`; they join without overlap.
- **Changes:** Explicit proposed `NonexistentLocalDate { localDate, timeZone }` error in `docs/API_CONTRACTS.md`, synthetic hand-reviewed JSON fixture `test/fixtures/skipped-local-day.json`, eight standard-library-only Node contract regressions `test/skipped-local-day.test.mjs`, validation gate in `docs/VALIDATION.md`. No timezone converter or event reader was implemented.
- **Verification:** Python 3 stdlib `zoneinfo` conversion and round trips **PASS**, system tzdb **2025b** from `/usr/share/zoneinfo/tzdata.zi`. **Node v22.16.0 PASS:** `node --check test/skipped-local-day.test.mjs` (exit 0); `node --test test/skipped-local-day.test.mjs` (8 passed / 0 failed, exit 0) in a local offline two-file reconstruction whose actual Git blob SHA-1 values **exactly match** the committed GitHub fixture `b8826057234a8a8d3b73dfcba3078a45f67ae1d0` and test `5a6bebc6dd54f875295f882b3ff08a58d37af992`. Full-checkout integration and real Rust/WASM/Python timezone/query implementation are **not run / not implemented**.
- **Risks / next:** Keep project implementation status *proposed*; reconcile with separate Europe/Rome contract PR #22 after it lands, run actual standard-library fixture tests and then cross-language Rust/WASM/Python boundary parity when implementations exist. No proprietary astronomical data, production integration, publication, release or merge.


## 2026-11-18 — Rome local-day fixture integration review

- Reconciled this branch with current main, preserving both work-log entries.
  The Rome and Markdown checker suites passed 25/25 combined on Windows, the
  repository-local link check and Rust format gate passed, and Node 22.18.0
  ICU 77.1 / tzdb 2025b independently confirmed all seven UTC date boundaries.
- These checks validate fixture boundaries only. The `onDate` adapter is
  still proposed; no event data or astronomical coverage is implied.

## 2026-11-18 — Synthetic fixtures and UTC microsecond integration

- Reconciled PR #4 with main and incorporated the dependent PR #16 without
  rewriting history. Conflicting documentation retains current Rust status
  and the earlier fixture handoff.
- Windows `core.autocrlf=true` changed checked-out JSON to CRLF, causing
  the byte-for-byte generator check to fail. `.gitattributes` now fixes
  the synthetic v0 JSON fixtures to LF. A fresh Windows worktree passed
  all 6 fixture tests and the repository-local link check. The 7 additional
  microsecond tests passed on their original branch and are retained here.
- These are fabricated fixtures and do not establish scientific accuracy,
  event coverage, or the availability of a timezone adapter.

## 2026-11-18 — Windows cross-volume link containment

- A real Windows symlink from a temporary checkout on C: to a directory on
  D: was incorrectly accepted: `path.relative` returns an absolute path for
  different volumes. The checker now rejects that result before resolving it.
- Added a portable `path.win32` regression for a different drive, an outside
  sibling and a valid descendant. All 17 Node tests pass on Windows, the
  checker passes on this checkout, and the real C:-to-D: symlink probe now
  rejects the outside target. This is an offline checker change only.

This is the shared state for agents. Add a dated brief entry **in each working draft PR**, link issues and PRs, and update the roadmap only when completed. Avoid duplicate PRs by checking GitHub before starting.

## 2026-11-10 — P0.1 synthetic fixture contract (in review)

- **Issue/PR/branch:** [#1](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/1) / [draft PR #4](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/4) / `feat/p0-1-synthetic-fixtures`.
- **Facts:** seven test-only fabricated fixtures (five valid, two deliberately invalid), no real astronomical dataset, no production DB access.
- **Files:** `tools/generate-synthetic-fixtures.mjs`, `test/fixtures/schema-v0.json`, `test/fixtures/v0/*.json`, `test/fixtures/README.md`, `test/synthetic-fixtures.test.mjs`, roadmap and README.
- **Checks performed:** fetched the exact generator, test module and committed JSON via GitHub; executed six test callbacks against fetched contents using a V8 JavaScript harness: **6/6 PASS**. These checks exercise deterministic byte generation, validation of valid/invalid records, signed microsecond timestamps, lunar phases, retrograde ingress repetition and UTC instants at a DST transition.
- **Checks NOT RUN:** `node --test test/synthetic-fixtures.test.mjs` in a checked-out repository (local environment cannot access GitHub); Cargo checks (Rust workspace not implemented). GitHub Actions not used.
- **Remaining:** run the exact Node test command in a normal checkout before merging. No phase/body coverage claims or binary decoding yet.
- **Next smallest task:** issue #2 minimal Rust core/format workspace; #3 byte-level VSEPH golden header afterward. Do not mark P0.1 merged/done while PR #4 is draft.

## 2026-11-10 — Original PostgreSQL row-ID uniqueness enforced throughout experimental VSEPH-P0 (draft PR #5)

- **Existing draft branch:** `feat/p0-2-rust-workspace`, [PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5); owner-authorized CSV/binary dataset remains untouched on [PR #6](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/6). No redundant PR.
- **Bug fixed:** the indexed P0 reader previously accepted `source_id=0` and a repeated PostgreSQL row ID at a different event time (even when the block checksum was valid). `crates/events-p0/src/lib.rs` now rejects zero/repeated IDs in any individually decoded block and `P0Archive::verify_all()` checks **entire-family uniqueness** across all bodies and blocks. IDs may coincide between independent source families (separate original tables).
- **Tests committed, NOT RUN in Rust:** four new `golden_p0.rs` tests with synthetic checksum-valid compressed archives: zero source ID, duplicate in one block, duplicate in two blocks and duplicate across two bodies in one family. The last two are discoverable only with full validation, not necessarily a targeted query.
- **Independent Python oracle:** `tools/audit_p0_bytes.py` now enforces the same full-family rule. `tools/test_audit_p0_bytes.py` contains five new semantic tests (four rejected bad-ID patterns and one legal cross-family ID reuse), extending the actual suite to **13 tests**.
- **Actual execution:** exact GitHub-committed Python auditor `ca5b8afbe5de8c16deceacbf785d80a525eb44ec`, test script `f7f3afb3a19dd8cfb77f5d4f86fc81c0ca8c82f6`, and synthetic fixture `64f38ded0a336f0d2652e994bf87b8e16ce8d393` were reconstructed byte-for-byte and checked using `git hash-object`. Command `VSEPH_P0_PATH=/mnt/data/virgostars-events-20261110.vseph-p0 python -m unittest discover -s /mnt/data/vseph_verify_next/tools -p test_audit_p0_bytes.py -v`: **13/13 PASS**, including full real-data ID scan and all checksum-valid adversarial fixtures. Independent `python tools/audit_p0_bytes.py /mnt/data/virgostars-events-20261110.vseph-p0 --sha256 c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`: **761/761 blocks, 380,844/380,844 events**, sections `synod=70,554`, `motion=266,516`, `ingress=43,774`, **no zero or duplicate source IDs**, full archive digest matches.
- **Docs:** AGENTS.md, README, DEVELOPMENT, P0_BYTE_AUDIT, ROADMAP (P1.3 remains in progress), this log; no astronomy calculations or source data modified.
- **Not validated:** `cargo fmt`, `cargo clippy`, `cargo test`, `cargo build --release` and actual Rust/Python parity **NOT RUN**. The container lacks `cargo/rustc`; Rust distribution DNS lookup fails. These remain blockers to merge.
- **Next:** execute all four Cargo gates in a real Rust environment, run `p0-verify --sha256` on the assembled PR #6 file and compare Rust/Python block identity audits; preserve original source ID as an immutable key in future appended datasets.
- **No merge, deploy, GitHub Actions, production database access, new package publication or data-license selection.**

## 2026-11-10 — Scientific CSV ↔ VSEPH-P0 exact record-field parity (draft PR #5)

- **PR/branch:** existing [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`; dataset remains separate and unchanged on [draft PR #6](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/6). No new overlapping PR.
- **Implementation:** `tools/verify_csv_p0.py` (Python 3.10+ stdlib) loads the owner-authorized **normalized/headered** public `sinodi.csv`, `moto_pianeti.csv`, `ingresso_segni.csv` into disposable SQLite keyed by (family, body, original source row ID), then compares **every scientific field** against the actual decoded P0 record (timestamps as signed UTC microseconds, NULL/empty/variable synod phases, motion direction, zodiac sign). First executes independent block/header/file-hash auditor; requires exact CSV headers, detects duplicates, source-only/archive-only records and corrupted or modified values; no database write/network access.
- **Tests:** `tools/test_verify_csv_p0.py` 11 synthetic tests: exact event parity, year 0002 / negative POSIX time, altered ingress sign, motion direction, phase time, NULL↔[] change, missing or duplicate source row, corrupted P0 block, wrong expected SHA and wrong CSV headers.
- **Actual execution (repeated after final code fix):** **11/11 synthetic tests PASS**. Real owner-approved public normalized CSVs from the 2026-11-10 publication bundle compared with `virgostars-events-20261110.vseph-p0`: **380,844/380,844 records** identical field by field, **761 blocks**; exact counts **synod 70,554, motion 266,516, ingress 43,774**; archive SHA `c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`. All source tables and binary remain unchanged. Last authoring run uses a local API-compatible `audit_file` helper for initial framing verification; the combined draft checkout with the exact repo auditor must still be executed before merge.
- **GitHub identity:** committed code Git blob SHA-1 `29c481f16ecd08fcf7adcdc5090f5cad3984d7d3` and 11-test source `cab363f6a1849ac2cfb2b60484d39350bf9d3605` match the executed local bytes exactly.
- **Documentation:** `docs/CSV_P0_FIELD_PARITY.md` describes repeatable Windows/Linux steps, scientific limitations and instructions for contributors filling gaps; updated README, DEVELOPMENT, AGENTS and roadmap P1.3 (still in progress).
- **Not claimed:** scientific correctness, completeness of calendar intervals or automatic backfill. Rust `cargo fmt`, `clippy`, `test`, `build` and Rust/Python runtime parity **NOT RUN** (no Rust toolchain in the current environment). No GitHub Actions, production changes, merge, release or dataset-license decision.
- **Next:** rerun in temporary checkout joining PR #5+PR #6 with exact `tools/audit_p0_bytes.py`, run all Cargo gates on Rust-equipped machine, reconcile test results, and retain an immutable snapshot/digest when adding newly calculated events.

## 2026-11-10 — Local Rust gate runner with strict cross-language audit summary parity (draft PR #5)

- **PR / branch:** [#5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`, updated in place; no merge or new PR. PR #6 still contains the separate public dataset.
- **Code:** `tools/validate_rust.py` (Python 3.10+ stdlib, portable to Windows/Linux/macOS) provides deterministic, fail-fast execution of Cargo format, Clippy, all Rust tests and release build. Optional `--archive <path> --sha256 <digest>` additionally runs the independent Python full-block auditor and Rust `p0-verify` CLI on the **same immutable dataset** and enforces identical JSON `sha256/blocks/records/sections`, verified digest flag and `coverage_certified:false`. Never makes changes to Git branches, production services or scientific dataset; no GitHub Actions.
- **Tests:** new `tools/test_validate_rust.py` with 9 cases covering missing Cargo, required digest, absolute/relative archive paths, malformed/uppercase SHA-256, ordered gates, immediate stop after a simulated Clippy failure, independent dual audit invocation, JSON parity and refusal to accept a Rust CLI report without the verified-digest flag. A mocked Cargo is used only to test orchestration; **does not compile Rust**.
- **Execution verified:** `PYTHONPATH=/mnt/data/local_rust/tools python -m unittest discover -s /mnt/data/local_rust/tools -p test_validate_rust.py -v` → **9/9 PASS**. The executed scripts match their GitHub source blobs exactly (`validate_rust.py` git SHA-1 `a2945a108383ba17b896f612b4b18caed3890722`, `test_validate_rust.py` `15fbfc8e32a02c30b3d088f73c0bee56141d9614`). Running `python tools/validate_rust.py` in this environment fails with a clear Cargo-not-found message and nonzero exit, as intended.
- **Independent real dataset recheck:** `python -m unittest discover -s /mnt/data/local_rust/tools -p test_audit_p0_bytes.py -q` with `VSEPH_P0_PATH=/mnt/data/virgostars-events-20261110.vseph-p0` → **8/8 PASS**. Full Python audit against trusted digest `c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e` → **761 blocks / 380,844 events / all block hashes PASS**.
- **Still blocked:** `rustc` and `cargo` unavailable and cannot be fetched from external networks; Rust format, Clippy, tests, release build and Rust/Python runtime parity **NOT RUN**. Passing the new Python runner tests must not be represented as successful Rust compilation or full event-by-event scientific validation.
- **Docs:** `docs/LOCAL_RUST_CHECKS.md` with beginner-friendly Windows PowerShell and Unix instructions, and developer/agent README updates. No dataset/license changes, GitHub Actions, merge, deploy or release.

## 2026-11-10 — Whole-file SHA-256 verification and record-count overflow hardening (draft PR #5)

- **PR/branch:** [draft #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`; no competing PR, no merge or changes to the dataset in [PR #6](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/6).
- **Implementation:** `crates/events-p0/src/lib.rs` now uses checked addition across family totals (malformed header cannot cause unchecked `sum()` overflow); exposes `archive_sha256()` (bounded-memory streaming file digest) and `verify_archive_sha256(expected)` (strict lowercase 64-digit hex and full-file comparison). The SHA-256 helper is reused by `crates/events-p0/src/coverage.rs`; previously the policy adapter duplicated hashing logic.
- **CLI:** `crates/events-p0/src/bin/p0-verify.rs` accepts `--sha256 <trusted-manifest-digest>` and returns nonzero when it differs; JSON now includes the computed `sha256` and `sha256_checked_against_expected`. Without `--sha256`, the digest is informational only. Archive-wide block integrity checking remains `verify_all()`; neither form proves the dates have complete astronomical coverage.
- **Tests:** three **new Rust golden tests written, NOT RUN**: matching whole-file digest, CLI correct digest, wrong/malformed CLI digest. Existing Rust golden CLI test now checks JSON SHA fields. Documented in `docs/DEVELOPMENT.md`, `docs/P0_BYTE_AUDIT.md`, `docs/REVIEWED_COVERAGE_RUST.md`, `AGENTS.md`, `README.md`.
- **Executed evidence:** `VSEPH_P0_PATH=/mnt/data/virgostars-events-20261110.vseph-p0 python -m unittest discover -s /mnt/data/local_rust/tools -p test_audit_p0_bytes.py -v`: **8/8 PASS**; independent Python full-block auditor with trusted digest `c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`: **761/761 blocks, 380,844/380,844 records**, matching whole-file SHA-256. These validate Python and the actual dataset, not Rust runtime behavior.
- **Blocked verification:** no `rustc`/`cargo`; `curl https://static.rust-lang.org/...` fails DNS. Cargo fmt/clippy/test/release build **NOT RUN**. The new Rust code and CLI remain experimental, PR draft; do not merge as validated.
- **Next:** execute full Cargo gates in a Rust-equipped checkout, fix compile/format issues, run CLI with `--sha256` on the reassembled PR #6 dataset, then continue byte-level VSEPH v1 format work (issue #3). No Actions, deploy, release or source data changes.

## 2026-11-10 — Rust P0 exhaustive verification and CLI (draft PR #5)

- **PR/branch:** [#5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`; no new PR or merge.
- **Code:** `crates/events-p0/src/lib.rs` adds `P0AuditSummary` and `P0Archive::verify_all()`, processing each compressed block with exact decoded per-family counts, without interpreting data gaps as completeness. `crates/events-p0/src/bin/p0-verify.rs` provides an offline JSON-producing CLI with error exit code. No stable v1 format changes.
- **Tests added (Rust, NOT RUN):** four new `golden_p0.rs` cases: full synthetic archive counts, corrupt nonqueried block, successful CLI JSON, CLI failure on corrupt archive. The ignored real-snapshot test now reads all 761 compressed blocks / 380,844 records and verifies section totals in Rust when executed in a combined PR checkout. `tools/test_audit_p0_bytes.py` adds a matching independently executable Python test for corruption outside a targeted query.
- **Actual validation:** `VSEPH_P0_PATH=/mnt/data/virgostars-events-20261110.vseph-p0 python -m unittest discover -s /mnt/data/local_rust/tools -p test_audit_p0_bytes.py -v` → **8/8 PASS**. `python .../audit_p0_bytes.py .../virgostars-events-20261110.vseph-p0 --sha256 c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e` → **761 blocks and 380,844 events, SHA valid**. Independent Python test confirmed Mercury targeted query still succeeds with an unrelated ingress block corrupt, while full validation rejects the file.
- **Unverified:** no `cargo`/`rustc` installed. Attempted system package index refresh failed to complete in time. The new Rust methods and CLI have **NOT been compiled or executed**; no Rust/Python runtime parity claim is made. Continue to block merge until Cargo fmt, clippy, tests and release build pass.
- **Next:** run Cargo checks in a Rust-equipped checkout; fix any compile/style errors; compare Rust `verify_all()` against the Python reference and manifest; then continue VSEPH v1 and reviewed-coverage work. No CI Actions, deploy, data edits or merge.

## 2026-11-10 — Independent full-block P0 integrity audit (draft PR #5)

- **Existing PR/branch:** [#5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`; no competing PR and no changes to the separate public snapshot on PR #6.
- **Implementation:** `tools/audit_p0_bytes.py` independently decodes **all** P0 zlib blocks with strict limits and checks source ID varints, delta timestamps, phases, direction, sign, index ordering, header/section counts, block/file SHA-256; `tools/test_audit_p0_bytes.py` has 7 tests (one optional against real data). New `docs/P0_BYTE_AUDIT.md` includes reproducible commands and PowerShell instructions.
- **Verification really executed:** in a local mirror of the exact file tree, `VSEPH_P0_PATH=/mnt/data/virgostars-events-20261110.vseph-p0 python -m unittest discover -s tools -p test_audit_p0_bytes.py -v`: **7/7 PASS**, including malicious/truncated tests; `python tools/audit_p0_bytes.py /mnt/data/virgostars-events-20261110.vseph-p0 --sha256 c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`: **761 blocks / 380,844 records / all hashes PASS**; independently generated 1470-byte golden fixture **4 blocks / 8 events PASS**. Matched Git blobs of committed Python source with executed local files.
- **Toolchain limitations:** `rustc` and `cargo` were not found; GitHub clone DNS unavailable. **Cargo fmt, clippy, test, release build remain NOT RUN.** Python byte audit validates file framing, **not** the Rust reader's compilation, cross-language runtime parity, or astronomical completeness.
- **Next:** run Rust gates on a Rust-equipped checkout, compare actual Rust decoded events with Python reference against the full snapshot, improve the normative VSEPH v1 format, and preserve fail-closed reviewed coverage.
- **No merge, deploy, GitHub Actions, package publication, or dataset modification.**

## 2026-11-10 — Rust fail-closed state coverage policy (draft PR #5)

- **Task/branch/PR:** P0.6 preliminary Rust coverage semantics; `feat/p0-2-rust-workspace`, [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5). Existing PR #6 already contains the same experimental policy contract in Python and the scientific archive, so no competing PR created.
- **Implementation:** `crates/events-core/src/coverage.rs` shared `CoveragePolicy`, `ReviewedWindow`, `CoverageAssessment`; explicit family/body [start,end) windows, nonempty human reviewer/evidence, no overlap. `crates/events-p0/src/coverage.rs` loads the JSON `virgostars-reviewed-coverage/v0` policy, verifies SHA-256 of the entire archive, prevents a mutated binary from inheriting a verified policy, and exposes `CoverageAwareP0.sign_at` / `direction_at` with `UnknownCoverage`, `UnknownInitialState` and `Reviewed`.
- **Code/tests/docs:** 5 new core unit tests plus 7 P0 integration tests against the independently Python-generated P0 golden fixture; `docs/REVIEWED_COVERAGE_RUST.md` and this log. Tests cover pre-1970 moments, inclusive/exclusive bounds, previous-window state rejection, overlapping/invalid review metadata, independent motion/ingress coverage, wrong SHA, mutated archive and zero-window policy.
- **Actual validation executed:** `cd /mnt/data && python -m unittest -v test_vseph_prototype`: **6/6 PASS**. Inspected original local binary SHA-256 `c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`, file size 4,143,385 bytes, sections summing to 380,844, 761 blocks. A raw Moon ingress query for year 3000 returned its last **recorded** event in 2099; this demonstrates why fail-closed state classification is necessary.
- **Not run:** Rust `cargo fmt`, `cargo clippy`, `cargo test`, `cargo build` — the container has no Rust compiler and GitHub cannot be cloned via DNS. Tests are written, NOT executed; no Rust compilation or Rust/Python behavioral parity is claimed.
- **Known limitations:** policy contents are asserted by a reviewer, not independently proven by software. Real dataset policy on PR #6 still has zero approved intervals. Rehashing whole P0 file per covered query is correct but not optimized. Existing PR #5 is not merge-ready; PR #6 still separate; code and data licenses tracked separately.
- **Next:** run Cargo checks on a real Rust checkout, fix any compiler/clippy/format issues, exercise the 2026-11-10 zero-window policy against the actual archive, then finalize a stable VSEPH v1 reader. No deploy, merge, data modifications or GitHub Actions.

## 2026-11-10 — P0 binary decoder in Rust (draft PR #5)

- **Branch/PR:** feat/p0-2-rust-workspace / [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5). Existing PR reused; dataset and Python reference remain on separate PR #6.
- **Implementation:** new isolated crates/events-p0/ Rust crate with bounded VSEPH-P0 JSON-header/index parser, independently verified zlib blocks with SHA-256, varint decoder, exact i64 timestamps, source IDs, and recorded-event queries at/next/previous/between/synod_at.
- **Fixture:** independent Python-built 1470-byte, 8-event, four-block golden file; SHA-256 4b7dbe3171633402b76565df79a31066f58913b52b2839c735ea3e68cb413499; seven active Rust tests and one explicitly ignored real-snapshot integration test defined, NOT executed with Cargo.
- **Executed checks:** Python P0 reference reader verified all expected golden fixture records/query outcomes and integrity, and six existing Python synthetic tests passed. Real binary header shows 380,844 records, 761 indexed blocks, 4,143,385 bytes.
- **Not executed:** cargo fmt, cargo clippy, cargo test, cargo build; rustc/cargo unavailable. No Rust runtime parity or successful compilation is claimed.
- **Scientific boundary:** P0 reader produces recorded events only. The separate SHA-bound coverage policy in PR #6 is not yet ported to Rust; verified sign/direction state must not be inferred from the last record.
- **Next:** execute standard Cargo gates, correct compile/style issues, run ignored real-data integration test on combined checkout, then define stable VSEPH v1 format and move reviewed coverage semantics into Rust.
- **No merge, deployment, GitHub Actions, production changes or dataset modification.**

## 2026-11-10 — Indexed Rust queries and synod navigation (draft PR #5)

- **Existing PR / branch:** [#5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5), `feat/p0-2-rust-workspace`; extended rather than opening another Rust PR. PR #6 covers the Python experimental binary reader and SHA-bound coverage policy and remains separate.
- **Implementation:** new `crates/events-core/src/indexed.rs`, exposed from `lib.rs`. In-memory immutable grouped index; deterministic per-family/body ordering; reject same-series/same-instant duplicate input. Implement recorded-event `at`, strict `next`/`previous`, [start,end) `between`; `synod_at` returning a handle supporting `event`, `next`, `previous` and `next_recorded_start`.
- **Scientific safety:** these APIs explicitly return **recorded events, not proven sign/motion states**. No inference across missing periods. Production-grade coverage state requires reviewed windows tied to the dataset digest.
- **Tests added (not executed):** six new Rust unit tests and two external integration tests covering strict bounds, pre-epoch timestamp, empty/missing series, duplicate rejection, cross-family same-time, same-body synod navigation and gap awareness. Existing 13 tests unchanged.
- **Checks performed:** GitHub connector readback and structural checks (file presence, public re-export, test declarations). No Cargo toolchain on authoring container; `cargo fmt/clippy/test/build` **NOT RUN**, and no compilation claim made. Standard Cargo verification remains mandatory before merge.
- **Next:** run Cargo checks and fix any compile/style errors; freeze VSEPH v1 header/index (#3), implement file decoder, and move SHA-bound coverage semantics from Python into Rust before exposing verified states in bindings.
- **No merge, deploy, package release, data change or GitHub Actions**.

## 2026-11-10 — P0.2 Rust workspace (draft PR #5)

- **Issue / PR / branch:** [#2](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/2) / [draft PR #5](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/5) / `feat/p0-2-rust-workspace` (branch from `main`; no merge).
- **Existing work check:** [draft PR #4](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/4) already addresses P0.1 synthetic JS fixtures. P0.2 does not copy or publish them.
- **Implementation:** dependency-free Rust workspace; `virgostars-events-format` candidate magic probe only; `virgostars-events-core` strongly typed body/timestamp/sign/direction, synod phase order/null semantics, motion and ingress models; unified event enum. Format/parser indexing and actual `next()` remain out of scope.
- **Files:** `Cargo.toml`, `crates/events-core/{Cargo.toml,src/lib.rs,tests/public_api.rs}`, `crates/events-format/{Cargo.toml,src/lib.rs}`, `docs/DEVELOPMENT.md`, `AGENTS.md`, this log and roadmap.
- **Checks NOT RUN:** `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, `cargo build --workspace --release`; Cargo/rustc are absent from authoring environment. Test cases have been written but not executed.
- **Source verification:** GitHub file fetch/readback and manifest/source inspection performed; these are NOT a substitute for compilation.
- **Blockers:** no Rust toolchain in current environment; run standard checks before PR is eligible for review/merge.
- **Next step:** issue #3 byte-level VSEPH format/golden bytes after review, or iterate on any Cargo issues. Do not claim P0.2 complete, deploy or merge without verification and approval.

## 2026-11-10 — repository initialization

- **Baseline:** public repository empty; first README created, CPAL-1.0 licensing and project/agent docs initialized.
- **Implemented:** documentation only.
- **Not implemented:** Rust workspace, VSEPH parser/file, exporter, real dataset, JavaScript bindings, Python bindings, migration adapter or releases.
- **Checks available:** GitHub file/write verification and document review only. No runtime test suite exists yet; cargo, node, python tests **not run**.
- **Reported data baseline:** synods 70,554; motion 266,516; ingresses 43,774; total 380,844, not audited.
- **Seed GitHub issues:** [#1 — synthetic fixtures](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/1); [#2 — Rust workspace](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/2); [#3 — VSEPH format](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/3).
- **Next recommended task:** P0.1 synthetic fixture contract, then P0.2 minimal Rust workspace. Keep dataset unpublished pending owner choice of license.
- **Open question for maintainer:** what separate open-data license should govern published dataset binaries? Decision is required before first data release, **not** before local code work.

## 2026-11-15 — P1 local-day UTC/DST golden fixtures (issue #20)

- **Issue/PR/branch:** [#20](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/20), [PR #22](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/22), `agent/chat-8f2d9c4a/20-dst-local-day-goldens`, base `main`; agent session `chat-8f2d9c4a`.
- **Scope:** `test/fixtures/local-day-utc-boundaries.json` (seven independently sourced UTC intervals), `test/local-day-utc-boundaries.test.mjs` (eight offline deterministic tests), and concise updates to the proposed API/validation contracts.
- **Evidence:** Independently calculated each bound with Python 3 `zoneinfo` and the environment's system IANA timezone database: Europe/Rome spring-forward 2026-03-29 is 82,800 seconds; fall-back 2026-10-25 is 90,000 seconds. Source data are *calendar-time fixtures only*, not released astronomical events or a new timezone algorithm.
- **Executed:** Node.js v22.16.0 local mirror: `node --check test/local-day-utc-boundaries.test.mjs` **PASS**; `node --test test/local-day-utc-boundaries.test.mjs` **8 passed, 0 failed**. Test logic and seven fixture records were copied into the GitHub branch via the GitHub connector. A full checkout command was **not** run; independent review remains required.
- **Risk/blocker:** UTC bounds reflect current 2026 IANA rules and may need refresh if jurisdictional policies change. No `onDate` implementation, VSEPH dataset, native Rust engine, event query parity or production integration is claimed.
- **Next:** independent exact-head reviewer validates source/fixture readback; a future actual `onDate` adapter must be tested against these golden values; owner decides integration.

## 2026-11-15 — offline Markdown link validator (agent chat-78b40c6e)

- **Issue/PR/branch:** [issue #17](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/17), [draft PR #18](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/18), `agent/chat-78b40c6e/17-check-markdown-links` → `main`.
- **Facts observed:** Gate A in [VALIDATION.md](VALIDATION.md) requires consistent local links; `main` has no dedicated offline Markdown-link checker (checked before implementing). No network or source dataset access needed.
- **Code/tests:** Added `tools/check-local-markdown-links.mjs` (root/doc tree, local references, missing targets, line numbers) and `test/doc-links.test.mjs` (seven isolated synthetic fixture cases). No astronomical or VSEPH-format changes.
- **Executed locally:** Node.js `v22.16.0`; `node --test test/doc-links.test.mjs` → 7 passed, 0 failed; `node tools/check-local-markdown-links.mjs` → exit 0, `Repository-local Markdown links: OK`. Both ran against a **self-contained local mirror of the new files**, not a complete GitHub repository checkout. The latter result does **not** establish that all existing repository documentation links are valid.
- **Additional verification (2026-11-15, session chat-78b40c6e):** locally re-ran `node --check tools/check-local-markdown-links.mjs`, `node --check test/doc-links.test.mjs`, `node --test test/doc-links.test.mjs` (7 passed, 0 failed) and `node tools/check-local-markdown-links.mjs` (exit 0) on the self-contained mirror. Independently fetched the PR-head GitHub tree and all **17** root/docs Markdown files, checked resolved local target paths against that tree: **zero missing targets detected**. This was a separate remote tree/content audit, **not** the CLI against a complete checkout.
- **Not run:** CLI across the complete repository checkout (outbound GitHub host unavailable in local container); no Rust, GitHub Actions or cross-language checks.
- **Risks and next:** This is not a CommonMark AST/fragment validator. In a full checkout of draft PR #18, rerun both Node commands and fix any reported links before final review. No merge or deploy.

### 2026-11-15 — reviewer-requested quoted/indented code regression fix

- **Reviewer finding:** Independent PR #18 review at head `2718d0527e6e803fc63ffeb1445a6d8e8f25ea2d` reported `AGENT-REVIEW ... verdict=changes`: the existing scanner treats Markdown links in blockquoted fenced code and 4-space-indented code as real references.
- **Change on the same agent-owned branch:** `stripBlockquoteMarkers` now normalizes `> ` containers before fence parsing, tracks fence-container depth, and skips 4+-space or tab-indented code lines while preserving real links and original file line numbers. No new dependencies or astronomical behavior. Three focused regressions added to `test/doc-links.test.mjs` (now **10 authored test cases**).
- **Post-fix exact-blob validation:** Recreated the **complete committed** `tools/check-local-markdown-links.mjs` and `test/doc-links.test.mjs` in an isolated local mirror; `git hash-object` outputs **`233cb86eab4cd23a283ba57fc66e7785b2f198ac`** and **`13a726bda03ac5aa26995090c8b312f4152b0a11`**, matching the GitHub blob SHAs on this PR. On Node v22.16.0, `node --check` on both exact files **passed**, `node --test test/doc-links.test.mjs` **10/10 passed, 0 failed** (including CLI exit-code fixtures), and `node tools/check-local-markdown-links.mjs` **exited 0** on the two-file mirror.
- **Post-fix remote repository audit:** Independently fetched the latest PR-head tree and all **17** root/`docs/**` Markdown files via GitHub. The updated quoted-fence/indented-code parsing and tree-path audit examined **38** relative link targets and found **0** missing targets. This is a tree/content link audit, **not** execution of the CLI on the complete checkout.
- **Still not run:** Full-checkout `node tools/check-local-markdown-links.mjs` or real symlink-target checks; the local execution container cannot resolve GitHub. The previous independent `verdict=changes` applies only to the prior commit, and a fresh independent review is still needed.
- **Separate follow-up:** [issue #19](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/19) tracks symlink-escape hardening, which is intentionally not bundled in this small quoted-code regression fix. No data, production, workflow, release or merge changes.

### 2026-11-15 — security follow-up for symlink escapes (#19)

- **Issue/review:** [#19](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/19) and independent `AGENT-REVIEW verdict=changes` at historical PR #18 heads `ed03b3253d7eabdb3c5bce6e035db7f67e65d302` and `3ebd9edea662ae0d373246d7be61fb80b430df17` identified a lexical-root/symlink traversal bypass. The owner of this same PR/issue-17 claim implemented the correction on the already-owned feature branch, avoiding a competing feature branch.
- **Files:** `tools/check-local-markdown-links.mjs` now canonicalizes the repo root and each existing target through `realpath`, rejects any resolved target outside the canonical root, fails closed on dangling/looped links, and prevents following a `docs` root symlink that escapes the checkout or dangles. Markdown scanning still skips nested directory symlinks; ordinary in-repo file/directory link targets and compatible internal symlinks are valid. `test/doc-links.test.mjs` adds six synthetic offline cases (16 total), including Windows privilege-aware skipping and a separate dangling-`docs`-root regression.
- **Exact-blob test evidence:** Recreated the complete committed checker and test files in `/mnt/data/vseph_agent17`. Local `git hash-object` results for them: `3b5d68479608ffa588c66ae3de192a7df6cb6cd8` and `c3b5a3c76500c0ea52775e5404e6ffdbff1dcb8e`, **both identical to the corresponding GitHub content SHA** on this PR. Node v22.16.0: `node --check` on each full file passed, `node --test test/doc-links.test.mjs` **16 passed, 0 failed, 0 skipped** (Linux, including file/directory symlinks and CLI nonzero), `node tools/check-local-markdown-links.mjs` exited 0 on the isolated two-file mirror.
- **Limits:** No real out-of-repository attack was observed in checked-in documentation; synthetic fixture tests demonstrate fail-closed resolution only. This checker is not an OS sandbox against concurrent hostile filesystem mutation or a full CommonMark parser. The CLI has **not** been executed against a complete GitHub checkout (local container cannot resolve GitHub DNS); prior GitHub tree audit saw 17 Markdown files/38 local links but did not perform a real filesystem symlink walk. GitHub Actions, astronomical code/data, production and deployment remain untouched.
- **Next:** Request independent exact-head review of [PR #18](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/18); owner handles integration of this code PR under the fleet's docs-only merge restriction.

## Template for future entries

### YYYY-MM-DD — <short task>
- **Issue/PR/branch:**
- **Facts observed / exact source:**
- **Code/docs/fixtures changed:**
- **Commands run and results (or not run):**
- **Unresolved risks / blockers:**
- **Next smallest safe task:**

## 2026-11-15 — fixed non-hour IANA and 30-minute DST local-day fixtures (agent chat-7b2d91ea)

- **Issue/branch:** [#23](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/23), [PR #26](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/26), `agent/chat-7b2d91ea/23-nonhour-local-days` → `main`; independent review pending.
- **Facts:** `docs/API_CONTRACTS.md` proposes half-open UTC intervals for local `onDate` queries, but `main` has no callable `onDate` implementation. Existing parallel PR #22 covers Rome 23/25-hour days; this work does not touch its files.
- **Added:** `test/fixtures/non-hour-zone-local-days.json` (five independent reference cases: Kathmandu, two Chatham dates, Lord Howe autumn/spring), `test/non-hour-zone-local-days.test.mjs` (nine deterministic Node golden/mutation checks), and this validation documentation.
- **Executed:** Python 3 `zoneinfo` independently checked all five specified zone/day UTC intervals on 2026-11-15. On Node.js v22.16.0, `node --check test/non-hour-zone-local-days.test.mjs` → exit 0; `node --test test/non-hour-zone-local-days.test.mjs` → **9 passed, 0 failed, exit 0** in an isolated exact-blob mirror. Exact Git blob IDs: test `ad1e23558873edbd5d550d4c56a1133f594909c3`; fixture `4e8a6b8bcef7c188e9182b0040381ec786d7130e`.
- **Not run:** full repo/npm/Cargo tests; actual runtime `onDate` (not implemented), device, database or production checks.
- **Next:** independent PR review, then compare eventual timezone wrapper outputs against these fixed references; never derive the test oracle using the same wrapper.

## 2026-11-15 — synthetic onDate microsecond membership around Rome DST

- **Issue / branch:** [#24](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/24) · `agent/chat-c4d91e7a/24-rome-dst-microsecond-membership` · session `chat-c4d91e7a`; draft PR linked in issue/PR once opened.
- **Source facts:** [API contract](API_CONTRACTS.md) defines `onDate` on a local IANA calendar date as a UTC half-open range. Separate [PR #22](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/22) provides independent Europe/Rome 2026 UTC bounds. No real `onDate` adapter is shipped on `main` in this work.
- **Changed:** new synthetic `test/fixtures/local-day-event-membership.json` (20 invented motion/ingress instants across 6 local dates), `test/local-day-event-membership.test.mjs` (9 Node tests), and this validation/work log. Checks include inclusive starts, exclusive ends, adjacent-day uniqueness, 23h/25h intervals, exact ±1 µs neighbors and malformed fixture rejection; timestamps are represented with integer `BigInt` microseconds.
- **Executed on Node.js v22.16.0:** `node --check test/local-day-event-membership.test.mjs` **passed**; `node --test test/local-day-event-membership.test.mjs` **9 passed, 0 failed** in an isolated local directory. Exact Git blob SHAs of fixture and test were compared against the GitHub branch. **Not run:** complete repository test suite, Cargo/Rust, WASM/Python, an actual `onDate` wrapper or any real/private dataset.
- **Open risks:** historic/future IANA timezone rules may change; tzdb version was not pinned. Same-instant cross-family event ordering remains a separate contract decision and is intentionally omitted from this fixture. Reconcile shared docs with PR #22 before any integration.
- **Next:** execute the real adapter on the fixture when its UTC-range/IANA wrapper exists, compare IDs exactly and rerun native cross-language acceptance tests. No dataset license, merge, publication, GitHub Actions or production deployment here.

### 2026-11-14 — Pre-install Python wheel data-exclusion gate (draft PR #5)

Introduced `tools/wheel_contents_policy.py` and 8 standalone unit methods. Before creating a venv or calling pip, the offline prebuilt-wheel verifier checks ZIP integrity/path safety, a single dist-info envelope, per-member and total size limits, symbolic links and known owner-dataset filenames/directories. The wheel verifier's mocked-test fixtures are now real minimal ZIP wheels and include fail-before-venv regression. **Local Python 3.13.5 standalone guard tests: 8/8 PASS**; full repository source/native test suites, real Cargo build, installed-wheel 51 tests, owner CSV/P0 parity and release were **not executed**. This does not authorize redistribution or certify absence of disguised data.

### 2026-11-14 — Python wheel ZIP header and resource-budget hardening (draft PR #5)

Extended the pre-install wheel integrity checker with four regressions: reject `.csv.gz`/`.p0.zst` and related compressed data suffixes, sniff the raw 8-byte `VSEPH-P0` signature despite a benign filename, cap wheel ZIP member count and expansion ratio to prevent resource-exhaustion during installation. **12/12 isolated Python 3.13 unit tests PASS; bytecode compilation of both changed files PASS**. This is only wheel packaging validation: no Rust/Cargo build, installed 51-case native suite, real scientific-data verification, license approval, release, or merge. ZIP-inside-ZIP and opaque disguised datasets are not certified absent.

### 2026-11-14 — Fail-closed Rust/Python phase-window consistency (draft PR #5)

The Python facade now checks that any **known Rust-derived stage** is still current **before its next original recorded threshold**. A matching `started_at_us` alone was insufficient: e.g. a stale `R2` after the original `R3` boundary could be silently accepted. The wire verifier now receives the requested UTC microsecond instant and rejects expired stage labels at equality and after a threshold. The classifying algorithm is **still exclusively Rust**; this check only validates the claimed stage's recorded temporal window. Extended an existing Python API test method with 5 stale cases plus an inclusive boundary case, correcting the earlier stale-D1 acceptance fixture; mandatory test-method totals remain **42 Python source / 51 installed native**. Six local isolated Python 3.13.5 phase-window tests passed against a mirrored verifier function; exact complete checkout and Cargo/native tests have **not** been run.

### 2026-11-14 — Native unknown-phase reason cross-check (draft PR #5)

Added `python/virgostars_events/_unknown_status.py` to fail closed when Rust reports a phase as unknown for a reason inconsistent with original recorded metadata: `NULL` vs incomplete extras, supported vs unsupported body, open-ended cycle with a known next anchor, Moon discontinuity without a next anchor/three phases, or out-of-cycle codes that cannot arise from the validated public `get_synods_at(X)` query. The Python layer **does not infer astronomical phases or coverage**; Rust remains the only classifier. The existing 18-method API test module gained six mocked native-response mutations (test method count unchanged) and the new `tools/test_unknown_stage_reason.py` adds nine small focused tests. **Executed locally:** exactly matching Git blob helper and regression files, Python stdlib `unittest` **9/9 PASS**, plus `py_compile` both files. Full existing 42-case Python source gate, 51-case installed native wheel acceptance, Cargo build and owner CSV/P0 data parity **not executed**. Draft PR #5 only, no merge/Actions/release.

### 2026-11-14 — Unknown-stage temporal provenance hardening (draft PR #5)

Expanded the read-only Python native-wire guard to reject a claimed `unknown_open_ended_cycle` before the last recorded phase threshold, `unknown_discontinuous_moon_anchors` unless the next recorded Moon anchor is **strictly over 45 days** later (and after the third threshold), and `unknown_invalid_cycle_bounds` unless the third recorded phase reaches or crosses the known next anchor. That 45-day heuristic mirrors the provisional Rust source and does **not** attest scientific completeness or fill gaps. Updated the Python phase verifier to pass its already checked current anchor and query instant; expanded one existing API method with four rejection and three acceptance scenarios, without introducing more API test methods. **Actually executed locally on Python 3.13.5:** `PYTHONPATH=python python -m unittest discover -s tools -p test_unknown_stage_reason.py -v` **15/15 PASS** and bytecode compilation of the exactly Git-SHA-matching two changed helper/test files PASS. **Not run:** 42-case exact source suite, Cargo/rustc, 51-case installed native-wheel gate and owner-scientific CSV/P0 parity. No merge, GitHub Actions, dataset mutation or publication.


### 2026-11-14 — Recorded last-stage and next-anchor wire integrity (draft PR #5)

Rust only reports a known fourth recorded synod stage when a later recorded cycle anchor exists; for the Moon, a recorded gap >45 days also makes the last stage scientifically unverified. Previously, the Python wire guard checked the claimed stage start and its next phase threshold but did not reject a fabricated D4/CAL2 with **no next anchor**, a CAL2 inside a year-long Moon gap, or an early code whose third original phase reaches/passes its next anchor. The validator now rejects those internal transport inconsistencies, without independently computing astronomy or reclassifying any valid unknown stage. Added 10 standalone synthetic regression methods and additional mocked API cases; the existing 18 API test methods remain. **Actually run in local Python 3.13:** `PYTHONPATH=python python -m unittest discover -s tools -p test_native_final_stage.py -v` — **10/10 PASS**; local gate source and test Git object hashes matched the blobs staged for PR #5 (`de472831`, `a506a3b2`). **Not executed:** full 42 source suite, 51 installed native-wheel tests, Cargo fmt/clippy/build, scientific CSV/P0 parity. No merge, release, GitHub Actions or dataset mutation.


### 2026-11-14 — Pre-install wheel distribution and version identity gate (draft PR #5)

Added `tools/wheel_identity.py` (stdlib-only) and integrated it into the existing `inspect_wheel_contents()` stage used by the clean offline wheel verifier. Before pip, it rejects wheel filenames that do not identify **virgostars_event_ephemeris**, wheel `.dist-info` directory mismatch, unsupported `Wheel-Version`, missing/duplicate Name/Version metadata headers, metadata names or versions mismatching the filename, and oversized metadata (over 256 KiB). Adjusted the synthetic wheel fixture to include required `Version`, and authored a regression rejecting an unrelated METADATA Name **before venv creation**. **Executed locally** in Python 3.13.5: `python -m unittest discover -s tools -p test_wheel_identity.py -v` **9/9 PASS** and `python -m compileall -q tools` PASS. Local test/helper source hashes matched their Git blob hashes; full wheel verifier test module and installed native wheel were **not** executed. Cargo/rustc unavailable; full 42-case Python source suite, 51-case installed native gate and scientific owner dataset parity still pending. No merge, Actions, release or data changes.


### 2026-11-14 — Reject ZIP regular-file versus implicit-directory collisions (draft PR #5)

Read the latest PR #5 head and independently reproduced a Win32 device-name regex bug in a matching local source copy (23 tests with 6 failing subcases); another agent fixed that exact regex and added regression coverage before this update was committed, so no duplicate fix was pushed. Identified a different remaining ZIP hazard: distinct entry names can still overlap when one regular file is a parent directory of another ZIP entry, in either order or with Windows case folding. Added `portable_files` and `portable_directories` sets (including implicit parents) to the pre-install `tools/wheel_contents_policy.py` validator and an order/case/valid-directory regression in `tools/test_wheel_contents_policy.py`. **Actually executed on Python 3.13 using Git-blob-matching source and tests:** `python -m unittest discover -s tools -p 'test_wheel*.py' -v`: **25/25 PASS**, and `python -m compileall -q tools` PASS. The exact modified policy/test Git object SHAs were verified before committing. **Not executed:** Cargo/rustc, the full source 42-test gate, prebuilt wheel install and 51 native acceptance cases, original CSV/P0 parity. No merge, dataset edits, Actions or release.


### 2026-11-14 — Rust/Python Moon coverage warning consistency (draft PR #5)

The existing Python wrapper only checked that every record claimed unreviewed coverage and included `no_reviewed_coverage_policy`; it could still display **missing** `moon_recorded_cycle_gap_over_45_days` despite a recorded Moon gap >45 days or display a **fabricated** Moon gap on another body. Added a small source-only `_coverage_wire.py` validator mirroring Rust's exact **strictly greater than 45 days** recorded-anchor condition; also rejects malformed, duplicate or non-string warning codes while permitting unique extra warning strings. Updated the facade and an existing API test method (retained 18 total API methods) with long-gap acceptance/rejection, planet spoofing, duplicate and malformed warnings. Created 12 synthetic focused tests in `tools/test_native_coverage_wire.py`; **all 12 executed PASS** on Python 3.13.5, and both test/helper bytecode compilation PASS. Both tested sources have Git blob hashes matching created blobs (`9c3066d`, `cac831d`). This is **not** a calculation of missing new moons or scientific coverage certification. Full 42-case Python source gate, 51-case native installed wheel, Rust/Cargo and authorized real scientific CSV/P0 parity have **not** been run. No merge, GitHub Actions, or dataset changes.


### 2026-11-14 — First Python wheel: reject unready Cargo/PyO3 environments before tests (draft PR #5)

Reviewed `pyproject.toml`, Rust binding manifest, `Cargo.lock`, existing `check_m0_build_env.py`, the build orchestrator and its required wheel preflight. **Confirmed blocker:** tracked `Cargo.lock` has no package sections for `pyo3`, `tempfile` or `virgostars-events-python` even though the binding manifest requires them. A `cargo --locked` build cannot yet succeed. The separate read-only checker already reports these issues, but the main builder previously launched the 42 source tests, P0 audit tests and wheel suite before recognizing its missing prerequisites. Connected the existing `check_m0_build_env.problems(ROOT)` at the start of `build_python_mvp.main`, fail-closed before invoking maturin, any test subprocess or creating a local wheel. Added a new mocked regression for stale-lock/missing-Cargo early failure; existing 17 mocked builder methods share a controlled no-issues readiness seam. Updated `validate_wheel_preflight.py` 17→18 method minimum and matching self-tests. **Actual execution:** four locally isolated Python simulations of this new decision flow **4/4 PASS**, bytecode compilation PASS. The full *exact repository* 18-method builder test module and 4-suite preflight **not run**; the simulations do not prove native-wheel readiness. Cargo/rustc unavailable locally, no genuine lockfile regeneration, 42-case source/51-case native acceptance, wheel installation or owner-scientific parity. **No merge, Github Actions, dataset changes or release.**

## 2026-11-14 — PR #14 integrated into mandatory 42-case Python source gate

- **Scope / branch:** Added the positive paired-Unicode and three negative surrogate wire mutations to the existing `test_response_is_json_serializable_and_new_moon_same_object` method in `python/tests/test_python_api.py`. `tools/validate_python_sources.py` already discovers this module, requiring exactly 18 tests; the method count remains 18 and the configured combined 18+8+16 source gate remains **42**. The standalone `test_native_json_unicode.py` remains as a focused five-case check.
- **Conflict resolution:** Read the latest upstream draft #5 and reconciled the branch using a two-parent Git commit with the latest Rust/Python source tree as the base; retained upstream additions to `test_python_api.py`, wheel-preflight gates and work log. Changed only four feature files relative to that upstream snapshot: `_wire.py`, `test_python_api.py`, `test_native_json_unicode.py`, `docs/WORK_LOG.md`. No force updates.
- **Actually executed (Python 3.13.5, exact GitHub-blob-matching helper and standalone test):** `PYTHONPATH=python python -m unittest discover -s python/tests -p test_native_json_unicode.py -v` → **5/5 PASS**; `python -m py_compile python/virgostars_events/_wire.py python/tests/test_native_json_unicode.py` → **PASS**. Separately ran one valid-escape and three mutated canonical JSON decode checks locally → **4/4 PASS**; these **do not** substitute for the full facade suite. Exact Git blob SHA verified: `_wire.py` `7bd9aa9a0fb5d2aa92b7eb26dd77742c4a6d6d17`, standalone test `c48f33e9bdfd3de00bad27576d47ed173b705754`.
- **Not executed / next:** run the full `python tools/validate_python_sources.py` **42-case** gate from a proper checkout, the native 51-case wheel suite and Cargo fmt/Clippy/test/release, and authorized original-data audit. Neither full Python gate nor scientific parity is claimed to pass. No dataset, astronomical core, GitHub Actions, main merge, deployment or release changes.
- **Review:** https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/14 (stacked draft against PR #5).

## 2026-11-14 — Reject lone Unicode surrogates in native synod JSON (stacked draft PR #14)

- **Task / PR:** Isolated transport-hardening patch on `fix/python-native-json-unicode-scalars-20261114`, stacked on Rust/Python draft PR #5 at base commit `471a7dafe7e7dbc9ff8a9287aed6cf6f657e2899`; review at https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/14. Does not claim pilot issue #13.
- **Reproduced defect:** Python `json.loads` accepts a lone `\\ud800` escaped surrogate in a nested synod response, even though it cannot be encoded as Unicode scalar UTF-8. The pre-fix source matched Git blob `f34f8c5ab8bf0b1de0cfe2489010f423eee09398`.
- **Fix:** `python/virgostars_events/_wire.py` now rejects any unpaired surrogate within JSON keys/values using a nonrecursive traversal, while retaining the strict duplicate-key and nonfinite-number parser. Adds `python/tests/test_native_json_unicode.py` for valid paired characters, invalid high/low surrogates, raw Python surrogate text, and previous guardrails.
- **Actually executed:** isolated Python `PYTHONPATH=python python3 -m unittest discover -s python/tests -p test_native_json_unicode.py -v` **5/5 PASS** and `python3 -m py_compile python/virgostars_events/_wire.py python/tests/test_native_json_unicode.py` **PASS**. Local mirror contained the exact source helper and test plus a stub package initializer, **not** the full repository checkout. GitHub byte identity confirmed by blob SHA-1: helper `7bd9aa9a0fb5d2aa92b7eb26dd77742c4a6d6d17`, test `c48f33e9bdfd3de00bad27576d47ed173b705754`.
- **Not run / blockers:** complete Python source suite, compiled PyO3 wheel and Rust Cargo checks, original owner data parity. `cargo`/`rustc` unavailable in local runtime; no scientific accuracy or release claim.
- **Next:** run full Python tests and native acceptance on a clean checkout; review and incorporate this stacked PR into #5 only after CI-equivalent checks. No production, dataset, GitHub Actions, merge or release changes.

## 2026-11-14 — Replace recursive new_moon JSON alias comparison (stacked draft PR #14)

- **Confirmed bug:** `same_json_value` recursively invoked itself on nested native JSON dictionaries and lists. On Python 3.13.5 with standard recursion limit 1000, two identical ~650-level nested structures raised `RecursionError` (reproduced with the previous algorithm). The helper is used to validate the Rust `new_moon` alias against the Moon record, before the Python facade projects the data.
- **Fix:** `python/virgostars_events/_wire.py` now compares pairs iteratively with an explicit stack; validates exact scalar types at every level and checks dictionary keys / list lengths. It continues rejecting `True` vs `1` and `1` vs `1.0`, preserves order-insensitive JSON objects, and handles deeply nested valid values without recursive Python calls.
- **Tests:** extended `python/tests/test_native_json_unicode.py` from 5 to **8** methods for type-exact nested aliases, equality through 700 list levels and unequal leaf after 700 dictionary levels; embedded deep/type assertions inside an existing `python/tests/test_python_api.py` method, keeping that mandatory suite's **18** declared methods. Source gate remains configured at **42** cases; this gate was **not run**.
- **Actually run:** CPython **3.13.5** `PYTHONPATH=. python -m unittest discover -s tests -p 'test_native_json_unicode.py' -v` **8/8 PASS** in an isolated directory with exact GitHub source blobs and stub package initializer; `python -m compileall -q virgostars_events/_wire.py tests/test_native_json_unicode.py` **PASS**. `git hash-object` matched GitHub blobs: `_wire.py` **bb0ae72b2dce2d677300cd98a638aeb3a6f3befe**, test **944ea650fd36728bd83531ed5ff513887debb8b6**.
- **Remaining:** full 42-case source gate, 51-case native wheel, Cargo fmt/Clippy/build/tests and original owner-data parity **not run**. No Rust algorithm/astronomy, dataset, packaging policy, GitHub Actions, release, deploy or main merge modified. Review: https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/14.

## 2026-11-14 — Fail closed on native JSON integers beyond Rust bounds (draft PR #14)

- **Scope:** Python-only strict transport hardening for the experimental P0 Rust-backed synod facade. Python `json.loads` ordinarily accepts arbitrary-precision JSON integer literals; Rust event transport uses `i64` timestamps and `u64` source identifiers. The `decode_native_json` parser now uses `parse_int=_bounded_json_int` and rejects any integer outside signed i64 minimum through unsigned u64 maximum. This does not infer astronomy or mutate archived events.
- **Boundaries:** exact signed minimum `-9223372036854775808` and unsigned maximum `18446744073709551615` preserved; lower/higher and very large decimal literals rejected without float conversion. Existing duplicate-key, surrogate and non-finite-number checks retained.
- **Code/tests:** `python/virgostars_events/_wire.py`, `python/tests/test_native_json_unicode.py` (8 → **9** methods), plus integer boundary checks inside an **existing** `python/tests/test_python_api.py` method so the mandatory 18-method API suite and 42-test source gate retain their configured counts.
- **Actually executed:** Python **3.13.5** `PYTHONPATH=. python -m unittest discover -s tests -p test_native_json_unicode.py -v` **9/9 PASS** in an isolated helper/test mirror; `python -m compileall -q virgostars_events/_wire.py tests/test_native_json_unicode.py` **PASS**. The tested local Git blobs match GitHub post-push: helper `6a8396b06b1947453ed5d07c3f0354754d91c5b1` and tests `b978b840cc4e0b08b4cd59d36660846369a3e03e`.
- **Not run:** complete 42-case Python source suite, compiled 51-case PyO3 wheel suite, Cargo fmt/Clippy/build/tests, authorized original CSV/P0 archive parity. GitHub direct clone unavailable from local runtime (DNS). A helper-only pass is not proof of full native acceptance or astronomical coverage.
- **Next:** execute complete Python source and native gates on a full checkout; inspect PR #5's latest updates before integration. No dataset changes, GitHub Actions, main merge, deployment or release. https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/14


## 2026-11-17 — Rust-first consumer and replaceable regeneration source ([draft PR #32](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/32))

- **Owner change:** prioritize one Rust native API for Desktop + Mobile; Python/WASM later. Add a development-only route to regenerate missing event intervals from existing backend astrology algorithms, using Swiss temporarily and VirgoStars-Ephemeris after validated parity.
- **Inspected source:** six routines from private `Cesare-ml/virgo-stars/backend/routines` plus helper dependencies `func.js`, `sinodi-func.js`, `ampolla-func.js`. Exact filenames, implementation caveats, stage map and source blob identities in [REGENERATION_PIPELINE.md](REGENERATION_PIPELINE.md). No private source or data copied into this public repository.
- **New crates:** `crates/events-rust` validates an independently trusted P0 digest, audits every block and exposes read-only Rust synod/event navigation for application consumers. `crates/events-generator` introduces a `LongitudeProvider` trait and bounded station/ingress candidate searches with synthetic tests. These candidates do **not** fill a real gap, assign source IDs or certify completeness.
- **Executable staging:** `vseph-generate-candidates` runs the two search modes against a separately deployed JSONL position provider. The process declares its ephemeris/version/frame/time scale/flags, and every sample must echo body/time. Output is unverified candidate brackets, never source IDs or auto-edited database records; no Swiss binaries or source are bundled.
- **Validation (Linux, Rust 1.90):** Cargo-generated `Cargo.lock` now contains the full workspace dependencies; `cargo test --locked --workspace`, `cargo clippy --locked --workspace --all-targets -- -D warnings` and `cargo build --locked --workspace --release` passed, as did targeted fmt for the two new crates. Two small pre-existing Rust source gates needed a bound temporary index and a type alias to compile cleanly under these checks. **Whole-workspace** `cargo fmt --all -- --check` still fails on pre-existing files; Windows/Android targets, original real-data parity and scientific acceptance of six generator families remain **NOT RUN**.
- **Next smallest task:** integrate a pinned native consumer in Desktop and Android, implement a separately licensed Swiss JSONL provider adapter with source/golden parity and adaptive scanning, then port synods/aspects/eclipses. No data modification, GitHub Actions, merge, release or production deployment.
## 2026-11-17 — Rust native consumer: authenticated private snapshot lifecycle (draft PR #32)

- **Scope restricted to `virgostars-event-ephemeris` Rust consumer:** the reader no longer depends on the original source path after opening. It first checks the trusted digest spelling and source framing, copies into a unique temporary private directory, re-opens and authenticates the **copied** bytes against the independently supplied SHA-256, then verifies all compressed blocks before returning the reader.
- Added `open_verified_in(source, trusted_sha256, private_cache_root)` for mobile/native sandboxes where the OS default temp directory may be inaccessible. The reader owns and deletes the temporary snapshot at drop; on bad digest/corruption the temporary directory is cleaned up. Do not use a public/untrusted cache folder or assume this protects against attackers already able to alter app-private files.
- **Linux Rust 1.90 checks:** `cargo test --locked --workspace` PASS (including six native consumer synthetic integration tests and one pre-existing ignored workspace test), `cargo clippy --locked --workspace --all-targets -- -D warnings` PASS; targeted rustfmt and whitespace check PASS. Snapshot integration tests demonstrate overwritten/deleted sources retain stable queries, bad hash never leaks staged files, designated cache is removed at drop, and concurrent read-only calls are `Send + Sync`.
- **Not claimed:** Windows/Android Tauri target test, owner dataset scientific parity, a malicious writable-cache threat model, or any regeneration of missing event data. No Desktop/Mobile/Swiss/provider-generator code, original archive, DB, GitHub Actions, merge or release changed in this follow-up.

## 2026-11-17 — Offline candidate gap-fill scripts (draft PR #32)

- **Owner request:** prepare scripts to calculate missing event intervals within **VirgoStars-Event-Ephemeris only**. Added Rust `gaps::detect_sparse_spans` and `vseph-fill-gaps` (`plan` or `calculate`) on an independently trusted, full-block-audited private P0 snapshot. Original source IDs are preserved as adjacent-anchor evidence only; uncertain window edges/no-record intervals are distinguished, not declared scientifically absent. A hard global sample budget and per-chunk scan limits prevent accidental century-scale expensive runs.
- **Candidate calculations:** existing station and sign-ingress detectors integrated into gap windows; Moon–Sun tropical longitude candidates added for new Moon, first quarter, full Moon, last quarter. Non-Moon synods and aspect/solar/lunar eclipse families are explicitly unsupported at this stage; no format/schema extension or existing data mutation.
- **Temporary Swiss bridge:** optional separately deployed Node JSON-lines adapter imports the original private `backend/services/astrology/func.js` (`swisseph` and `luxon` installed there) and reports source revision/module SHA; protocol v2 carries exact *decimal-string* UTC microseconds to avoid JS 2^53 rounding across millennia. The legacy backend quantizes to one-second UTC, not subsecond science. No Swiss code, kernels, backend files or private exports copied here.
- **Operator scripts:** `tools/compute-missing-intervals.ps1` supports bounded resumable batches (default max ten 1-year slices) including two known Moon source discontinuities and user-selected ingress windows; new UTF-8 JSON staging outputs are never overwritten. Actual Windows PowerShell execution, original Swiss/kernel dependency run, Moon historical parity, huge long-range ingress computation and scientific gap certification are **NOT RUN**. Linux synthetic Rust generator/CLI tests and Node bridge mock tests were executed; final gates recorded in the PR. No dataset DB writes, GitHub Actions, merge or release.

## 2026-11-17 — Independent staging provenance and structural review (draft PR #32)

- **Scope:** extended only `VirgoStars-Event-Ephemeris` regeneration tooling. Added Rust `vseph-review-candidates` with an independent `--sha256` trusted archive input, complete P0 authentication, exact recomputation of recorded source anchor intervals, strict staging/provider JSON schema, candidate-to-family/body/gap/precision checks and duplicate/order rejection. Source IDs in generated candidates are rejected, not synthesized.
- **Producer contract:** `vseph-fill-gaps` now emits explicit calculation settings (step, precision, chunk, max steps) so the separate auditor can reject candidate brackets wider than requested resolution. Windows `compute-missing-intervals.ps1` calls the independent Rust reviewer against its temporary file and moves it into staging only on success. Existing artifacts remain unmodified and skipped without re-review.
- **Scientific boundary:** review output always says `coverage_certified: false`, `astronomical_accuracy_verified: false`, `safe_to_import: false`; detects structural/provenance inconsistency, **not** missed crossings, source semantics, orbital truth or historical coverage. No archive records/DB/output IDs updated and no publication authorized.
- **Tests:** synthetic end-to-end reviewer tests exercise plan/calculation success, tampered anchor, forged source ID, oversized bracket, wrong family/provider frame and SHA mismatch. Run exact locked workspace tests, Clippy, release build and targeted fmt before promotion. Windows PowerShell and original source/Swiss real dataset must be validated independently; no GitHub Actions, main merge or release.

## 2026-11-17 — Optional second-provider numerical event crossing checks (draft PR #32)

- **Progress within Rust event library:** extended `vseph-review-candidates` with optional `--reference-provider-program`, using an independent JSONL v2 position process to check each candidate **at its bracket endpoints**. Stations must cross longitude-speed zero with the declared sense; ingresses must cross the expected adjacent tropical sign with the declared retrograde flag, including zodiac wrap; Moon phases must cross the declared Moon–Sun 0°/90°/180°/270° angle with locally advancing relative longitude. Reject same self-declared generator/reference identity; cap to 10,000 reviewed candidates; do not emit partial JSON if any check fails.
- **Windows operator workflow:** optional `-ReferenceProviderProgram` in `tools/compute-missing-intervals.ps1` enables numerical checking after structural verification and before a new staging JSON is retained. Explicit custom `-ProviderProgram` no longer incorrectly demands Swiss-specific backend environment variables, enabling future native VirgoStars-Ephemeris adapters. Existing files are not replaced or rechecked. No change to original archive, SQL, production apps or release assets.
- **Synthetic proof:** added E2E tests for agreeing/disagreeing second-provider ingress positions, wrong target sign, same identity, all four lunar phase targets and forged phase; added unit tests for both station directions and retrograde Pisces re-entry across 0° zodiac longitude. The test provider uses a *self-declared* different identity, not genuinely independent astronomy.
- **Limits:** this only checks bracket **consistency with the supplied provider**; it cannot prove the provider independent or correct, eliminate missed double-crossings, reconcile different ephemeris rounding or legacy synod grouping, or authorize scientific coverage. The review must continue to report `astronomical_accuracy_verified:false`, `reference_independence_scientifically_established:false` and `safe_to_import:false`. Real Swiss/DE441 cross-provider and original-source golden tests, Windows PowerShell execution, and approved owner dataset are **not run**.

## 2026-11-17 — Bounded half-step rescan against missed close-spaced event pairs (draft PR #32)

- **Generator advancement:** `vseph-fill-gaps --mode calculate --cadence-check half` now rescans every chunk with half the initial sample stride and compares the two ordered candidate lists (count, family/body, phase, ingress sign/retrograde or station direction, and midpoint within declared precision). A mismatch aborts **without partial JSON**. The combined original+fine scan steps are budgeted **before provider startup** under the existing hard one-million-step ceiling. Half-step must remain at least the requested event-bracket precision.
- **Regression:** a deterministic fake Mars longitude-speed profile has two station roots within a one-day interval, with positive speed at both day endpoints and negative speed at midday. A coarse daily scan silently returns zero, whereas half-day sampling detects two; the guarded CLI refuses to emit the misleading empty candidate set. Additional unit/integration checks cover a passing half-step ingress and budget failure before process launch. This is a sampling heuristic, **not exhaustive continuous-time analysis**.
- **Staging and operator script:** result includes `cadence_check` metadata; Rust structural reviewer strictly validates its schema and consistency while explicitly reporting `cadence_check_independently_recomputed:false`. PowerShell adds `-VerifyHalfStep`, distinct `_halfstep`/`_reference` filenames to prevent silently reusing weaker existing results, and continues preserving original files. No real data, source IDs, PostgreSQL, apps or release assets changed.
- **Outstanding:** actual Windows PowerShell run and independent Swiss/VirgoStars-Ephemeris parity/golden history validation remain **not performed**. No GitHub Actions, main merge or automatic import/release.

## 2026-11-17 — Adaptive midpoint risk scan for motion stations (draft PR #32)

- **Rust-only increment:** added `adaptive_station_scan` as an opt-in **heuristic quality gate** for offline motion station generation. With `--adaptive-station-depth 1..8`, each coarse segment gets a midpoint speed sample; suspect intervals showing a sign change or pronounced midpoint speed dip are recursively split, with existing zero-crossing bracketing applied to the leaves. Original uniformly sampled candidates and adaptive candidates must agree in count, direction and bracket-midpoint precision before any staging JSON is emitted. This does not alter the library's recorded-event reader.
- **Bounds:** `step_us / 2^depth >= precision_us` and `--max-steps` are required. Initial coarse and optional half-step grid work is budgeted before provider launch; all adaptive midpoint probes share the **remaining** budget across UTC chunks. On exhaustion or contradictory events the executable fails with **empty stdout**. These probe counts do not include every internal bracket-refinement sample; they must not be misreported as an absolute provider-evaluation ceiling.
- **Review and Windows:** output includes an explicitly uncertified `adaptive_station_check` with selected depth, probe/refinement/leaf counts and matched candidates. The separate structural reviewer validates only metadata/provenance, reporting `adaptive_station_check_independently_recomputed:false`. Windows PowerShell optionally passes `-AdaptiveStationDepth` for motion calculations and uses `_adaptiveN` filename isolation; the script has **not** been exercised on Windows.
- **Synthetic acceptance:** focused E2E tests cover a hidden pair of station roots, a smooth speed profile, no-stdout failure on too-small budget, and forged adaptive metadata rejection; Cargo workspace tests/Clippy/release build to be recorded at commit. Same-sign curves can conceal unprobed multiple roots: **no mathematical completeness, genuine Swiss/DE441 parity, astronomical coverage certification, automatic SQL import, PR merge or release**.

## 2026-11-17 — Adaptive tropical ingress/re-entry risk check (draft PR #32)

- **Rust-only extension:** `adaptive_ingress_scan` now probes longitude and instantaneous speed midpoints for intervals near a tropical 30° boundary, unexpected zodiac sign transition or motion reversal, and recursively brackets suspicious leaves with the existing ingress code. `vseph-fill-gaps --mode calculate --family ingresses --adaptive-ingress-depth 1..8` compares adaptive vs initial candidates, aborting on a count/sign/direction/precision disagreement without producing partial staging output. It shares the existing bounded, residual midpoint-probe budget; no reader API or source dataset changes.
- **Concrete regression:** synthetic Mars longitude 29° Aries at both ends of one day, with a short excursion to 31° Taurus at midday, creates a forward ingress and retrograde re-entry. Coarse daily samples see zero; the adaptive rescan finds both and refuses to stage a scientifically misleading empty result. Added passing normal-ingress, bounded budget and forged reviewer-metadata tests; this fixture does not establish real astronomical accuracy.
- **Review and operator script:** output can include `adaptive_ingress_check` (`zodiac_boundary_midpoint`, configured depth, probe/leaf counts, `coverage_certified:false`). The reviewer checks provenance and metadata only, and must report `adaptive_ingress_check_independently_recomputed:false`; PowerShell accepts `-AdaptiveIngressDepth` for ingress calculations and isolates files with `_ingressAdaptiveN`. Tests use deterministic fake Rust position executable, **not real Swiss**. Windows PowerShell integration has **not run**.
- **Limitations:** same-sign triple-sample curves may still hide very short sign excursions. This is **not a mathematical completeness proof, not an independent astronomical verification and not permission to import or replace source rows**. Real Swiss/DE441 golden checks, source parity, independently reviewed coverage, Windows target execution, release and PR merge remain outstanding.
- **Executed Linux gates:** `cargo fmt -p virgostars-events-generator`, `cargo test --locked --workspace --quiet` (all executed tests pass, 1 pre-existing ignored), `cargo clippy --locked --workspace --all-targets -- -D warnings`, and `cargo build --locked --workspace --release --quiet` all PASS under Rust 1.90. Additional synthetic unit test covers Pisces→Aries→Pisces wrap-around; CLI rejects an ingress-only flag used for motion calculation before provider startup.

## 2026-11-17 — Adaptive Moon phase-angle aliasing guard (draft PR #32)

- **Rust-only scientific risk check:** added optional `adaptive_lunar_scan` for `vseph-fill-gaps --mode calculate --family synods --body Moon --adaptive-lunar-depth 1..8`. The checker probes midpoint Moon–Sun relative angles/speeds, fails closed if either half advances ≥30°, if half advances disagree with the coarse 0–360° result (hidden revolution), or if a bounded instantaneous-speed estimate exceeds the safe 30° step threshold. Otherwise it selectively refines risk segments near 0°/90°/180°/270° quarter boundaries and compares generated bracket candidates with the original scan. Every midpoint probe consumes the same shared residual budget; no output is emitted on anomaly or exhaustion.
- **Regression boundary:** deliberately synthetic Moon longitude wrapping **two complete turns plus 10° during one day** makes the ordinary daily phase detector return zero while the new guard raises `AmbiguousLunarStep` without staging JSON. Additional normal 40-day Moon-quarter tests preserve the five generated bracket identities, shared-budget exhaustion and strict self-reported metadata validation. These are **not physically realistic lunar velocities** and do not validate real scientific coverage.
- **Workflow:** new uncertified `adaptive_lunar_check` staging metadata, reviewer reports `adaptive_lunar_check_independently_recomputed:false`, and PowerShell `-AdaptiveLunarDepth` creates separately named `_lunarAdaptiveN` outputs, with the existing independent structural review. No original P0/DB writes, source IDs, feature changes to the mobile/desktop reader, or Swiss code bundled.
- **Still blocked:** real Swiss/DE441 source parity, physical velocity and epoch verification, actual Windows PowerShell test, scientific proof of continuous-time coverage, releases/merge. This is a development-only heuristic; a full 360° alias between all checked samples can still escape detection if provider speeds are wrong, so **coverage_certified and safe_to_import remain false**.
- **Executed Linux/Rust 1.90 gates:** targeted `cargo fmt -p virgostars-events-generator`, `cargo test --locked --workspace --quiet`, `cargo clippy --locked --workspace --all-targets -- -D warnings` and `cargo build --locked --workspace --release --quiet` all PASS; the existing workspace still has 1 previously ignored test. Windows PowerShell, real Swiss and owner-data parity were **not** executed.

## 2026-11-17 — SHA-bound independent reference-event timestamp comparison (draft PR #32)

- **Scope:** extended the existing `vseph-review-candidates` read-only Rust reviewer with optional `--reference-events JSON --reference-events-sha256 TRUSTED_DIGEST [--reference-tolerance-us N]`. It hashes the entire independently supplied JSON before schema parsing (16 MiB cap), insists on exact family/body/window and **all authenticated sparse-span boundaries**, and compares all staged brackets one-to-one against ordered unique signed UTC microsecond reference instants with identical phase/direction/sign and gap index. Zero tolerance by default; optional tolerance must not exceed declared candidate bracket precision. Any missing/extra reference event, invalid field, wrong digest, wrong span/identity or outside-bracket timestamp exits with **no stdout**. Optional source ephemeris provider check remains independently usable.
- **Trust boundary:** the supplied reference file and its SHA are **operator-authored inputs**; the tool cannot establish reference software independence, reference completeness, signed scientific provenance or actual longitude accuracy. Output preserves `reference_events_scientifically_independent:false`, `astronomical_accuracy_verified:false`, `coverage_certified:false`, `safe_to_import:false`. Do not derive reference records from staging for actual validation (the synthetic tests do so only to exercise the checker). No automatic golden creation/import, and no change to owner archive, PostgreSQL, source IDs, reader crate or Windows batch script. CPAL attribution preserved.
- **Synthetic tests:** end-to-end checks use all three currently supported families (forward ingress, Moon quarter phases and two stations), digest mismatches, changed timestamps/signs, missing/extra events, false spans, invented keys, precision-cap refusal and exact accepted tolerance. These synthetic inputs do **not** validate real historical astronomy or source row semantics.
- **Executed Linux Rust 1.90 gates:** `cargo fmt -p virgostars-events-generator`, `cargo test --locked --workspace --quiet` (all executed tests pass; one pre-existing ignored), `cargo clippy --locked --workspace --all-targets -- -D warnings` and `cargo build --locked --workspace --release --quiet` all PASS. `Cargo.lock` updated by Cargo only to reflect the generator's existing-workspace `sha2` dependency; no new crate version. **Not executed:** trusted real source reference comparison, real Swiss/DE441 ephemeris runs, Windows PowerShell, Windows/Android apps, original CSV/P0 parity. Next task: obtain an owner-approved independent reference epoch list with pinned ephemeris/version/time-scale flags and run reviewed true-source comparisons; keep PR draft and G1 open.

## 2026-11-17 — Reference timestamp discrepancy metrics (draft PR #32)

- **Scope:** the optional SHA-bound golden-event reviewer now emits `reference_timestamp_tolerance_us`, `reference_max_abs_midpoint_offset_us`, `reference_max_outside_bracket_us` and `reference_events_requiring_tolerance`, measuring actual UTC microsecond offsets between independently supplied reference instants and staged candidate bracket geometry. Absolute midpoint offsets use the integer midpoint; outside-bracket excess counts accepted tolerance use. New fields are JSON null when no golden reference file is checked, not fabricated zero precision claims. The old `reference_event_timestamps_matched` and pass/fail fields remain backward compatible. No statistical uncertainty, scientific independence or astronomical accuracy is inferred from midpoint offsets.
- **Safety:** all differences computed using signed 128-bit intermediates; ref events still must pass the original one-to-one label/time/span/digest verification first. Failures continue to produce empty stdout. Tests verify zero offsets for synthetic midpoint fixtures across all three supported families, positive offsets for endpoint values and exactly one accepted 50-microsecond tolerance overshoot. Missing reference file yields null metrics. No real owner data, database edits, P0 changes, licensed provider integrations, release or merge.
- **Executed checks:** Rust 1.90 `cargo fmt -p virgostars-events-generator`, `cargo test --locked -p virgostars-events-generator --test review_cli --quiet` (16/16), `cargo test --locked --workspace --quiet` (all executed tests pass, 1 pre-existing ignored), `cargo clippy --locked --workspace --all-targets -- -D warnings` and `cargo build --locked --workspace --release --quiet` all PASS on Linux. **Not run:** real trusted Swiss/DE441 golden event parity, Windows PowerShell or Windows/Android app builds. G1 remains in progress and PR #32 remains draft.

## 2026-11-17 — Optional independent-provider full sparse-span rescan (draft PR #32)

- **Issue:** the independent longitude provider previously checked only the brackets found by the original scan. A producer could omit a crossing or return *zero* events for an entire sparse interval, and endpoint checks would not independently search it.
- **Implementation:** `vseph-review-candidates --reference-provider-program EXEC --reference-rescan-step-us N` now optionally rescans **every authenticated source sparse span** with a separately identified reference provider at a strictly finer scan step, even for an empty staged candidate list. It uses the same candidate generation implementations for motions, ingresses and Moon quarters, then compares all events one-to-one by span index, family label and microsecond bracket midpoint within the declared producer precision. Invalid steps, missing provider, zero spans, plan mode, same declared provider identity, mismatch or reference ambiguity **abort without JSON stdout**. Independent-reference provenance remains self-reported.
- **Bounds and visibility:** preflight caps the *aggregate* finer-grid scan at **100,000 steps** and refuses >10,000 discovered candidates; normal numerical bracket checks remain active for nonempty stage candidates. Report adds rescan performed/step/actual grid steps/matched candidate count/consistency; all `coverage_certified`, `astronomical_accuracy_verified` and `safe_to_import` claims remain **false**. The extra scan does not bound underlying root-refinement provider calls and is **not** proof of completeness between finite samples.
- **Synthetic regression:** end-to-end fixtures cover a normal forward ingress, all five Moon phase samples, hidden pairs of Mars station changes and forward/backward sign crossings that a one-day grid entirely misses, deliberately deleted candidates from otherwise valid staging, an empty matching rescan, step/budget/plan/provider failures and lack of partial review output. These are mathematical mock models, not Swiss/DE441, and different self-declared provider names do not prove independent kernels.
- **Validation:** Linux Rust 1.90 `cargo fmt -p virgostars-events-generator`, `cargo test --locked -p virgostars-events-generator --test review_cli --quiet` (**21/21 PASS**), `cargo test --locked --workspace --quiet` (all executed tests PASS, one pre-existing ignored), `cargo clippy --locked --workspace --all-targets -- -D warnings` and `cargo build --locked --workspace --release --quiet` all **PASS**. **Still pending:** trusted true-source independent ephemeris/golden comparisons, original CSV/P0 parity, Windows batch and Windows/Android app gates, scientific completeness and owner approval. No P0/source DB edits, imported data, Actions, merges, releases or deployment. Draft PR #32 stays stacked on draft #5.

## 2026-11-17 — Opt-in Windows orchestration for reference full-span rescan (draft PR #32)

- **Scope:** exposed `-ReferenceRescanStepHours N` in the existing resumable `tools/compute-missing-intervals.ps1` operator. It requires `-Mode calculate`, a separately installed/resolved `-ReferenceProviderProgram`, and a positive integer step strictly finer than `-StepHours`. An omitted option preserves previous behavior; a supplied 0, negative/equal/coarser step, plan mode or missing reference provider fails before starting the interval loop.
- **Artifact isolation:** append `_reference_rescanNh` to calculated staging filenames when enabled, preserving the existing no-overwrite/skip behavior for previous ordinary, reference-bracket-only, half-step and adaptive artifacts. The reviewer receives exact integer UTC microseconds and must return `reference_rescan_performed`, matched counts, proper step, bounded nonzero grid steps and correspondence flag alongside `safe_to_import:false`, `coverage_certified:false`, `astronomical_accuracy_verified:false` before the staged JSON is saved. Failure leaves no new final staging artifact (temporary review input is removed in `finally`).
- **Documentation:** expanded README and regeneration examples with an explicit 6-hour producer / 3-hour distinct reference rescan; ROADMAP keeps G0/G1 open. The reference's self-declared identity still does not prove scientific independence, and sampled grids cannot certify completeness; all staging remains unverified. No original archive, DB, source IDs, credentials, production deployment, GitHub Actions or release modified.
- **Validation and blocker:** source changes are PowerShell-only (plus docs); Linux Rust 1.90 `cargo fmt -p virgostars-events-generator -- --check`, `cargo test --locked --workspace --quiet` (all executed tests PASS, 1 pre-existing ignored), `cargo clippy --locked --workspace --all-targets -- -D warnings` and `cargo build --locked --workspace --release --quiet` all **PASS**. **PowerShell executable is not installed in this Linux workspace**; Windows PowerShell 5.1/7 parser and end-to-end script runtime are NOT tested. Next owner-side gate: run a bounded synthetic/approved test in Windows with distinct provider executables, verify successful `_reference_rescanNh` artifact and fail-closed behavior for mismatched scans, then independently examine real Swiss/DE441 golden events before any scientific approval. PR #32 stays draft, stacked on #5.

## 2026-11-17 — Optional trusted SHA-256 for reference provider executable (draft PR #32)

- **Trust boundary improved:** `vseph-review-candidates` now accepts optional `--reference-provider-sha256 TRUSTED_LOWERCASE_DIGEST` with `--reference-provider-program`. It rejects malformed/missing-program digests before process launch; for valid 64-lowercase-hex input it SHA-256 streams the **specified regular non-symlink executable file**, capped at 512 MiB, and rejects a mismatch **before starting the provider**, without emitting partial JSON. On successful comparison the reviewer emits `reference_provider_digest_authenticated:true` and `reference_provider_executable_sha256`; without an explicit pin the boolean is false and digest null. Other structural/endpoint/full-span/golden checks and experimental safety flags remain unchanged.
- **Windows operator integration:** `tools/compute-missing-intervals.ps1 -ReferenceProviderSha256` forwards the independently supplied hash, validates exact lowercase syntax and provider requirement, demands matching reviewer digest/report flags before saving and uses `_sha` plus its first 12 characters in the staging filename. A changed reference-file pin therefore cannot be accidentally skipped because an older unpinned/differently pinned report already exists. Added a native PowerShell `Get-FileHash` example and documented the requirement to lowercase the result.
- **Regression:** the existing standalone synthetic Rust mock provider is hashed and checked with a finer rescan; wrong digest, invalid/uppercase digest, missing provider and symlinked executable (Unix) all fail closed. Prior unpinned behavior remains opt-in and reports null/no authenticated executable. End-to-end Rust `review_cli`: **24/24 PASS**. Linux Rust 1.90 `cargo fmt -p virgostars-events-generator -- --check`, `cargo test --locked --workspace --quiet` (all runnable tests PASS, 1 pre-existing ignored), `cargo clippy --locked --workspace --all-targets -- -D warnings` and `cargo build --locked --workspace --release --quiet` all **PASS**; `git diff --check` pending commit.
- **Unverified limits:** the SHA only confirms local bytes *at check time*. It cannot authenticate wrapper dependencies/imports, dynamic libraries, NASA kernels, runtime flags, author signatures, genuine scientific independence, or prevent a file replacement between check and launch; no source data or astronomical accuracy can be certified. Real authorized Swiss/DE441 golden comparisons, original CSV/P0 parity, actual Windows PowerShell 5.1/7 syntax and end-to-end execution, mobile/desktop builds, source licensing and owner approval remain pending. No archive/DB write, source ID invention, GitHub Actions, merge, release or deployment; draft PR #32 stacked on #5.

## 2026-11-17 — Complete-checkout Python gate repair (stacked on PR #14)

- **Base and scope:** `fix/python-native-json-unicode-scalars-20261114` at `aede3f6`, stacked on draft PR #14 and draft PR #5; two test files only, plus this log. No Rust runtime, scientific dataset, archive encoding or public API changes.
- **Reproduced on a fresh full Git checkout, Python 3.12.14:** `python tools/validate_python_sources.py` initially failed with two assertions and two errors in the 18-method API suite. `python -m unittest discover -s tools -p 'test_*.py' -q` initially failed with twelve subtest errors in the CSV/P0 varint regression (251 test methods discovered, one optional skip).
- **Cause and fix:** the P0 parity fixture encoder shadowed the imported `verify_csv_p0.uvar` decoder, so canonical/invalid-varint tests called the wrong function. Renamed only the local encoder to `encode_uvar`. API fixtures were stale after stricter JSON integer, stage-reason and Moon gap-warning validation; retained the fail-closed production checks and corrected fixture status, coverage warnings and assertions of the earlier transport rejection layer. The fixed regression still verifies strict u64/i64 boundaries and exactly recorded Moon status/gap disclosures.
- **Full-checkout commands passed:** `python tools/validate_python_sources.py` **42/42 PASS** (18 API + 8 CLI + 16 CSV oracle); `python -m unittest discover -s tools -p 'test_*.py' -q` **251 tests OK, one skipped optional case**; `python tools/validate_p0_synthetic.py` **15/15 PASS**; `PYTHONPATH=python python -m unittest discover -s python/tests -p 'test_native_json_unicode.py' -q` **9/9 PASS**; `python -m compileall -q python/virgostars_events python/tests tools` **PASS**; `git diff --check` **PASS**. All run without authentic owner archive or native Rust extension.
- **Unverified:** this host has no `cargo`/`rustc`, so locked Rust fmt/Clippy/test/release, PyO3/maturin wheel installation and 51-case native acceptance are **not run**. The owner dataset's full CSV/P0 equality and astronomical coverage remain unverified here. One skipped tools case is not silently counted as a pass.
- **Next:** regenerate/review the known-stale `Cargo.lock` with Rust installed, run `python tools/validate_rust.py` and native wheel acceptance against an explicitly trusted local P0 archive; independently review this stacked PR before integrating the draft chain. No main merge, release, dataset edits, GitHub Actions or production changes.

## 2026-11-28 — Python distribution name and Windows wheel checks

The planned Python distribution is `vs-event-ephemeris`; `virgostars_events` remains the Python import. The future npm name is also `vs-event-ephemeris`, but no Node package is implemented by this change. Wheel metadata and isolated installed-wheel checks use the new distribution identity. On Windows, the wheel inspector now rejects ZIP names changed by host normalization, and synthetic ZIP fixtures preserve raw backslashes; the wheel-gate test also handles Windows path separators.

Windows validation: the wheel identity, wheel-content and wheel-gate unit suites passed 9, 16 and 12 tests respectively. A real local `maturin build --release --locked --offline` produced an abi3 Windows wheel, and `tools/verify_python_wheel.py` installed it offline in a fresh venv and passed 51/51 mandatory tests with no skips. The first attempt using the sandbox's default temporary path failed to launch the console executable; rerunning with a temporary directory under the worktree passed. No real owner dataset, scientific coverage validation, npm package or publication is included.

## 2026-11-28 — Rust dependency notices for Python candidates

Added a reproducible offline notice collector covering locked Cargo graphs for Windows x64, Linux x64, macOS x64 and macOS arm64, with the upstream license texts included in the Python package. Other targets require their own review. The wheel policy now rejects a package missing those notices or containing bytes that differ from the reviewed source. On Windows, `python tools/collect_rust_dependency_notices.py --check`, the 18 wheel-content tests and 12 wheel-verifier tests passed. A rebuilt Windows abi3 wheel included the notices and passed the complete isolated installed-wheel gate: 51/51 mandatory synthetic tests, no skips. No additional target build, real event-archive parity, event coverage certification or package publication was performed.

## 2026-11-28 — Locked Python source distribution candidate

Maturin's raw source archive retained the full workspace Cargo.lock while reducing the workspace; `pip wheel` failed under the required `--locked` setting. Added a local preparation tool which checks the original lockfile and third-party notices, safely extracts into a new temporary directory, asks Cargo to reduce the lockfile offline, and rejects changes to any retained registry dependency version, source, checksum or new dependency edge. It refuses bundled scientific data and never overwrites the destination. Python 3.12 and cached Cargo dependencies are required by the preparation tool.

Windows verification: `python -m unittest discover -s tools -p test_prepare_locked_sdist.py -q` passed 3 tests. `pip wheel --no-index --no-deps --no-build-isolation` built the prepared sdist offline, and `python tools/verify_python_wheel.py --wheel <rebuilt-wheel>` passed all 51 mandatory installed-native tests without skips. This exercises synthetic fixtures, not independent event accuracy or owner-data coverage; no package was published.

## 2026-11-28 — Experimental Python package metadata

Prepared a focused PyPI description for `vs-event-ephemeris` 0.1.0, explicitly describing the caller-provided P0 archive and unreviewed coverage, and identifying the tested Windows wheel. The package remains an experimental reader and does not compute new events or include an event dataset. Metadata no longer claims an OS-independent prebuilt wheel.

On Windows the prepared locked source archive built offline into a native abi3 wheel; the installed-wheel gate passed 51/51 mandatory tests and `twine check` passed for both artifacts. Independent `test_audit_p0_bytes.py` ran 15 synthetic cases successfully; its optional real-snapshot case was skipped because no archive was supplied. A focused review found length caps, checked offsets and integrity checks in P0 parsing, but this is not an independent security audit or scientific validation. Linux/macOS and real-data coverage remain unverified.

## 2026-11-28 — Source-distribution NOTICE gate

The initial PyPI upload accepted the Windows 0.1.0 wheel but rejected its source archive because metadata listed `NOTICE` while the archive omitted that file. Explicitly include `NOTICE` in maturin sdists and make the preparation gate reject missing or changed project notices alongside the dependency notices. Four preparation-tool tests pass, including missing and changed notices. A newly prepared archive contains the reviewed `NOTICE`; the initial rejected archive was never uploaded.

## 2026-11-28 — Experimental Node archive reader candidate

Added `bindings/event-node`, a Rust N-API transport around the existing P0 reader. Like the Python binding it requires an independently trusted archive SHA-256 and queries a private authenticated snapshot; no dataset is bundled. The Node interface accepts signed POSIX UTC microsecond bigint values and represents returned timestamps and source IDs as decimal strings. Results retain unreviewed coverage, missing phases and the Rust lunar continuity guard. It does not calculate aspects or certify completeness.

Windows x64 validation: offline locked release compilation and Clippy passed; `npm test` covered trusted SHA checks, closed readers, integer bounds, recorded synthetic anchors, phase boundaries, NULL/empty thresholds and source replacement; strict TypeScript compile passed. An assembled local tgz installed into an isolated npm consumer and returned the expected synthetic Moon phase. The package includes the CPAL license, project NOTICE and Rust dependency notices generated for the Windows graph, including a hash-pinned napi-rs upstream license. No Linux/macOS build, real archive parity, scientific coverage certification or npm publication is implied by these local results.

## 2026-11-29 — Node binding for recorded legacy aspects

Added the `LegacyAspectArchive` Node/TypeScript source interface over the same
Rust reader. It requires a trusted hash and explicit `assumeUtcPosix: true`,
uses bigint query bounds and decimal-string event times, preserves the
unreviewed-coverage flag and rejects over 10,000 matches rather than silently
truncating. Year 0000, canonical pairs, source immutability, invalid inputs
and size limits are covered by synthetic native tests. The reader does not
bundle source files or claim astronomical completeness.

Windows x64/Node 22: native release build, five Node tests (no skips), strict
TypeScript consumer compilation, locked offline Clippy, rustfmt check and
regenerated Windows dependency notices all passed. A locally assembled npm
candidate was installed offline in a clean project and queried source years
0001, 2026 and 2200. Every returned record matched the separately installed
Python binding for the same files and intervals: 1,991, 2,163 and 2,185 rows.
This is same-Rust-core transport parity, not independent scientific validation.
No npm publication or other platform build was performed.

## 2026-11-29 — Python binding for recorded legacy aspects

Added an experimental `LegacyAspectArchive` Python facade over the existing
Rust reader, with explicit `assume_utc_posix=True`, trusted SHA-256, integer
microsecond intervals, optional pair/type filters, no silent truncation beyond
10,000 events, lifecycle methods and unreviewed coverage metadata. The integer
interface can represent astronomical year 0000 without Python `datetime`.
No data or new package version is published; the existing PyPI 0.1.0 does not
include this interface. The installed-wheel gate now requires six additional
native aspect tests, for **57 mandatory tests** in total.

Windows/Python 3.12: locally built a locked offline abi3 wheel with maturin
1.9.6, installed it in a clean venv and passed all 57 mandatory tests with no
skips via `tools/verify_python_wheel.py`. A separate local installation checked
the real 0001, 2026 and 2200 source files against trusted digests and prior
inventoried in-year counts. `cargo test --locked --offline --workspace --quiet`
passed with three optional owner-data tests ignored; `cargo clippy --locked
--offline --workspace --all-targets -- -D warnings` and the dependency-notice
collector `--check` passed. These checks validate transport and recorded-source
parity, not time-scale provenance, scientific completeness or astronomy.

## 2026-11-29 — Experimental Rust reader for legacy aspect JSON

Added `legacy_aspects::LegacyAspectArchive` to the existing Rust consumer. It
reads one explicit local JSON file, verifies the caller-supplied SHA-256,
requires explicit `AssumeUtcPosix` interpretation of offset-free strings,
and returns recorded exact times for the five requested aspect types with
canonical pairs and half-open time queries. Pair/type filtering is available.
Parsing is bounded to 64 MiB, retains source-row ordinals and rejects duplicate
selected events and invalid source times. It does not infer complete coverage,
combine source files, repair cross-year duplicates, calculate astronomy, bundle
data, or expose this new reader through the existing Python/Node bindings.

Windows checks: `cargo fmt -p virgostars-event-ephemeris -- --check`,
`cargo test --locked --offline --workspace --quiet` (three ignored optional
owner-data checks) and `cargo clippy --locked --offline --workspace --all-targets -- -D warnings`
passed. The two optional new tests were also explicitly run against local
owner data: the year 0001, 2026 and 2200 files matched independently inventoried
counts, and all 2,198 file hashes and 4,556,250 recorded timestamps matched
the earlier local inventory. This establishes parser/source parity for those
files only, not independent scientific validation or a distributable dataset.
Cargo updated the lockfile for dependencies already present in the workspace.

## 2026-11-29 — Sample legacy conjunctions against JPL Horizons

Compared six owner-file conjunction times to independently retrieved Horizons
geocentric apparent ecliptic-of-date longitudes, including four Sun–Chiron
samples. The resulting signed angular residuals, source and response hashes,
request parameters and UT/model limitations are documented in
`LEGACY_ASPECT_HORIZONS_SAMPLES_2026-11-29.md`. An offline script repeats the
comparison from hash-pinned local inputs; no source event or response is
distributed. These are observations, not predeclared accuracy gates, a
physical orbit validation, or proof of dataset completeness.

## 2026-11-29 — Inventory owner-generated aspect files

Read and SHA-256-inventoried 2,198 existing local six-degree-orb files for
astronomical years 0000–2200. Missing file years, Chiron presence, repeated
cross-year timestamps and unverified source-time assumptions are documented in
`LEGACY_ASPECT_INVENTORY_0000_2200_2026-11-29.md`. Added an offline, bounded
JSON structural auditor with five synthetic tests; it does not write to the
source directory or distribute source events. This is not a coverage or
astronomy validation. Separately, six historical snapshot inputs matched their
published manifest digests and Rust P0 full-block audit reported 380,844 rows.

## 2026-11-28 — Experimental Python 0.1.0 on PyPI

Published the no-dataset experimental reader as `vs-event-ephemeris==0.1.0`: Windows x64 abi3 wheel SHA-256 `8ae3ca6faae59519f1d9b88c9ee0da3372d55c945742ca69a3a4acd15e08b47c`, prepared source distribution SHA-256 `0b90ee45649f25da95bbd68f6f9c404cf3206ec27db9f1ac0faf382181a71ef2`. Public PyPI metadata reports the same hashes; a fresh Windows virtual environment installed the package from PyPI and imported its native extension. The release wheel passed 51 mandatory synthetic installed-native tests; the prepared sdist built another wheel passing the same gate. Real-data coverage, Linux/macOS native binaries and independent security audit remain unverified. No event dataset is included or certified.

## 2026-11-29 — Explicit continuous aspect consumer queries

Source-tree Python and Node collection bindings can classify one requested
aspect under an explicitly selected legacy-derived point convention. The Rust
core recognizes exact node and osculating apsis identifiers in either order;
oppositions become a caller-declared continuous relationship, while other
queries retain ordinary authenticated recorded events. Existing raw queries
remain unchanged. This checks neither ephemeris availability nor scientific
coverage, and does not add data or publish packages. UTC/POSIX microseconds
are an explicit caller assumption. Synthetic integration tests cover both
pairs, reversed names, boundaries, source records, invalid inputs and fallback;
these are not independent astronomical validation.

Windows local verification: `python tools/validate_rust.py` passed locked
metadata, formatting, Clippy, workspace tests and release build (optional
owner-file tests remained ignored); `maturin build --release --locked
--offline` and `python tools/verify_python_wheel.py --wheel <local wheel>`
passed 62 mandatory installed-wheel cases without skips;
`python tools/test_validate_python_mvp.py` passed 14 gate tests;
`cargo build --release --locked --offline --manifest-path
bindings/event-node/Cargo.toml` and `node --test
bindings/event-node/test/*.test.cjs` passed 9 cases; strict TypeScript
consumer compilation passed. No independent astronomical comparison or
coverage review was performed for this transport change.

## 2026-11-29 — Recovered local collection and Chiron source investigation

Combined 347 individually authenticated Chiron candidate files and the
recovered 0000, 1919 and 2018 files into a local, unreviewed collection.
The Rust-backed Python reader validated each source and all annual
occurrences; a Node pass matched all 350 annual results and 67,448 grouped
records. The manifest, data and ephemeris kernels remain local. The 2,198
historical files are not part of this collection. Existing selected JPL
comparisons are exploratory, not independent coverage validation.

Horizons requests using explicit UT Julian dates failed for Chiron at dates
before 675 and returned a table at 1700. Its reported small-body integration
limit and the Swiss provider's model warnings are documented in
`RECOVERED_COLLECTION_AND_CHIRON_SOURCES_2026-11-29.md`; the locally inspected
Paris Observatory NIMAv16/v18 SPK segments cover TDB 2012–2033 and 2015–2036,
respectively, not ancient dates.
A pinned
20-instant JPL response supplies formal sky-plane uncertainty diagnostics,
not event-time error estimates or a justification to fill the gap.

Windows local checks: `python tools/test_audit_chiron_formal_uncertainty.py`
passed 2 tests; `python tools/test_verify_recovered_collection.py` passed 3
synthetic installed-native integration tests; both actual offline audits ran
successfully; a separate compiled Node consumer matched all annual counts.
`python -m py_compile` passed for the four new scripts; `git diff --check`
passed. `python tools/validate_rust.py` passed locked metadata, fmt, Clippy,
workspace tests and release build; optional owner-file tests remained ignored.

## 2026-11-29 — Integrate historical records and test ancient Chiron models

An offline collection of 2,198 historical and 350 recovered source files
passed individual Rust-backed authentication/count checks and combined
Python/Node parity in 2,203 actual timestamp intervals: 4,623,698 source
occurrences, 4,623,508 exact groups, 2,356 historical occurrences outside
their filename year, and two occurrences after 2200. The source files and
machine-specific manifest remain local, not bundled or scientifically
certified. A preselected one-per-century sample of 23 Sun–Moon conjunctions
was compared to Horizons; maximum absolute angular residual was 108.60768″
in year 0900, with UT and source correction assumptions unresolved.

IMCCE Miriade returned Chiron positions in years 0000 and 0674. ASTORB and
MPCORB outputs differed by 36.546804° and 10.517353° respectively, but by
0.64856″ in the modern 2000 control. Miriade ASTORB and local Swiss differed
by 10.793336° at a 0675 TT overlap, while the Sun control differed by 2.009″.
The models, reference frames and inputs are not yet reconciled and the
differences are not uncertainty bounds. No pre-675 events were imported.
See `HISTORICAL_COLLECTION_AND_MIRIADE_2026-11-29.md` for model details,
limitations, output hashes and local reproduction.

Windows local verification: `python tools/validate_rust.py` passed locked
metadata, formatting, Clippy, workspace tests and release build (optional
owner-data tests ignored). The actual 2,548-file Rust-backed Python run and
separate full Node parity run passed; the historical collection tests passed
three cases and the JPL and Miriade audit tests passed two cases each. Both
reports were reproduced offline from
their pinned responses; `python -m py_compile` passed the six new scripts.

## 2026-11-29 — Historical ΔT/DE441 reconciliation and package sizing

At the 23 previously selected Sun–Moon timestamps, local Swiss 2.09.03
`swe_calc_ut` and TT replay agreed at printed precision. Horizons TDB−UT and
local Swiss TT−UT differed by 196.281 s at the year-0900 sample. Replaying
the local Swiss calculation with the Horizons offset and then using the
owner's SHA-256-pinned classic DE441 explained the sample's ~108.608″
residual: the DE441 replay agreed with Horizons to 0.000462″ there, and to
within 0.005719″ over these 23 selected samples. The shared kernel makes this
an integration diagnostic, not independent scientific certification; TT/TDB,
UTC/UT1 and historical source provenance remain unresolved.

Additional IMCCE ASTORB/MPCORB Chiron comparisons differ by 2.278448° at
year 0700 and −40.74774″ at 1000; at 1700 ASTORB and MPCORB differ from a
JPL#171 TT point by −2.52292″ and +7.23771″ respectively. One epoch per date,
shared observations, model and frame differences, and the reported MPCORB
period anomaly prevent selecting a validated ancient trajectory.

Streaming ZIP level 6 of all 2,548 local authenticated sources measured
2,913,874,409 raw bytes and 369,826,506 ZIP bytes, without retaining an
archive. This raw representation is above PyPI's default per-file limit and
the current wheel policy's uncompressed limit; a compact format or shards,
coverage metadata and scientific review remain before data distribution.
See `HISTORICAL_TIMESCALE_AND_CHIRON_2026-11-29.md` for methods and hashes.

Windows checks: the two new Node synthetic tests and two new Python synthetic
tests passed; the two actual pinned-input diagnostics passed. `python
tools/validate_rust.py` passed locked metadata, formatting, Clippy, workspace
tests and release build; optional owner-file tests were ignored. No data,
kernel or package was published.

## 2026-11-30 — Compact aspect size experiment

Using the Rust-backed Python reader, authenticated all 2,548 local sources
and projected 4,623,698 occurrences into fixed-width 19-byte exploratory
records: 87,850,262 raw bytes and 37,426,808 gzip bytes. The compressed
stream was discarded. The two synthetic installed-native size-tool tests
passed, including duplicate source, count and digest failures. This estimate
does not include an actual format, index, source-hash/provenance catalog,
orb windows, package overhead or scientific coverage; no data was shipped.
See `HISTORICAL_TIMESCALE_AND_CHIRON_2026-11-29.md` for details and hashes.

## 2026-12-01 — Pluto-pair solar midpoint screening

Starting from main merge `7d93e69464156fbfa7ecc445b7686fe369042422`,
the separately supplied VirgoStars planetary engine was sampled at 634
Uranus–Pluto and 584 Neptune–Pluto daily-scan candidate midpoints, in TT,
with Earth geocenter and DE441 system barycenters. Independent Python geometry
recomputed the solar projection from the recorded apparent positions; no
midpoint was flagged by the nominal-radius/30″ heuristic. This does not
certify physical visibility, whole-bracket behavior, event accuracy or
coverage. Both implementations use DE441 and the native build is not
attested. Full method, hashes, local-only inputs, and evidence are in
[OUTER_PLUTO_TT_RECOVERY_2026-12-01.md](OUTER_PLUTO_TT_RECOVERY_2026-12-01.md).

Rust, Python and Node readers attach the annotations only to the exact pinned
daily report hashes; other inputs continue to return `unavailable`. The
project-generated sidecars contain no event dates or third-party kernel.
Windows local `tools/validate_rust.py` passed offline format, Clippy, workspace
tests and release build; the optional Rust owner-report test also passed for
the three original daily reports. Synthetic geometry/audit tests and Node
probe tests passed. The Node addon passed offline Clippy/release build and 15
tests with owner scans; an offline-installed tarball read both Pluto screens.
A fresh offline wheel built from sdist passed `tools/validate_python_mvp.py`
(68 tests without skips) and the separate local owner-scan test. These are
local build checks, not a package publication. Chiron pre-675, historical time
scales, whole-bracket solar checks, coverage certification and scientific
review remain open.

## 2026-12-01 — Historical numeric labels and a conditional Rome fold

Based on main merge `b93e81ad5e6299208827324bf222a50b1432afde`, an
authenticated compact-archive scan found 9 historical and 3 recovered source
occurrences in hypothetical Rome repeated wall-clock hours during 1970–2025;
no occurrences fell in hypothetical gaps. All 12 samples were checked against
the local original source rows. Under the local Swiss/DE441 model, six
planetary controls lie substantially closer to their requested angular aspects
at the recorded numeric label treated as UT than at that label minus either
Rome fold offset. A post-hoc Moon–Mercury sample was also checked at all
three UT instants with NASA/JPL Horizons. These measurements do not identify
the original generation timezone, establish ancient time scales, certify
event times or authorize altering any source data. Source inputs, kernel and
raw Horizons responses remain local; small derived summaries are committed.
See [HISTORICAL_WALL_TIME_FOLDS_2026-12-01.md](HISTORICAL_WALL_TIME_FOLDS_2026-12-01.md).

Windows local `python tools/validate_rust.py` passed offline format, Clippy,
workspace tests and release build. The Node transition/model tests passed 4/4;
the Python wall-clock/reference/evidence tests passed 4/4. The archive scan
and actual local model comparison ran against the pinned owner data, and the
post-hoc Horizons response metadata and all three epochs were checked. No
package, dataset or production release was published; historical timezone
provenance, ancient ΔT and Chiron remain open.

## 2026-12-01 — Isolated Chiron convergence diagnostic

From main merge `13c6ecca11115c407b1f89dd340c7dc4f333f788`, isolated the
nominal orbit and `draw039` from the previously pinned 65-particle Gaussian
experiment. Each was integrated separately at four PRS23 settings (`1e-21`
through `1e-27`) at the same four JD TT epochs; both were also run directly
to year 0000 at `1e-25`. A repeated `draw039` / `1e-21` run produced the same
SHA-256 bytes on this host. The unreviewed output summary compares the ten
new report hashes to three pinned previous ensemble reports, including angular,
position and velocity differences. In year 0000, `draw039` varies by about
0.0538–0.0894 degrees between consecutive settings and by 0.2869 degrees
between the direct and checkpoint runs at `1e-25`; the nominal orbit is less
sensitive in this experiment. This does not establish a cause, a numerical
error bound, a physical confidence interval or a historical event time. The
input fit, local kernels and integration libraries are not bundled. See
[CHIRON_ISOLATED_CONVERGENCE_2026-12-01.md](CHIRON_ISOLATED_CONVERGENCE_2026-12-01.md).

Actual checks: ten local ASSIST/REBOUND runs and an identical-repeat run;
`python -m unittest discover -s tools -p '*chiron_isolated*.py' -v` passed 5/5;
`python tools/validate_rust.py` passed offline format, Clippy, workspace tests
and release build. Scientific convergence and physical uncertainty before 675,
historic time-scale provenance and event completeness remain unreviewed; no
dataset or package release was created.

## 2026-12-01 — Chiron 0675 boundary and model-dependent candidates

From main merge `2a55cb929deded5042068873062116cf5acabdaa`, queried IMCCE
Miriade ASTORB/MPCORB Chiron positions and an IMCCE Sun control on nine 12-hour
TT epochs around the local Swiss 0675-01-04 boundary. In the first six epochs
the local Chiron provider returned its out-of-range error; both IMCCE models
returned numeric positions. Their same-epoch Chiron longitudes differ by
9.653–9.697°; at the three overlapping epochs ASTORB–Swiss differs by
10.850–10.862° and MPCORB–Swiss by 1.197–1.198°. The Sun control differs by
about +2.009″. The fits, source data and transformations may differ; these
are neither event-time errors nor uncertainty bounds.

Sampled 14 local partners at the same TT epochs and obtained three ASTORB
and one MPCORB mixed-provider 12-hour sign-change candidates before the
boundary. A post-hoc 3-hour rescan of those windows reproduced shared
samples and narrowed each candidate to one 3-hour interval. The two lunar
sextile intervals are at least 15 hours apart; the two ASTORB nodal
relationships are antipodal by explicit convention. Grid searches can miss
tangencies and other crossings, and model/frame compatibility remains
unresolved. No root, event accuracy, whole-period coverage, pre-675 Chiron or
release dataset is certified. Full method and inputs are in
[CHIRON_675_FIRST_DAYS_2026-12-01.md](CHIRON_675_FIRST_DAYS_2026-12-01.md).

Actual checks: local Swiss probes and two IMCCE grids per orbit fit completed;
both offline audit outputs were reproduced with identical hashes. The Python
audit suites passed 7/7 and Node probes 2/2; Windows offline
`python tools/validate_rust.py` passed fmt, Clippy, workspace tests and release
build. Only small project-generated summaries were committed; external raw
responses, ephemeris data and third-party libraries remain local. No package
or event dataset was published.

## 2026-12-01 — Custom MPC fit and matched-observable 0675 comparison

From main merge `c4a8bbd75d43142731ad98ad4bab5664df7a55b9`, replayed a
SHA-checked saved MPC Chiron KEP fit in Miriade at the nine existing 0675 TT
epochs and a 3-hour refinement, checking shared-epoch values and metadata.
The saved MPC CAR state was also integrated with the separately installed
ASSIST/REBOUND environment at `1e-21` and `1e-25`, using heliocentric
light-time and four JD TT epochs. Comparing the same custom MPC fit in Miriade
and ASSIST at the 0675 boundary gives +5.670350° in heliocentric astrometric
J2000 longitude; the two local numerical settings differ by 0.000004055°.
The services use different DE431/DE441 inputs, forces, CAR/KEP representations
and possibly corrections. Agreement of two local settings is not convergence
or a physical uncertainty bound, and the difference has no unique attributed
cause. The custom and named MPCORB Miriade 675 longitudes differ by about 1°;
their respective Moon-sextile candidate windows touch at a common endpoint.
No source or event timestamp was modified. See
[CHIRON_675_MPC_FIT_COMPARISON_2026-12-01.md](CHIRON_675_MPC_FIT_COMPARISON_2026-12-01.md).

Actual checks: two local integration runs, three explicit IMCCE requests,
four pinned heliocentric controls and all local provenance/position grids
audited; the derived report reproduced the same SHA-256. Windows
`python -m unittest discover -s tools -p 'test_*chiron_675*.py' -v` passed
12/12, and offline `python tools/validate_rust.py` passed fmt, Clippy, workspace
tests and release build. Scientific event timing, fit uncertainty, pre-675
coverage and historical source time scales remain open; no package or event
dataset was published.

## 2026-12-01 — Explicit reader for unreviewed 675 Chiron research reports

From main `f92bdff9ab1d3bced58a515447be557ea206c28e`, added a Rust reader
and thin Python and Node interfaces for two existing caller-supplied research
summaries, pinned to their documented SHA-256 values. Explicit consent is
required; queries use JD TT and return closed three-hour sign-change brackets
intersecting a half-open interval. Output retains model and mixed-provider
Earth-geocentric apparent ecliptic-of-date provenance, and explicitly denies
certification of event accuracy and coverage. The summaries contain four and
one model-specific candidates, respectively, and no dataset is bundled.
Model disagreement, the untraced native file use, Chiron before 675 and
historical source time scales remain unresolved; these are not validated events.
See [CHIRON_675_REPORT_READER_2026-12-01.md](CHIRON_675_REPORT_READER_2026-12-01.md).

Windows offline checks: `python tools/validate_rust.py` passed formatting,
Clippy, workspace tests and release build; the ignored Chiron report test was
also run explicitly against both pinned files. Node addon Clippy and release
build passed, as did `node --test test/*.test.cjs` (18/18) and two tests of an
offline-installed local npm tarball. Strict TypeScript consumer compilation
passed. A wheel built from the source distribution and installed in a fresh
virtual environment passed `python tools/validate_python_mvp.py` (71/71,
no skips); validator tests passed 14/14. These checks do not certify scientific
accuracy or completeness. No package or dataset was published.

## 2026-12-01 — Controlled MPC initial-state and asteroid-force tests

From main merge `e45bdbfdeb6e6702600a07e8a6179f48dc9156f8`, integrated
the pinned MPC CAR and KEP representations as separate ASSIST/REBOUND
simulations, with identical DE441 and force settings. In another experiment,
both simulations start from CAR and only one disables asteroid perturbations.
For each experiment both `1e-21` and `1e-25` epsilon settings were run at
four TT checkpoints. At JD 1967601.5 TT the KEP-minus-CAR geometric
heliocentric ecliptic J2000 longitude differences are −0.000001262° and
−0.000000693°; without-minus-with asteroids the differences are +0.051434755°
and +0.051438680°. These controlled tests do not explain or directly subtract
from the earlier +5.67° ASSIST–Miriade astrometric comparison. They are not
accuracy bounds or event validation. Input kernel use was not independently
traced, ancient TT-to-TDB validity remains unreviewed, and two settings do not
prove convergence. See [the detailed report](CHIRON_675_CONTROLLED_FORCE_TEST_2026-12-01.md).

Four local comparisons produced pinned small project-generated summaries; a
repeat of asteroid/1e-21 produced the same SHA-256 on this host. No
third-party files or event datasets were copied. Windows offline
`python tools/validate_rust.py` passed fmt, Clippy, workspace tests and release
build. The existing Chiron 675 Python tests passed 12/12 and new synthetic and
pinned-summary tests passed 3/3. No package or dataset was published.

## 2026-12-01 — Miriade Cartesian input control and historical comparison

From main merge `1e59bd493f22169fc5ac0e0bdd75abb1f52c1c30`, used the
same pinned MPC fit to submit a rotated J2000 equatorial Cartesian state to
Miriade with the original KEP elements and the same heliocentric astrometric
DE431 request settings as existing KEP-only responses. A state-only request
returned default Ceres and was rejected by the identity check; a +1 au x
control at the fit epoch changed returned x by 1.00001021 au, supporting
that the state vector influenced that request. The service does not echo the
propagated initial state or fully specify force settings; requests were separate
and service implementation was not version-pinned.

At five JD TT epochs, CAR-minus-KEP returned longitude differences in
heliocentric astrometric ecliptic J2000 were approximately −0.000000055°
(2026), +0.000000335° (2000), −0.000036424° (1700), +0.455300360° (0675)
and −58.568693099° (astronomical year 0000). At 0675, ASSIST CAR minus
Miriade CAR is +5.215049663° with different kernels and force models. These
comparisons do not establish which model is correct or validate event times,
coverage or uncertainty. See [the report](CHIRON_MIRIADE_CARTESIAN_2026-12-01.md).

Six accepted Miriade requests and a rejected identity control were executed;
the offline audit ran twice with matching SHA-256. New Python tests passed 4/4,
existing 675 tests 12/12, and offline Windows `python tools/validate_rust.py`
passed fmt, Clippy, workspace tests and release build; external-data tests
remain optional. Only the small derived summary was committed. No dataset,
external raw response or package was published.

## 2026-12-01 — Generate and verify the 0000–2200 aspect MVP without Chiron

Based on main `6b5cb87aebe77875f409c83910a0a966f2ce3543`. The owner removed
Chiron from the MVP and will launch the full calculation. The documented
operator workflow scans 14 bodies and lunar points from the same TT model,
with five aspects, explicit oppositions for antipodal pairs and restartable
annual files. VSE-TT01 binds every year to the exact run descriptor and the
manifest. Rust authenticates and decodes each queried year and exposes the
same query behaviour to Python and Node. The separate Windows bundle test
stages only authenticated run data and verifies both installed packages.
See [the runbook](ASPECT_MVP_RUNBOOK.md).

The local Swiss 2.09.03 adapter used the owner's classic DE441 file. Real
runs generated 4,082 records in 0000–0001, 5,928 in 1992–1994 and 2,016 in
2200. The independent Python auditor found no crossing bracket differences
between 3 h and 90 min grids for the two multi-year runs. All three 1993
Uranus/Neptune barycenter intervals overlap the previously sampled Horizons
brackets. A partial checkpoint resumed with identical manifest SHA-256.
The separately implemented reference (VirgoStars-Ephemeris long-term
planetary experiment and ERFA osculating lunar points with shared DE441)
checked 498, 474 and 402 preselected cases respectively for 1992–1994,
0000–0001 and 2200. The two early discrepancies are both representations of
one Pluto–node square at JD 1721471.081005 TT. The reference shows a −2.23″
midpoint residual and a post-hoc sign segment 900–930 s later, beyond the
predeclared 600 s. There is no scientific acceptance result for that case.

Windows verification: offline `python tools/validate_rust.py` passed,
including two new Rust reader tests. Node addon Clippy/release and strict
TypeScript check passed. `node --test tools/test_aspect_mvp_scan.cjs` and
`python -m unittest discover -s tools -p test_verify_aspect_mvp_dataset.py -v`
passed 4/4 each. The 18 existing Node cases and 71 Python installed-wheel
cases passed. `tools/Test-AspectMvpPackages.ps1 -AllowPartial` passed on both
real multi-year runs with the dataset inside the wheel and tarball. The
full-range scan and scientific review remain outstanding. External inputs
and generated annual files stay local. No package or dataset was published.

## 2026-12-01 — Run and resume the aspect MVP with one command

From main merge 8483d67d71f18bd9d30fd711f974e29fbdc4d726, added
the Windows operator command in tools/run_aspect_mvp.py and documented it
in the [runbook](ASPECT_MVP_RUNBOOK.md). It adopts existing validated
manifests, resumes either grid from the annual files, authenticates
completed phase outputs and installs both local packages for query tests.
The inputs keep the TT Gregorian interval, geocentric apparent ecliptic of
date for physical bodies and osculating lunar points. Aspect targets are
in degrees and event times are stored as brackets in JD TT. Chiron is
outside the 14-body and lunar-point MVP. The generator is unchanged so it
can reuse the maintainer's existing shards.

The maintainer's four-worker primary scan finished in 251 seconds from
the run descriptor and covered all 2,201 years with 4,407,492 records.
The separately implemented Python structural audit read all files and
checked the three sampled 1993 Horizons intervals. The reference check
using VirgoStars-Ephemeris and ERFA with shared DE441 examined 3,462
samples and flagged eight event records corresponding to four crossings
with antipodal lunar nodes. The angular residuals are within 5 arcseconds
but the shifts exceed the 600-second reference window. The full primary
manifest SHA-256 is
128051a424024a4b6e65e93689ba1f043bf511a87e263bf12e964d7e970e923d.

Windows checks passed offline in tools/validate_rust.py.
Python unittest discovery passed 6/6 in test_run_aspect_mvp.py and
4/4 in test_verify_aspect_mvp_dataset.py. A real 0000–0001 run adopted
the saved first annual file, produced both grids, found no grid
differences, installed both local packages and returned code 2 for
the reference discrepancies. A replay reused both manifests and the
three completed phases. An OS lock prevented a second workflow on the
same folder. A real partial Python environment recovered pip in place.
tools/Test-AspectMvpPackages.ps1 also passed for both installed packages
on the full primary dataset. The 90-minute full-span comparison and
scientific review are still pending. All data and binaries stayed local.

## 2026-12-01 — Expand the TT MVP with ingresses, stations and phases

Based on main merge 11331f33f562bbb4a077283fbd70f91228051577. The existing
VSE-TT01 primary archive still provides 4,407,492 aspects. At the owner's
request the additional VSE-TE01 catalog records 578,564 tropical ingresses,
381,077 longitudinal stations, 108,891 primary lunar phases, 84,801
planetary and node synod boundaries, and 14,578 solar lunar-apsis
conjunctions, including intermediate members in 1,952 multi-event series
for each apsis. The source matches the apparent geocentric ecliptic of date
for physical bodies and osculating lunar points. Dates are JD TT brackets
in the Gregorian astronomical years 0000–2200. Chiron remains out of scope.

The owner's completed aspect run reported equal 3-hour and 90-minute
crossing grids and eight reference timing discrepancies in the older report.
For the new families, successive 3 h, 90 min, 45 min and 22 min 30 s
scans exposed 150, 22 and 2 additional brief station candidates,
respectively. The preferred grid retains the new candidates. Common angular
events match the audited aspect data. The station pair around R3 identifies
R2/D4 and leaves short additional reversals accessible as stations. The
final structural audit found zero unresolved planetary cycle sequences.

The independent implementation sample with common DE441 checked 485 events.
Two timing discrepancies on antipodal node ingress records refer to one
crossing in year 0000. Five samples were flagged for solar review. The
50 primary phases from the USNO 2024 table matched their names and times
within the 45-second tolerance. Maximum absolute offset was 39.83 seconds
after bringing published minute times into TT. The source table digest is
64107d6828e5d1cb8b3e7ff0c0fc9e147aaf4bc873db6640f2d104fb8e31ebf5.
See the [TT event catalog runbook](TT_EVENT_MVP.md).

The new Rust-backed API was compiled through Python and Node. The complete
Windows run built and installed both local packages which passed queries
and integrity checks for 2,201 years, 4,407,492 aspects and 1,167,911 other
events. The event manifest digest is
0d5b47e28c0f9b00617373449e0e4766de9c337199d3f9cac888e7f257626497.
A separate 2024 smoke passed both installed consumers with all families.
The launcher recorded exit code 2 for the scientific findings while keeping
the installed bundle artifacts. The existing stable release acceptance
still requires scientific review of the remaining findings. No generated
data, kernels or registry artifacts were committed.

Windows verification also passed tools/validate_rust.py offline, Node addon
Clippy, the strict TypeScript consumer check, six Node scanner tests and
fifteen Python tests for assembly, audit and resume. The Rust suite includes
two new TT catalog cases for cross-year series, filters and corrupted files.

## 2026-12-01 — Resolve the TT MVP reference findings and prepare v1.0.0

Based on main fba17a07f742d6b50937f00b973643e491c22beb. Matched the lunar
reference to the separately fitted obliquity convention using the
published Vondrák series and ERFA. The two timing findings referred to one
antipodal ingress. Earth-centered ICRF Horizons DE441 Moon vectors also
bracket it. The corrected sample has zero out-of-window comparisons in
485 event and 3,462 aspect records. Independent Horizons geocentric
apparent longitude brackets confirm the five solar D1 reviews within five
seconds on each side of the stored midpoint. Four centers are behind the
nominal solar disk and one is about 2.12 arcseconds beyond its limb.
The 50 modern USNO primary phases again passed.

The original VSE-TT01 and VSE-TE01 snapshot digests are unchanged.
The maintainer selected CC BY 4.0 with attribution to VirgoStars for these
two manifests. Version 1.0.0 stabilizes the released reader and packages.
Coverage and model-review flags remain explicit. Third-party kernels and
binding binaries used during generation stay out of the release artifacts.
See [reference follow-up](TT_MVP_REFERENCE_FOLLOWUP_2026-12-01.md) and
[dataset license](../LICENSE-DATA.md).

The Windows release bundles installed offline in clean npm and Python
environments with both complete catalogs. The Rust workspace gate, 71
installed-wheel tests, 20 wheel policy tests, and four reference geometry
tests passed. The staged wheel and sdist passed Twine check. The standalone
data ZIP was read back successfully with its 4,407 members.

The registry accepted the 1.0.0 wheel and rejected the first source archive
because its License-File metadata declared LICENSE-DATA.md without a matching
root member. Included that file explicitly in the source distribution and
added a pre-extraction check for declared license files. Five source archive
tests passed. The corrected archive builds a wheel offline and passes strict
Twine checks. The published wheel and both TT data manifests are unchanged.

## 2026-12-01 — Expand the TT event catalog through astronomical year 5000

Based on main e0541553a85e80da7867009a3cd926a3839ce5ee. VSE-TE02 adds
signed longitudinal speed peaks and latitude synod phases while keeping
the VSE-TE01 reader and packaged 0000–2200 catalog available. The motion
scanner uses separate derivative windows for latitude and longitude.
The first 90-minute derivative stencil for longitudinal acceleration
showed spurious roots on nearly flat curves. The 12-hour stencil and
two-sided acceleration check resolve those false peaks in the regression
samples. The generator keeps annual checkpoints and the original
snapshot digests. Both bindings use the shared Rust decoder.

The two complete aspect scans have 10,014,430 records apiece across
5,001 years and zero grid mismatches. All 3,465 stratified reference
samples passed with the direct Vondrák obliquity convention in the
independent DE441 reader. With the pole-fit convention, one
Neptune–Pluto sextile of 4306 crossed 125 to 126 seconds before the
stored midpoint. The longitude residual at the midpoint fell from
0.085 to 0.000029 arcseconds with the direct fit. The full audit
contains 10,519 solar and 60 near-tangency flags.

The Windows locked workspace formatting, Clippy, tests and release
build passed. Synthetic scans exercise both speed directions and
latitude cycle assembly across year boundaries. See
[TT event contract and runbook](TT_EVENT_MVP.md).

The final extended catalog contains 3,238,500 events, including 187,502
signed longitude speed peaks and 397,509 latitude synod phases.
Its manifest SHA-256 is
`14f4595213f61e6c21ffcdecdebb341fe51b25ce1f5a3232556b0332a46ef618`.
The linked aspect manifest SHA-256 is
`d29d48e56984323ab2e268b094aa3a2510ec47d63618c7c09b1dca7d41737af3`.

The motion review screened 151 short physical pairs. It removed 68
pairs behind the solar disk where the matched reference maintained
the same direction, and two pairs whose numerical brackets touched.
The final catalog excludes all 16 disputed raw candidates from the two
finest grids. The assembly reported zero incomplete latitude or
longitudinal synod cycles. The audit retains its raw grid differences and
the aspect solar and tangency flags.

All 672 independently sampled events were within their documented
margins, including eight flagged solar cases. The maximum difference
in the 110 sampled peak speeds was 0.000001603 degrees per day. The
largest offset from the USNO minute-resolution data for the 50 Moon
phases of 2024 was 39.83 seconds. Both new readers also opened the
complete VSE-TE01 snapshot and its linked aspects. Ran seven JavaScript
tests and 24 Python tests in the relevant suites.

## 2026-12-01 — Extend the TT event catalog from astronomical year −5000 to 5000

Based on main 8a7434033e304fd473d6b024964028df3044502b. Signed annual
indexes and TT Julian Dates work in the existing aspect and extended
event readers. The annual filename convention uses a sign followed
by four digits for negative years. Latitude and apsis anchors can
start in the ancient input padding.

The generators authenticate and reuse compatible recorded annual scans
from the local 0000–5000 run. They check the exact kernel and provider,
runtime, cadence and scan algorithm before rebinding a year to the new
manifest. Years that contained only latitude context are scanned for
the full event set when they enter the output interval. Generation
continues with immutable annual checkpoints.

The Windows locked Rust format, Clippy, tests and release build passed.
JavaScript regressions verify the signed calendar and checkpoint
authentication. The Python tests check that ancient cycle anchors
stay inside the input padding. An independent comparison checked
1,987 aspect records from −5000, −4800, −4714, −4713 and −4000,
including epochs on both sides of Julian Date zero. All were within
the original angular and timing limits. The Swiss development provider
and independent DE441 reader both covered the ancient padding at
year −5300.

The raw aspect grids exposed four differences at one Moon–apsis
crossing in year −4713. At JD zero, direct probes returned the Moon
position from the preceding Swiss call. The development adapter now
interpolates the two samples offset by one centisecond. The two
corrected grids agree on all 1,961 records in that year. The independent
DE441 reference confirms the crossing near JD −0.062214 TT, with a
midpoint residual of 0.286 arcseconds. The authenticated migration
recalculates only −4713 and reuses the surrounding annual payloads
from the recognized previous sampler.

At year −1331, two apparent apsis reversals separated by 5.94 seconds
appeared only on the finest grid. The Swiss positions differentiated
over one minute and the independent lunar reference both retain
retrograde motion around the pair. The assembly now checks sub-minute
apsis reversals against independently derived speeds and removes the
antipodal records together when the reference holds a single direction.

The final candidate covers all 10,001 years and contains 20,025,615
aspects and 6,473,823 other events. It includes 372,417 speed peaks
and 794,937 latitude synod phases. The SHA-256 digests are
`49268c1a8dc8a2414c40628452eb84c5963c95af558564ac79f98b30abcd951b`
for the aspect manifest and
`793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377`
for the event manifest.

The complete aspect grids agree. The independent computation passed
3,465 aspect and 680 event samples under the original limits. Eight
event samples carry a solar review flag. The fine-grid review resolved
all 36 disputed candidates. The final assembly reports zero incomplete
synod cycles and preserves the 5,001 event payloads of the earlier
catalog byte for byte. The reference report also confirms the 50 USNO
lunar phases of 2024 within the minute-resolution margin.

The signed Rust readers passed the workspace gate. Ten JavaScript
tests and 25 Python tests passed for the scanner, data contract,
assembler, runbook and reference helpers. Both new readers verified
the complete earlier VSE-TE01 and VSE-TE02 archives offline.

## 2026-12-02 — Prepare the 1.1.0 data distribution

The owner authorized publication of the −5000–5000 snapshot under CC BY 4.0
with VirgoStars attribution. The Python package pins two separately
authenticated data-wheel dependencies to fit the default PyPI file limit;
the npm candidate contains the same linked TT manifests. The Windows
candidate installations verified every annual aspect and event shard. The
source archive also built an offline native wheel. These checks verify
distribution integrity and reader behavior, not physical completeness.

An additional JPL Horizons review examined the eight previously flagged
event samples. Five conjunctions passed the stated reference limits; three
speed peaks near the solar disk failed. The review, values, evidence hashes
and unverified coverage flags are documented in [TT_RELEASE_1.1.0.md](TT_RELEASE_1.1.0.md).

## 2026-12-02 — Prepare an npm-only 1.1.1 retry

The authorized direct npm upload of 1.1.0 returned success, but the npm
lifecycle endpoint continued to report `validating` and the public registry
exposed only the `0.0.0-stage` placeholder. A subsequent stage attempt
returned a conflict and the authenticated stage list was empty. These
observations resemble the open [npm registry issue 9889](https://github.com/npm/cli/issues/9889);
they do not establish its cause in this particular case.

Prepare npm 1.1.1 as an independent patch version for the same reader and
the exact same TT manifests and data license. Python remains at 1.1.0. This
change does not certify coverage or resolve the documented solar discrepancies.
Registry publication and availability must be checked separately.
