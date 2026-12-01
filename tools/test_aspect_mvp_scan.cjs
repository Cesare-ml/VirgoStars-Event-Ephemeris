/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { tmpdir } = require('node:os');
const { createHash } = require('node:crypto');
const { openReuse, yearLabel } = require('./tt_mvp_reuse.cjs');
const { test } = require('node:test');
const { DAY, january1, scanSegment, swissProvider } = require('./aspect_mvp_scan.cjs');

function scan(at, left, right) {
  const rows = [];
  scanSegment(left, right, at(left), at(right), at, (...row) => rows.push(row));
  return rows;
}

test('calendar spans signed years, Gregorian centuries and the end of 2200', () => {
  assert.equal(january1(-5000), -105152.5);
  assert.equal(january1(-4799) - january1(-4800), 366);
  assert.equal(january1(0) - january1(-1), 365);
  assert.equal(yearLabel(-1), '-0001');
  assert.equal(january1(0), 1721059.5);
  assert.equal(january1(1) - january1(0), 366);
  assert.equal(january1(1901) - january1(1900), 365);
  assert.equal(january1(2001) - january1(2000), 366);
  assert.equal(january1(2201), 2524958.5);
});

test('exact boundary belongs to its right segment and a longitude wrap is not a conjunction', () => {
  const at = tick => ({ angle: (tick - 1000) / 1000, speed: DAY / 1000 });
  assert.deepEqual(scan(at, 0, 1000), []);
  assert.deepEqual(scan(at, 1000, 2000), [[1000, 1000, 0, 0]]);
  const wrap = tick => ({ angle: tick < 1000 ? 179 + tick / 1000 : -181 + tick / 1000, speed: DAY / 1000 });
  assert.deepEqual(scan(wrap, 0, 2000), [[1000, 1000, 4, 0]]);
});

test('resolving a reversal detects two crossings and keeps a numerical tangency separate', () => {
  const at = (tick, level) => ({
    angle: ((tick - 1000) / 1000) ** 2 + level, speed: DAY * 2 * (tick - 1000) / 1e6,
  });
  const rows = scan(tick => at(tick, -0.25), 0, 2000);
  assert.deepEqual(rows, [[500, 500, 0, 0], [1500, 1500, 0, 0]]);
  assert.deepEqual(scan(tick => at(tick, 0), 0, 2000), [[1000, 1000, 0, 16]]);
});

test('position calls fail if Swiss falls back or drops the requested speed flag', () => {
  const fake = {
    SEFLG_JPLEPH: 1, SEFLG_SPEED: 256, SE_SUN: 0, SE_MOON: 1, SE_MERCURY: 2, SE_VENUS: 3,
    SE_MARS: 4, SE_JUPITER: 5, SE_SATURN: 6, SE_URANUS: 7, SE_NEPTUNE: 8, SE_PLUTO: 9,
    SE_TRUE_NODE: 11, SE_OSCU_APOG: 13,
  };
  for (const rflag of [258, 1, 257]) {
    fake.swe_calc = () => ({ rflag, longitude: 0, latitude: 0, distance: 1, longitudeSpeed: 1 });
    const position = swissProvider(fake);
    if (rflag === 257) assert.equal(position(1721059.5, 0).longitude_deg, 0);
    else assert.throws(() => position(1721059.5, 0), /unusable JPL/);
  }
});

test('JD zero uses a centred sample and never asks Swiss for the cache sentinel', () => {
  const calls = [];
  const fake = {
    SEFLG_JPLEPH: 1, SEFLG_SPEED: 256, SE_SUN: 0, SE_MOON: 1, SE_MERCURY: 2, SE_VENUS: 3,
    SE_MARS: 4, SE_JUPITER: 5, SE_SATURN: 6, SE_URANUS: 7, SE_NEPTUNE: 8, SE_PLUTO: 9,
    SE_TRUE_NODE: 11, SE_OSCU_APOG: 13,
    swe_calc(jd) {
      calls.push(jd);
      return {
        rflag: 257, longitude: jd < 0 ? 359.999 : 0.001,
        longitudeSpeed: jd < 0 ? 12 : 14, latitude: jd < 0 ? -1 : 1, distance: 1,
      };
    },
  };
  const position = swissProvider(fake)(0, 1);
  assert.deepEqual(calls, [-1 / DAY, 1 / DAY]);
  assert.equal(position.longitude_deg, 0);
  assert.equal(position.latitude_deg, 0);
  assert.equal(position.speed, 13);
});

