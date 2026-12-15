/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
 * See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
 */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const { equation, solve } = require('./chiron_resolution.cjs');
const { referenceCheck } = require('./generate_chiron.cjs');
const DAY = 86400;
const epoch = 2451545;
const evidence = file => JSON.parse(fs.readFileSync(
  path.join(__dirname, '..', 'docs', 'evidence', file), 'utf8'));

test('directed bisection on both sides, boundaries and non-roots', () => {
  for (const sense of [1,-1]) {
    for (const seconds of [-172800, -125.5, 0, 0.065, 100000]) {
      const expected = epoch + seconds / DAY;
      const root = solve(t => sense * (t - expected), epoch, sense);
      assert.ok(Math.abs(root - expected) * DAY < 0.001);
    }
  }
  assert.equal(solve(t => t - epoch, epoch, -1), null);
  assert.equal(solve(() => 1, epoch, 1), null);
  assert.equal(solve(t => t < epoch ? 179 : -179, epoch, -1), null);
  assert.equal(solve(t => t - epoch - 3, epoch, 1), null);
  assert.throws(() => solve(() => NaN, epoch, 1), /nonfinite/);
});

test('directed aspects, opposite lunar points and reversed boundary', () => {
  const read = (_, id) => [({0:179, 11:59, 13:119, 15:359})[id], id === 15 ? 3 : 1];
  for (const [body_b,target_degrees] of [['Sun',180], ['true Node',60],
    ['true Node Sud',240], ['osc. Apogee',120], ['osc. Perigee',300]]) {
    assert.equal(equation({family:'aspect', body_b, target_degrees}, read)(epoch),0);
  }
  assert.equal(equation({family:'ingress', sign_index:11, motion_after:'retrograde'}, read)(epoch),-1);
  assert.equal(equation({family:'synod_phase', phase:'R3'}, read)(epoch),0);
  assert.equal(equation({family:'latitude_synod_phase', phase:'D1'}, read)(epoch),2);
  assert.throws(() => equation({family:'synod_phase', phase:'R2'}, read));
});

test('recovering a distant Swiss crossing cannot relax the original acceptance window', () => {
  const row = {family:'ingress', sign_index:0, motion_after:'direct',
    start_jd_tt:epoch, end_jd_tt:epoch};
  const read = t => [(t-epoch-300/DAY)*0.01];
  const check = referenceCheck(row, read);
  assert.ok(check.angular_error_arcsec < 1);
  assert.equal(check.crosses,false);
  assert.equal(check.pass,false);
  assert.ok(Math.abs((solve(equation(row, read),epoch,1)-epoch)*DAY-300)<0.001);
});

test('speed peak uses the original five-point acceleration across longitude wrap', () => {
  const read = t => [(360 + t - epoch - (t-epoch)**3 / 10) % 360];
  const acceleration = equation({family:'speed_peak'},read);
  assert.ok(acceleration(epoch - 0.1) > 0);
  assert.ok(acceleration(epoch + 0.1) < 0);
  assert.ok(Math.abs(solve(acceleration,epoch+0.01,-1)-epoch)*DAY < 0.001);
});

test('recorded screens preserve Swiss failures separately from common-state controls', () => {
  const evidenceFile = evidence('chiron-resolution-1.4.0.json');
  assert.equal(evidenceFile.rows,1562);
  for (const key of ['diagnosis','families']) {
    assert.equal(Object.values(evidenceFile[key]).reduce((a,b) => a+b),1562);
  }
  assert.deepEqual(evidenceFile.within_limits,{primary:1562,swiss:0,swiss_de441:17,hybrid:1562});
  assert.equal(evidenceFile.angular_rows_no_swiss_crossing,190);
  assert.equal(evidenceFile.accuracy_verified,false);
  assert.equal(evidenceFile.coverage_certified,false);
  assert.ok(evidenceFile.absolute_offsets.remaining_arcsec.max < 0.000846);
});

test('near-Sun rate alternatives remain distinct from extrema and original rows', () => {
  const { turns, source_sha256 } = evidence('chiron-resolution-latitude-1.4.0.json');
  const summary = evidence('chiron-resolution-1.4.0.json');
  assert.equal(summary.source_sha256,source_sha256);
  assert.equal(turns.length,6);
  assert.deepEqual(turns.filter(t => t.decision==='earlier_rate_reversal')
    .map(t => t.source_index),[27594]);
  for (const i of [23521,27594]) {
    const t = turns.find(t => t.source_index===i);
    const rate = t.primary.reported_rate_root_jd_tt;
    assert.ok(t.recommended.start_jd_tt <= rate && rate <= t.recommended.end_jd_tt);
    const extreme = t.primary.position_extremum;
    assert.ok(extreme.end_jd_tt < t.recommended.start_jd_tt ||
      extreme.start_jd_tt > t.recommended.end_jd_tt);
    assert.equal(t.original.reference_within_limits,true);
    assert.equal(t.recommended.reference_within_limits,i===23521);
    const controls = summary.deflection_sensitivity.filter(x => x.source_index===i);
    assert.equal(controls.length,4);
    for (const control of controls) {
      assert.equal(control.turns.length,control.model.endsWith('_no_deflection') ? 0 : 2);
    }
  }
});
