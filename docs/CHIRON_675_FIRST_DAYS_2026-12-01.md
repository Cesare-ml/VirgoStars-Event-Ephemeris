# Chiron in the first days of 0675: model-dependent candidate intervals

For a subsequent saved-MPC-fit and more comparable two-integrator test, see
[the MPC fit comparison](CHIRON_675_MPC_FIT_COMPARISON_2026-12-01.md).
The source checkout additionally offers an explicitly unreviewed, caller-supplied
[research report reader](CHIRON_675_REPORT_READER_2026-12-01.md).

This is a research comparison, **not** a verified ephemeris or a stable event
dataset. It investigates the first three days missing from the
[local Swiss scan](CHIRON_0675_PARTIAL_2026-11-29.md). The returned intervals
are not exact event times and must not be imported as certified events.

## Sources and conventions

Separately requested [IMCCE Miriade ephemcc](https://ssp.imcce.fr/webservices/miriade/api/ephemcc/)
positions use Chiron `a:2060`, ASTORB or MPCORB osculating inputs, planetary
theory DE431, relativistic perturbations, Earth geocenter, TT, and the service's
apparent ecliptic-of-date option. The two fits can share observations and are
not statistically independent samples of uncertainty. Miriade's response also
labels `coosys` as J2000 `ec_ICRF`; how that metadata relates to its apparent
of-date frame still needs reconciliation. Its returned numbers before the Swiss
limit do not themselves validate a historical orbit.

The separately installed local Swiss Ephemeris 2.09.03 was sampled using
`swe_calc` with TT, `SEFLG_SWIEPH | SEFLG_SPEED`, Earth geocenter and apparent
tropical ecliptic-of-date longitudes. It reported Chiron unavailable below
JD 1967601.5 TT and returned positions from that boundary onward. The local
`seas_06.se1` hash was checked, but the native files actually opened were not
independently traced. Neither the kernel nor the Swiss implementation is
distributed here. The declared south true node and osculating perigee are the
180° opposites of the true north node and osculating apogee, respectively;
they are explicit project conventions, not independently computed points.

Nine epochs, every 12 hours from JD 1967598.5 to 1967602.5 TT, were fixed
before querying the services. On the first six epochs Swiss returned its
out-of-range result for Chiron. The two Miriade Chiron solutions differ by
**9.653°–9.697°** in apparent longitude across the nine samples. At the
three epochs where the Swiss local source also returns Chiron, ASTORB differs
from it by **10.850°–10.862°** and MPCORB by **1.197°–1.198°**. These are
signed shortest-angle position differences, not statistical error bounds or
event-time uncertainties; they do not establish which trajectory is correct.
As a limited coordinate sanity check, the Miriade–Swiss Sun longitude
difference at the same nine epochs is approximately **+2.009 arcseconds**.
The Sun check does not reconcile all frame corrections or validate Chiron.

## Finite-grid exploratory candidates

For the missing half-open interval `[1967598.5, 1967601.5)` TT, the nine
12-hour samples were used to compare each Miriade Chiron longitude with 14
separately sampled local Swiss bodies/points and directed angles 0°, 60°, 90°,
120°, 180°, 240°, 270° and 300°. The two providers use different models and
their remaining correction conventions have not been proven identical. A
strict residual sign change, excluding the ±180° wrap, indicates only a
**candidate interval under that mixed convention**. No exact-zero sample
occurred. Sparse sampling can miss tangencies, multiple crossings or rapid
oscillations; it cannot establish complete coverage.

After the 12-hour results were inspected, both Miriade sources and the Swiss
partners were sampled at three-hour intervals over the selected candidate
windows. Source metadata and shared epoch values were checked against the
original grid. This **post-hoc, same-provider** refinement narrows the observed
sign-change intervals but is not independent root validation:

| Chiron fit | Relationship | JD TT interval | Proleptic Gregorian TT interval |
| --- | --- | --- | --- |
| ASTORB | Moon sextile, directed 60° | 1967600.0–1967600.125 | Jan 2, 12:00–15:00 |
| ASTORB | North true node trine, directed 120° | 1967599.5–1967599.625 | Jan 2, 00:00–03:00 |
| ASTORB | South true node sextile, directed 300° | 1967599.5–1967599.625 | Jan 2, 00:00–03:00 |
| MPCORB | Moon sextile, directed 60° | 1967599.25–1967599.375 | Jan 1, 18:00–21:00 |

The two nodal relationships are simultaneous by the declared antipode
convention, not two independent physical occurrences. The two Moon intervals
are separated by at least 15 hours, illustrating that the selected fit matters.
The fine grid was applied only to the coarse candidates, not as an independent
full three-hour scan of all pairs. TT calendar labels above are not UTC.

## Reproduction and limitations

The small project-generated [coarse audit](evidence/chiron-675-model-grid-audit-2026-12-01.json)
and [refined audit](evidence/chiron-675-refined-grid-audit-2026-12-01.json)
record the input hashes, signs and unreviewed status. Raw IMCCE responses,
Swiss data and the candidate-input position grids remain local. The tools
make no implicit network calls; the Miriade fetcher makes a single explicit
request, refuses to overwrite an output, validates the requested metadata and
prints its hash. A later service response may differ if its orbit fit changes;
the auditors deliberately reject different input hashes.

```text
python tools/fetch_chiron_675_miriade.py --help
node tools/probe_chiron_675_swiss.cjs --help
node tools/probe_chiron_675_partners.cjs --help
python tools/audit_chiron_675_models.py --help
python tools/audit_chiron_675_refined.py --help
node --test tools/test_probe_chiron_675_swiss.cjs tools/test_probe_chiron_675_partners.cjs
python -m unittest discover -s tools -p 'test_audit_chiron_675_*.py' -v
```

Numerical and physical uncertainty, model differences and source time-scale
provenance remain unresolved. Neither fit can currently fill the three-day
gap as stable data, and this work does not cover years 0000–0674.
