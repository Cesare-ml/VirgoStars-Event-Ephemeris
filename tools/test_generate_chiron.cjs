/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
 * See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
 */
'use strict';

const assert = require('node:assert/strict');

const test = require('node:test');
const {angular,root,stencil,latitudeCycles,compareScans,referenceCheck,discrepancies} = require('./generate_chiron.cjs');

function crossings(fn, a=0, b=1) {
  const events=[];
  angular(a,b,fn(a),fn(b),fn,(target,bracket)=>events.push({target,...bracket}));
  return events;
}

test('directed angular roots at the wrap and all eight targets',()=>{
  for (const angle of [0,60,90,120,180,240,270,300]) {
    const rows=crossings(t=>[(angle+t+359.5)%360,1]);
    assert.deepEqual(rows,[{target:angle,start_jd_tt:0.5,end_jd_tt:0.5}]);
  }
  assert.equal(crossings(t=>[30+t-0.5,1]).length,0);
});

test('same-side endpoints across a reversal retain both crossings',()=>{
  const rows=crossings(t=>[60+(t-0.5)**2-0.04,2*t-1]);
  assert.equal(rows.length,2);
  for (const [i,t] of [0.3,0.7].entries()) {
    assert.ok(rows[i].start_jd_tt<=t && t<=rows[i].end_jd_tt);
    assert.ok((rows[i].end_jd_tt-rows[i].start_jd_tt)*86400<=0.25);
  }
});

test('half-open cells and nonfinite/ambiguous probes',()=>{
  const fn=t=>[59+t,1];
  assert.equal(crossings(fn).length,0);
  assert.equal(crossings(fn,1,2)[0].start_jd_tt,1);
  assert.throws(()=>crossings(t=>[t,NaN]));
  assert.throws(()=>crossings(t=>[100*t,100]));
  assert.throws(()=>root(0,1,-1,1,()=>NaN));
  assert.throws(()=>root(0,1,-1,-1,()=>0));
});

test('latitude uses first turn in each half and excludes open cycles',()=>{
  const rows=['R3','D4','D1','R2','R2','R3','D4','D1','R2'].map((phase,i)=>
    ({family:'latitude_synod_phase',phase,start_jd_tt:i,end_jd_tt:i}));
  assert.deepEqual(latitudeCycles(rows).map(r=>[r.start_jd_tt,r.cycle_start_jd_tt]),[[2,2],[3,2],[5,2],[6,2]]);
  assert.throws(()=>latitudeCycles(rows.filter(r=>r.start_jd_tt!==6)));
});

test('cadence diagnostics report alternate first turns without rewriting source rows',()=>{
  const main={family:'latitude_synod_phase',phase:'R2',start_jd_tt:15,end_jd_tt:15.01};
  const other={...main,start_jd_tt:1,end_jd_tt:1.01};
  assert.deepEqual(discrepancies([main],[other]),[{primary:main,reference:other}]);
  assert.equal(main.start_jd_tt,15);
});

test('the peak stencil preserves wraparound and the direct acceleration reversal',()=>{
  const x=t=>(360+t-t**3/6)%360;
  const [v,acc]=stencil(x,0);
  assert.ok(Math.abs(v-1)<1e-10 && Math.abs(acc)<1e-10);
  const event={family:'speed_peak',start_jd_tt:0,end_jd_tt:0,direction:'direct',speed_degrees_per_day:1};
  assert.ok(referenceCheck(event,t=>[x(t)]).pass);
  assert.ok(!referenceCheck(event,t=>[x(t)+t]).pass);
});

test('separate scans reject changed targets and non-overlapping brackets',()=>{
  const row={family:'aspect',target_degrees:60,start_jd_tt:1,end_jd_tt:2};
  compareScans([row],[{...row,start_jd_tt:2}]);
  assert.throws(()=>compareScans([row],[]));
  assert.throws(()=>compareScans([row],[{...row,target_degrees:300}]));
  assert.throws(()=>compareScans([row],[{...row,start_jd_tt:3,end_jd_tt:4}]));
});
