// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {signedArcsec,referenceLabel,table,checked,compute,addJplComparison}=require('./compare_historical_ephemerides.cjs');

test('handles astronomical year zero, angles, targets and invalid data',()=>{
  assert.equal(referenceLabel('0000-01-23 09:49:51'),'b0001-Jan-23 09:49:51.000');
  assert.equal(signedArcsec(1,359),7200);
  const payload={signature:{source:'NASA/JPL Horizons API'},result:'Target body name: Sun (10) Center-site name: GEOCENTRIC ObsEcLon Date__(UT)\n$$SOE\n2000-Jan-01 00:00:00.000, , , 23.5, 0,\n$$EOE'};
  assert.equal(table(payload,'Sun (10)',false).get('2000-Jan-01 00:00:00.000').lon,23.5);
  assert.throws(()=>table(payload,'Moon (301)',false),/response/);
  assert.throws(()=>table({...payload,result:payload.result.replace('23.5','NaN')},'Sun (10)',false),/row/);
  assert.throws(()=>table({...payload,result:payload.result.replace('23.5','')},'Sun (10)',false),/row/);
  assert.throws(()=>checked({longitude:1,rflag:4},2),/fallback/);
});

test('compares explicit time scales and fails closed on fallback',()=>{
  const samples=Array.from({length:23},(_,i)=>({year:i*100,numeric_time:`${String(i*100).padStart(4,'0')}-01-01 00:00:00`,timestamp_us:0}));
  const plan={kind:'STRATIFIED_SUN_MOON_CONJUNCTION_SAMPLES_NOT_COVERAGE',coverage_certified:false,accuracy_verified:false,samples};
  const sun=new Map(samples.map(p=>[referenceLabel(p.numeric_time),{lon:10,dt:null}]));
  const moon=new Map(samples.map(p=>[referenceLabel(p.numeric_time),{lon:10.001,dt:100}]));
  const s={SE_MOON:1,SE_SUN:0,SEFLG_SWIEPH:2,SEFLG_JPLEPH:1,SEFLG_SPEED:256,
    swe_deltat:()=>({delta:100/86400}),
    swe_calc_ut:(_jd,body)=>({longitude:body===1?10.001:10,rflag:258}),
    swe_calc:(_jd,body,flags)=>({longitude:body===1?10.001:10,rflag:flags})};
  const rows=compute(s,plan,sun,moon);addJplComparison(s,rows);
  assert.equal(rows.length,23);assert.ok(Math.abs(rows[0].horizons_minus_de441_arcsec)<1e-9);
  assert.ok(Math.abs(rows[0].swiss_tt_replay_difference_arcsec)<1e-9);
  assert.throws(()=>compute({...s,swe_calc_ut:()=>({longitude:1,rflag:4})},plan,sun,moon),/fallback/);
});
