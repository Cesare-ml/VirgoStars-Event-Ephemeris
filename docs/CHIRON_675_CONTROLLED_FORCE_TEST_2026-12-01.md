# Chiron 0675: controlled local initial-state and force comparisons

For a subsequent same-service Cartesian-input control at five epochs, see
[the Miriade comparison](CHIRON_MIRIADE_CARTESIAN_2026-12-01.md).

This diagnostic follows the [MPC fit and integrator comparison](CHIRON_675_MPC_FIT_COMPARISON_2026-12-01.md).
It does not validate Chiron's ancient orbit, generate events, measure physical
uncertainty or establish scientific coverage. It narrows two hypotheses for
the previously observed approximately +5.67° difference between ASSIST and
Miriade at JD 1967601.5 TT; that earlier comparison used **astrometric**
heliocentric J2000 longitude, while the tests below use **geometric** longitude.
The two measurements cannot be subtracted as if they were identical observables.

## Method

The pinned MPC snapshot (SHA-256 `44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1`)
contains both osculating Cartesian and Keplerian representations at JD
2461200.5 TT. The Keplerian state is constructed using the local ASSIST solar
mass and REBOUND's two-body conversion. Both heliocentric ecliptic J2000
states are rotated to equatorial coordinates and integrated as separate
massless particles in independent ASSIST/REBOUND IAS15 simulations. For each
pair the force settings and exact-finish checkpoints are the same. The same
four TT epochs were used in each run, from 2026 backwards to early 0675, with
two adaptive epsilon settings, `1e-21` and `1e-25`. The integrator uses a
geocentric ERFA TT-to-TDB approximation; historical validity is not independently
established. The local classic DE441 file and JPL small-body perturbation file
are checked by hash but native file use was not independently traced.

The second experiment starts both simulations from the same Cartesian state,
disabling only ASSIST's `ASTEROIDS` force for the variant. The baseline uses
Sun, planets, asteroid perturbations, Earth/Sun harmonics, EIH relativistic
terms and the nongravitational option; no nongravitational coefficients were
provided. The no-asteroids run is a controlled sensitivity experiment, not a
representation of Miriade's force model. We have not established the precise
Miriade perturber set or force implementation.

## Results at JD 1967601.5 TT

All angles are signed shortest differences in heliocentric **geometric**
ecliptic J2000 longitude, variant minus baseline. Vector distances are in au.

| Experiment | epsilon | Longitude difference | Position distance |
| --- | ---: | ---: | ---: |
| KEP vs CAR, same forces | 1e-21 | −0.000001262° | 0.000000368 au |
| KEP vs CAR, same forces | 1e-25 | −0.000000693° | 0.000000202 au |
| Without vs with asteroids | 1e-21 | +0.051434755° | 0.015008964 au |
| Without vs with asteroids | 1e-25 | +0.051438680° | 0.015010110 au |

The two initial representations are almost identical at the fit epoch
(position distance 2.72e-14 au in this local conversion). Under these specific
conditions their 0675 geometric longitudes also remain close. Turning off all
asteroid perturbations changes the result substantially more, but the measured
effect is still much smaller than the earlier cross-service astrometric
difference. These observations do not identify the cause of the latter: force
models, ephemerides, observables, numerical behaviour and other conventions
still differ. Two epsilon settings do not prove numerical convergence, and
one initial fit cannot bound orbital uncertainty.

## Reproducibility

The four project-generated, unreviewed difference summaries are
[`representation/1e-21`](evidence/chiron-mpc-representation-1e-21-2026-12-01.json),
[`representation/1e-25`](evidence/chiron-mpc-representation-1e-25-2026-12-01.json),
[`asteroids/1e-21`](evidence/chiron-mpc-asteroids-1e-21-2026-12-01.json), and
[`asteroids/1e-25`](evidence/chiron-mpc-asteroids-1e-25-2026-12-01.json).
They retain hashes, versions, force settings, epochs and explicit false
certification flags. They contain differences, not third-party source files or
an event dataset. One repeated asteroid/1e-21 run produced the same SHA-256
`6a4be4e79c5294d31747eefb2c41acbcac93109989e60955eec7f1d371c120b6` on the same
host; this establishes local byte repeatability, not independent validation.
Source snapshot, kernels and external libraries remain local.
The script requires explicit input paths, verifies all three hashes and refuses
to overwrite an existing report. Use `--help` for the two experiment and
epsilon choices. Synthetic and pinned-summary tests run with:

```text
python -m unittest discover -s tools -p test_compare_chiron_mpc_initial_states.py -v
```

Independent historical event checks, the cause of the inter-service
disagreement, pre-675 Chiron and complete 0000–2200 aspect coverage remain open.