test('checkpoint reuse authenticates the manifest, recording identity and annual bytes', t => {
  const root = fs.mkdtempSync(path.join(tmpdir(), 'tt-reuse-'));
  const files = ['run.json', 'manifest.json', '0000.vst'].map(name => path.join(root, name));
  t.after(() => {
    for (const file of files) if (fs.existsSync(file)) fs.unlinkSync(file);
    fs.rmdirSync(root);
  });
  const sha = bytes => createHash('sha256').update(bytes).digest('hex');
  const write = (file, value) => fs.writeFileSync(file, JSON.stringify(value));
  const read = (file, limit) => {
    assert(fs.statSync(file).size <= limit);
    return fs.readFileSync(file);
  };
  const makeRun = (first, script) => ({
    format: 'VSE-TT01', start_year: first, end_year: 0, step_centiseconds: 1080000,
    generator_sha256: { 'generate_aspect_mvp.cjs': script, 'aspect_mvp_scan.cjs': 'same algorithm' },
  });
  write(files[0], makeRun(0, 'old generator'));
  fs.writeFileSync(files[2], 'annual bytes');
  write(files[1], {
    format: 'VSE-TT01', run_sha256: sha(read(files[0], 1024)),
    years: [{ year: 0, count: 1, sha256: sha(read(files[2], 1024)) }],
  });
  const options = { 'reuse-dir': root, 'reuse-sha256': sha(read(files[1], 1024)) };
  const current = makeRun(-5000, 'new generator');
  const reuse = openReuse(options, current, read, 'generate_aspect_mvp.cjs');
  assert.equal(current.reused_manifest_sha256, options['reuse-sha256']);
  assert.equal(reuse.read(-1, '-0001.vst', 1024), null);
  assert.equal(reuse.read(0, '0000.vst', 1024).bytes.toString(), 'annual bytes');
  assert.throws(() => openReuse({ ...options, 'reuse-sha256': '0'.repeat(64) },
    current, read, 'generate_aspect_mvp.cjs'), /reusable input changed/);
  assert.throws(() => openReuse(options, { ...current, step_centiseconds: 540000 },
    read, 'generate_aspect_mvp.cjs'), /different format, cadence/);
  fs.writeFileSync(files[2], 'wrong bytes');
  assert.throws(() => reuse.read(0, '0000.vst', 1024), /reusable input changed/);
});

test('the reviewed JD-zero repair reuses surrounding years and regenerates the affected year', t => {
  const root = fs.mkdtempSync(path.join(tmpdir(), 'tt-zero-'));
  const files = ['run.json', 'manifest.json', '-4714.vst', '-4713.vst'].map(name => path.join(root, name));
  t.after(() => {
    for (const file of files) if (fs.existsSync(file)) fs.unlinkSync(file);
    fs.rmdirSync(root);
  });
  const sha = bytes => createHash('sha256').update(bytes).digest('hex');
  const read = file => fs.readFileSync(file);
  const makeRun = scan => ({
    format: 'VSE-TT01', start_year: -4714, end_year: -4713, step_centiseconds: 1080000,
    generator_sha256: { 'aspect_mvp_scan.cjs': scan },
  });
  const source = makeRun('ffe2717bc7cc2dee2bf1ee6ec130e7591d77338ba887c2fcda774044566fa70e');
  fs.writeFileSync(files[0], JSON.stringify(source));
  fs.writeFileSync(files[2], 'unaffected bytes');
  fs.writeFileSync(files[3], 'bytes before correction');
  fs.writeFileSync(files[1], JSON.stringify({
    format: 'VSE-TT01', run_sha256: sha(read(files[0])),
    years: [-4714, -4713].map((year, i) => ({ year, count: 1, sha256: sha(read(files[i + 2])) })),
  }));
  const options = { 'reuse-dir': root, 'reuse-sha256': sha(read(files[1])) };
  const reviewed = makeRun('84e219eaa778254a91c54e50233f016510b2611130176ea2e6cad239fb7484db');
  const reuse = openReuse(options, reviewed, read, 'generate_aspect_mvp.cjs');
  assert.equal(reuse.read(-4714, '-4714.vst', 1024).bytes.toString(), 'unaffected bytes');
  assert.equal(reuse.read(-4713, '-4713.vst', 1024), null);
  assert.throws(() => openReuse(options, makeRun('unknown change'), read, 'generate_aspect_mvp.cjs'),
    /different format, cadence/);
});
