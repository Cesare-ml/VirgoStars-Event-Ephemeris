/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import test from 'node:test';
import { gzipSync } from 'node:zlib';
import { loadEventWasm } from '../dist/package/index.mjs';

const wasm = await WebAssembly.compile(readFileSync(new URL('../dist/package/events.wasm', import.meta.url)));
const optIn = { allowUnreviewed: true };
const data = process.env.VSEPH_WASM_DATA && resolve(process.env.VSEPH_WASM_DATA);
const digest = '793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377';
const aspectDigest = '49268c1a8dc8a2414c40628452eb84c5963c95af558564ac79f98b30abcd951b';
const sha = bytes => createHash('sha256').update(bytes).digest('hex');

function fixture() {
  const shard = gzipSync(JSON.stringify({ year: 0, rows: [[0, 1, 1, 2, 0], [100, 5, 2, 1, 1]] }));
  const hash = '0'.repeat(64);
  const manifest = Buffer.from(JSON.stringify({
    format: 'VSE-TE02', time_scale: 'TT', start_year: 0, end_year: 0,
    accuracy_verified: false, coverage_certified: false, safe_to_import: false,
    aspects_sha256: hash, event_grid_sha256: ['1'.repeat(64), '2'.repeat(64)],
    provider: {
      engine: 'Swiss Ephemeris', version: 'synthetic', kernel_use_independently_traced: false,
      frame: 'Swiss apparent geocentric ecliptic of date for physical bodies; Swiss osculating lunar points',
      kernel_sha256: hash, wrapper_sha256: hash, addon_sha256: hash,
    },
    years: [{ year: 0, count: 2, sha256: sha(shard) }],
  }));
  return { sha256: sha(manifest), files: new Map([['event-mvp/manifest.json',manifest], ['event-mvp/0000.json.gz',shard]]) };
}

test('only the synchronous file import is required, with opt-in before reads', async () => {
  assert.deepEqual(WebAssembly.Module.imports(wasm), [{ module: 'catalog', name: 'read', kind: 'function' }]);
  const { sha256, files } = fixture();
  let reads = 0;
  const api = await loadEventWasm(wasm, key => { reads++; return files.get(key); });
  assert.throws(() => api.openEvents(sha256), /allowUnreviewed/);
  assert.throws(() => api.openAspects(sha256, { allowUnreviewed: 1 }), /allowUnreviewed/);
  assert.throws(() => api.openSupplement(new Uint8Array([0])), /allowUnreviewed/);
  assert.throws(() => api.openEvents('bad', optIn), /SHA-256/);
  assert.equal(reads, 0);
  assert.throws(() => api.openSupplement(new Uint8Array([0]), optIn), /SHA-256/);
  assert.throws(() => api.openEvents('0'.repeat(64), optIn), /SHA-256/);
  const reader = api.openEvents(sha256.toUpperCase(), optIn);
  assert.equal(reader.verifyAll().records, 2);
  assert.equal(reader.verifyAll().coverage_certified, false);
  const first = 1721059.5;
  const rows = reader.betweenTtJd(first, first + 1).events;
  assert.equal(rows[0].phase, 'new_moon');
  assert.deepEqual(reader.nextTtJd(first).events, [rows[1]]);
  assert.deepEqual(reader.previousTtJd(rows[1].start_jd_tt).events, [rows[0]]);
  assert.deepEqual(reader.betweenTtJd(first, rows[1].start_jd_tt).events, [rows[0]]);
  assert.throws(() => reader.nextTtJd(NaN), /finite/);
  assert.throws(() => reader.nextTtJd(first, { invalid: 'filter' }), /unknown field/);
  assert.throws(() => reader.nextTtJd(first, { family: 'x'.repeat(20000) }), /too large/);
  files.get('event-mvp/0000.json.gz')[0] ^= 1;
  assert.throws(() => reader.nextTtJd(first), /SHA-256/);
  reader.close();
  reader.close();
  assert.throws(() => reader.openAspects(), /closed/);
  assert.throws(() => reader.verifyAll(), /closed/);
});

test('rejected input, missing shards and nested calls leave the instance usable', async () => {
  const { sha256, files } = fixture();
  let read;
  const api = await loadEventWasm(wasm, (key, max) => read(key, max));
  const open = () => api.openEvents(sha256, optIn);
  read = () => new Promise(() => {});
  assert.throws(open, /synchronous/);
  read = (_, max) => new Uint8Array(max + 1);
  assert.throws(open, /oversized/);
  read = open;
  assert.throws(open, /reentrant/);
  read = key => files.get(key);
  const readers = Array.from({ length: 8 }, open);
  assert.throws(open, /too many/);
  readers.pop().close();
  const reader = open();
  read = () => { throw new Error('file unavailable'); };
  assert.throws(() => reader.verifyAll(), /file unavailable/);
  read = key => files.get(key);
  assert.equal(reader.verifyAll().records, 2);
  reader.close();
  readers.forEach(r => r.close());
});

