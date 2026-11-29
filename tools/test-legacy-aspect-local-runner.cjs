/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Modification (2026-11-29): test long bounded orb-window searches.
 * Modification (2026-11-29): test selected ephemeris precedence.
 */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const vm = require('node:vm');
const test = require('node:test');
const { checkSwissResult, configureEphemerisEnvironment, parseArgs, replaceExactlyOnce, transformSource, within } = require('./legacy_aspect_local_runner.cjs');

const sample = ['const ANNO_INIZIO = "0000";', 'const ANNO_FINE = "0001";',
  'var dataora = dataora_iter;', 'var elB = PIANETI[b];',
  'var dt_iter_m = moment(dataora);\n  do {', 'if(t==0){', 'if(t==listaAspetti.length-1){',
  'aInit = aCurr;\n          aPrec = aCurr;'].join('\n');

test('selected ephemeris takes precedence over inherited paths in the child environment', () => {
  const environment = { SE_EPHE_PATH:'stale', ASTRODIENST_EPHE_PATH:'other', TZ:'local', UNRELATED:'keep' };
  const selected = path.resolve('selected-ephemeris');
  configureEphemerisEnvironment(environment, selected);
  assert.deepEqual(environment, {SE_EPHE_PATH:selected, ASTRODIENST_EPHE_PATH:selected, TZ:'UTC', UNRELATED:'keep'});
});

test('transforms boundary checks and limits explicit Chiron scope', () => {
  const result = transformSource(sample, 1700, 'chiron');
  assert.match(result, /ANNO_INIZIO = "1700"/);
  assert.match(result, /ANNO_FINE = "1701"/);
  assert.match(result, /listaAspetti\[t\]\.dataora === listaAspetti\[0\]\.dataora/);
  assert.match(result, /listaAspetti\[t\]\.dataora === listaAspetti\[listaAspetti.length-1\]\.dataora/);
  assert.equal((result.match(/elA !== 'Chiron'/g) || []).length, 2);
  assert.match(result, /guard > 100000/);
  assert.throws(() => transformSource(sample + '\nif(t==0){', 1700, 'all'));
  assert.throws(() => transformSource(sample, 675, 'all'));
  assert.throws(() => replaceExactlyOnce('abc', 'missing', 'x'));
});

test('long boundary searches remain bounded and report the failing pair', () => {
  const fixture = `
    const ANNO_INIZIO = "0000";
    const ANNO_FINE = "0001";
    function unused() { while (false) { var dataora = dataora_iter; } var elB = PIANETI[b]; }
    function other(listaAspetti,t) { let aInit,aPrec,aCurr; if(t==0){} if(t==listaAspetti.length-1){} aInit = aCurr;\n          aPrec = aCurr; }
    function one(occorrenza, tmp_offs_secondi, stop) {
      var dataora = occorrenza.dataora, elA = occorrenza.elA, elB = occorrenza.elB, aspetto = occorrenza.aspetto;
      let calls = 0;
      var dt_iter_m = moment(dataora);\n  do { calls++; if (calls === stop) break; } while (true);
      return calls;
    }
    module.exports = one;
  `;
  const context = { module: { exports: null }, moment: () => ({}) };
  vm.runInNewContext(transformSource(fixture, 1662, 'all'), context);
  const row = { dataora: '1662-01-01', elA: 'Uranus', elB: 'Chiron', aspetto: 'congiunzione' };
  assert.equal(context.module.exports(row, 21600, 20001), 20001);
  assert.equal(context.module.exports(row, 21600, 100000), 100000);
  assert.throws(() => context.module.exports(row, 21600, 100001), /100000 steps: Uranus \/ Chiron \/ congiunzione from 1662-01-01 step 21600/);
});

