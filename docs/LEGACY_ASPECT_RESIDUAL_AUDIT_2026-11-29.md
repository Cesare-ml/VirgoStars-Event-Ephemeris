# Local same-provider aspect residual diagnostics

`tools/audit_aspect_residuals.py` measures an angular residual at every
recorded candidate time in one caller-supplied **Chiron-only staged annual
file**. It opens an explicit local `virgostars.longitude.v2` provider process,
queries both bodies, and subtracts the requested angle (0°, 60°, 90°, 120°,
180°) from the smaller circular longitude separation. Residuals are signed
arcseconds. No root refinement, generation, import, coverage declaration or
automatic data download occurs.

The SHA-256 of the source bytes must be supplied explicitly; malformed or
duplicate candidates and JSON keys, non-finite or out-of-range positions,
mismatched provider responses, failed provider exits and timeouts fail closed.
Output creation is exclusive and happens only after successful queries.
The tool accepts 1–50,000 candidates from astronomical years 0001–9999;
year 0000 is not supported by the supplied legacy position bridge. It forces
`TZ=UTC` for that process and interprets timestamp strings as POSIX UTC
seconds. This is a caller assumption, not verified historic time provenance.
The process reports geocentric tropical ecliptic longitudes in degrees; the
legacy backend's correction and time-model conventions require review.

Example with the separately supplied legacy Swiss bridge and backend:

```powershell
$env:VSEPH_LEGACY_FUNC_MODULE = '<absolute-backend-path>/services/astrology/func.js'
$env:VSEPH_LEGACY_COMMIT = '<40-character-backend-revision>'
$env:ASTRODIENST_EPHE_PATH = '<absolute-local-ephemeris-directory>'
python tools/audit_aspect_residuals.py --candidate <staged-year.json> `
  --sha256 <trusted-candidate-sha256> --year 1665 `
  --provider <absolute-path>/tools/providers/legacy-swiss-position.cjs `
  --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_aspect_residuals.py -v
```

The report retains the provider's self-reported identity/source digest, the
observed provider-file hash, threshold counts and the 25 largest absolute
residuals. The provider file hash is observed before execution, not a secure
snapshot; provider metadata, source dependencies and kernels are not
independently authenticated. Counts above 1, 10, 60 and 600 arcseconds are
descriptive, **not** preapproved acceptance thresholds. A small residual
against the same model is a consistency measurement, not independent
scientific validation, an event-time error, evidence of complete event
detection or a guarantee of physical accuracy.

## Local execution

The 25 staged years 0676–0700 and 22 staged years 1679–1700 were generated
in isolated local runs: respectively 4,407 and 3,886 unreviewed Chiron
records. Python and Node returned identical records for both runs, and the
Rust multi-file reader preserved all source occurrences. Their local batch
summary SHA-256 hashes are
`33b4a4120d47ab084df28bf5ae252dd6e37c37072f7c66588103f1c90c2d461a`
and `9bd03b3a98dbdca770b93c80bff3b8228a73b6c8d544bb9361414a6eff1b42f5`.
They are local self-reported inventories, not independent trust anchors.

Using the same local model, all 15,307 staged records for 0676–0700 and
1639–1700 were measured. There were 5,842 residuals with absolute value
above 1 arcsecond and none above 10 arcseconds; the maximum absolute value
was 9.4288123 arcseconds for the Moon–Chiron square at numeric time
`0681-05-26 11:44:45`. The local combined report SHA-256 is
`167de771dbc96d8c19f10fdc4c27686632c056726519dce88712cb9b8567eb63`.
The backend function digest self-reported by the bridge was
`3cd2a26503ce17710ac8adcb32fef915c205d86891b8aeb0332aa88092ba3126`.
These measurements do not certify any year or pair as complete or accurate.

## Three external Horizons measurements

For three 1665 Moon–Chiron candidates, separate NASA/JPL Horizons observer
queries used Moon center `301` (DE441), Chiron `2060;` (JPL#171), Earth
geocenter `500@399` (DE441), `TIME_TYPE=UT`, `TLIST_TYPE=JD` and
`QUANTITIES=31`. The responses specify no atmospheric refraction; they
provide apparent IAU76/80 ecliptic-of-date longitude of target centers with
light-time, gravitational deflection and aberration. Assuming the candidate
numeric times are UT, circular separation minus the aspect angle gives:

| Numeric source time | UT Julian date | Aspect | Residual |
|---|---:|---|---:|
| 1665-06-11 02:43:49 | 2329350.613761574 | square | −7.03908″ |
| 1665-10-12 23:18:59 | 2329474.4715162036 | sextile | +7.10244″ |
| 1665-12-11 13:22:15 | 2329534.0571180554 | conjunction | +6.74928″ |

Offline verification requires the candidate SHA-256
`a4fbca3352d2b390c0f1a1971d69f9143750a9452dec6fa0cacf24e1e4e402e9`,
Moon response SHA-256
`7256cf78dc8de475da34aff68cfc929282c0956d062a14994cd739807d27b367`
and Chiron response SHA-256
`e189a78b560b0357e3eb2f3710e7ee389f426d10ffde6e48fbda52d4be64dfc5`:

```powershell
python tools/audit_moon_chiron_1665.py --candidate <1665.json> `
  --horizons-moon <moon.json> --horizons-chiron <chiron.json> `
  --output <new-local-comparison.json>
python -m unittest discover -s tools -p test_audit_moon_chiron_1665.py -v
```

The source UTC assumption and corrections are not established, there is no
predeclared tolerance, and the models may share ephemerides. These selected
measurements do not independently establish completeness, precision or
event-time errors. The data, external backend and kernels are not distributed.