test('released linked shards support year -5000, year 5000 and strict neighbors', {skip: !data}, async () => {
  const paths = [];
  const api = await loadEventWasm(wasm, key => { paths.push(key); return readFileSync(join(data, key)); });
  const catalog = api.openEvents(digest, optIn);
  const aspects = catalog.openAspects();
  assert.deepEqual(paths, ['event-mvp/manifest.json', 'aspect-mvp/manifest.json', 'aspect-mvp/run.json']);
  const first = -105152.5;
  const end = 3547637.5;
  for (const reader of [catalog, aspects]) {
    assert.throws(() => reader.nextTtJd(first - 1), /scanned/);
    assert.deepEqual(reader.previousTtJd(first).events, []);
    assert.ok(reader.nextTtJd(first).events[0].start_jd_tt < first + 366);
    assert.ok(reader.previousTtJd(end).events[0].start_jd_tt >= end - 366);
  }
  const months = catalog.betweenTtJd(2451544.5, 2451575.5, { body: 'Moon', family: 'lunar_phase' });
  assert.equal(months.aspects_sha256, aspectDigest);
  assert.deepEqual(months.events.map(e => e.phase), ['new_moon', 'first_quarter', 'full_moon', 'last_quarter']);
  const filter = { bodyA: 'Mars', bodyB: 'Venus', targetDegrees: 300 };
  const sextile = aspects.nextTtJd(2451544.5, filter);
  assert.equal(sextile.events[0].aspect, 'sextile');
  assert.deepEqual(aspects.previousTtJd(sextile.events[0].start_jd_tt + 1, filter), sextile);
  assert.throws(() => aspects.nextTtJd(2451544.5, { targetDegrees: NaN }), /invalid/);
  assert.equal(catalog.betweenTtJd(625475, 625476, { body: 'Uranus', family: 'speed_peak' })
    .events[0].solar_review_status, 'horizons_outside_limits');
  for (const [start_jd_tt, end_jd_tt, count] of [[2421960, 2422344, 52], [2458135, 2458489, 48]]) {
    const recovery = catalog.moonRecovery({ start_jd_tt, end_jd_tt, family: 'lunar_phase' });
    assert.equal(recovery.events.length, count);
    assert.equal(recovery.format, 'VSE-MR01');
    assert.equal(recovery.safe_to_import, false);
    assert.ok(recovery.events.every(row => row.body === 'Moon' && !('source_id' in row)));
  }
  const ingress = catalog.moonRecovery({ start_jd_tt: 2488070.5, end_jd_tt: 2488100.5, family: 'ingress' });
  assert.ok(ingress.events.length > 10);
  assert.equal(ingress.mode, 'replace_full_stream');
  assert.ok(paths.includes('event-mvp/-5000.json.gz') && paths.includes('aspect-mvp/5000.vst'));
  catalog.close();
  aspects.close();
});

test('pinned supplement exposes Chiron and eclipses independently of the base files',
  {skip: !process.env.VSEPH_WASM_SUPPLEMENT}, async () => {
    const api = await loadEventWasm(wasm);
    const bytes = readFileSync(process.env.VSEPH_WASM_SUPPLEMENT);
    const db = api.openSupplement(bytes, optIn);
    assert.equal(db.info().supplement_sha256, sha(bytes));
    assert.equal(db.info().records, 84_751);
    assert.equal(db.info().coverage_certified, false);
    assert.throws(() => api.openSupplement(bytes, optIn), /already open/);
    for (const family of ['aspect', 'station', 'ingress', 'speed_peak', 'synod_phase',
      'latitude_synod_phase', 'solar_eclipse', 'lunar_eclipse']) {
      const { events } = db.query({ family, next: 2451544.5 });
      assert.equal(events.length, 1);
      assert.equal(events[0].family, family);
      const when = events[0].start_jd_tt;
      assert.deepEqual(db.query({ family, previous: when + 0.0001 }).events[0], events[0]);
      assert.deepEqual(db.query({ family, start_jd_tt: when, end_jd_tt: when + 0.0001 }).events[0], events[0]);
    }
    const aspect = db.query({ body: 'Chiron', body_b: 'Moon', target_degrees: 90, next: 2451544.5 });
    assert.equal(aspect.events[0].body_b, 'Moon');
    assert.equal(aspect.events[0].target_degrees, 90);
    const eclipse = db.query({ family: 'solar_eclipse', kind: 'total', reference_within_limits: true, next: 2451544.5 });
    assert.equal(eclipse.events[0].kind, 'total');
    assert.equal(eclipse.events[0].reference_within_limits, true);
    assert.throws(() => db.query({ body: 'Chiron', next: -105152.5 }));
    assert.throws(() => db.query({ family: 'solar_eclipse', body: 'Chiron', next: 2451544.5 }));
    db.close();
    assert.throws(() => db.info(), /closed/);
  });

