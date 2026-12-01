// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {tmpdir}=require('node:os'),{join}=require('node:path');
const {Chiron675Report}=require('../index.js');
const GRID='e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b';
const CUSTOM='f5223f31839ae0bb1c8e72dd03dec4ad2d817af1ca5a96e4ba586d8524bb4aac';
const grid=process.env.VSEPH_CHIRON_675_GRID||join(__dirname,'../../../docs/evidence/chiron-675-refined-grid-audit-2026-12-01.json');
const custom=process.env.VSEPH_CHIRON_675_CUSTOM||join(__dirname,'../../../docs/evidence/chiron-675-mpc-model-audit-2026-12-01.json');

test('reads pinned reports, filters models and never certifies candidates',()=>{
  const r=new Chiron675Report(grid,GRID.toUpperCase(),{allowUnreviewed:true});
  const all=r.betweenTtJd(1967598.5,1967601.5);assert.equal(all.candidates.length,4);
  assert.equal(all.accuracy_verified,false);assert.equal(all.coverage_certified,false);assert.equal(all.safe_to_import,false);
  assert.equal(r.betweenTtJd(1967598.5,1967601.5,{model:'ASTORB'}).candidates.length,3);
  assert.equal(r.betweenTtJd(1967598.5,1967601.5,{model:'MPCORB',body:'Moon',targetDegrees:60}).candidates.length,1);
  const node=r.betweenTtJd(1967599.5,1967599.625,{body:'true Node'}).candidates[0];
  assert.equal(node.directed_target_deg,120);
  assert.equal(r.betweenTtJd(node.end_jd_tt,1967600,{body:'true Node'}).candidates.length,1);
  r.close();assert.throws(()=>r.betweenTtJd(1967598.5,1967601.5),/closed/);
  const other=new Chiron675Report(custom,CUSTOM,{allowUnreviewed:true});
  const row=other.betweenTtJd(1967598.5,1967601.5).candidates[0];assert.equal(row.model,'MPC_CUSTOM');assert.equal(row.start_jd_tt,1967599.125);other.close();
});

test('requires consent, authenticates bytes and keeps the opened snapshot',()=>{
  assert.throws(()=>new Chiron675Report(grid,GRID,{allowUnreviewed:false}),/allowUnreviewed/);
  assert.throws(()=>new Chiron675Report(grid,'0'.repeat(64),{allowUnreviewed:true}),/unsupported/);
  const dir=fs.mkdtempSync(join(tmpdir(),'vseph-chiron675-'));
  try{
    const file=join(dir,'report.json');fs.copyFileSync(grid,file);
    const r=new Chiron675Report(file,GRID,{allowUnreviewed:true});fs.writeFileSync(file,'changed');
    assert.equal(r.betweenTtJd(1967598.5,1967601.5).candidates.length,4);
    assert.throws(()=>r.betweenTtJd(NaN,1967601.5),/interval/);
    assert.throws(()=>r.betweenTtJd(1967598.5,1967601.5,{model:'other'}),/model/);
    assert.throws(()=>r.betweenTtJd(1967598.5,1967601.5,{targetDegrees:true}),/angle/);
    r.close();assert.throws(()=>new Chiron675Report(file,GRID,{allowUnreviewed:true}),/SHA-256/);
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
});

test('rejects forged native certification',()=>{
  const index=require.resolve('../index.js'),native=require.resolve('../native/virgostars_events.node');
  const oldIndex=require.cache[index],oldNative=require.cache[native];let result;
  class Fake{betweenTtJd(){return JSON.stringify(result);}}
  try{
    delete require.cache[index];require.cache[native]={id:native,filename:native,loaded:true,exports:{NativeChiron675Report:Fake}};
    const Reader=require('../index.js').Chiron675Report;const r=new Reader('ignored',GRID,{allowUnreviewed:true});
    result={sha256:GRID,report_kind:'CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION',time_scale:'TT',observer:'Earth geocenter',
      frame:'mixed-provider apparent ecliptic of date; conventions not fully reconciled',directed_quantity:'Chiron longitude minus partner longitude',
      candidate_semantics:'sampled sign-change bracket, not a validated event',accuracy_verified:false,coverage_certified:false,safe_to_import:false,
      file_use_not_independently_verified:true,candidates:[]};
    assert.equal(r.betweenTtJd(1967598.5,1967601.5).candidates.length,0);
    for(const field of ['accuracy_verified','coverage_certified','safe_to_import']){result[field]=true;assert.throws(()=>r.betweenTtJd(1967598.5,1967601.5),/report/);result[field]=false;}
    r.close();
  }finally{require.cache[index]=oldIndex;require.cache[native]=oldNative;}
});
