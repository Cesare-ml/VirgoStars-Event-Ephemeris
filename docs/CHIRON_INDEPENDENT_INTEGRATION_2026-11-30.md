# Exploratory independent integration of Chiron

This diagnostic uses a separate integrator and the existing MPC orbit. It is
**not** validation of a historical trajectory, an uncertainty interval, or an
event dataset. No new event or coverage window was generated or approved.

## Inputs and method

The initial orbit is the MPC snapshot pinned in the
[previous comparison](MPC_MIRIADE_CHIRON_COMPARISON_2026-11-30.md), SHA-256
`44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1`.
Its heliocentric, ecliptic ICRF Cartesian state is at JD 2461200.5 TT, in au and
au/day. We rotated by the snapshot's 84381.448 arcsecond obliquity to equatorial
ICRF, added the Sun's barycentric state, and integrated backwards in TDB.
Geocentric ERFA `dtdb` supplied the TT-to-TDB offset; the historical use of that
approximation has not been independently validated. The MPC fit is labelled
DE431/AST17 and no nongravitational terms; the integration uses a different
planetary and perturbation model. The ASSIST force list included the
non-gravitational option, but no particle-specific non-gravitational coefficients
were supplied. No inference is made about the unmodelled physical uncertainty.

The isolated Linux environment reported ASSIST `1.1.9` (Git hash
`2f41a5a37207c997e75fa705e3413665f9df9ee4`), REBOUND `4.4.11`/IAS15 and
ERFA `2.0.1.5`. The conda package was named `assist-1.1.11` although its imported
module and Python metadata both reported `1.1.9`; the discrepancy is unresolved.
ASSIST, REBOUND and their dependencies were installed separately for this
experiment and are not bundled or added as library dependencies. Locally used
input files were the owner's classic DE441, observed SHA-256
`476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da`, and the
[JPL asteroid perturbation file](https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/sb441-n16.bsp),
observed SHA-256 `919d612ce3c72a78fc7158f9120156542d0f21e6b8b052e4c1339c759747fd90`.
These observed hashes identify local bytes, not independently signed checksums.
Neither file is redistributed here. ASSIST returned nonfinite asteroid
velocities; the separate position check below does not verify those velocities.

Using the DE441 solar GM, independent conversion of MPC's Keplerian elements
to Cartesian initial conditions matched the MPC Cartesian position to
`2.71e-14` au and velocity to `6.68e-18` au/day. This checks initial-state
representation, not the later integration or its physical model.

## Modern controls

At five sampled dates, ASSIST Sun and Earth barycentric ICRF states matched
[JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html) DE441 states
within `4.45e-16` au and `7.36e-18` au/day. The same planetary solution is used
on both sides, so this is a reader/reference check, not independent validation
of DE441. At the same dates a separate SPK reader reconstructed Ceres barycentric
positions from its heliocentric segment plus the Sun within `2.5e-16` au.

The table compares the integrated Chiron barycentric **geometric ICRF** state
with Horizons Chiron solution JPL#171, not the same orbit fit. Horizons epochs
are TDB; distances are Euclidean position differences, not uncertainties. Before
running, loose frame/centering sanity limits of `1e-4` au for 2026 and `1e-3` au
for 2000 were declared; both passed. The 1700 row had no predetermined limit.
Both fits are constrained by observations, and force models differ; this is not
an independent historical orbit truth.

| JD TDB | ASSIST minus Horizons, position norm (au) | IAS15 1e-9 vs 1e-11 position norm (au) |
| ---: | ---: | ---: |
| 2461200.5 | 4.0900e-6 | 0 |
| 2451544.5 | 1.9292e-6 | 2.31e-14 |
| 2341972.5 | 1.6066e-5 | 6.65e-12 |

## Historical diagnostic and limitations

At each JD TT below, ASSIST reports a heliocentric **geometric** ecliptic J2000
longitude and Miriade reports a heliocentric **astrometric** ecliptic J2000
longitude, using its [documented API](https://ssp.imcce.fr/webservices/miriade/api/ephemcc/).
The latter uses DE431 and MPC KEP elements; ASSIST uses DE441, the separate
JPL perturbation file, and the MPC CAR state. Both derive from the same current
MPC fit, but use different integrations, inputs and corrections. These are
direction differences, **not event times** or an error bound. Because geometric
and astrometric coordinates are not identical observables, especially the
small 1700 difference is not an accuracy test. The year numbering is
astronomical, so year 0000 exists in this calculation.

| JD TT | Year | ASSIST 1e-9 longitude | Miriade longitude | Signed shortest difference |
| ---: | ---: | ---: | ---: | ---: |
| 2341972.5 | 1700 | 178.658566° | 178.657781° | +0.000785° |
| 1967233.5 | 0674 | 321.397345° | 315.195444° | +6.201901° |
| 1721059.5 | 0000 | 119.530555° | 59.528697° | +60.001859° |

Two 1e-9 runs with different intermediate exact-finish checkpoints differed by
`0.000000291°` at 0674 and `0.000001668°` at 0000. This is a scheduling
check at one tolerance, **not** convergence. Attempts at 1e-10 and 1e-11
did not reach 0674 during the allotted runs and were stopped; one 1e-11
checkpoint run reached JD 1984392.75 TT but progressed very slowly around
JD 1984xxx. No cause has been established and no converged 0674/0000 result
is claimed. The discrepancy does not establish which model is correct.

## Local evidence and offline audit

The original generated input/output and temporary research scripts remain
local; they are not scientific data published with the package. The script
hashes for the modern control, historical control, checkpoint run, and Miriade
queries were respectively `f465a672556e168090b561f4a5e8379b6a65b4c6816f56b7dcbd9a4b79f0c4a7`,
`23ad9b6915dd4b8ea80e7c882af3db6da9ccbfaead897ad5fd28c3c49ecf0ac6`,
`fd9b205b68339654f5cfb1152459380f17e7c231057dcd7055c65a099672ac12`, and
`722db03026a74fc82cb43bfde147229bae3e5f810c16f17e32339327a46505b1`.
They use explicit local paths and are not included in the repository; this
limits reproduction to someone with those local inputs and scripts. The
standard-library `tools/audit_assist_chiron.py` independently checks the pinned
report/response hashes and coordinate metadata and recomputes the table. Its
offline output SHA-256 was
`ead41992684a12436d4b622488489cce072162b10a290b299590b6508ca349fc`.

```text
python tools/audit_assist_chiron.py --help
python -m unittest discover -s tools -p test_audit_assist_chiron.py -v
```

Further work must diagnose the strict-tolerance slowdown, obtain a converged
solution with fully comparable observables, assess force-model and observation
systematics, propagate a justified covariance sample, and define an acceptance
criterion before considering historical Chiron events for scientific review.
