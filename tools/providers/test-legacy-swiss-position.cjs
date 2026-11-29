/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Modification (2026-11-29): ensure fatal errors terminate with stdin open.
 * Modification (2026-11-29): test explicitly selected direct Chiron mode.
 * Modification (2026-11-29): test explicit ephemeris path precedence.
 */
'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const BASE_ENV = { ...process.env, VSEPH_LEGACY_CHIRON_DIRECT: '', ASTRODIENST_EPHE_PATH: '',
  SE_EPHE_PATH: '', TEST_CHECK_EPHE: '' };

function mockBackend(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'vseph-provider-test-'));
  const resolvedRoot = fs.realpathSync(root);
  const resolvedTemp = fs.realpathSync(os.tmpdir());
  t.after(() => {
    const rel = path.relative(resolvedTemp, resolvedRoot);
    if (!rel || rel === '..' || rel.startsWith(`..${path.sep}`) || path.isAbsolute(rel)
        || !path.basename(resolvedRoot).startsWith('vseph-provider-test-')) throw new Error('unsafe test cleanup path');
    fs.rmSync(resolvedRoot, { recursive: true, force: true });
  });
  const packageDir = path.join(root, 'node_modules', 'swisseph');
  fs.mkdirSync(packageDir, { recursive: true });
  fs.writeFileSync(path.join(packageDir, 'index.js'), `module.exports = {
    SEFLG_SPEED: 256, SEFLG_SWIEPH: 2, SE_CHIRON: 15, SE_GREG_CAL: 1,
    swe_set_ephe_path(p) {
      if (!p || p !== process.env.ASTRODIENST_EPHE_PATH || p !== process.env.SE_EPHE_PATH) throw new Error('wrong ephemeris path');
    },
    swe_julday(y, m, d, h, calendar) {
      if (y !== 675 || m !== 1 || d !== 4 || Math.abs(h - (12 + 34 / 60 + 56 / 3600)) > 1e-9 || calendar !== 1)
        throw new Error('incorrect Gregorian UTC date');
      return 1967602.024259259;
    },
    swe_calc_ut() {
      if (process.env.TEST_SWISS_MODE === 'fallback') return { longitude: 123, rflag: 260 };
      if (process.env.TEST_SWISS_MODE === 'error') return { error: 'out of range' };
      if (process.env.TEST_SWISS_MODE === 'invalid') return { longitude: NaN, rflag: 258 };
      return { longitude: 123, longitudeSpeed: 2, rflag: 258 };
    },
  };`);
  const modulePath = path.join(root, 'func.cjs');
  fs.copyFileSync(path.join(__dirname, 'fixtures/mock-func.cjs'), modulePath);
  return modulePath;
}

test('legacy adapter preserves high precision signed i64 timestamps as decimal strings', async (t) => {
  const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
    env: {
      ...BASE_ENV,
      VSEPH_LEGACY_FUNC_MODULE: mockBackend(t),
      VSEPH_LEGACY_COMMIT: 'a'.repeat(40),
      TEST_SWISS_MODE: 'ok',
      TEST_NO_LUNAR_BASE: '',
    },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  const input = [
    { body: 'Mars', utc_microseconds: '32000000000000001' },
    { body: 'Moon', utc_microseconds: '-32000000000000001' },
  ];
  for (const value of input) {
    proc.stdin.write(`${JSON.stringify(value)}\n`);
  }
  proc.stdin.end();
  const chunks = [];
  const errors = [];
  proc.stdout.on('data', (data) => chunks.push(data));
  proc.stderr.on('data', (data) => errors.push(data));
  const exit = await new Promise((resolve) => proc.on('close', resolve));
  assert.equal(exit, 0, Buffer.concat(errors).toString());
  const rows = Buffer.concat(chunks).toString().trim().split('\n').map(JSON.parse);
  assert.equal(rows.length, 3);
  assert.equal(rows[0].protocol, 'virgostars.longitude.v2');
  assert.equal(rows[1].utc_microseconds, input[0].utc_microseconds);
  assert.equal(rows[2].utc_microseconds, input[1].utc_microseconds);
  assert.equal(rows[1].longitude_speed_degrees_per_day, 2);
});

test('adapter rejects malformed body without returning a fake astronomical sample', async (t) => {
  const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
    env: {
      ...BASE_ENV,
      VSEPH_LEGACY_FUNC_MODULE: mockBackend(t),
      VSEPH_LEGACY_COMMIT: 'b'.repeat(40),
      TEST_SWISS_MODE: 'ok',
      TEST_NO_LUNAR_BASE: '',
    },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  proc.stdin.end('{"body":"unknown","utc_microseconds":"0"}\n');
  const chunks = [];
  proc.stdout.on('data', (data) => chunks.push(data));
  const exit = await new Promise((resolve) => proc.on('close', resolve));
  assert.equal(exit, 2);
  const rows = Buffer.concat(chunks).toString().trim().split('\n');
  assert.equal(rows.length, 1);
  assert.equal(JSON.parse(rows[0]).protocol, 'virgostars.longitude.v2');
});

