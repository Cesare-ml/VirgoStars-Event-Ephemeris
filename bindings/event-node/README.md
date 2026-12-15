# vs-event-ephemeris (Node.js)

## Chiron, global eclipses and recovered lunar events

Download the [1.4.0 research supplement](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz)
once. The reader pins its SHA-256. It contains 36,914 Chiron records
(1900–2099) and 47,837 global eclipses (−5000–5000). Query in Julian Date TT.
The `reference_within_limits` filter selects rows that passed the specified
Swiss comparison. Use `original_reference_within_limits` set to false for
the 1,765 original exceptions and `kind_changed` set to true for 11 revised
solar eclipses. The updated Swiss screen flags 1,769 records. All original
exceptions have model-specific numerical checks. Scientific approval is
pending. The 1.4 reader also accepts the exact 1.3 supplement.

```js
const { TtSupplement, TtEventDataset } = require('vs-event-ephemeris');
const bytes = require('node:fs').readFileSync('vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz');
const db = new TtSupplement(bytes, {allowUnreviewed: true});
console.log(db.query({next: 2460400, family: 'solar_eclipse'}).events);
console.log(db.query({previous: 2460400, body: 'Chiron', family: 'station'}).events);
db.close();
const base = TtEventDataset.openBundled('793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377', {allowUnreviewed: true});
console.log(base.moonRecovery({start_jd_tt: 2458135, end_jd_tt: 2458489, family: 'lunar_phase'}));
base.close();
```

See [coverage and tolerances](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/v1.4.0/docs/RELEASE_1.4.0.md).
The separate recovery view selects complete TT cycles and sign transitions
without assigning historical UTC timestamps or P0 identifiers.

## Base catalog

The repository documents the offline TtEventDataset API and its linked aspect archive in the [TT event MVP](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/main/docs/TT_EVENT_MVP.md).

The Windows x64 package for Node.js 20 or later includes the offline TT
catalog for astronomical years −5000–5000. It reads precomputed brackets
for aspects, sign ingresses, stations, lunar phases, synod phases, speed
peaks and solar lunar-apsis conjunctions. The TT data carry review and coverage flags.
The catalog requires `allowUnreviewed: true`; its accuracy and complete
coverage have not been certified. Three sampled speed peaks near the solar
disk fail the JPL Horizons comparison limits. Chiron is excluded. See the
[release review](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/main/docs/TT_RELEASE_1.1.0.md)
for the values and remaining limitations.
The caller-supplied VSEPH-P0 reader remains available for recorded UTC
events.

~~~js
const { TtEventDataset } = require('vs-event-ephemeris');
const catalog = TtEventDataset.openBundled(
  '793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377',
  { allowUnreviewed: true }
);
const phases = catalog.betweenTtJd(2460310.5, 2460676.5, { family: 'lunar_phase' });
const next = catalog.nextTtJd(2460310.5, { family: 'lunar_phase' }).events;
const aspects = catalog.openAspects();
const prior = aspects.previousTtJd(2460310.5, { bodyA: 'Sun', bodyB: 'Moon', targetDegrees: 0 });
aspects.close();
catalog.close();
~~~

Version 1.2.0 adds `nextTtJd(at, filter)` and `previousTtJd(at, filter)` on
both readers. They accept the same filters as `betweenTtJd` and preserve
the response metadata. The `events` array contains at most one record,
strictly after or before `at` by bracket start. The array is empty if the
catalog has no matching record in that direction. Each `speed_peak` has
a `solar_review_status` field. The three known discrepancies are marked
`horizons_outside_limits`. All other speed peaks are `unreviewed`.

The TT data use CC BY 4.0 with VirgoStars attribution. The license file
is provided at data/LICENSE-DATA.md.

```js
const { VirgoStarsEvents } = require('vs-event-ephemeris');
const events = new VirgoStarsEvents('events.p0', '<independently trusted 64-digit SHA-256>');
try {
  const result = events.getSynodsAtMicros(1767268800000000n);
  console.log(result.synods);
} finally {
  events.close();
}
```

The input is an exact bigint of POSIX UTC microseconds. Returned microseconds
and source IDs are decimal strings, not floating-point numbers. Missing phases
remain unknown; even a recorded phase is not an astronomical completeness
guarantee. `close()` releases the JavaScript reference; native cleanup may
wait for garbage collection.

