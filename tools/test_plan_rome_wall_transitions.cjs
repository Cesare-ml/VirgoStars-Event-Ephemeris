// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {offsetAt,transitions}=require('./plan_rome_wall_transitions.cjs');
test('finds synthetic gaps and folds with exact half-open wall intervals',()=>{
  const f=t=>t<100?0:t<300?3600:0;
  const rows=transitions(f,0,400,20);
  assert.deepEqual(rows.map(x=>[x.kind,x.start_wall_seconds,x.end_wall_seconds]),[['gap',100,3700],['fold',300,3900]]);
  assert.throws(()=>transitions(f,0,400,0),/interval/);
});
test('checks modern Rome transitions and distinguishes UTC from local wall labels',()=>{
  const start=Date.UTC(2024,0,1)/1000,end=Date.UTC(2025,0,1)/1000;
  const rows=transitions(offsetAt,start,end,21600);
  assert.equal(rows.length,2);
  assert.deepEqual(rows.map(x=>[x.kind,new Date(x.start_wall_seconds*1000).toISOString(),new Date(x.end_wall_seconds*1000).toISOString()]),[
    ['gap','2024-03-31T02:00:00.000Z','2024-03-31T03:00:00.000Z'],
    ['fold','2024-10-27T02:00:00.000Z','2024-10-27T03:00:00.000Z']]);
});
