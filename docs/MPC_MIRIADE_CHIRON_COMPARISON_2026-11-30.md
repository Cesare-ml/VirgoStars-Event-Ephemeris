# MPC orbit and Miriade Chiron diagnostics

For a later exploratory propagation of selected covariance directions,
see [the sensitivity experiment](CHIRON_COVARIANCE_SENSITIVITY_2026-11-30.md).

This investigation compares one MPC orbit snapshot with Miriade responses
and a replay through that same service. It is not independent validation of
an ancient trajectory, a propagated uncertainty estimate, or a dataset
release. No Chiron events were created or imported.

## Pinned source snapshots

On 2026-11-30 the [Minor Planet Center Orbits API](https://docs.minorplanetcenter.net/mpc-ops-docs/apis/get-orb/)
was queried with a GET request carrying the documented JSON body `desig` for
`2060` and `1`. GET requests using only a URL query parameter returned HTTP
400; the JSON-body requests succeeded. The actual response was a two-item
array containing an orbit object and status 200. The returned
[MPC_ORB format](https://docs.minorplanetcenter.net/mpc-ops-docs/orbits/mpc-orb-json/)
contains elements, fit metadata and covariance. Its bytes are retained
locally, not redistributed.

The pinned Chiron snapshot reports osculating epoch MJD 61200.0 TDT
(JD 2461200.5 TT, 2026-06-09), ecliptic ICRF, planetary ephemeris DE431,
force-model label AST17, no nongravitational terms, semimajor axis
13.684267394222358 au, and fit timestamp 2026-11-28 17:37:47 UTC.
The selected-optical-observation count is 5,892. The saved Miriade MPCORB
observer response reports 5,879 observations; these fields may not have
identical selection definitions, and equality of the two fits is not
established. The MPC snapshot's quoted covariance and period uncertainty
describe that fitted solution and epoch; they have **not** been propagated to
historical dates here.

## Orbital-period scale

The MPC snapshot reports periods in days. Comparing them with previously
saved Miriade MPCORB metadata at JD 2451544.5 TT gives:

| Body | MPC period, days | Miriade metadata, days | MPC / Miriade |
| --- | ---: | ---: | ---: |
| Chiron | 18489.73788799 | 322.70680038 | 57.295780151 |
| Ceres | 1679.85312311 | 29.31896798 | 57.295779454 |

`180/π = 57.295779513...`; after scaling the Miriade numbers by this factor,
the relative differences from the separately retrieved MPC periods are
approximately −1.11e-8 for Chiron and +1.03e-9 for Ceres. The small remaining
differences can include different solution revisions and other conventions.
This is strong evidence of a **scale correspondence in the reported
metadata**, not proof of an internal implementation defect or a basis for
automatically modifying positions. The MPC periods also match a two-body
Kepler check of their reported semimajor axes using the solar constant cited
in [the preceding diagnostic](MIRIADE_PERIOD_DIAGNOSTIC_2026-11-30.md).

## Replay of the retrieved MPC elements

The Chiron MPC KEP elements and epoch were supplied to Miriade as a custom
asteroid target. For each epoch, a separate built-in MPCORB request was made
with the same Miriade options: TT, DE431, Earth geocenter, apparent
ecliptic-of-date spherical coordinates. The offline audit checks the custom
input against the pinned MPC elements and each response's target, date,
center, frame, units and source label. The response also labels `coosys`
as J2000 `ec_ICRF`; the relationship between this metadata and the
apparent-of-date description remains to be reconciled.

| Astronomical year | JD TT | Custom-current MPC minus built-in MPCORB longitude |
| --- | ---: | ---: |
| 0000 | 1721059.5 | +27.50900661° |
| 0674 | 1967233.5 | −1.09403708° |
| 2000 | 2451544.5 | −0.02742″ |
| 2026 | 2461200.5 | −0.00554″ |

Both trajectories were computed by the **same service**. The differences
compare one current MPC fit and Miriade's labelled solution, whose exact fit
and force-model provenance are not established. Their increasing divergence
backward in these four samples is consistent with sensitivity to input and/or
model choices, but is not a confidence interval and does not identify a
correct ancient orbit. A more recent orbital fit is not automatically a
validated year-0000 ephemeris.

The MPC response hash for Chiron is
`44ec8cf24ce859f812929843790b889ce1524c5189b1dbc3b54c75e29a95eed1`;
all other input hashes are pinned in the two audit scripts. The period report
SHA-256 is `92e6cbbc96c23c8124d146b3264a0520b31b7f6bccc83e4414f2c6a756723fbb`,
and the replay report SHA-256 is
`9978290079ab4b23cbc8e2c46c9d83bd200aa6c0133846fa01f8b0653b13bbaa`.
Both were reproduced offline. Run the scripts with `--help` for explicit
local input paths; both fail on a hash mismatch or an existing output file.

```powershell
python tools/audit_mpc_miriade_periods.py --help
python tools/audit_mpc_miriade_replay.py --help
python -m unittest discover -s tools -p 'test_audit_mpc_miriade*.py' -v
```

Chiron before 675, the first three days of 675, source time-scale conventions
and astronomical acceptance criteria remain unresolved. A credible release
would require documented model provenance, independent comparisons and
uncertainty propagation suitable for the requested epochs.
