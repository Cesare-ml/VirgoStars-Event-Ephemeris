# All Uranus–Neptune TT candidates: Horizons triage and solar-disk outlier

This is a research comparison, **not** a scientifically approved dataset,
event-time uncertainty or completeness certificate. No event, kernel, Swiss
Ephemeris library or Horizons response is bundled in a package. It extends
the [43-candidate study](OUTER_TT_RECOVERY_2026-12-01.md).

## All 660 candidate midpoints

The two pinned daily and half-day local scans produce the same 660 overlapping
candidate brackets. Before the new requests, the full midpoint plan selected
**all 660**, in source order, with the previously chosen exploratory
1-arcsecond angular triage threshold. The 17 batches of at most 40 epochs
were requested serially for each of the two targets; the local plan SHA-256 is
`1aa642988a83573793efe675276829a796798524fa638e87589f2fb6c4cda632`.
The first request with 100 epochs returned HTTP 502; reducing batch size
worked. The 34 saved response SHA-256 values are in the derived report.

Horizons observer tables used JD **TT**, Earth geocenter `500@399`, Uranus
and Neptune **system barycenters** (`7`, `8`), DE441, airless apparent
ecliptic-of-date longitude (quantity 31). The response identifies IAU76/80
of-date coordinates, light-time, solar deflection and stellar aberration;
see the [JPL Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html).
The local scan's Swiss version and observed DE441 file hash are documented in
the prior study; the actual opened file was not independently traced. Both
models therefore share DE441 and can have correlated errors. Swiss and
Horizons of-date conventions are not assumed identical.

The signed residual is `wrap(Uranus − Neptune − target)` at the bracket
midpoint. Of 660 samples, **659** are within 1″; their maximum absolute
residual is **0.00684″**. The remaining sample is **+3.97944″**, candidate
index 261, directed target 120°, JD `2033492.45911026 TT` (proleptic
Gregorian 855-05-30 around 23:01 TT). The threshold was a triage rule, not
an accuracy specification. Output longitude is rounded by Horizons; one
midpoint per candidate cannot establish a timing error or find omitted roots.
The [derived comparison](evidence/outer-tt-horizons-midpoints-2026-12-01.json)
includes all epochs, residuals and input hashes. Its SHA-256 is
`b93a9449ba884785fb369e188415599313dca280bf091c1b700dc10c18689404`.

## Solar-disk geometry and a separate sign bracket

Additional Horizons queries (quantities 23 and 31) at five TT epochs around
the outlier give Uranus–Sun angular separation **0.0427°** at the candidate
midpoint. A separate Sun query (quantity 13) reports a solar angular diameter
of **1887.150″**, corresponding to a radius of **0.262104°**. Uranus's
apparent direction is therefore projected within the solar disk; this is not
an ordinary visible observation. Horizons states apparent coordinates include
deflection, but the result alone does not explain how either implementation
handles rays projected inside the disk.

The pinned local Swiss diagnostic evaluates the same five JDs with usual
apparent flags and separately with `SEFLG_NOGDEFL`. The following signed
Uranus–Neptune–120° residuals are in arcseconds:

| JD TT | Uranus–Sun separation | Horizons | Swiss apparent | Swiss without solar deflection |
| ---: | ---: | ---: | ---: | ---: |
| 2033491.45911026 | 0.8520° | −244.99764″ | −244.99748″ | −245.51136″ |
| 2033492.41744359 | 0.0069° | −6.45120″ | −7.25069″ | −6.45340″ |
| 2033492.45911026 | 0.0427° | +3.97944″ | −0.00020″ | +3.97747″ |
| 2033492.50077693 | 0.0799° | +14.41332″ | +10.30763″ | +14.41138″ |
| 2033493.45911026 | 0.9367° | +254.76120″ | +254.76122″ | +255.22429″ |

These observations support a **conditional inference** that the discrepancy
is associated with differing treatment of solar deflection in the disk. They
do not establish the implementations' internal rules, select a correct
physical model, or justify silently replacing a candidate. The detailed
[derived diagnostic](evidence/outer-tt-solar-case-2026-12-01.json) has
SHA-256 `9a7aa2841cf87f74df562c8464fd5ba4d821a7a4e63ee03811d6f4152022f4d0`.

As a post-hoc follow-up, two sequential grids bracketed the Horizons residual
sign change between JD **2033492.44319590** and **2033492.44325377 TT**
(approximately 22:38:12–22:38:17 TT on the same proleptic Gregorian date).
The original Swiss bracket is JD **2033492.4591064453–2033492.4591140747
TT**. The two numerical brackets are separated by approximately **22.83 to
22.92 minutes**, conditional on these implementations and settings. This is
not a physical error bar. The [derived bracket audit](evidence/outer-tt-solar-refinement-2026-12-01.json)
has SHA-256 `6ec39816fc028eab9deff88e079057fd63beea7991023e79952e220625d5226f`.

## Reproduction and remaining limitations

`tools/fetch_outer_tt_horizons.py` is an explicit development-only network
command; its tests are offline. It verifies the two pinned source scans,
requests only the planned NASA/JPL data, makes one request at a time with a
pause, never overwrites existing responses and stops on errors. The full audit
does not make network calls. The pre-existing local Swiss package and legally
obtained classic DE441 remain external. `tools/probe_outer_solar_swiss.cjs`
repeats the local five-epoch diagnostic after verifying the file hash. The
solar audit scripts pin the exact local NASA responses; because those raw
responses are not distributed, reproducing their exact hashes requires the
saved local files. Fresh Horizons queries can independently recheck the full
midpoint comparison; their response hashes may differ.

```text
python tools/fetch_outer_tt_horizons.py --daily <daily.json> --halfday <halfday.json> --output-dir <empty-existing-directory>
python tools/audit_outer_tt_full_horizons.py --daily <daily.json> --halfday <halfday.json> --reference-dir <responses-directory> --output <new-audit.json>
node tools/probe_outer_solar_swiss.cjs --backend <absolute-backend-package.json> --ephe-dir <absolute-ephemeris-directory> --output <new-probe.json>
python tools/audit_outer_tt_solar_case.py --help
python tools/audit_outer_tt_solar_refinement.py --help
python -m unittest discover -s tools -p 'test_*outer*tt*.py' -v
node --test tools/test_probe_outer_solar_swiss.cjs
```

The JSON evidence consists of project-generated comparison results based on
local scans and NASA/JPL Horizons outputs, with source and hashes recorded;
it is not a JPL kernel or raw Horizons response. Courtesy NASA/JPL-Caltech;
no endorsement is implied. The work does not resolve Chiron, other body pairs,
historical time-scale provenance, unsampled roots or the scientific review
needed before a package dataset release.
