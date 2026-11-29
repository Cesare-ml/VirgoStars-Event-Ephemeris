// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { mkdtempSync, writeFileSync, rmSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const { createHash } = require('node:crypto');
const { LegacyAspectArchive } = require('../index.js');

const rows = [
  { aspetto: 'opposizione', elA: 'Venus', elB: 'Mars', dataIngresso: '1969-12-31 23:59:57',
    dataUscita: '1970-01-01 00:00:02', dateEffettive: ['1969-12-31 23:59:59', '1970-01-01 00:00:01'] },
  { aspetto: 'congiunzione', elA: 'Moon', elB: 'Sun', dataIngresso: '1970-01-01 00:00:00',
    dataUscita: '1970-01-01 00:00:02', dateEffettive: ['1970-01-01 00:00:00'] },
  { aspetto: 'trigono', elA: 'Moon', elB: 'Mars', dataIngresso: '0000-01-01 00:00:00',
    dataUscita: '0000-01-01 00:00:01', dateEffettive: ['0000-01-01 00:00:00'] },
];

function fixture(data = rows) {
  const dir = mkdtempSync(join(tmpdir(), 'vs-aspect-node-'));
  const path = join(dir, 'aspects.json');
  const bytes = Buffer.from(JSON.stringify(data));
  writeFileSync(path, bytes);
  return { dir, path, digest: createHash('sha256').update(bytes).digest('hex') };
}

test('exact bounds, canonical pairs, year 0000 and explicit coverage', () => {
  const f = fixture();
  try {
    const a = new LegacyAspectArchive(f.path, f.digest.toUpperCase(), { assumeUtcPosix: true });
    const r = a.getAspectsBetweenMicros(-1000000n, 1000000n);
    assert.equal(r.sha256, f.digest);
    assert.equal(r.coverage_reviewed, false);
    assert.equal(r.time_interpretation, 'assumed_utc_posix');
    assert.deepEqual(r.events.map(e => e.timestamp_us), ['-1000000', '0']);
    const pair = a.getAspectsBetweenMicros(-2000000n, 2000000n,
      { bodyA: 'Venus', bodyB: 'Mars', aspect: 'opposition' });
    assert.deepEqual(pair.events.map(e => e.timestamp_us), ['-1000000', '1000000']);
    assert.equal(pair.events[0].body_a, 'Mars');
    const start = -62167219200000000n;
    assert.equal(a.getAspectsBetweenMicros(start, start + 1n).events[0].aspect, 'trine');
    writeFileSync(f.path, 'modified');
    assert.equal(a.getAspectsBetweenMicros(-2000000n, 2000000n).events.length, 3);
    a.close();
    assert.throws(() => a.getAspectsBetweenMicros(0n, 1n), /closed/);
    assert.throws(() => new LegacyAspectArchive(f.path, f.digest, { assumeUtcPosix: true }), /SHA-256 mismatch/);
  } finally { rmSync(f.dir, { recursive: true, force: true }); }
});

test('rejects invalid assumptions, i64 bounds and filters', () => {
  const f = fixture();
  try {
    assert.throws(() => new LegacyAspectArchive(f.path, f.digest, {}), /assumeUtcPosix/);
    assert.throws(() => new LegacyAspectArchive(f.path, 'bad', { assumeUtcPosix: true }), /64 hexadecimal/);
    const a = new LegacyAspectArchive(f.path, f.digest, { assumeUtcPosix: true });
    assert.throws(() => a.getAspectsBetweenMicros(0, 1n), /bigint/);
    assert.throws(() => a.getAspectsBetweenMicros(0n, 0n), /interval/);
    assert.throws(() => a.getAspectsBetweenMicros(-(2n ** 63n) - 1n, 0n), /interval/);
    assert.throws(() => a.getAspectsBetweenMicros(0n, 1n, { bodyA: 'Mars' }), /both bodies/);
    assert.throws(() => a.getAspectsBetweenMicros(0n, 1n, { aspect: 'unknown' }), /unknown aspect/);
    a.close();
  } finally { rmSync(f.dir, { recursive: true, force: true }); }
});

test('oversized result fails instead of silently truncating', () => {
  const times = Array.from({ length: 10001 }, (_, i) =>
    new Date(i * 1000).toISOString().replace('T', ' ').replace('.000Z', ''));
  const f = fixture([{ aspetto: 'sestile', elA: 'Mars', elB: 'Venus',
    dataIngresso: '1970-01-01 00:00:00', dataUscita: '1970-01-01 03:00:00', dateEffettive: times }]);
  try {
    const a = new LegacyAspectArchive(f.path, f.digest, { assumeUtcPosix: true });
    assert.throws(() => a.getAspectsBetweenMicros(0n, 10001000000n), /10000/);
    assert.equal(a.getAspectsBetweenMicros(0n, 1000000n).events.length, 1);
    a.close();
  } finally { rmSync(f.dir, { recursive: true, force: true }); }
});
