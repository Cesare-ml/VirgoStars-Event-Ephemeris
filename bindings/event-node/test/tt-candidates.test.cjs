// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {tmpdir}=require('node:os'),{join}=require('node:path'),{createHash}=require('node:crypto');
const {TtCandidateReport}=require('../index.js');

if (process.env.VSEPH_TT_CANDIDATES) test('reads the optional local unreviewed research scan',()=>{
  const reader=new TtCandidateReport(process.env.VSEPH_TT_CANDIDATES,
    '40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494',{allowUnreviewed:true});
  const rows=reader.betweenTtJd(1721059.5,2524958.5).candidates;
  assert.equal(rows.length,660);assert.equal(rows[261].candidate_index,261);
  assert.equal(rows[261].solar_screen.status,'solar_projection_needs_review');
  assert.equal(rows[0].solar_screen.status,'unreviewed_no_solar_flag');
  assert.equal(rows[261].solar_screen.physical_occultation_verified,false);
  const filtered=reader.betweenTtJd(2033492.4,2033492.5,120).candidates;
  assert.equal(filtered.length,1);assert.equal(filtered[0].candidate_index,261);
  assert.equal(filtered[0].solar_screen.status,'solar_projection_needs_review');
  assert.equal(reader.betweenTtJd(2449000,2449400,0).candidates.length,3);
  reader.close();
  if(process.env.VSEPH_TT_HALFDAY_CANDIDATES){
    const half=new TtCandidateReport(process.env.VSEPH_TT_HALFDAY_CANDIDATES,
      '1701b51aeb97ba3d12fa2d2c4c0da4cafbcbbe4050d42973357b747b45b3ca15',{allowUnreviewed:true});
    const other=half.betweenTtJd(1721059.5,2524958.5).candidates;
    assert.equal(other.length,660);assert.equal(other[261].solar_screen.status,'unavailable');
    assert.equal(other[261].solar_screen.evidence_sha256,null);half.close();
  }
  for(const [variable,sha,pair,count] of [
    ['VSEPH_TT_URANUS_PLUTO','0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10','uranus-pluto',634],
    ['VSEPH_TT_NEPTUNE_PLUTO','fc4e58c61aa2702005e1dfcb580256d1250d3c31faf100e7ad8d1d999eade498','neptune-pluto',584],
  ]) if(process.env[variable]){
    const r=new TtCandidateReport(process.env[variable],sha,{allowUnreviewed:true});
    const out=r.betweenTtJd(1721059.5,2524958.5);assert.equal(out.pair,pair);assert.equal(out.candidates.length,count);
    assert.ok(out.candidates.every(x=>x.solar_screen.status==='unreviewed_no_solar_flag'&&x.solar_screen.physical_occultation_verified===false));r.close();
  }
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
    assert.equal(result.candidates[0].candidate_index,0);
    assert.equal(result.candidates[0].solar_screen.status,'unavailable');
    assert.equal(result.candidates[0].solar_screen.evidence_sha256,null);
    assert.equal(result.coverage_certified,false);assert.equal(result.accuracy_verified,false);
    assert.equal(reader.betweenTtJd(2448999,2449000).candidates.length,0);
    assert.equal(reader.betweenTtJd(2449000,2449001,60).candidates.length,0);
    assert.throws(()=>reader.betweenTtJd(NaN,2449001),/interval/);
    reader.close();assert.throws(()=>reader.betweenTtJd(2449000,2449001),/closed/);
    assert.throws(()=>new TtCandidateReport(file,sha,{allowUnreviewed:true}),/SHA-256 mismatch/);
  } finally {fs.rmSync(dir,{recursive:true,force:true});}
});

test('rejects fabricated or unbound solar screening',()=>{
  const indexPath=require.resolve('../index.js'),nativePath=require.resolve('../native/virgostars_events.node');
  const oldIndex=require.cache[indexPath],oldNative=require.cache[nativePath],sha='c'.repeat(64);let payload;
  class FakeReader{betweenTtJd(){return JSON.stringify(payload);}}
  try{
    delete require.cache[indexPath];require.cache[nativePath]={id:nativePath,filename:nativePath,loaded:true,exports:{NativeTtCandidateReport:FakeReader}};
    const Reader=require('../index.js').TtCandidateReport;const reader=new Reader('ignored',sha,{allowUnreviewed:true});
    const valid=()=>({sha256:sha,time_scale:'TT',frame:'Swiss apparent geocentric true ecliptic of date',pair:'uranus-neptune',targets:'DE441 Uranus and Neptune system barycenters',accuracy_verified:false,coverage_certified:false,safe_to_import:false,
      file_use_not_independently_verified:true,candidates:[{candidate_index:0,target_degrees:0,start_jd_tt:2449000,end_jd_tt:2449000.000005,solar_screen:{status:'unavailable',scope:null,
        evidence_sha256:null,limb_guard_arcsec:null,physical_occultation_verified:false}}]});
    for(const field of ['status','scope','evidence_sha256','physical_occultation_verified']){
      payload=valid();payload.candidates[0].solar_screen[field]=field==='physical_occultation_verified'?true:'false';
      assert.throws(()=>reader.betweenTtJd(2449000,2449001),undefined,field);
    }
    payload=valid();delete payload.candidates[0].solar_screen.evidence_sha256;
    assert.throws(()=>reader.betweenTtJd(2449000,2449001));
    payload=valid();payload.targets='DE441 Uranus and Pluto system barycenters';
    assert.throws(()=>reader.betweenTtJd(2449000,2449001),/pair/);
    payload=valid();payload.frame='ICRF';
    assert.throws(()=>reader.betweenTtJd(2449000,2449001),/response/);
    const plutoSha='0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10';
    const pluto=new Reader('ignored',plutoSha,{allowUnreviewed:true});payload=valid();payload.sha256=plutoSha;
    payload.pair='uranus-pluto';payload.targets='DE441 Uranus and Pluto system barycenters';
    payload.candidates[0].solar_screen={status:'unreviewed_no_solar_flag',scope:'candidate_midpoint',
      evidence_sha256:'4f4e6ac9919b9eabbffc4ba421676723b805a68e2c4acfb14c149678b9628970',limb_guard_arcsec:30,physical_occultation_verified:false};
    assert.equal(pluto.betweenTtJd(2449000,2449001).candidates.length,1);
    payload.candidates[0].solar_screen.evidence_sha256='a'.repeat(64);
    assert.throws(()=>pluto.betweenTtJd(2449000,2449001),/screening/);
    payload.pair='neptune-pluto';payload.targets='DE441 Neptune and Pluto system barycenters';
    assert.throws(()=>pluto.betweenTtJd(2449000,2449001),/pair/);pluto.close();
    reader.close();
  }finally{require.cache[indexPath]=oldIndex;require.cache[nativePath]=oldNative;}
});
