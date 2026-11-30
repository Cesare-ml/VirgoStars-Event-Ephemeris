/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE. */
'use strict';
const test=require('node:test');const assert=require('node:assert/strict');
const {parseLabel,compare}=require('./compare_historical_delta_matrix.cjs');
test('parses astronomical year zero and rejects invalid dates',()=>{
  assert.deepEqual(parseLabel('b0001-Feb-29 12:30:00.000'),{year:0,month:2,day:29,decimalHour:12.5});
  assert.throws(()=>parseLabel('0900-Feb-29 12:30:00.000'));
  assert.throws(()=>parseLabel('2000-Jan-01 24:00:00.000'));
});
test('computes time offsets without certifying source time',()=>{
  const samples=[];
  for(const year of [0,900,2000])for(let i=0;i<30;i++)samples.push({year,label_ut_assumed:`${year===0?'b0001':String(year).padStart(4,'0')}-Jan-01 00:00:00.000`,partner:'Sun',aspect:'conjunction',tdb_minus_ut_seconds:100,residual_arcsec:0});
  const report={kind:'SELECTED_REFERENCES_AND_BRACKET_NOT_FULL_VALIDATION',coverage_certified:false,accuracy_verified:false,samples};
  const fake={SE_GREG_CAL:1,swe_julday:()=>2451545,swe_deltat:()=>({delta:90/86400}),swe_version:()=> 'synthetic'};
  const out=compare(fake,report);assert.equal(out.groups['0'].count,30);assert.equal(out.groups['900'].min_delta_difference_seconds,10);assert.equal(out.coverage_certified,false);
  report.samples.pop();assert.throws(()=>compare(fake,report));
});
