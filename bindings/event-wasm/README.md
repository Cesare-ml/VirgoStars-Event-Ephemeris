# VirgoStars Event Ephemeris for WebAssembly

This package runs the shared Rust TT readers in a browser worker or Node.
It contains no catalog data, network client or astronomy kernel. Supply
the authenticated catalogs separately. Verify the archive checksum before
loading code. For local checks `SHA256SUMS` covers the extracted files.

Extract `vs-event-ephemeris-tt-catalog-1.3.0.zip` from v1.3.0 beside the files from
`vs-event-ephemeris-wasm-1.4.0.tar.gz`. The ZIP supplies the `data` folder
for both examples. To query Chiron or eclipses, also download
`vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz` and leave it compressed.

## Node

Extract the archive alongside a directory named `data` containing the
released `event-mvp` and `aspect-mvp` folders. The data in the published
Node package also use this layout. A Node native extension is unnecessary.

```js
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { loadEventWasm } from './index.mjs';

const wasm = await loadEventWasm(
  readFileSync('events.wasm'),
  name => readFileSync(join('data', name)),
);
const events = wasm.openEvents(
  '793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377',
  { allowUnreviewed: true },
);
const aspects = events.openAspects();
try {
  const phases = events.betweenTtJd(2451544.5, 2451575.5, { family: 'lunar_phase' });
  console.log(phases.events.map(row => row.phase));
  console.log(aspects.nextTtJd(2451544.5, { bodyA: 'Venus', bodyB: 'Mars' }));
} finally {
  aspects.close();
  events.close();
}
```

## Browser worker

Serve `index.mjs`, `events.wasm` and your worker module from the same
origin. The main page can send the selected folder to a dedicated worker.

```html
<input type="file" id="catalog" webkitdirectory multiple>
<script type="module">
  const worker = new Worker('./worker.mjs', { type: 'module' });
  worker.onmessage = ({ data }) => console.log(data);
  document.querySelector('#catalog').onchange = e => worker.postMessage([...e.target.files]);
</script>
```

Save this module as `worker.mjs`. Select the parent directory containing
`event-mvp` and `aspect-mvp`. The loader maps paths from the selected files
and uses `FileReaderSync` in the worker to read only requested shards.

```js
import { browserFileSource, loadEventWasm } from './index.mjs';
const binary = await (await fetch('./events.wasm')).arrayBuffer();
self.onmessage = async ({ data }) => {
  const api = await loadEventWasm(binary, browserFileSource(data));
  const events = api.openEvents(
    '793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377',
    { allowUnreviewed: true },
  );
  try {
    self.postMessage(events.nextTtJd(2451544.5, { body: 'Moon', family: 'lunar_phase' }));
  } finally {
    events.close();
  }
};
```

Alternatively, give `loadEventWasm` a synchronous `(path, maxBytes) => Uint8Array`
callback over an in-memory map. Names use forward slashes. Missing or
changed shards raise errors. Never return a promise or call the reader
again from its own callback. Loading WebAssembly requires a compatible
browser security policy. The wrapper only imports local file access.

## Query rules

Use numerical Julian dates in TT. `betweenTtJd(start, end, filter)` matches
bracket starts in `[start, end)`. `nextTtJd` and `previousTtJd` search strictly
after or before the supplied instant. Navigation returns zero or one row
in `events`. Scans may read additional years until the first match. A range
query returns at most 10,000 rows. The TT catalog covers astronomical
years −5000 through 5000. Explicit consent is required for every independent
open. The published results remain unreviewed and carry their provenance.

Call `events.openAspects()` to use the linked manifest, or
`api.openAspects(sha256, { allowUnreviewed: true })` with a separate trusted
digest. Directed aspect targets follow the canonical result body order.
`verifyAll()` reads every listed shard and can take several minutes.
Close readers explicitly. An instance supports up to eight live readers,
including at most one supplement.
Dropping the instance and its reader references allows garbage collection
of the module's linear memory.

The separate `openSupplement(bytes, { allowUnreviewed: true })` API takes
a version-pinned compressed supplement as a `Uint8Array`. Use `info()`,
`query({ start_jd_tt, end_jd_tt, family })` or `query({ next: jd, family })`,
then `close()`. For historical Moon comparisons the base event reader
also offers `moonRecovery({ start_jd_tt, end_jd_tt, family })` for
`lunar_phase` or `ingress`. These queries keep generated TT evidence
separate from the original P0 records.

Code is CPAL-1.0. See LICENSE, NOTICE and THIRD_PARTY_RUST.txt. The base
TT data are licensed separately under LICENSE-DATA.md.

Powered by VirgoStars — https://www.virgostars.it/
