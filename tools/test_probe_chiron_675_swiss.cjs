// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {probe}=require('./probe_chiron_675_swiss.cjs');
test('preserves the provider boundary and rejects silent fallback',()=>{
  const s={SE_CHIRON:15,SE_SUN:0,SEFLG_SWIEPH:2,SEFLG_SPEED:256,swe_calc(jd,body){if(body===0)return {longitude:270,rflag:258};return jd<1967601.5?
    {error:"Chiron's ephemeris is restricted to JD 1967601.5 - JD 3419437.5"}:
    {longitude:10,latitude:2,distance:15,longitudeSpeed:0.1,rflag:258};}};
  const rows=probe(s);assert.equal(rows.length,9);assert.equal(rows.filter(x=>x.status==='provider_out_of_range').length,6);
  assert.equal(rows[6].jd_tt,1967601.5);assert.equal(rows[6].status,'returned');
  s.swe_calc=(jd,body)=>body===0?{longitude:270,rflag:258}:{longitude:10,latitude:2,distance:15,longitudeSpeed:0.1,rflag:258};
  assert.throws(()=>probe(s),/pre-boundary/);
  s.swe_calc=(jd,body)=>body===0?{longitude:270,rflag:258}:jd<1967601.5?{error:'restricted to JD 1967601.5'}:{longitude:10,latitude:2,distance:15,longitudeSpeed:0.1,rflag:256};
  assert.throws(()=>probe(s),/fallback/);
});
