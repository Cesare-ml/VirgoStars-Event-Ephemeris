# Exploratory Chiron–planet reference samples

Before requesting reference positions, a local plan selected 20 candidate
records from the owner's SHA-checked Chiron inventory: for each of Moon,
Mercury, Venus, Sun, Mars, Jupiter, Saturn, Uranus, Neptune and Pluto, select
the earliest recorded Chiron aspect in 1627–1699 and the latest in 1700–1849.
Ties are ordered by recorded time and aspect. The plan's SHA-256 is
`e49e5f9bf91f7967d02c48f9a4ff42ef6fd4e727bb286808a3f630fe0619e642`;
the self-reported local source inventory hash is
`f9f5033f440b4b7ddf148b5c25bc59a3b2815452e33f342eef57bc59a8202140`.
The plan also fixed an exploratory absolute angular triage level of 30
arcseconds before these requests. It is **not** an agreed scientific accuracy
specification or release acceptance threshold. Some selected samples were
already used in earlier diagnostics; this is **not** an independent holdout.

Separate NASA/JPL Horizons observer requests used Chiron `2060;` (solution
JPL#171) and the relevant planet/Moon center, Earth geocenter `500@399`,
`QUANTITIES=31`, `TIME_TYPE=UT`, `TLIST_TYPE=JD`, `CAL_TYPE=GREGORIAN`,
`APPARENT=AIRLESS`, and degree output. Horizons identifies these as apparent
IAU76/80 ecliptic-of-date longitudes, with light-time, gravitational
deflection and aberration. The source timestamps have no verified offset or
time scale; their numeric values were **assumed UT** for this diagnostic.
The reported residual is the smaller circular longitude separation minus
the requested aspect angle, in arcseconds.

Horizons returned planet-center references for **17 of 20** selected times.
Their largest absolute residual was **5.40396 arcseconds** (Moon–Chiron
trine, numeric UT `1627-01-02 20:36:37`); none exceeded the exploratory
30-arcsecond triage level. These results do not establish event-time error,
complete detection, scientific independence or an approved accuracy bound.
The legacy generator and reference service can use overlapping ephemerides,
and different time/frame/correction assumptions can affect the comparison.

For the three earlier Saturn, Neptune and Pluto samples, the Horizons
planet-center requests were unavailable. Separate, **post-selection**
queries for their system barycenters returned residuals −0.68004, −1.95012
and +0.82152 arcseconds respectively. A system barycenter is not the planet
center; these values are additional exploratory diagnostics and are not
counted as successful planet-center comparisons or against the triage level.

## Offline reproduction

The audit reads the separately saved local plan, inventory and pinned
Horizons JSON responses; it verifies candidate file hashes and selected
identities. It performs no network calls and refuses to overwrite output.
The optional barycenter directory adds the explicitly labeled diagnostics
without changing the three missing center statuses:

```powershell
python tools/audit_horizons_chiron_samples.py --plan <local-plan.json> `
  --inventory <local-inventory.json> --references <reference-directory> `
  --late-references <separate-late-center-directory> `
  --barycenter-references <optional-barycenter-directory> --output <new-report.json>
python -m unittest discover -s tools -p test_audit_horizons_chiron_samples.py -v
```

The reproduced report including barycenter diagnostics has SHA-256
`0419cd3e12dcfc417a2d447b89fdc3ea8a3d027f38ddabcb4386a3418f61b761`.
It records `accuracy_verified: false`, `coverage_certified: false` and
`safe_to_import: false`. The local paths in the pinned inventory are specific
to the machine that produced it. The source candidates and Horizons JSON
responses are not distributed by this repository change.

Reference API: [NASA/JPL Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html).
