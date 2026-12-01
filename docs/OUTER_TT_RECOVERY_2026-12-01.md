# Uranus–Neptune aspect candidates in TT, years 0000–2200

**Follow-up:** a later full 660-midpoint comparison found one 3.97944″
solar-disk outlier that the 43-sample check did not select. See
[the complete triage and model comparison](OUTER_TT_ALL_HORIZONS_2026-12-01.md).

This is a local recovery experiment under [C1](EVENT_CONVENTIONS_C1_2026-12-01.md),
not an approved dataset or complete coverage. It considers one body pair,
the five requested aspect types and a single DE441-based provider. No new
event is bundled in a package.

## Search and sampled agreement

`tools/scan_outer_pair_tt.cjs` uses a separately installed Swiss Ephemeris
2.09.03 binding with explicitly selected JPL classic DE441, checked
`JPLEPH | SPEED` return flags and the observed kernel SHA-256
`476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da`.
It evaluates Uranus and Neptune **system-barycenter**, geocentric apparent
true-ecliptic-of-date longitude at numerical Julian Dates TT. The native file
actually opened was not independently traced; the flag and hash do not by
themselves establish this. Neither the binding nor the kernel is distributed.

The scan searches the oriented residual `Uranus − Neptune − target` for
targets 0°, 60°, 90°, 120°, 180°, 240°, 270° and 300°, rejecting angular
branch-cut flips. Strict sign-change brackets are refined to at most one
second of **TT**. It counted no exact-zero grid samples. Two independently
executed scans with grid steps of one and one-half day returned the same
**660 overlapping candidate brackets**:

| Aspect | Oriented target(s) | Candidates |
| --- | --- | ---: |
| Conjunction | 0° | 27 |
| Sextile | 60°, 300° | 138 |
| Square | 90°, 270° | 173 |
| Trine | 120°, 240° | 207 |
| Opposition | 180° | 115 |

The local source collection inventoried in
[the earlier matrix](HISTORICAL_ASPECT_MATRIX_AND_REFERENCES_2026-11-30.md)
had no exact occurrences for the first three combinations. These 338
candidates therefore provide concrete recovery material, but the original
source timestamps have unknown time scales and the provider conventions may
differ. They are **not** 338 individually certified events. Finite sampling
can miss a tangency or multiple crossings between samples, and the two scans
share a provider, model and input file.

Before requesting references, a deterministic plan selected the first
candidate for each of the eight oriented targets in each of five consecutive
440-year eras, plus the three 1993 conjunctions: **43 candidates**. It fixed
an exploratory 1-arcsecond angular triage threshold. Horizons observer tables
for target barycenters `7` and `8`, Earth geocenter `500@399`, apparent
ecliptic-of-date longitude and **TT** were requested at the candidate-bracket
midpoints. Horizons reports DE441, light-time, gravitational deflection and
stellar aberration in its IAU76/80 ecliptic-of-date convention; the local
Swiss of-date convention is not asserted identical. All 43 residuals were
below the threshold, with maximum absolute residual **0.00684″**. Both
implementations share DE441, so this is a sampled cross-implementation and
convention check, not independent validation of DE441 or all event times.
An angular residual is not itself a timing-error bound for slow bodies.

For the three 1993 conjunctions, converting the Swiss/DE441 TT brackets to
UTC using ERFA and the then-known leap seconds gives approximately
08:06:11.480–12.139, 07:54:16.588–17.248 and 20:07:51.335–51.994 UTC,
respectively. Each overlaps the independently requested Horizons DE441
**barycenter** bracket in [the previous study](OUTER_CONJUNCTION_RECOVERY_1993_2026-11-30.md).
The three **planet-center** brackets in that study are different targets.
This limited modern conversion must not be extended to ancient timestamps or
future leap seconds without the appropriate data and uncertainty model.
`tools/audit_outer_1993_c1.py` separately verifies all three interval overlaps
against the pinned Horizons report using the known 1993 TAI−UTC offsets (27 s
before and 28 s after the July leap second) and TT−TAI = 32.184 s. This agrees
with the [IERS record](https://www.bipm.org/documents/20126/53814635/Monographie%2094-1%20%281994%29.pdf/c4069c93-155d-5565-7e3b-5bf5d4ff76c7?download=true&t=1617185896053&version=1.6#page=40).
Its reproducible local report SHA-256 is
`9607aa9e51183e709fcab9e27b4fa55119892aabc5414e20d85e60d3c4be68e7`.

## Local files and checks

The daily and half-day local reports have SHA-256 values
`40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494` and
`1701b51aeb97ba3d12fa2d2c4c0da4cafbcbbe4050d42973357b747b45b3ca15`.
The comparison and preselected reference plan has SHA-256
`1ad6a4917485cf853b57abf9e72e9b60ace98ec37fd63252d8553df3915fba74`;
the separately saved Horizons response hashes are pinned by
`tools/audit_outer_tt_horizons.py`. Its local audit report SHA-256 is
`e3efc213cf25905c1320e78faef792c3866a371001effb3d7e0a00a4e96f2f00`.
Inputs and generated candidate files remain local and unreviewed.

```text
node tools/scan_outer_pair_tt.cjs --backend <absolute-backend-package.json> --ephe-dir <absolute-ephemeris-directory> --kernel-sha256 <trusted-sha256> --step-days <1-or-0.5> --output <new-report.json>
python tools/audit_outer_tt_scans.py --help
python tools/audit_outer_tt_horizons.py --help
python tools/audit_outer_1993_c1.py --help
node --test tools/test_scan_outer_pair_tt.cjs
python -m unittest discover -s tools -p test_audit_outer_tt.py -v
python -m unittest discover -s tools -p test_audit_outer_1993_c1.py -v
```

The scans do not certify every root, other body pairs, legacy timestamps or
Chiron. A versioned TT-interval dataset representation, scientifically reviewed
uncertainty and coverage, and Rust-backed consumer/package tests remain
necessary before these candidates can enter the npm and PyPI releases.