test('WASM responses equal native Node responses', {skip: !process.env.VSEPH_WASM_NATIVE}, async () => {
  assert.ok(data, 'set VSEPH_WASM_DATA');
  const native = createRequire(import.meta.url)(resolve(process.env.VSEPH_WASM_NATIVE));
  const api = await loadEventWasm(wasm, key => readFileSync(join(data, key)));
  const events = api.openEvents(digest, optIn);
  const other = new native.TtEventDataset(join(data, 'event-mvp'), digest, optIn);
  for (const [reader, reference] of [[events, other], [events.openAspects(), other.openAspects()]]) {
    for (const jd of [-105152.5, 1721059.5, 2451544.5, 3547300]) {
      assert.deepEqual(reader.betweenTtJd(jd, jd+30), reference.betweenTtJd(jd, jd+30));
      assert.deepEqual(reader.nextTtJd(jd), reference.nextTtJd(jd));
      assert.deepEqual(reader.previousTtJd(jd), reference.previousTtJd(jd));
    }
    reader.close();
    reference.close();
  }
});

test('all supplement rows and historical Moon queries agree with native Node 1.4.0', {
  skip: !process.env.VSEPH_WASM_NATIVE || !process.env.VSEPH_WASM_SUPPLEMENT,
}, async () => {
  assert.ok(data, 'set VSEPH_WASM_DATA');
  const native = createRequire(import.meta.url)(resolve(process.env.VSEPH_WASM_NATIVE));
  const api = await loadEventWasm(wasm, key => readFileSync(join(data, key)));
  const bytes = readFileSync(process.env.VSEPH_WASM_SUPPLEMENT);
  const supplement = api.openSupplement(bytes, optIn);
  const reference = new native.TtSupplement(bytes, optIn);
  assert.deepEqual(supplement.info(), reference.info());
  let count = 0;
  for (let start = -105152.5; start < 3547637.5; start += 10_000) {
    const query = { start_jd_tt: start, end_jd_tt: Math.min(start + 10_000, 3547637.5) };
    const rows = supplement.query(query);
    assert.deepEqual(rows, reference.query(query));
    count += rows.events.length;
  }
  assert.equal(count, 84_751);
  const scope = { start_jd_tt: -105152.5, end_jd_tt: 3547637.5 };
  const revised = supplement.info().revision === '1.4.0';
  for (const [filters, expected] of [
    [{ original_reference_within_limits: false }, 1765],
    [{ reference_within_limits: false }, revised ? 1769 : 1765],
    [{ kind_changed: true }, revised ? 11 : 0],
  ]) {
    const query = { ...scope, ...filters };
    const response = supplement.query(query);
    assert.deepEqual(response, reference.query(query));
    assert.equal(response.events.length, expected);
  }
  supplement.close();
  reference.close();

  const events = api.openEvents(digest, optIn);
  const other = new native.TtEventDataset(join(data, 'event-mvp'), digest, optIn);
  for (const [start_jd_tt, end_jd_tt, family] of [
    [2421960, 2422344, 'lunar_phase'], [2458135, 2458489, 'lunar_phase'],
    [2488070.5, 2488100.5, 'ingress'],
  ]) {
    const query = {start_jd_tt, end_jd_tt, family};
    assert.deepEqual(events.moonRecovery(query), other.moonRecovery(query));
  }
  events.close();
  other.close();
});

test('verify every released event and aspect shard', {skip: process.env.VSEPH_WASM_FULL !== '1'}, async () => {
  assert.ok(data, 'set VSEPH_WASM_DATA');
  const api = await loadEventWasm(wasm, key => readFileSync(join(data, key)));
  const catalog = api.openEvents(digest, optIn);
  const aspects = catalog.openAspects();
  for (const [reader, count] of [[catalog, 6473823], [aspects, 20025615]]) {
    const result = reader.verifyAll();
    assert.equal(result.records, count);
    assert.equal(result.years, 10001);
    assert.equal(result.accuracy_verified, false);
    reader.close();
  }
});
