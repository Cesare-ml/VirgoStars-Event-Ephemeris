// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {EPOCHS,probe}=require('./probe_outer_solar_swiss.cjs');
function fixture(){return {SEFLG_JPLEPH:1,SEFLG_SPEED:256,SEFLG_NOGDEFL:512,SE_SUN:0,SE_URANUS:7,SE_NEPTUNE:8,
  swe_calc:(jd,id,flag)=>({longitude:id+1,latitude:0,longitudeSpeed:0,rflag:flag})};}
test('probes five fixed TT instants with and without deflection',()=>{
  const rows=probe(fixture());assert.equal(rows.length,10);assert.equal(rows[0].jd_tt,EPOCHS[0]);
  assert.equal(rows[0].uranus.rflag,257);assert.equal(rows[1].uranus.rflag,769);
});
test('rejects fallback, missing flags and nonfinite positions',()=>{
  const a=fixture();a.swe_calc=()=>({longitude:1,latitude:0,longitudeSpeed:0,rflag:256});assert.throws(()=>probe(a),/fallback/);
  const b=fixture();delete b.SEFLG_NOGDEFL;assert.throws(()=>probe(b),/missing/);
  const c=fixture();c.swe_calc=()=>({longitude:NaN,latitude:0,longitudeSpeed:0,rflag:257});assert.throws(()=>probe(c),/invalid/);
});
