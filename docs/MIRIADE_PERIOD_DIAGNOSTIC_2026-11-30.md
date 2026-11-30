# Miriade period-metadata diagnostic

For a later comparison with actual MPC orbit snapshots and a custom MPC-element
replay, see [the MPC/Miriade follow-up](MPC_MIRIADE_CHIRON_COMPARISON_2026-11-30.md).

This local diagnostic investigates a metadata inconsistency in previously
obtained Chiron responses. It does **not** validate the historical orbit,
backfill an event, quantify ancient trajectory uncertainty or certify any
coverage. Chiron before 675 and the first three days of 675 remain missing
from the available collection.

## Inputs and settings

On 2026-11-30, Miriade `ephemcc` was requested for asteroids `a:2060`
(Chiron) and `a:1` (Ceres, as a control), independently selecting `astorb`
and `mpcorb`. Observer-state requests used heliocenter `@sun`, TT,
planetary theory DE431, astrometric J2000, rectangular ecliptic coordinates
and three dates one hour apart around JD 2451544.5 and 2461400.5. The latter
is 2026-12-26 00:00 TT, the osculation date in both returned CSVs. Position
units are au; velocity units are au/day. These are **astrometric states**,
not independently established instantaneous geometric states. Miriade's
[API documentation](https://ssp.imcce.fr/webservices/miriade/api/ephemcc/)
describes these options.

Separate `-get=orbital_params` requests for both source labels produced
byte-identical CSV responses for each body: SHA-256
`a8ffeadf4526a32b16f48610c545760cbc3d2d2335af4447161a406fc2ce2b68`
for Chiron and
`1b00b81403f25edae2591c1fad03b27fc5b7bfa3e1540b7a324fa230e371888a`
for Ceres. The CSV format resembles the documented ASTORB response and
contains semimajor axes 13.67701265 and 2.76663997 au respectively. Identical
bytes alone do not establish why the endpoint returned them, or authenticate
which actual elements were used by the observer calculation for each label.

## State-derived consistency check

For each returned middle state, compute a *two-body proxy*:
`1/a = 2/|r| - |v|²/GM_sun` and `P = 2π sqrt(a³/GM_sun)`. We use
`GM_sun = 132712440041.279419 km³/s²` from the
[JPL DE440/DE441 paper](https://ssd.jpl.nasa.gov/doc/Park.2021.AJ.DE440.pdf)
and the [IAU 2012 exact astronomical unit](https://www.iau.org/static/resolutions/IAU2012_English.pdf).
These proxies neglect perturbations, source-specific constants and the
distinction between astrometric and geometric states; they are not claimed as
precise osculating elements. A central finite difference of the hourly
positions also checks the scale of the returned velocities. At the 2026
epoch the largest component difference was about 3.72e-8 au/day for Ceres
and 9.51e-9 au/day for Chiron; this does not determine the error source.

| Body and requested source | Reported period, days | State-derived proxy, days | Proxy / reported |
| --- | ---: | ---: | ---: |
| Chiron ASTORB | 18475.0363 | 18475.0461 | 1.000001 |
| Chiron MPCORB | 322.7068 | 18475.0406 | 57.2502 |
| Ceres ASTORB | 1680.8440 | 1680.8439 | 1.000000 |
| Ceres MPCORB | 29.3190 | 1680.8431 | 57.3295 |

At JD 2451544.5 TT, the corresponding proxies were 18,329.4875 and
18,329.4817 days for Chiron ASTORB/MPCORB, and 1,680.7113 and 1,680.7105 days
for Ceres. Different epochs need not produce the same two-body elements.
Miriade labels all four reported metadata periods as days. The two MPCORB
ratios are close to, but not equal to, 180/π. A units or scaling problem is
a hypothesis, **not an identified cause**: the source elements and their
epochs were not independently authenticated. The near-agreement between
current ASTORB and MPCORB state-derived scales does not prove either model's
accuracy or explain their large ancient longitude differences.

The independently published [NIMAv18 solution](https://lesia.obspm.fr/lucky-star/obj.php?p=1459)
lists approximately 50.70 years for Chiron at its own 2025 epoch. This
corroborates the order-of-magnitude concern but uses a different fit and epoch.
No source response, SPK, code or dataset is included in this repository.

## Replay from explicit CSV elements

The Chiron CSV's numerical elements and osculation date were supplied back to
Miriade as a custom asteroid target through the documented `-target`
interface. The input included the CSV's semimajor axis, eccentricity,
inclination, node, perihelion argument, mean anomaly, CEU, CEU rate and H/G
values. The response was compared with previously saved, separately pinned
ASTORB and MPCORB responses at JD 1721059.5, 1967233.5 and 2451544.5 TT
(astronomical years 0000, 0674 and 2000). All three used Earth geocenter,
DE431, apparent ecliptic of date and longitude/latitude in degrees.

At each of the three dates the explicit-input result matched the ASTORB
response's printed longitude and latitude, and the recorded observer distance
had zero difference at returned floating-point precision. The signed
longitude differences between this replay and the MPCORB-labelled results
were approximately **+36.546804°**, **+10.517353°** and **+0.64856″**,
respectively. This corroborates that the tested CSV and custom input reproduce
those three ASTORB-labelled positions under Miriade's calculation. It does
not establish why the endpoint returned identical CSV bytes for both labels,
what MPCORB elements were actually used, or which ancient model is correct.
All comparisons use the same service and are not independent trajectory
validation.

The year-0000 custom request first timed out at 60 seconds; a separate retry
with a 150-second limit returned the saved response. The offline
`tools/audit_miriade_csv_replay.py` verifies the two CSV hashes, checks that
the custom input matches their numeric elements, and validates the nine
response hashes, target labels, frame, units and epochs. Its local report
SHA-256 is
`e739cd7b0ab650289207ecf02f30664f65f6f708bdd270d98cbebb4c493a1ba8`.
The tool's `--help` lists the caller-supplied file paths; it does not make
network requests or overwrite an existing report.

## Reproduction

The offline `tools/audit_miriade_period_metadata.py` checks 12 locally saved
inputs against fixed SHA-256 values, validates body, source label, time scale,
center, frame, units and dates, then writes a new report without overwriting.
All input hashes are in the script. The local report SHA-256 is
`45f4e7be65bbbedf618b4c81824ecb0d44503a8d7df996577196ce4e74b35ea7`.
Inputs and report remain local.

```powershell
python tools/audit_miriade_period_metadata.py `
  --states-2000 <local-2000-response-directory> `
  --states-2026 <local-2026-response-directory> `
  --elements <local-elements-response-directory> --output <new-report.json>
python -m unittest discover -s tools -p test_audit_miriade_period_metadata.py -v
python tools/audit_miriade_csv_replay.py --help
python -m unittest discover -s tools -p test_audit_miriade_csv_replay.py -v
```
