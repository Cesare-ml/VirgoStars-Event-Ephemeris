/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE. */
'use strict';
const test=require('node:test');const assert=require('node:assert/strict');
const {circular,bisectSeconds,residual}=require('./recover_outer_swiss_1993.cjs');
test('circular residual wraps correctly',()=>{
  assert.ok(Math.abs(circular(0.1,359.9)-0.2)<1e-10);
  assert.ok(Math.abs(circular(359.9,0.1)+0.2)<1e-10);
  assert.throws(()=>circular(NaN,1));
  assert.throws(()=>circular(360,1));
});
test('brackets ascending, descending and sampled exact zero',()=>{
  const a=bisectSeconds(t=>t-5.3,0,10);assert.equal(a.lower,5);assert.equal(a.upper,6);assert.ok(a.lowerResidual<0&&a.upperResidual>0);
  const d=bisectSeconds(t=>5.3-t,0,10);assert.equal(d.lower,5);assert.equal(d.upper,6);
  const exact=bisectSeconds(t=>t-5,0,10);assert.equal(exact.lower,4);assert.equal(exact.upper,6);
});
test('rejects missing brackets, wraps, and nonfinite values',()=>{
  assert.throws(()=>bisectSeconds(()=>1,0,10));
  assert.throws(()=>bisectSeconds(t=>t<5?-179:179,0,10));
  assert.throws(()=>bisectSeconds(t=>t===5?NaN:t-5.2,0,10));
});
test('rejects fallback ephemeris flags',()=>{
  const s={SE_GREG_CAL:1,SEFLG_SWIEPH:2,SEFLG_SPEED:256,SE_URANUS:7,SE_NEPTUNE:8,
    swe_julday:()=>2450000,swe_calc_ut:()=>({longitude:1,rflag:256})};
  assert.throws(()=>residual(s,0),/fallback/);
});
