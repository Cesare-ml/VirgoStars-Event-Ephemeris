// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync, mkdtempSync, writeFileSync, rmSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const { createHash } = require('node:crypto');
const { VirgoStarsEvents } = require('../index.js');

const fixture = Buffer.from(readFileSync(join(__dirname, '../../../crates/events-p0/tests/fixtures/synthetic.p0.base64'), 'utf8').trim(), 'base64');
const digest = createHash('sha256').update(fixture).digest('hex');

test('requires a valid independently supplied digest and authenticates archive bytes', () => {
  assert.throws(() => new VirgoStarsEvents('missing', 'x'), /64 hexadecimal/);
  const dir = mkdtempSync(join(tmpdir(), 'vs-event-node-'));
  try {
    const path = join(dir, 'sample.p0'); writeFileSync(path, fixture);
    assert.throws(() => new VirgoStarsEvents(path, '0'.repeat(64)), /SHA-256 mismatch/);
    const reader = new VirgoStarsEvents(path, digest.toUpperCase());
    assert.throws(() => reader.getSynodsAtMicros(1), /bigint/);
    assert.throws(() => reader.getSynodsAtMicros(2n ** 63n), /i64/);
    reader.close();
    assert.throws(() => reader.getSynodsAtMicros(1n), /closed/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('returns exact recorded boundaries, unknowns, and a private snapshot', () => {
  const dir = mkdtempSync(join(tmpdir(), 'vs-event-node-'));
  try {
    const path = join(dir, 'sample.p0'); writeFileSync(path, fixture);
    const reader = new VirgoStarsEvents(path, digest);
    const before = reader.getSynodsAtMicros(-876545n);
    assert.equal(before.new_moon, null);
    assert.equal(before.synods.Moon.source_id, null);
    assert.equal(before.dataset.coverage_certified, false);
    const start = reader.getSynodsAtMicros(1500000n);
    assert.equal(start.synods.Moon.source_id, '12');
    assert.equal(start.synods.Moon.cycle_start_us, '1500000');
    assert.deepEqual(start.synods.Moon.phase_thresholds_us, ['1700000', '1800000', '1900000']);
    assert.equal(start.synods.Moon.phase.code, 'CRESC1');
    for (const [instant, code, status] of [
      [1499999n, null, 'unknown_missing_phase_thresholds'],
      [1500000n, 'CRESC1', 'derived_from_recorded_thresholds'],
      [1699999n, 'CRESC1', 'derived_from_recorded_thresholds'],
      [1700000n, 'CRESC2', 'derived_from_recorded_thresholds'],
      [1799999n, 'CRESC2', 'derived_from_recorded_thresholds'],
      [1800000n, 'CAL1', 'derived_from_recorded_thresholds'],
      [1899999n, 'CAL1', 'derived_from_recorded_thresholds'],
      [1900000n, null, 'unknown_open_ended_cycle'],
    ]) {
      const phase = reader.getSynodsAtMicros(instant).synods.Moon.phase;
      assert.equal(phase.code, code, `${instant} code`);
      assert.equal(phase.status, status, `${instant} status`);
    }
    const mercury = reader.getSynodsAtMicros(2000000n).synods.Mercury;
    assert.equal(mercury.source_id, '21');
    assert.deepEqual(mercury.phase_thresholds_us, []);
    writeFileSync(path, Buffer.from('changed'));
    const next = reader.getSynodsAtMicros(1700000n);
    assert.equal(next.synods.Moon.phase.code, 'CRESC2');
    assert.equal(next.dataset.sha256, digest);
    assert.equal(next.synods.Moon.coverage.status, 'unreviewed');
    reader.close();
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
