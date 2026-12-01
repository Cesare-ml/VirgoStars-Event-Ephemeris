# Chiron: isolated-particle numerical convergence diagnostic

This experiment follows the [64-draw Gaussian sensitivity study](CHIRON_GAUSSIAN_ENSEMBLE_2026-12-01.md).
It does **not** validate the historical orbit, assign a physical confidence
interval, recover aspect events, or certify an ephemeris. Its purpose is to
test whether a numerical discrepancy in `draw039` persists when that sample
is integrated separately from the other 64 massless particles.

## Reproducible setup

The original pinned plan is used unchanged: its current MPC fit, assumed
Gaussian KEP covariance and drawn samples are described in the earlier study.
Only `nominal` and the previously identified `draw039` are selected. Each
is integrated **alone** from JD 2461200.5 TT using separately installed ASSIST
1.1.9, REBOUND 4.4.11 IAS15 and ERFA 2.0.1.5, the owner's classic DE441 file,
and the separately obtained JPL asteroid-perturber file. Their input hashes
are checked by the adapter. The time argument is converted using the same
geocentric ERFA `dtdb` approximation as before; ancient validity is not
independently established. Kernel bytes are hashed but the files actually
opened by the native libraries are not independently traced.

The observed ASSIST defaults contain Sun, planets, asteroid perturbers,
Earth/Sun harmonics, EIH relativistic terms and the non-gravitational option;
no per-particle non-gravitational coefficients were supplied. No minimum step
is imposed. PRS23 adaptive mode 2 is set **after** attaching ASSIST, as in the
earlier experiment. The development adapter checks this force configuration
and zero minimum step. IAS15 `epsilon` is an adaptive numerical setting, not a
physical accuracy guarantee; see [REBOUND's IAS15 documentation](https://rebound.hanno-rein.de/integrators/ias15/).

Four settings (`1e-21`, `1e-23`, `1e-25`, `1e-27`) were run with exact-finish
checkpoints at the same four JD TT epochs as the earlier ensemble. At `1e-25`
each orbit was also integrated **directly** to the year-0000 epoch without the
three intermediate checkpoints. These scheduling and tolerance comparisons
were fixed before running; the original worst sample was selected **after** the
earlier ensemble results, so it is not an unbiased sample of the uncertainty
distribution. One `draw039` / `1e-21` checkpoint run was repeated with the
same setup and produced identical bytes. That is repeatability on one local
environment, not numerical convergence or independent physical validation.

## Numerical differences

Each value below is the absolute shortest-angle difference in **heliocentric
geometric ecliptic J2000 longitude**, in degrees, between two single-particle
runs for the *same* initial sample. Astronomical year 0000 means 1 BCE.

| JD TT (year) | Sample | `1e-21` vs `1e-23` | `1e-23` vs `1e-25` | `1e-25` vs `1e-27` |
| --- | --- | ---: | ---: | ---: |
| 1967233.5 (0674) | nominal | 0.000001421 | 0.000000150 | 0.000003670 |
| 1967233.5 (0674) | draw039 | 0.000001515 | 0.000000911 | 0.000001169 |
| 1721059.5 (0000) | nominal | 0.000008143 | 0.000000860 | 0.000021027 |
| 1721059.5 (0000) | draw039 | 0.089378 | 0.053821 | 0.068730 |

At year 0000, `draw039` differed by **0.286875°** between its direct and
checkpoint runs at `1e-25`, and by **0.271987°** between its single-particle
and earlier 65-particle checkpoint runs at that same setting. The corresponding
differences for `nominal` were 0.000011744° and 0.000022497°. The direct vs
checkpoint `draw039` barycentric ICRF position-vector norm difference was
0.052642 au; the summary also records velocity differences in au/day. These
are differences between the specified computational paths, not bounds on the
true position. They do not identify a unique cause or establish that a smaller
epsilon must monotonically improve the result.

At the year-0000 endpoint this experiment therefore does **not** establish
numerical convergence for `draw039`, even though the same initial conditions
are repeatable in an identical local rerun. The earlier conditional Gaussian
spread and force-model/observation uncertainties also remain; none of these
figures is a geocentric apparent aspect-time uncertainty. More comparable
independent integrations and a reviewed physical uncertainty criterion are
needed before considering pre-675 Chiron events for release.

## Artifacts and checks

The adapter `tools/integrate_chiron_isolated.py` requires explicit paths and
never downloads data or overwrites reports. It is a development-only bridge;
ASSIST, REBOUND, their GPL-licensed dependencies, MPC input, raw integrations
and the DE441 and asteroid kernels are not bundled. The
[derived comparison](evidence/chiron-single-ensemble-audit-2026-12-01.json)
contains only measurements, source hashes and false release flags. The offline
auditor checks all ten single-particle report hashes, all three corresponding
earlier 65-particle report hashes, coordinate/time metadata and finite vector
fields before recomputing longitude and vector differences.

```text
python tools/integrate_chiron_isolated.py --help
python tools/audit_chiron_isolated_convergence.py --help
python -m unittest discover -s tools -p '*chiron_isolated*.py' -v
```

The output contains no event timestamps and cannot be consumed as an event
dataset. Source times, other body/aspect gaps, actual historical Chiron
accuracy and scientific release review remain open.
