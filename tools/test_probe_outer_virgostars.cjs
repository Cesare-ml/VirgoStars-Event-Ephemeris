// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {circular,positions,solarProjection,scan,solarRefine,signChange,modernGuard}=require('./probe_outer_virgostars.cjs');
function mock(longitude=()=>60){return {calculateUt1(targets,time){
  assert.deepEqual(targets,['Sun','UranusBarycenter','NeptuneBarycenter']);assert.equal(time.deltaTSeconds,0);
  return {epoch:{jdTt:time.jdUt1,jdTdb:time.jdUt1},positions:targets.map((target,i)=>({target,
    eclipticLongitudeDeg:i===0?68:i===1?longitude(time.jdUt1):300,eclipticLatitudeDeg:0,distanceAu:i===0?1:20}))};
}};}
test('preserves TT, directed angles and all candidate positions',()=>{
  const rows=Array.from({length:660},(_,i)=>({start_jd_tt:1722000+i,end_jd_tt:1722000+i+0.000005,target_degrees:120}));
  const found=scan(mock(),rows);assert.equal(found.length,660);assert.equal(found[0].candidate_index,0);
  assert.equal(found[0].residual_arcsec,0);assert.equal(circular(60,300,120),0);
  assert.throws(()=>scan(mock(),rows.slice(1)),/660/);
});
test('brackets an isolated synthetic crossing and rejects wrap jumps',()=>{
  const root=2033492.44+0.000004;
  const result=solarRefine(mock(jd=>60+(jd-root)*0.1));
  const [a,b]=result.bracket;assert.ok(a.jd_tt<root&&root<b.jd_tt);
  assert.ok((b.jd_tt-a.jd_tt)*86400<=1);assert.equal(signChange(179,-179),false);
});
test('rejects wrong epoch, swapped targets and nonfinite positions',()=>{
  const e=mock();e.calculateUt1=()=>({epoch:{jdTt:0,jdTdb:0},positions:[]});assert.throws(()=>positions(e,1),/epoch/);
  const b=mock(()=>NaN);assert.throws(()=>positions(b,1),/position/);
});
test('marks solar-disk projections and a conservative limb band',()=>{
  const sun={longitude_deg:0,latitude_deg:0,distance_au:1};
  const target=lon=>({longitude_deg:lon,latitude_deg:0,distance_au:20});
  assert.equal(solarProjection(sun,target(0.04)).status,'inside_apparent_disk');
  assert.equal(solarProjection(sun,target(2)).status,'outside_apparent_disk');
  const radius=solarProjection(sun,target(0)).apparent_solar_radius_degrees;
  assert.equal(solarProjection(sun,target(radius)).status,'near_apparent_limb');
  assert.equal(solarProjection(sun,{...target(0),distance_au:0.5}).status,'not_certainly_behind_sun');
});
test('requires explicit modern-API boundary behavior',()=>{
  const e={calculateModernPlanetsUt1(targets,time){
    if(time.jdUt1!==2449020.83832169)throw Object.assign(new Error('range'),{code:'OUT_OF_RANGE'});
    return {epoch:{jdTt:time.jdUt1},positions:[{target:'UranusBarycenter'}]};
  }};
  assert.deepEqual(modernGuard(e).map(x=>x.result),['OUT_OF_RANGE','returned','OUT_OF_RANGE']);
  assert.throws(()=>modernGuard({calculateModernPlanetsUt1(){throw Error('wrong error');}}),/unexpected/);
});
