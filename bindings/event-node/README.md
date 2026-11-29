# vs-event-ephemeris (Node.js)

Experimental, offline Node.js interface to the VirgoStars Rust VSEPH-P0
reader. This package reads a caller-supplied archive of recorded events; it
does not download or contain a dataset and does not calculate conjunctions,
trines, or other new events. Coverage is unreviewed.

The first native binary supports Windows x64 and Node.js 20 or later.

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
The reader does not join or deduplicate annual files, certify their coverage,
or bundle event data. This API is source-only and has not been published in a
new npm version; the candidate native binary is Windows x64 only.

Source and issue tracker: https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris

The code is CPAL-1.0; the package contains LICENSE, NOTICE and the Rust
dependency notices. Powered by VirgoStars — https://www.virgostars.it/
