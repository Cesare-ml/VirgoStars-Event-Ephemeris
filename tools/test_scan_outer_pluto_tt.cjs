// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {providerFor}=require('./scan_outer_pluto_tt.cjs');
function mock(){return {SEFLG_JPLEPH:1,SEFLG_SPEED:256,SE_URANUS:7,SE_NEPTUNE:8,SE_PLUTO:9,
  swe_calc:(jd,id,flag)=>({longitude:id+jd,rflag:flag})};}
test('selects the requested ordered barycenter pair and TT sample',()=>{
  assert.deepEqual(providerFor(mock(),'uranus-pluto')(1),[8,10]);
  assert.deepEqual(providerFor(mock(),'neptune-pluto')(1),[9,10]);
  assert.throws(()=>providerFor(mock(),'other'),/unsupported/);
});
test('rejects fallback and malformed providers',()=>{
  const a=mock();a.swe_calc=()=>({longitude:1,rflag:256});assert.throws(()=>providerFor(a,'uranus-pluto')(1),/fallback/);
  const b=mock();delete b.SE_PLUTO;assert.throws(()=>providerFor(b,'neptune-pluto'),/flags/);
});
