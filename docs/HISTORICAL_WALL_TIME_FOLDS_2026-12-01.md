# Historical aspect labels: a conditional Rome clock-fold investigation

This is a diagnostic of offset-free **recorded labels**, not evidence that the
original generator ran in `Europe/Rome`, not an approved timezone conversion,
and not a scientifically certified event dataset. No recorded timestamp is
changed. This investigation covers numeric labels from 1970 through 2025 only;
it does not resolve ancient ΔT or Chiron before 675.

## Inventory under an explicit hypothesis

The authenticated local VSE-AS02 projection contains 4,623,698 source
occurrences overall. For the numeric-label interval 1970–2025 it contains
118,261 historical and 2,191 recovered occurrences. The compact audit checks
the archive against its independently pinned manifest and occurrence counts;
the 12 selected examples below were also checked against their original
source bytes and occurrence fields. The archive's signed UTC/POSIX integer
representation is used **only to order the original numeric strings**, not to
declare their actual timezone or convert them into instants.

Node v22.18.0 / ICU 77.1 / tzdb 2025b was used to generate a pinned plan of
112 hypothetical `Europe/Rome` transitions for 1970–2025. The six-hour UTC
probe grid and second-level bisection assume there are no two offset changes
within a probe interval. For that specific rule set, there are:

| Source origin | Occurrences in spring gaps | Occurrences in autumn folds | Distinct sources with fold occurrences |
| --- | ---: | ---: | ---: |
| Historical | 0 | 9 | 7 |
| Recovered | 0 | 3 | 1 |

These are source occurrences, not independent physical events; duplicate
times and relationships are retained. The absence of gap labels does not
prove the source zone or data completeness. The local backend revision
`dcfb9006058ceea7d522214532158d11b0c9f052` uses local Moment arithmetic
on offset-free strings, while its planetary calculation parses numeric input
as UTC. That current code and installed time-zone rules are **not authenticated
as the code, configuration or zone that generated any specific file**. A fold
is ambiguous only if the numeric label is interpreted as Rome civil time;
it is not inherently an ambiguous UTC timestamp.

## Six planetary controls and alternative interpretations

All 12 fold occurrences were examined. Six use only Sun, Moon or planets and
the five requested aspect angles; the other six involve lunar nodes, apsides
or Chiron and were excluded from this particular comparison. This selection
and the later Horizons control are post-hoc, without a predeclared acceptance
threshold. Local Swiss Ephemeris 2.09.03 with the owner's classic DE441 file
was evaluated at the numeric label as UT and at that label minus the two Rome
offsets, 1 and 2 hours. `swe_calc_ut` uses the installed Swiss time model;
the output is apparent geocentric ecliptic-of-date longitude. The opened
kernel was not independently traced. Results are absolute shortest angular
distances from either orientation of the requested angle, in arcseconds:

| Recorded numeric label | Aspect | Label as UT | Label − 1 h | Label − 2 h |
| --- | --- | ---: | ---: | ---: |
| 1985-09-29 02:48:51 | Moon–Jupiter sextile | 0.139″ | 1,820.441″ | 3,641.772″ |
| 1988-09-25 02:11:26 | Mars–Jupiter sextile | 0.006″ | 43.997″ | 88.003″ |
| 1989-09-24 02:50:06 | Venus–Pluto conjunction | 0.061″ | 167.847″ | 335.645″ |
| 1992-09-27 02:48:25 | Moon–Mercury conjunction | 0.537″ | 1,972.757″ | 3,946.735″ |
| 2003-10-26 02:42:43 | Moon–Neptune square | 0.080″ | 2,263.353″ | 4,526.346″ |
| 2018-10-28 02:52:00 | Saturn–Sun sextile, recovered | 0.033″ | 138.168″ | 276.307″ |

This supports using the **numeric label as the input UT-like value in these
six local comparisons**; it does not prove the generation environment or
establish a time-scale contract for other rows. Angular residual at a time is
not an event-time error, an uncertainty bound, or proof of a missed crossing.

## Post-hoc independent-implementation control

For the 1992 Moon–Mercury sample, [NASA/JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
was queried for Moon center `301` and Mercury center `199`, Earth geocenter
`500@399`, airless apparent IAU76/80 ecliptic of date (quantity 31), DE441,
and `TIME_TYPE=UT`. The three requested JD UT values were 2448892.53362269,
2448892.57528935 and 2448892.61695602, respectively the numeric label minus
two hours, minus one hour, and unchanged. Horizons identifies modern UT output
with UTC conventions; this is not a reconstruction of historical source
metadata. Moon-minus-Mercury signed angular residuals were **−3946.5774″,
−1972.6002″ and −0.38016″**. Horizons is a separate implementation, but it
shares DE441 with the local check, has its own corrections and frame model,
and this is one post-hoc sample rather than an independent kernel validation.

The small project-generated [inventory](evidence/rome-wall-audit-1970-2025-2026-12-01.json),
[local model comparison](evidence/rome-fold-models-2026-12-01.json), and
[Horizons audit](evidence/rome-fold-1992-horizons-audit-2026-12-01.json)
include input hashes, source row identities and limitations. Original source
files, native libraries, kernels and raw Horizons responses remain local.
Courtesy NASA/JPL-Caltech; no endorsement is implied.

## Reproduction

Use the separately obtained local archive, manifest, native Swiss binding and
kernel. The plan's byte hash depends on the named Node/ICU/tzdb versions.
The final audit consumes separately saved, pinned Horizons responses; its
request settings and three epochs are specified above. Each output path must
be new and no tool makes hidden network requests.

```text
node tools/plan_rome_wall_transitions.cjs --expected-tzdb 2025b --output <new-plan.json>
python tools/audit_historical_rome_wall.py --help
node tools/compare_rome_fold_models.cjs --help
python tools/audit_rome_fold_horizons.py --help
node --test tools/test_plan_rome_wall_transitions.cjs tools/test_compare_rome_fold_models.cjs
python -m unittest discover -s tools -p 'test_audit_*rome*.py' -v
```

Source generation settings, UTC/UT1/TT provenance, full event coverage and
the ancient Chiron trajectory remain open. No result here authorizes shifting
the stored dates or releasing the dataset as scientifically reviewed.