test('a singleton at the final sample extends its exit even with unrelated rows', () => {
  // Minimal synthetic old-style clustering: the extension callback records
  // direction, so this tests behavior rather than an astronomical calculation.
  const fixture = `
    const ANNO_INIZIO = "0000";
    const ANNO_FINE = "0001";
    function unused() { while (false) { var dataora = dataora_iter; } var elB = PIANETI[b]; }
    function unusedLoop() { var dt_iter_m = moment(dataora);\n  do { break; } while(false); }
    function one(listaAspetti, t) {
      const aCurr = listaAspetti[t], TEMPO_OFFS = 6; let aInit, aPrec; const count = 0;
      function getUltimaOccorrenzaDellAspettoCorrente(row, direction) { return {row, direction}; }
      if (count === 0) {
        aInit = aCurr;
          aPrec = aCurr;
        if(t==0){ aInit = getUltimaOccorrenzaDellAspettoCorrente(listaAspetti[t],-TEMPO_OFFS); }
      } else {
        if(t==listaAspetti.length-1){ aPrec = getUltimaOccorrenzaDellAspettoCorrente(listaAspetti[t],TEMPO_OFFS); }
      }
      return {aInit, aPrec};
    }
    module.exports = one;
  `;
  const context = { module: { exports: null } };
  vm.runInNewContext(transformSource(fixture, 1700, 'all'), context);
  const one = context.module.exports;
  const samples = [{ dataora: 'start', body: 'unrelated' },
    { dataora: 'end', body: 'target' }, { dataora: 'end', body: 'unrelated' }];
  const terminal = one(samples, 1);
  assert.equal(terminal.aInit.body, 'target');
  assert.equal(terminal.aPrec.direction, 6);
  const middle = one([{ dataora: 'start' }, { dataora: 'middle' }, { dataora: 'end' }], 1);
  assert.equal(middle.aPrec.direction, undefined);
  const both = one([{ dataora: 'only' }], 0);
  assert.equal(both.aInit.direction, -6);
  assert.equal(both.aPrec.direction, 6);
});

test('fails closed for missing, non-finite, error or fallback positions', () => {
  assert.deepEqual(checkSwissResult({ longitude: 1, rflag: 258 }, 258, 256, 2), { longitude: 1, rflag: 258 });
  for (const result of [null, { error: 'failed' }, { longitude: NaN, rflag: 258 },
    { longitude: 1, rflag: 260 }, { longitude: 1 }]) {
    assert.throws(() => checkSwissResult(result, 258, 256, 2));
  }
  assert.deepEqual(checkSwissResult({ error: 'unused non-speed output' }, 2, 256, 2), { error: 'unused non-speed output' });
});

test('requires explicit absolute paths, valid year and scope, and distinct options', () => {
  const root = path.resolve('synthetic-root');
  const args = ['--backend', root, '--ephemeris', root, '--output', path.join(root, 'new'), '--year', '1700', '--scope', 'all'];
  assert.equal(parseArgs(args).year, 1700);
  assert.throws(() => parseArgs([...args, '--year', '1701']));
  assert.throws(() => parseArgs(args.slice(0, -1)));
  assert.throws(() => parseArgs(args.map((x) => x === '1700' ? '0675' : x)));
  assert.throws(() => parseArgs(args.map((x) => x === root ? 'relative' : x)));
  assert.equal(within(path.join(root, 'child'), root), true);
  assert.equal(within(`${root}-other`, root), false);
});

test('rejects an unknown source before creating an output directory', (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'vseph-local-runner-'));
  const resolvedRoot = fs.realpathSync(root);
  const resolvedTemp = fs.realpathSync(os.tmpdir());
  t.after(() => {
    if (resolvedRoot === resolvedTemp || !within(resolvedRoot, resolvedTemp)
        || !path.basename(resolvedRoot).startsWith('vseph-local-runner-')) throw new Error('unsafe test cleanup path');
    fs.rmSync(resolvedRoot, { recursive: true, force: true });
  });
  const backend = path.join(root, 'backend');
  const ephemeris = path.join(root, 'ephemeris');
  const output = path.join(root, 'new-output');
  fs.mkdirSync(path.join(backend, 'routines'), { recursive: true });
  fs.mkdirSync(ephemeris);
  fs.writeFileSync(path.join(backend, 'routines', 'calcolo-aspetti-per-db.js'), sample);
  const result = spawnSync(process.execPath, [path.join(__dirname, 'legacy_aspect_local_runner.cjs'),
    '--backend', backend, '--ephemeris', ephemeris, '--output', output, '--year', '1700', '--scope', 'all'],
  { encoding: 'utf8' });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /unsupported legacy calculator SHA-256/);
  assert.equal(fs.existsSync(output), false);
});
