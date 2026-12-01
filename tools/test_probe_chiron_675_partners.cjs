// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {BODIES,probe}=require('./probe_chiron_675_partners.cjs');
test('preserves sampled bodies and explicit antipodes while rejecting fallback',()=>{
  const s={SEFLG_SWIEPH:2,SEFLG_SPEED:256,swe_calc(jd,id){return {rflag:258,longitude:id};}};
  Object.values(BODIES).forEach((key,i)=>s[key]=i);
  const rows=probe(s);assert.equal(rows.length,9);assert.equal(Object.keys(rows[0].longitudes_deg).length,14);
  const refined=probe(s,'refined');assert.equal(refined.length,13);assert.equal(refined[0].jd_tt,1967599);assert.equal(refined[12].jd_tt,1967600.5);
  assert.throws(()=>probe(s,'unknown'),/grid/);
  assert.equal(rows[0].longitudes_deg['true Node Sud'],(rows[0].longitudes_deg['true Node']+180)%360);
  assert.equal(rows[0].longitudes_deg['osc. Perigee'],(rows[0].longitudes_deg['osc. Apogee']+180)%360);
  s.swe_calc=()=>({rflag:256,longitude:10});assert.throws(()=>probe(s),/fallback/);
});
