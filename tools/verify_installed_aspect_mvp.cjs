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
assert(bytes.length <= 8 * 1024 * 1024);
assert.equal(createHash('sha256').update(bytes).digest('hex'), expectedSha);
const audit = JSON.parse(bytes);
const local = createRequire(path.join(path.resolve(consumer), 'package.json'));
const entry = local.resolve('vs-event-ephemeris');
assert.equal(entry, path.join(path.resolve(consumer), 'node_modules', 'vs-event-ephemeris', 'index.js'));
const { TtAspectDataset } = local('vs-event-ephemeris');
const options = { allowUnreviewed: true };
assert.throws(() => TtAspectDataset.openBundled('0'.repeat(64), options), /SHA-256/);
const reader = TtAspectDataset.openBundled(audit.manifest_sha256, options);
try {
  const verified = reader.verifyAll();
  for (const key of ['start_year', 'end_year', 'years', 'records', 'solar_review', 'near_tangency']) {
    assert.equal(verified[key], audit[key]);
  }
  assert(audit.integration_queries.length > 0);
  for (const { start, end, count, first, last } of audit.integration_queries) {
    const data = reader.betweenTtJd(start, end);
    assert.equal(data.events.length, count);
    assert.deepEqual(data.events[0], first);
    assert.deepEqual(data.events.at(-1), last);
    assert.deepEqual(data.continuous_oppositions, [['true Node', 'true Node Sud'], ['osc. Apogee', 'osc. Perigee']]);
    const filtered = reader.betweenTtJd(start, end, {
      bodyA: first.body_b, bodyB: first.body_a, targetDegrees: first.target_degrees,
    });
    assert.deepEqual(filtered.events[0], first);
    const pair = { bodyA: first.body_a, bodyB: first.body_b, targetDegrees: first.target_degrees };
    assert.deepEqual(reader.previousTtJd(first.end_jd_tt, pair).events, [first]);
    assert(!reader.nextTtJd(first.start_jd_tt, pair).events.some(row => row.start_jd_tt <= first.start_jd_tt));
  }
  if (audit.horizons_1993 !== null) {
    const data = reader.betweenTtJd(2448988.5, 2449353.5, { bodyA: 'Uranus', bodyB: 'Neptune', targetDegrees: 0 });
    const bounds = rows => rows.map(({ start_jd_tt, end_jd_tt }) => [start_jd_tt, end_jd_tt]);
    assert.deepEqual(bounds(data.events.filter(row => !row.near_tangency)), bounds(audit.horizons_1993));
  }
} finally {
  reader.close();
}
console.log(`PASS installed npm package: ${audit.years} years, ${audit.records} records`);
