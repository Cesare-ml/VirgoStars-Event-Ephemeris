// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {tmpdir}=require('node:os'),{join}=require('node:path'),{createHash}=require('node:crypto');
const {TtCandidateReport}=require('../index.js');

if (process.env.VSEPH_TT_CANDIDATES) test('reads the optional local unreviewed research scan',()=>{
  const reader=new TtCandidateReport(process.env.VSEPH_TT_CANDIDATES,
    '40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494',{allowUnreviewed:true});
  assert.equal(reader.betweenTtJd(1721059.5,2524958.5).candidates.length,660);
  assert.equal(reader.betweenTtJd(2449000,2449400,0).candidates.length,3);
  reader.close();
});

test('reads authenticated unreviewed TT intervals and preserves snapshot',()=>{
  const dir=fs.mkdtempSync(join(tmpdir(),'vseph-tt-'));
  try {
    const report={kind:'UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS',start_jd_tt:1721059.5,end_jd_tt:2524958.5,step_days:1,
      frame:'Swiss apparent geocentric true ecliptic of date',targets:'DE441 Uranus and Neptune system barycenters',time_scale:'TT',
      swiss_version:'test',kernel_sha256_observed:'a'.repeat(64),file_use_not_independently_verified:true,flags:'SEFLG_JPLEPH | SEFLG_SPEED',
      candidates:[{target_degrees:0,start_jd_tt:2449000,end_jd_tt:2449000.000005,start_residual_degrees:-0.001,end_residual_degrees:0.001}],
      exact_zero_samples:0,accuracy_verified:false,coverage_certified:false,safe_to_import:false,limitations:'synthetic test'};
    const data=Buffer.from(JSON.stringify(report)),file=join(dir,'report.json'),sha=createHash('sha256').update(data).digest('hex');
    fs.writeFileSync(file,data);
    assert.throws(()=>new TtCandidateReport(file,sha,{allowUnreviewed:false}),/allowUnreviewed/);
    const reader=new TtCandidateReport(file,sha.toUpperCase(),{allowUnreviewed:true});
    fs.writeFileSync(file,'changed');
    const result=reader.betweenTtJd(2449000,2449001,0);
    assert.equal(result.candidates.length,1);assert.equal(result.time_scale,'TT');
    assert.equal(result.coverage_certified,false);assert.equal(result.accuracy_verified,false);
    assert.equal(reader.betweenTtJd(2448999,2449000).candidates.length,0);
    assert.equal(reader.betweenTtJd(2449000,2449001,60).candidates.length,0);
    assert.throws(()=>reader.betweenTtJd(NaN,2449001),/interval/);
    reader.close();assert.throws(()=>reader.betweenTtJd(2449000,2449001),/closed/);
    assert.throws(()=>new TtCandidateReport(file,sha,{allowUnreviewed:true}),/SHA-256 mismatch/);
  } finally {fs.rmSync(dir,{recursive:true,force:true});}
});
