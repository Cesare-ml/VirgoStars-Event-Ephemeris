# Chiron: small Gaussian covariance ensemble and numerical sensitivity

For a subsequent single-particle and checkpoint-schedule comparison of the
worst sample, see [the isolated-particle diagnostic](CHIRON_ISOLATED_CONVERGENCE_2026-12-01.md).

This is an exploratory numerical diagnostic, not validation of historical
Chiron events or a physical confidence interval. The local MPC orbit snapshot
and covariance are the same pinned inputs used by the
[directed-probe study](CHIRON_COVARIANCE_SENSITIVITY_2026-11-30.md).

## Method and assumptions

`tools/plan_chiron_gaussian_sample.py` checks the pinned MPC snapshot and its
six-dimensional KEP covariance, then uses a fixed seed (`20261201`) to draw
64 vectors from an **assumed Gaussian** distribution in those elements. It
retains the nominal state separately. The plan is reproducible and is fixed
before integration. This is not a fitted posterior: the Gaussian assumption,
observational systematics, potential non-gravitational effects and force-model
errors have not been independently characterized. A 64-draw empirical result
does not establish precise tail probabilities.

The 65 massless particles were propagated together backward from the MPC fit
epoch using the separately installed ASSIST/REBOUND environment documented
in [the earlier study](CHIRON_ADAPTIVE_CONVERGENCE_2026-11-30.md), with
DE441, the local JPL asteroid-perturber file, IAS15 PRS23 and four tolerance
settings. Four reports at `1e-19`, `1e-21`, `1e-23` and `1e-25` were audited
per sample. These tolerance parameters are not physical accuracy bounds.
The integrations, GPL tools and local ephemeris files remain external and are
not distributed. A [published Chiron dynamics study](https://acta.astrouw.edu.pl/Vol52/n3/pap_52_3_6.pdf)
also describes strongly chaotic evolution, but does not validate this
particular ensemble or the resulting event times.

Each spread below is the shortest circular difference from the nominal
heliocentric **geometric ecliptic J2000** longitude, in degrees. It is not a
geocentric apparent aspect-time uncertainty. The numbers are from the
`1e-25` run; the last column is the worst difference between matched samples
at `1e-23` and `1e-25`.

| JD TT | Median absolute spread, 64 draws | Maximum spread | Largest tolerance difference |
| ---: | ---: | ---: | ---: |
| 2451544.5, year 2000 | 0.00000209° | 0.00000840° | <0.000000001° |
| 2341972.5, year 1700 | 0.00020667° | 0.00067362° | <0.000000001° |
| 1967233.5, year 0674 | 1.03787° | 3.94946° | 0.00000407° |
| 1721059.5, year 0000 | 47.43533° | 148.60203° | 0.21457° |

At year 0674, 35 of 64 draws differed from nominal by more than 1°. At year
0000, 40 of 64 exceeded 30° and 19 exceeded 90°. These counts describe this
small conditional experiment only, not probabilities for Chiron's real
position. One sample (`draw039`) changed by approximately 0.202° between
`1e-21` and `1e-23`, and 0.215° between `1e-23` and `1e-25` at year 0000;
these runs have **not** established numerical convergence for every draw.
The largest tolerance difference at 0674 was approximately 0.00000485° for
`1e-19` versus `1e-21`, also not an uncertainty bound.

## Local evidence and limits

The pinned sample plan SHA-256 was
`dc9b8037e79a92faca218ccc21d515283b5bf92042247f168316768461e1344f`.
`tools/audit_chiron_gaussian_ensemble.py` checks the plan and all 65 labels at
each epoch and each tolerance, then computes spreads and matched-sample
differences. Its local output SHA-256 is
`2e8076ae4145872000f1fcfddb8cbfb8b7649b1a005c88f6675c35e9208a878d`.
The local integration script and inputs are not included, limiting
independent reproduction; report hashes and settings are recorded by the
auditor. Both the plan and audit explicitly set all release/coverage flags
to false.

```text
python tools/plan_chiron_gaussian_sample.py --help
python tools/audit_chiron_gaussian_ensemble.py --help
python -m unittest discover -s tools -p 'test_*chiron_gaussian*.py' -v
```

These observations support retaining **unknown**, not declaring that any
particular ancient trajectory is impossible. A defensible pre-675 dataset
still needs independently reproducible convergence, observational/model
systematics and an accepted event-time uncertainty. The experiment does not
generate or certify Chiron aspect events.
