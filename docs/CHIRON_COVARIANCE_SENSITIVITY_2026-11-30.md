# Exploratory Chiron covariance-axis sensitivity

This is a **small directional sensitivity experiment**, not a Monte Carlo,
historical confidence interval, independent trajectory validation or event
dataset. The distribution, model error and historical accuracy are not
established. No Chiron events were created or imported.

## Initial fit and predetermined probes

The local MPC Chiron orbit snapshot described in
[the preceding comparison](MPC_MIRIADE_CHIRON_COMPARISON_2026-11-30.md)
has SHA-256
`44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1`.
Its osculating epoch is JD 2461200.5 TT; the KEP elements and covariance are
for ecliptic ICRF, with semimajor axis in au, eccentricity dimensionless and
angles in degrees. The snapshot labels its planetary ephemeris DE431 and
force model AST17, and reports no nongravitational terms.

`tools/plan_chiron_covariance.py` checks the pinned source and six-by-six KEP
covariance, including diagonal consistency with the reported standard
deviations. It factors a normalized correlation matrix and makes the nominal
state plus positive and negative displacements of three standardized units
along each of six Cholesky directions. The Cholesky directions are not
principal axes. These 12 points are **not** random draws and do not bound a
99.7% joint-confidence region in six dimensions. The covariance is treated
as a local fit approximation, not proof that all uncertainty sources or
systematic errors are represented. The
[MPC orbit tutorial](https://docs.minorplanetcenter.net/tutorials/notebooks/mpc_tutorial_orbit_to_rebound/)
describes sampling the full covariance; this smaller experiment deliberately
does not estimate a distribution.

The local plan fixed the labels and two target epochs before the requests:
JD 1721059.5 and 1967233.5 TT, corresponding to astronomical years 0000 and
0674. Its SHA-256 was
`a1cd0f0ffc45e0dc13ef5701be3b56ab91c25eb2434cf975296c5633c0c71dba`;
regenerating it produced identical bytes. Miriade custom-target calls used
DE431, Earth geocenter, apparent ecliptic of date and spherical longitude in
degrees. Miriade also labels its `coosys` field J2000 `ec_ICRF`; the relation
between that metadata and the apparent-of-date description remains unresolved.
A request containing both epochs as a single very large step returned HTTP
400, so each epoch was requested separately.

## Results under the DE431 setting

Each recorded difference is the signed shortest circular longitude difference
between a probe and its nominal result at the **same instant**. These are
angular position differences, not event-time errors:

| TT epoch | Samples | Largest absolute difference from nominal |
| --- | ---: | ---: |
| JD 1721059.5, year 0000 | 13/13 | 178.0501° |
| JD 1967233.5, year 0674 | 13/13 | 7.1780° |
| JD 2451544.5, year 2000 | 3/13 | 0.01701″ |

The modern epoch was added **after** the initial plan as a control and has
only the nominal and first positive/negative probes; its value is not the
maximum across all directions. The year-0000 extreme is `axis2_minus`; at
year 0674 the extreme is `axis0_minus`. The year-0000 nominal and
`axis2_minus` requests were repeated after observing the results; each
repeat matched the original response **byte for byte**. Repeatability in
one service is not evidence of numerical accuracy or independence.

## Post-hoc planetary-model control

The same nominal and `axis2_minus` inputs were also requested at
JD 1721059.5 TT with DE406. Miriade reported the theory as
`DE406/LE406`. Relative to the DE431 results, their signed circular
longitude differences were −21.8803° and −179.6409°, respectively. Only
these two DE406 trajectories were tested. The underlying MPC fit used
DE431, and changing the planetary theory introduces a deliberate model
difference. This illustrates sensitivity of this calculation to its inputs
and settings; it neither identifies the cause nor measures model uncertainty.
All trajectories used Miriade; no independent integrator was checked.

## Reproduction and limits

The local response manifest records every response hash and explicitly marks
the incomplete 2000 control. Its SHA-256 is
`fd54476422186d3de3548b3c045212f7ca2d8aeaed2a20ccfd43badf06f8eb16`.
The combined audit, including post-hoc repeat and DE406 checks, produced
SHA-256 `827b4e944a5dfb835b0ae3a65e6c9f2f73e2c7dcf64ab67a407262b60a95d0fa`
in two offline runs. Individual DE406 response hashes were
`7546f97a03aea71f0a4f02d35513d76dd3e6e5c3184ec9ee46b42ab9ede0d166`
and `c5777a9dbdb5007688e239cca202464301ffc84de737b65c3513962dc3df218b`.
External MPC and Miriade responses, generated plan, manifest and outputs
remain local and are not redistributed.

```powershell
python tools/plan_chiron_covariance.py --help
python tools/collect_chiron_covariance_manifest.py --help
python tools/audit_chiron_covariance.py --help
python -m unittest discover -s tools -p '*chiron_covariance*.py' -v
```

The collector refuses missing probes unless `--allow-partial` is explicit;
the auditor independently reports missing labels and never silently fills
them. All three scripts require explicit local paths, make no network calls
and refuse to overwrite output files. Source hashes and metadata checks
provide traceability, not scientific accuracy. A defensible early-Chiron
release would still require an independently verified integration,
adequate covariance sampling and convergence analysis, model and
observation-systematics assessment, and a defined acceptance criterion.
