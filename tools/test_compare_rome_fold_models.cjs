// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {distance,residual,compare}=require('./compare_rome_fold_models.cjs');
test('uses shortest directed branch and refuses ephemeris fallback',()=>{
  assert.ok(Math.abs(distance(359,1,0)-7200)<1e-8);
  assert.equal(distance(300,0,60),0);
  const s={SEFLG_JPLEPH:1,SEFLG_SPEED:2,SE_SUN:0,SE_MOON:1,swe_calc_ut(){return {rflag:2,longitude:10}}};
  assert.throws(()=>residual(s,{elA:'Sun',elB:'Moon',aspetto:'sestile'},2450000),/fallback/);
});
test('preserves all three offset hypotheses and rejects changed source identity',()=>{
  const manifestHash='e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb';
  const planHash='2819f1c50556471a2367f47467c55d4550ea2ed37ec2ddcfef2030bc920f80ef';
  const safe={accuracy_verified:false,coverage_certified:false,safe_to_import:false};
  const digest='a'.repeat(64),label='1970-01-01 02:46:40';
  const rows=Array.from({length:12},(_,i)=>({elA:'Sun',elB:i<6?'Moon':'true Node',aspetto:'congiunzione',dateEffettive:[label]}));
  const samples=rows.map((_,i)=>({source_sha256:digest,source_row:i,source_occurrence:0,origin:'historical',kind:'fold',time_us_numeric_label:10000*1e6}));
  const audit={...safe,kind:'HISTORICAL_WALL_LABELS_AGAINST_HYPOTHETICAL_ROME_TRANSITIONS',transition_plan_sha256:planHash,manifest_sha256:manifestHash,
    counts:{'historical:fold':9,'recovered:fold':3},first_examples:samples};
  const plan={...safe,kind:'HYPOTHETICAL_ROME_WALL_TRANSITIONS_NOT_SOURCE_PROVENANCE',tzdb_version:'2025b',windows:[{kind:'fold',start_wall_seconds:10000,end_wall_seconds:13600,offset_before_seconds:7200,offset_after_seconds:3600}]};
  const manifest={...safe,sources:[{sha256:digest,origin:'historical'}]};
  const s={SEFLG_JPLEPH:1,SEFLG_SPEED:2,SE_SUN:0,SE_MOON:1,swe_calc_ut(jd,id){return {rflag:1,longitude:id}},swe_version(){return 'synthetic'}};
  const result=compare(s,audit,plan,manifest,()=>rows);
  assert.equal(result.samples.length,6);assert.equal(result.skipped.length,6);
  assert.deepEqual(result.samples[0].hypotheses.map(x=>x.subtract_seconds_from_numeric_label),[0,7200,3600]);
  assert.equal(result.accuracy_verified,false);
  rows[0].dateEffettive=['1970-01-01 02:46:41'];assert.throws(()=>compare(s,audit,plan,manifest,()=>rows),/source sample/);
});
