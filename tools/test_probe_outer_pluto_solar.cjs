// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {scan}=require('./probe_outer_pluto_solar.cjs');
test('preserves midpoint, ordering and flags solar projections without certifying them',()=>{
  const rows=Array.from({length:634},(_,i)=>({start_jd_tt:1722000+i,end_jd_tt:1722000+i+0.000005,target_degrees:0}));
  const engine={calculateUt1(targets,time){
    assert.deepEqual(targets,['Sun','UranusBarycenter','PlutoBarycenter']);assert.equal(time.deltaTSeconds,0);
    return {epoch:{jdTt:time.jdUt1,jdTdb:time.jdUt1},positions:targets.map((target,i)=>({target,
      eclipticLongitudeDeg:i===2?100:i===1?0.04:0,eclipticLatitudeDeg:0,distanceAu:i===0?1:20}))};
  }};
  const samples=scan(engine,rows,'uranus-pluto');
  assert.equal(samples.length,634);assert.equal(samples[0].candidate_index,0);
  assert.equal(samples[0].solar_projection.first.status,'inside_apparent_disk');
  assert.equal(samples[0].solar_projection.second.status,'outside_apparent_disk');
  assert.throws(()=>scan(engine,rows.slice(1),'uranus-pluto'),/count/);
  assert.throws(()=>scan({calculateUt1(){return null;}},rows,'uranus-pluto'),/epoch/);
});
