# Chiron integration: adaptive-step diagnosis and convergence probes

This updates the [previous independent-integration diagnostic](CHIRON_INDEPENDENT_INTEGRATION_2026-11-30.md).
The same pinned MPC state, local DE441 and JPL asteroid file, ASSIST 1.1.9,
REBOUND 4.4.11 and ERFA 2.0.1.5 were used. This is a development experiment,
not a release dataset, approved source, event-time validation or historical
uncertainty estimate.

## Slowdown and mitigation

From a saved nominal state near JD 1984758 TT, the original IAS15 setup at
`epsilon=1e-11` initially used day-sized steps, but after 1,000 steps progressed
only 252.65 days; the median of those steps was about `4.05e-5` days. Turning
off asteroid forces, GR, Earth/Sun harmonics or nongravitational forces one at
a time did not remove the collapse. Those tests alter the force model and do
not identify the underlying physical or numerical cause.

The installed ASSIST attachment changed REBOUND's `adaptive_mode` from
`prs23` to `global` without changing epsilon. Setting mode 2 (`prs23`) **after**
attaching ASSIST crossed more than 400 days from the same saved state in a
small number of steps at `epsilon=1e-11`. No minimum time step was imposed and
all the original force options remained enabled. Mode 3 also crossed this
short test, but is not otherwise assessed here. REBOUND documents both the
[adaptive criteria and caution about a minimum timestep](https://rebound.hanno-rein.de/integrators/ias15/).
The role of the adaptive criterion is experimentally demonstrated; the
underlying reason the `global` estimator collapsed is not established.

The correction applies to the **local research setup**, not an existing event
generator or public library API. The relevant sequence was:

```python
extras = assist.Extras(sim, ephem)  # retains ASSIST force callbacks
sim.ri_ias15.adaptive_mode = 2     # PRS23, after attachment
```

ASSIST and REBOUND were installed separately for local research; neither code,
binary, nor ephemeris is distributed here. Their installed metadata reports
GPL licenses; this repository adds no runtime dependency on them. The local
research scripts and results were not committed, which limits independent
reproduction; their inputs, configurations and output hashes are recorded here
and in the audit tool. The PRS23 epsilon is an adaptive-step setting, **not**
an accuracy guarantee and is not directly interchangeable with the `global`
criterion's epsilon.

## Selected numerical checks

We integrated backwards with PRS23 at `1e-19` and `1e-21`, without a step
floor. The nominal heliocentric geometric ecliptic J2000 longitude differences
between these two runs were `1.10e-8` degrees at JD 1967233.5 TT (year 0674)
and `6.36e-8` degrees at JD 1721059.5 TT (astronomical year 0000, 1 BCE).
These are selected agreement checks, not a proven global error bound or proof
of physical accuracy. Looser PRS23 values produced substantially different
ancient trajectories, so the numerical setting matters.

Using the identical 13 directed KEP covariance probes as the earlier
[sensitivity study](CHIRON_COVARIANCE_SENSITIVITY_2026-11-30.md), we integrated
all particles as massless in one simulation for each tolerance. Longitude is
heliocentric, geometric, ecliptic J2000 and in degrees. Each spread is the
largest shortest-angle difference from the nominal orbit among those 13 samples;
the last column is the largest same-sample difference between the two tolerances.

| Year (JD TT) | 13-probe spread from nominal | Largest 1e-19/1e-21 difference |
| --- | ---: | ---: |
| 2000 (2451544.5) | 0.000005126° | 1.14e-13° |
| 1700 (2341972.5) | 0.000828566° | 6.25e-12° |
| 0674 (1967233.5) | 5.588427° | 0.000001914° |
| 0000 (1721059.5) | 114.332183° | 0.000151293° |

The earlier Miriade study used **geocentric apparent ecliptic-of-date**
longitudes and DE431, whereas these runs use a different force model and
heliocentric geometric coordinates; the spreads must not be compared as if
they were identical observables. Six ±3 Cholesky directions are neither a
Monte Carlo nor a joint confidence region, and do not include all model and
observation systematics. Their disagreement demonstrates sensitivity in this
experiment, not the probability that any particular trajectory is correct.

For modern control, PRS23 `1e-21` and Horizons JPL#171 barycentric geometric
ICRF positions differ by `4.0900e-6`, `1.9292e-6` and `1.6066e-5` au at JD
2461200.5, 2451544.5 and 2341972.5 TDB respectively. The first two met the
loose, previously declared centering checks; the 1700 value had no predefined
limit. The source orbits and force models differ; these are not bounds on
actual historical error.

## More comparable Miriade diagnostic

To improve on the prior geometric-versus-astrometric comparison, the local
ASSIST calculation iterated light travel time between the target at emission
and Sun at reception, at the same TT dates converted to approximate TDB.
It was compared to Miriade's heliocentric astrometric J2000 ecliptic longitude.
The comparison uses the same MPC fit but distinct initial representations,
DE441/JPL-asteroid versus DE431 models, and potentially different remaining
corrections. Matching the light-time convention does not prove that the entire
observable or force model is identical.

| Year | ASSIST minus Miriade longitude |
| --- | ---: |
| 2026 | +0.000000475° |
| 2000 | +0.000082827° |
| 1700 | −0.001508328° |
| 0674 | +6.200526592° |
| 0000 | +60.000204453° |

These remain angular model differences, not event-time residuals or proof of
which historical trajectory is correct. Ancient TT/TDB conversion and source
time-scale assumptions are not independently resolved.

## Offline audit and outstanding work

`tools/audit_chiron_adaptive_convergence.py` checks pinned local report and
Miriade hashes, frame metadata, 13 sample labels, finite values and matching
epochs, then recalculates the tables. Its output SHA-256 was
`d0cc934fd919acb9d8c57d6df2c44a3df8be4f09aeecf2119a5364f5290cf82a`.

```text
python tools/audit_chiron_adaptive_convergence.py --help
python -m unittest discover -s tools -p 'test_audit_*chiron*.py' -v
```

The source event files still need authenticated time scales and generation
settings, independent reference roots, completeness checks across bodies and
aspects, and reviewed uncertainty limits. The 13 initial states and two
numerical tolerances cannot establish an accurate pre-675 Chiron ephemeris or
validate the historical event dataset. No new data is imported or packaged.
