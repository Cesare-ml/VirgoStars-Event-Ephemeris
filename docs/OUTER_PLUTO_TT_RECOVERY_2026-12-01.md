# Unreviewed Uranus–Pluto and Neptune–Pluto TT candidates

This is a local recovery and cross-check, **not** a scientifically approved
event dataset or a complete coverage claim. The reports remain caller-supplied;
no kernel, Swiss library, raw Horizons response or full candidate dataset is
bundled or published by this change.

## Inventory and scans

The local VSE-AS02 archive was reconstructed from 2,548 authenticated original
files. Its SHA-256 `727161904c2014c00e7d222225535b5fc6d51bc9ffbb797ecf7119d704179fee`
and the regenerated 525-combination observation matrix SHA-256
`91d6eb6c7fbb62241b1125482ce2b5aab4c78a612798a51b1953fc92503fc502`
match the [previous audit](HISTORICAL_ASPECT_MATRIX_AND_REFERENCES_2026-11-30.md).
The archive has no recorded exact conjunctions, sextiles or squares for
Uranus–Pluto or Neptune–Pluto in astronomical years 0000–2200 under its
**assumed, unverified UTC/POSIX** timestamp interpretation. This does not
establish why records are absent, or that other empty combinations are missing
physical events.

The new local research scans use separately installed Swiss Ephemeris 2.09.03,
the caller's classic DE441 file (observed SHA-256
`476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da`),
Earth geocenter, apparent true ecliptic of date, and **system barycenters**.
The actual native file opened was not independently traced. They search
`Uranus − Pluto − target` or `Neptune − Pluto − target`, in degrees, on JD
**TT** over `[1721059.5, 2524958.5)`. Strict sign changes are bisected to
at most one second numerically; this is not physical accuracy. Daily and
half-day runs yielded the same counts, with every corresponding interval
overlapping:

| Pair | Conjunction | Sextile | Square | Trine | Opposition | All candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Uranus–Pluto | 35 | 131 | 163 | 197 | 108 | 634 |
| Neptune–Pluto | 10 | 159 | 79 | 283 | 53 | 584 |

The six empty archive combinations correspond to **577 local candidates** in
the first three columns. They are candidate sign brackets under a declared
model, not individually certified missing events. A sampled scan can miss
tangencies or multiple crossings, and the two cadences share the provider and
kernel. The full files remain local with these SHA-256 identities:

| Pair | Daily | Half-day |
| --- | --- | --- |
| Uranus–Pluto | `0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10` | `b54ca6349212384c4a5c095c47153d87a6a27d16596ba0118d860c8eb04facbf` |
| Neptune–Pluto | `fc4e58c61aa2702005e1dfcb580256d1250d3c31faf100e7ad8d1d999eade498` | `58ff144b8cd0297d34b42776803d651ee3ba102bb921de92ce819cd5d2a207e7` |

## Independent implementation checks

A fixed selection rule chooses the first available candidate for each directed
angle, the first available in each 200-year interval, and all conjunctions in
the predefined 1965–1966 or 1891–1893 control windows. Before the requests,
this selected **21** and **20** midpoints, respectively, and fixed an
exploratory angular threshold of 1″. Horizons observer tables used JD TT,
Earth geocenter, barycenters `7`, `8`, `9`, DE441, airless apparent
IAU76/80 ecliptic-of-date longitude and the corrections documented in the
[JPL Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html).
All 41 samples were within the threshold; maximum absolute residuals were
**0.07164″** and **0.05652″**, respectively. Shared DE441, differing frame
models and rounded printed longitudes limit the comparison. Angular residual
at one instant is not an event-time bound or proof that no root was missed.

For three preselected modern conjunctions per pair, separately requested
Horizons samples at **±6 hours TT** around each local candidate midpoint have
strict opposite residual signs. The table shows the approximate midpoint of
the **local Swiss** bracket, not an independently proven exact instant. Calendar
dates are proleptic Gregorian; no UTC conversion is implied.

| Pair | Local candidate midpoint (TT) | JPL endpoint residuals |
| --- | --- | --- |
| Uranus–Pluto | 1965-10-09 20:07:37 | −22.39632″, +22.37868″ |
| Uranus–Pluto | 1966-04-04 20:50:53 | +12.66372″, −12.59892″ |
| Uranus–Pluto | 1966-06-30 09:41:49 | −13.39164″, +13.47336″ |
| Neptune–Pluto | 1891-08-02 17:30:09 | −7.99524″, +7.97148″ |
| Neptune–Pluto | 1891-11-05 21:25:10 | +7.25148″, −7.26156″ |
| Neptune–Pluto | 1892-04-30 16:16:19 | −12.07764″, +12.10752″ |

