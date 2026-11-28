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

Source and issue tracker: https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris

The code is CPAL-1.0; the package contains LICENSE, NOTICE and the Rust
dependency notices. Powered by VirgoStars — https://www.virgostars.it/