test('fatal provider errors exit promptly even if the caller keeps stdin open', async (t) => {
  const source = mockBackend(t);
  for (const mode of ['invalid-request', 'error', 'fallback']) {
    const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
      env: { ...BASE_ENV, VSEPH_LEGACY_FUNC_MODULE: source, VSEPH_LEGACY_COMMIT: 'b'.repeat(40),
        TEST_SWISS_MODE: mode === 'invalid-request' ? 'ok' : mode },
      stdio: ['pipe', 'pipe', 'pipe'],
    });
    const chunks = [];
    proc.stdout.on('data', (data) => chunks.push(data));
    proc.stderr.resume();
    const closed = new Promise((resolve) => proc.on('close', resolve));
    proc.stdin.write(JSON.stringify({body:mode === 'invalid-request' ? 'unknown' : 'Moon', utc_microseconds:'0'}) + '\n' +
      JSON.stringify({body:'Sun', utc_microseconds:'0'}) + '\n');
    let timeout;
    const status = await Promise.race([closed, new Promise((resolve) => { timeout = setTimeout(() => resolve(null), 2000); })]);
    clearTimeout(timeout);
    if (status === null) { proc.kill(); await closed; }
    assert.equal(status, 2, `mode ${mode} did not fail promptly`);
    const rows = Buffer.concat(chunks).toString().trim().split('\n');
    assert.equal(rows.length, 1);
    assert.equal(JSON.parse(rows[0]).protocol, 'virgostars.longitude.v2');
  }
});

test('adapter forwards explicitly supported derived lunar points to the backend', async (t) => {
  const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
    env: {
      ...BASE_ENV,
      VSEPH_LEGACY_FUNC_MODULE: mockBackend(t),
      VSEPH_LEGACY_COMMIT: 'c'.repeat(40),
      TEST_SWISS_MODE: 'ok',
      TEST_NO_LUNAR_BASE: '',
    },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  const names = ['true Node', 'true Node Sud', 'osc. Apogee', 'osc. Perigee'];
  proc.stdin.end(names.map((body) => JSON.stringify({ body, utc_microseconds: '0' })).join('\n') + '\n');
  const chunks = [];
  const errors = [];
  proc.stdout.on('data', (data) => chunks.push(data));
  proc.stderr.on('data', (data) => errors.push(data));
  const exit = await new Promise((resolve) => proc.on('close', resolve));
  assert.equal(exit, 0, Buffer.concat(errors).toString());
  const rows = Buffer.concat(chunks).toString().trim().split('\n').map(JSON.parse);
  assert.deepEqual(rows.slice(1).map((row) => row.body), names);
  assert.ok(rows.slice(1).every((row) => Number.isFinite(row.longitude_degrees)));
});

test('direct Chiron mode is explicit and preserves Gregorian UTC seconds', async (t) => {
  const source = mockBackend(t);
  const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
    env: { ...BASE_ENV, VSEPH_LEGACY_FUNC_MODULE: source, VSEPH_LEGACY_COMMIT: 'f'.repeat(40),
      VSEPH_LEGACY_CHIRON_DIRECT: '1', ASTRODIENST_EPHE_PATH: fs.realpathSync(path.dirname(source)),
      SE_EPHE_PATH: 'conflicting-inherited-path', TEST_SWISS_MODE: 'ok' },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  const requests = [{body:'Chiron',utc_microseconds:'-40865945104000000'}, {body:'Sun',utc_microseconds:'0'}];
  const output = [], errors = [];
  proc.stdout.on('data', (data) => output.push(data));
  proc.stderr.on('data', (data) => errors.push(data));
  proc.stdin.end(requests.map(JSON.stringify).join('\n') + '\n');
  assert.equal(await new Promise((resolve) => proc.on('close', resolve)), 0, Buffer.concat(errors).toString());
  const rows = Buffer.concat(output).toString().trim().split('\n').map(JSON.parse);
  assert.match(rows[0].provider, /direct-chiron/);
  assert.match(rows[0].flags, /direct Chiron/);
  assert.deepEqual(rows.slice(1).map((row) => row.body), ['Chiron', 'Sun']);
  assert.equal(rows[1].utc_microseconds, requests[0].utc_microseconds);
  assert.equal(rows[1].longitude_degrees, 123);
  assert.equal(rows[1].longitude_speed_degrees_per_day, 2);
});

