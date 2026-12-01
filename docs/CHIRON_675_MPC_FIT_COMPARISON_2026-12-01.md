# Chiron in 0675: fitted-orbit and integrator comparison

For subsequent same-integrator state and asteroid-force sensitivity tests,
see [the controlled comparison](CHIRON_675_CONTROLLED_FORCE_TEST_2026-12-01.md).

This is a research diagnostic, not validation of a historical orbit or event
dataset. It follows the [675 boundary investigation](CHIRON_675_FIRST_DAYS_2026-12-01.md)
and the [MPC fit replay](MPC_MIRIADE_CHIRON_COMPARISON_2026-11-30.md).

## Comparing fitted inputs in the same service

The saved MPC Chiron orbit snapshot is pinned by SHA-256
`44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1`.
Its fit epoch is JD 2461200.5 TT. The custom target's six KEP elements and
epoch were checked against this snapshot before sending them to
[IMCCE Miriade](https://ssp.imcce.fr/webservices/miriade/api/ephemcc/).
The Miriade named MPCORB fit is a separate service-provided solution; its
precise fit and force-model provenance are not established. These solutions
may share observations and are not independent samples of uncertainty.

The same service computed the custom fit at the nine previously sampled
epochs, every 12 hours from JD 1967598.5 to 1967602.5 TT. Its reported
coordinates are Earth-geocentric apparent ecliptic of date, DE431. Relative
to the named MPCORB response, the custom-fit longitude is **1.004°–1.008°
smaller** over those samples. Relative to the named ASTORB response it is
**10.657°–10.705° smaller**. At the final three epochs, where the separately
installed Swiss Chiron source returns a value, custom minus Swiss is
**+0.19314° to +0.19334°**. These are angular differences at fixed times,
not event-time errors or confidence bounds. Miriade's J2000 `coosys` metadata
and apparent-of-date description, and other frame/correction differences,
remain to be reconciled. The results do not identify a correct model.

Using the same 14 local Swiss partners and 12-hour finite-grid sign-change
procedure as the previous investigation, the custom fit produced one candidate
Moon–Chiron sextile bracket in the first three days. A **post-hoc** three-hour
rescan reproduced the shared 12-hour samples and narrowed that candidate to
JD TT **1967599.125–1967599.25**, or January 1, 15:00–18:00 TT in proleptic
Gregorian year 0675. The earlier named MPCORB candidate was 18:00–21:00 TT;
the brackets share an endpoint, and these intervals do not establish an exact
time, physical event or error bound. This mixed-provider comparison samples
only selected times and can miss tangencies or multiple crossings. It uses
the same Miriade propagation service for the two fit comparisons and does not
validate either trajectory.

## Comparing two integrators with the saved MPC fit

In a separately installed ASSIST/REBOUND environment, the MPC Cartesian state
was integrated with the local classic DE441 and a JPL asteroid-perturber file.
The state was rotated from ecliptic to equatorial ICRF; the same fit was
supplied to Miriade as KEP elements. Prior checks found these two initial
representations close at the fit epoch, but their extrapolations need not
remain close. For a more comparable observable, the local calculation
iterated one-way light time from the Sun at reception to Chiron at emission,
then reported heliocentric **astrometric ecliptic J2000** longitude. Miriade
was separately asked for heliocentric astrometric J2000 rectangular coordinates
for the custom target at JD 1967601.5 TT, and the same observable from saved
requests was used at three modern control epochs. TT to TDB in the local
integration uses a geocentric ERFA approximation whose ancient validity has
not been independently established.

| JD TT (astronomical year) | ASSIST minus Miriade longitude | Local `1e-21` minus `1e-25` |
| --- | ---: | ---: |
| 2461200.5 (2026) | +0.000000475° | 0.000000000° |
| 2451544.5 (2000) | +0.000082827° | 0.000000000° |
| 2341972.5 (1700) | −0.001508328° | −0.000000000034° |
| 1967601.5 (0675) | +5.670350023° | +0.000004055° |

These are position differences, **not aspect-time errors or validated
uncertainties**. ASSIST uses DE441 plus a separate asteroid file and a CAR
initial state; Miriade uses DE431 and the submitted KEP elements. Their
perturbations, coordinate handling and remaining light/relativity corrections
may differ. Two local numerical settings at one epoch do not prove
convergence; [previous isolated runs](CHIRON_ISOLATED_CONVERGENCE_2026-12-01.md)
also exposed a much more sensitive covariance draw. The comparison shows an
unresolved disagreement on a closer observable; it does not isolate a unique
cause or show which propagation is physically correct.

## Reproducibility and boundaries

The [derived audit](evidence/chiron-675-mpc-model-audit-2026-12-01.json)
contains input hashes, sample differences, conditional candidate brackets and
false certification flags. It was reproduced from pinned local inputs. The
MPC source response, custom target, IMCCE responses, local input grids, ASSIST
and REBOUND libraries, and both ephemeris files remain external and are not
included. The fetcher makes a single explicitly requested IMCCE call and will
refuse to overwrite an output; the integration and audit do not use network.

```text
python tools/fetch_chiron_675_custom_miriade.py --help
python tools/integrate_chiron_675_lighttime.py --help
python tools/audit_chiron_675_mpc_models.py --help
python -m unittest discover -s tools -p 'test_*chiron_675*.py' -v
```

These candidate intervals cannot yet be shipped as a stable dataset. Accepted
historical uncertainty, a comparable independent force-model assessment,
actual event-time validation and 0000–0674 coverage remain open.
