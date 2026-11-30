/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE. */
'use strict';
const test=require('node:test');const assert=require('node:assert/strict');
const {circular,residual,opposite,scan,providerFor}=require('./scan_outer_pair_tt.cjs');
test('circular residual handles wrap and rejects invalid input',()=>{
  assert.ok(Math.abs(circular(0.1,359.9)-0.2)<1e-10);
  assert.ok(Math.abs(residual(1,359,0)-2)<1e-10);
  assert.throws(()=>circular(360,0));assert.throws(()=>residual(0,0,45));
  assert.equal(opposite(-179,179),false);
});
test('finds and bounds crossings with explicit orientation',()=>{
  const provider=t=>[59+3*t,0],out=scan(provider,0,2,1);
  assert.equal(out.candidates.length,1);
  const root=out.candidates[0];assert.equal(root.target_degrees,60);
  assert.ok(root.start_jd_tt<1/3&&root.end_jd_tt>1/3);
  assert.ok((root.end_jd_tt-root.start_jd_tt)<=1/86400);
  assert.ok(root.start_residual_degrees*root.end_residual_degrees<0);
});
test('does not turn angular branch-cut wrapping into a root',()=>{
  const provider=t=>[(179+2*t)%360,0],out=scan(provider,0,1,1);
  assert.equal(out.candidates.filter(x=>x.target_degrees===0).length,0);
});
test('records an exact grid zero without fabricating a boundary root',()=>{
  const out=scan(t=>[60+t,0],0,1,1);
  assert.ok(out.exact_zero_samples>0);assert.equal(out.candidates.length,0);
});
test('rejects fallback and nonfinite provider results',()=>{
  const fake={SEFLG_JPLEPH:1,SEFLG_SPEED:256,SE_URANUS:7,SE_NEPTUNE:8,swe_calc:()=>({longitude:1,rflag:2})};
  assert.throws(()=>providerFor(fake)(1),/fallback/);
  assert.throws(()=>scan(()=>[NaN,0],0,1,1));
  assert.throws(()=>scan(()=>[1,2],0,1,2));
});
