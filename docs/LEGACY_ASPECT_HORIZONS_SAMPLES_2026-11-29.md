# Legacy aspect timestamps: six Horizons comparisons

This is a small independent **reference check**, not acceptance of the
0000–2200 event dataset, the VirgoStars ephemeris engine or its coverage.
On 2026-11-29 six conjunction instants were selected from the owner's existing
six-degree-orb annual files and compared with separately requested NASA/JPL
Horizons observer ecliptic longitudes. The legacy files' timestamp strings do
not contain a time scale or UTC offset. For this diagnostic only their
numeric calendar fields were supplied as Horizons UT. This assumption is
particularly consequential before UTC existed and where ΔT is uncertain.

The signed residual below is `wrap180(λtarget − λSun)` in arcseconds at the
**recorded legacy time**, not an event-time error or statistical uncertainty.
Horizons reports apparent, airless, geocentric Earth ecliptic-of-date
longitude (observer quantity 31), with light-time, deflection and aberration;
its IAU76/80-compatible frame is documented in the [Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html).
The individual source files do not independently establish the corresponding
legacy frame, ephemeris, flags, ΔT model or time scale. The source backend
uses Swiss Ephemeris; possible shared ephemeris inputs and model differences
have not been ruled out. Agreement therefore does not prove independent
physical accuracy.

| Legacy event | Recorded numeric calendar time | Horizons residual |
|---|---|---:|
| Sun–Moon conjunction | 0001-01-11 11:02:06 | −54.6426″ |
| Sun–Chiron conjunction | 1626-03-15 19:29:17 | −1.06128″ |
| Sun–Chiron conjunction | 1850-12-06 12:27:25 | −0.63144″ |
| Sun–Moon conjunction | 2026-01-18 19:51:56 | −1.39572″ |
| Sun–Chiron conjunction | 2026-04-16 15:10:24 | −0.00072″ |
| Sun–Chiron conjunction | 2200-12-19 07:26:49 | +3.77172″ |

The 2026 Moon/Sun Horizons sequence sampled every second shows a negative
residual at 19:51:58 UT (−0.43884″) and a positive residual at 19:51:59 UT
(+0.03960″). Assuming continuity, its crossing is bracketed in that second;
the legacy record's numeric time is 2–3 seconds earlier. The one-year-0001
residual is much larger, but cannot be assigned solely to an algorithmic
error without reconciling ancient UT, ΔT, ecliptic and source settings.
All values are limited by Horizons' printed 0.0000001° resolution. No
tolerance was predeclared, so these are measurements, not pass/fail results.

## Request details and reproduction

The requests used [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
`EPHEM_TYPE=OBSERVER`, `CENTER=500@399`, `QUANTITIES=31`, `APPARENT=AIRLESS`,
`TIME_TYPE=UT`, `CAL_TYPE=GREGORIAN`, `ANG_FORMAT=DEG`, `CSV_FORMAT=YES`,
and `TIME_DIGITS=SECONDS`. Commands were Sun `10`, Moon `301`, and Chiron
`2060;`. Horizons returned Sun/Moon/Earth source `DE441` and Chiron orbit
solution `JPL#171`. The one-second 2026 grid used `START_TIME=2026-01-18
19:51:50`, `STOP_TIME=2026-01-18 19:52:05`, and unitless `STEP_SIZE=15`.
That modern grid's default mixed calendar and Gregorian calendar agree.

The five selected calendar timestamps were supplied to the Sun request as
explicit UT Julian dates: `1721435.959791667`, `2315018.312002315`,
`2397098.019039352`, `2461147.132222222`, `2524945.810289352`, with
`TLIST_TYPE=JD`; the first was also supplied to the Moon. Four Chiron
timestamps were supplied as Gregorian calendar values using `TLIST_TYPE=CAL`.
The API responses used here reported signature version 1.2 and are retained
locally, not shipped. Hashes of all five responses and five source years are
pinned in `tools/audit_horizons_legacy_aspect_samples.py`.

```powershell
python tools/audit_horizons_legacy_aspect_samples.py --sources <legacy-orb-6-dir> `
  --responses <saved-horizons-json-dir> --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_horizons_legacy_aspect_samples.py -v
```

The script verifies input hashes and selected source-event identity, parses
the geocentric Horizons tables and calculates signed circular residuals. It
does not request network data, edit source files or certify completeness.

## Chiron and long dates

The current `vs-ephemeris` extended contract restricts its lunar points and
Chiron calculations to TT JD 2415020.02–2488069.98, approximately 1900–2100,
and needs a separate compatible Chiron SPK; it cannot generate the requested
full interval as currently implemented. JPL's [long-term ephemerides documentation](https://ssd.jpl.nasa.gov/horizons/manual.html#longterm)
describes an ordinary small-body numerical integration interval of AD 1600–2500
and warns that useful spans depend on orbit uncertainty. This does not prove
that reliable Chiron predictions are available for every year in that range,
and does not validate the 0800–1626 legacy Chiron rows. Dates outside the
available model or verified uncertainty range remain unresolved.