The source binding also offers an experimental reader for one caller-supplied
legacy aspect JSON file. It reads recorded exact timestamps and does not
generate new events. The caller must explicitly choose how to interpret the
offset-free source times; this example **assumes** UTC/POSIX, including for
historical dates. Coverage is always unreviewed.

```js
const { LegacyAspectArchive } = require('vs-event-ephemeris');
const aspects = new LegacyAspectArchive('tabella_aspetti_2026.json',
  '<independently trusted 64-digit SHA-256>', { assumeUtcPosix: true });
try {
  const found = aspects.getAspectsBetweenMicros(1767225600000000n, 1798761600000000n,
    { bodyA: 'Mars', bodyB: 'Venus', aspect: 'trine' });
  console.log(found.events, found.coverage_reviewed);
} finally { aspects.close(); }
```

Bounds are `bigint` and returned timestamps are decimal strings, including
astronomical year 0000. Supported types: `conjunction`, `sextile`, `square`,
`trine`, `opposition`. Over 10,000 matches fail instead of being truncated.
`LegacyAspectArchive` does not join annual files or certify coverage. The
source tree also exposes `LegacyAspectCollection` for explicitly supplied
files. It groups exact timestamp/pair/aspect keys while retaining each
source digest and row/occurrence, without merging nearby timestamps:

```js
const { LegacyAspectCollection } = require('vs-event-ephemeris');
const collection = new LegacyAspectCollection([
  { path:'first.json', sha256:'<first-trusted-sha256>' },
  { path:'second.json', sha256:'<second-trusted-sha256>' },
], { assumeUtcPosix:true });
try {
  const found = collection.getAspectsBetweenMicros(1767225600000000n, 1798761600000000n);
  console.log(found.events, found.source_sha256, found.coverage_reviewed);
} finally { collection.close(); }
```

The Rust collection holds up to 4,096 files in memory and rejects queries
over 100,000 source occurrences before filtering. The binding rejects more
than 10,000 grouped matches rather than truncating. No event data is bundled
or coverage certified. The new APIs are source-only and have not been
published in a new npm version; the candidate native binary is Windows x64 only.

## Experimental TT research brackets

`TtCandidateReport` reads a separately supplied, hash-verified Uranus–Neptune,
Uranus–Pluto or Neptune–Pluto research scan; its bounds are Julian Dates **TT**,
not UTC timestamps. The returned `pair` identifies the directed body order. The
native binary includes a compact, explicitly unreviewed solar midpoint screen
for three exact daily scan digests. Each returned `solar_screen` is
`solar_projection_needs_review`, `unreviewed_no_solar_flag`, or `unavailable`
when the input is not the screened scan. A missing flag does not certify
visibility, an entire bracket, an event time or completeness. The 30″ limb
guard is a screening heuristic. The scan itself is not included.

The source checkout also exposes `Chiron675Report` for either of two
caller-supplied unreviewed 675 research summaries. It requires explicit
`allowUnreviewed: true` and a supported digest. Its three-hour TT brackets are
mixed-model candidates, not validated events or certified coverage; summaries
are neither bundled nor downloaded.

```js
const { Chiron675Report } = require('vs-event-ephemeris');
const research = new Chiron675Report('local-refined-summary.json',
  'e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b',
  { allowUnreviewed: true });
const result = research.betweenTtJd(1967598.5, 1967601.5, { model: 'MPCORB', body: 'Moon' });
console.log(result.candidates, result.coverage_certified);
research.close();
```

```js
const { TtCandidateReport } = require('vs-event-ephemeris');
const report = new TtCandidateReport('local-report.json', '<64-digit SHA-256>',
  { allowUnreviewed: true });
try {
  const result = report.betweenTtJd(2033492.4, 2033492.5, 120);
  console.log(result.candidates.map(c => c.solar_screen));
} finally { report.close(); }
```

The source-tree `TtAspectDataset` API opens the generated VSE-TT01 files by
manifest hash. Local integration bundles support
`TtAspectDataset.openBundled(hash, { allowUnreviewed: true })`. For either
source, `betweenTtJd(start, end, { bodyA, bodyB, targetDegrees })` finds
numerical bracket starts in a half-open TT interval. See the
[generation and validation guide](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/blob/main/docs/ASPECT_MVP_RUNBOOK.md).

Source and issue tracker: https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris

The code is CPAL-1.0; the package contains LICENSE, NOTICE and the Rust
dependency notices. Powered by VirgoStars — https://www.virgostars.it/