test('configured backend ephemeris path overrides an inherited Swiss path', async (t) => {
  const source = mockBackend(t);
  const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
    env: { ...BASE_ENV, VSEPH_LEGACY_FUNC_MODULE: source, VSEPH_LEGACY_COMMIT: 'f'.repeat(40),
      ASTRODIENST_EPHE_PATH: fs.realpathSync(path.dirname(source)), SE_EPHE_PATH: 'stale-inherited-path',
      TEST_CHECK_EPHE: '1', TEST_SWISS_MODE: 'ok' },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  const output = [], errors = [];
  proc.stdout.on('data', (data) => output.push(data));
  proc.stderr.on('data', (data) => errors.push(data));
  proc.stdin.end('{"body":"Sun","utc_microseconds":"0"}\n');
  assert.equal(await new Promise((resolve) => proc.on('close', resolve)), 0, Buffer.concat(errors).toString());
  const rows = Buffer.concat(output).toString().trim().split('\n').map(JSON.parse);
  assert.match(rows[0].flags, /ephemeris path explicitly configured/);
  assert.equal(rows[1].body, 'Sun');
});

test('direct Chiron mode rejects fallback and invalid configuration', async (t) => {
  const source = mockBackend(t);
  for (const mode of ['fallback', 'error']) {
    const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
      env: { ...BASE_ENV, VSEPH_LEGACY_FUNC_MODULE: source, VSEPH_LEGACY_COMMIT: 'a'.repeat(40),
        VSEPH_LEGACY_CHIRON_DIRECT: '1', ASTRODIENST_EPHE_PATH: fs.realpathSync(path.dirname(source)), TEST_SWISS_MODE: mode },
      stdio: ['pipe', 'pipe', 'pipe'],
    });
    const out = [];
    proc.stdout.on('data', (data) => out.push(data));
    proc.stderr.resume();
    const closed = new Promise((resolve) => proc.on('close', resolve));
    proc.stdin.write('{"body":"Chiron","utc_microseconds":"-40865945104000000"}\n');
    const timeout = setTimeout(() => proc.kill(), 2000);
    const status = await closed;
    clearTimeout(timeout);
    assert.equal(status, 2);
    assert.equal(Buffer.concat(out).toString().trim().split('\n').length, 1);
  }
  for (const [option, directory] of [['yes', fs.realpathSync(path.dirname(source))], ['1', 'relative']]) {
    const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
      env: { ...BASE_ENV, VSEPH_LEGACY_FUNC_MODULE: source, VSEPH_LEGACY_COMMIT: 'a'.repeat(40),
        VSEPH_LEGACY_CHIRON_DIRECT: option, ASTRODIENST_EPHE_PATH: directory },
      stdio: ['pipe', 'pipe', 'pipe'],
    });
    const out = [];
    proc.stdout.on('data', (data) => out.push(data));
    proc.stderr.resume();
    proc.stdin.end();
    assert.notEqual(await new Promise((resolve) => proc.on('close', resolve)), 0);
    assert.equal(Buffer.concat(out).length, 0);
  }
});

test('derived point is rejected if the backend lacks its base point', async (t) => {
  const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
    env: { ...BASE_ENV, VSEPH_LEGACY_FUNC_MODULE: mockBackend(t), VSEPH_LEGACY_COMMIT: 'e'.repeat(40),
      TEST_SWISS_MODE: 'ok', TEST_NO_LUNAR_BASE: '1' },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  proc.stdin.end('{"body":"true Node Sud","utc_microseconds":"0"}\n');
  const out = [];
  proc.stdout.on('data', (data) => out.push(data));
  const exit = await new Promise((resolve) => proc.on('close', resolve));
  assert.equal(exit, 2);
  assert.equal(Buffer.concat(out).toString().trim().split('\n').length, 1);
});

test('adapter refuses Swiss fallback, errors and non-finite position results', async (t) => {
  const source = mockBackend(t);
  for (const mode of ['fallback', 'error', 'invalid']) {
    const proc = spawn(process.execPath, [path.join(__dirname, 'legacy-swiss-position.cjs')], {
      env: { ...BASE_ENV, VSEPH_LEGACY_FUNC_MODULE: source, VSEPH_LEGACY_COMMIT: 'd'.repeat(40), TEST_SWISS_MODE: mode },
      stdio: ['pipe', 'pipe', 'pipe'],
    });
    proc.stdin.end('{"body":"Moon","utc_microseconds":"0"}\n');
    const out = [];
    const err = [];
    proc.stdout.on('data', (data) => out.push(data));
    proc.stderr.on('data', (data) => err.push(data));
    const exit = await new Promise((resolve) => proc.on('close', resolve));
    assert.equal(exit, 2, `mode ${mode}`);
    assert.match(Buffer.concat(err).toString(), /failed or fell back/);
    assert.equal(Buffer.concat(out).toString().trim().split('\n').length, 1);
  }
});
