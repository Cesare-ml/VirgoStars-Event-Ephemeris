/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');

const [consumer, report, expectedSha] = process.argv.slice(2);
const bytes = fs.readFileSync(report);
assert(bytes.length <= 512 * 1024);
assert.equal(createHash('sha256').update(bytes).digest('hex'), expectedSha);
const { queries, ...audit } = JSON.parse(bytes);
const local = createRequire(path.join(path.resolve(consumer), 'package.json'));
assert.equal(local.resolve('vs-event-ephemeris'),
  path.join(path.resolve(consumer), 'node_modules', 'vs-event-ephemeris', 'index.js'));
const { TtEventDataset } = local('vs-event-ephemeris');
const options = { allowUnreviewed: true };
assert.throws(() => TtEventDataset.openBundled('0'.repeat(64), options), /SHA-256/);
const reader = TtEventDataset.openBundled(audit.manifest_sha256, options);
try {
  assert.deepEqual(reader.verifyAll(), audit);
  for (const { start, end, event } of queries) {
    const data = reader.betweenTtJd(start, end, { body: event.body, family: event.family });
    assert.deepEqual(data.events[0], event);
    const filter = { body: event.body, family: event.family };
    assert.deepEqual(reader.previousTtJd(end, filter).events, [event]);
    assert(!reader.previousTtJd(start, filter).events.some(row => row.start_jd_tt >= start));
    assert(!reader.nextTtJd(start, filter).events.some(row => row.start_jd_tt <= start));
  }
  const aspects = reader.openAspects();
  try {
    assert.equal(aspects.verifyAll().manifest_sha256, audit.aspects_sha256);
  } finally {
    aspects.close();
  }
} finally {
  reader.close();
}
console.log('PASS installed npm TT events: ' + audit.years + ' years, ' + audit.records + ' events');