The JPL brackets are twelve hours wide; their sign changes do not demonstrate
that the subsecond Swiss brackets overlap JPL's roots. The
[Uranus–Pluto plan](evidence/outer-tt-uranus-pluto-plan-2026-12-01.json),
[midpoint audit](evidence/outer-tt-uranus-pluto-audit-2026-12-01.json) and
[control audit](evidence/outer-tt-uranus-pluto-controls-audit-2026-12-01.json),
and corresponding [Neptune–Pluto plan](evidence/outer-tt-neptune-pluto-plan-2026-12-01.json),
[midpoint audit](evidence/outer-tt-neptune-pluto-audit-2026-12-01.json) and
[control audit](evidence/outer-tt-neptune-pluto-controls-audit-2026-12-01.json)
record the samples and raw-input hashes. These are project-generated summaries,
not raw JPL tables or ephemeris kernels. Courtesy NASA/JPL-Caltech; no
endorsement is implied.

## Reader and reproduction

The experimental Rust `TtCandidateReport` and its Python and Node bindings
accept either local report with the required explicit consent and independently
supplied SHA-256. The `pair` field names the directed order and `targets`
identifies barycenters. All coverage/accuracy flags remain false. The existing
digest-bound solar midpoint screen now covers both exact daily Pluto reports;
other byte hashes, including half-day scans, remain `unavailable`. An unflagged
midpoint is not a physical visibility or accuracy guarantee.

## Solar midpoint diagnostic

The separately built VirgoStars planetary engine was sampled at each candidate
midpoint using its apparent geocentric positions for the Sun and named system
barycenters. JD TT was supplied through the explicit artificial UT1 adapter
with delta-T zero; no UTC or historical delta-T claim follows. An independent
Python geometry check recomputed spherical separations and the apparent solar
radius using a nominal 695,700 km Sun and a heuristic 30″ limb band. The
closest modeled distances outside the limb were 442.29″ for Uranus–Pluto
and 2,519.73″ for Neptune–Pluto; **zero** of 634 and 584 samples were flagged.
These are model-derived midpoint screens, not physical occultation tests,
uncertainty bounds, whole-bracket checks, or proof of coverage. The planetary
engine and the scan both use DE441, and the reported native build revision is
self-reported rather than attested.

The compact annotations are generated by `tools/export_outer_pluto_solar_screen.py`
from pinned [Uranus–Pluto evidence](evidence/outer-tt-uranus-pluto-solar-audit-2026-12-01.json)
and [Neptune–Pluto evidence](evidence/outer-tt-neptune-pluto-solar-audit-2026-12-01.json).
The probe and independent geometry audit are reproducible with the explicit
`tools/probe_outer_pluto_solar.cjs` and `tools/audit_outer_pluto_solar.py`
inputs. Raw probes, scans, kernel and native planetary implementation remain
local; only small project-generated summaries and screening indices are included.

```text
node tools/scan_outer_pluto_tt.cjs --pair <uranus-pluto|neptune-pluto> --backend <absolute-backend-package.json> --ephe-dir <absolute-ephemeris-directory> --kernel-sha256 <trusted-sha256> --step-days <1|0.5> --output <new-report.json>
python tools/audit_outer_pluto_tt.py --help
python tools/fetch_outer_pluto_horizons.py --help
python tools/audit_outer_pluto_horizons.py --help
python tools/audit_outer_pluto_controls.py --help
node --test tools/test_scan_outer_pluto_tt.cjs tools/test_scan_outer_pair_tt.cjs
python -m unittest discover -s tools -p 'test_audit_outer_pluto*.py' -v
```

The fetcher is an explicitly invoked development tool that makes sequential
requests without overwrites or automatic retries. Source scans and reference
responses are not distributed. Completeness, whole-bracket solar screening,
historical time-scale reconciliation, Chiron before 675 and scientific review
remain outstanding before a stable dataset release.

During local packaging, a wheel rebuilt from the sdist while reusing a Cargo
target directory shared with other checkouts loaded an older native module and
failed the installed TT integration test. Rebuilding the same sdist offline
with a **fresh** `CARGO_TARGET_DIR` and pip cache disabled passed all installed
checks. Reusing an unrelated target directory is therefore not a sufficient
release build procedure; run the installed native acceptance tests even when
Cargo reports a successful build. This observation does not establish a unique
root cause in Cargo or maturin.
