# Cross-checking TT candidates with VirgoStars planetary v1

This experiment tests the integration between the event research pipeline and
the separately built planetary engine. It does **not** release a dataset or
certify accuracy, coverage, a physical event time or historical UT1.

## Runtime and time-scale contract

On Windows, the `virgostars-planetary-node-native` addon was built offline
from a clean planetary checkout at revision
`f7df96fa600d4c14f9bae8ee812f91757b777aa1`, using its locked Cargo manifest.
The locally built addon SHA-256 was
`8b61d4c2784e250b83b41cd775f1a798cad7a05141e4038c638b82031d30759a`; the
JavaScript wrapper was
`5b0129b04876bfd18d214eb22862409ec71269250701980f4d359a476c1a46cc`.
The recorded source revision is self-reported: no signed build attestation is
claimed. The separately supplied classic DE441 file had SHA-256
`476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da`.
No addon, kernel, Swiss library or original input files are bundled here.

The existing long-range `calculateUt1` interface was used for Sun, Uranus
system barycenter and Neptune system barycenter. It accepts UT1 plus explicit
ΔT, whereas this research input is already **JD TT**. To address exactly the
desired TT numerically, the probe supplies the same JD in the UT1 field with
ΔT = 0 and checks the returned `jdTt`. This is an artificial API adapter,
**not** an estimate or representation of ancient UT1, UTC, or historical ΔT.
The API derives TDB using its own approximation; the approximation is not a
physical event-time error bound. No UT1 or UTC dates are produced by the probe.

At the same three test JDs, the separately exposed modern-frame API returned
`OUT_OF_RANGE` for year 855 and year 2150, and returned a value for the 1993
probe. The inspected revision guards JD TT `2415020.02–2488069.98` in that
API. It must not be used as if it covered the complete 0000–2200 MVP. The
long-range v1 interface has its own mixed long-term ecliptic conventions,
documented in the planetary repository; it is not automatically equivalent to
Horizons' IAU76/80 ecliptic of date. All three implementations use DE441, so
their comparisons are not independent validation of the kernel.

## Results at all 660 preselected TT midpoints

The input is the same authenticated unreviewed Swiss daily scan and its 660
midpoints as the [complete Horizons comparison](OUTER_TT_ALL_HORIZONS_2026-12-01.md).
The local planetary v1 residual `wrap(Uranus − Neptune − target)` stays below
1″ at all 660 midpoints; its maximum is **0.852714″**, candidate 261. At the
other 659 midpoints, the maximum absolute residual against the Swiss-selected
target is **0.001103″**. Horizons exceeds the same exploratory 1″ angular
triage on candidate 261. The different ecliptic/deflection models and printed
precision must be considered; these residuals do not imply timing accuracy.

An independent audit recomputes apparent-center spherical separations from
the recorded longitude, latitude and distance. It uses the 695,700 km nominal
solar radius from [IAU 2015 Resolution B3](https://arxiv.org/abs/1510.07674)
and a **30″ heuristic limb guard**. Only candidate 261 is
classified inside the apparent disk at the sampled midpoint; both targets in
the other 659 are classified outside the guard. This is a geometric screening
of the three apparent centers, not physical ray tracing or a guarantee about
the rest of the root bracket. The audit labels candidate 261
`solar_projection_needs_review`; other rows remain explicitly
`unreviewed_no_solar_flag`, not approved. The full 660-row
[derived comparison](evidence/outer-tt-planetary-crosscheck-2026-12-01.json)
has SHA-256
`b81eda7567187fe165beff980eda289956955e5a48610f406f431b8c2c85c4fd`.

## One solar-disk case

For the 120° candidate at proleptic Gregorian 855-05-30, the three numerical
TT sign brackets are:

| Calculation | JD TT bracket | Approximate time on that date (TT) |
| --- | --- | --- |
| Horizons | 2033492.44319590–2033492.44325377 | 22:38:12–22:38:17 |
| VirgoStars planetary v1 | 2033492.45448063–2033492.454489672 | 22:54:27.13–22:54:27.91 |
| Swiss/DE441 research scan | 2033492.4591064453–2033492.4591140747 | 23:01:06.80–23:01:07.46 |

The VirgoStars bracket is **16.17–16.26 minutes** after Horizons, and the
Swiss bracket is **6.65–6.67 minutes** after VirgoStars. The subsecond width
is only numerical root resolution; it is not a physical uncertainty. The
planetary model applies a guarded first-order point-mass solar deflection and
its source documents limits near the Sun. These observations do not establish
the correct physical direction through an opaque solar disk. C1 now requires
such candidates to remain in a review state even when a midpoint angular
threshold passes.

## Reproduction

Use a locally built, separately licensed planetary addon and a separately
obtained classic DE441 file. The probe verifies the supplied wrapper/native
hashes, kernel hash and pinned scan before opening the engine. It writes one
new file, never changes the source scan, and makes no network requests. The
raw local probe SHA-256 is
`19f2346b8f40812a186fdb3664778224905a980a7a1f420374b6874b91474650`;
its deterministic repeat matched. The output depends on the exact build and
platform and does not attest that an arbitrary binary matches source.

```text
cargo build --locked --offline --release --manifest-path bindings/planetary-node/Cargo.toml
node tools/probe_outer_virgostars.cjs --module <absolute-index.js> --module-sha256 <hash> --native-sha256 <hash> --kernel <absolute-de441.eph> --scan <absolute-daily.json> --source-revision <40-hex-git-revision> --output <new-probe.json>
python tools/audit_planetary_tt_probe.py --probe <probe.json> --horizons docs/evidence/outer-tt-horizons-midpoints-2026-12-01.json --refinement docs/evidence/outer-tt-solar-refinement-2026-12-01.json --daily <daily.json> --output <new-audit.json>
node --test tools/test_probe_outer_virgostars.cjs
python -m unittest discover -s tools -p test_audit_planetary_tt_probe.py -v
```

The first command runs in the planetary repository; the remaining commands run
in the event repository. The audit pins this specific local probe and reference
evidence; another build needs a new, separately reviewed audit. This check does
not solve Chiron before 675, certify any of the other pairs, or prove that the
660-event scan found every crossing.
