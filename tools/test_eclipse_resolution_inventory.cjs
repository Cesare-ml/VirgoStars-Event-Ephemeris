/*
 * The contents of this file are subject to the Common Public Attribution
 * License Version 1.0 (the "License"); you may not use this file except in
 * compliance with the License. You may obtain a copy at
 * https://opensource.org/license/CPAL-1.0.
 *
 * The Original Code is VirgoStars-Event-Ephemeris source code.
 * The Original Developer and Initial Developer is Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY KIND.
 * See repository LICENSE (Exhibits A and B) and NOTICE.
 *
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const {inventory, refine} = require('./eclipse_resolution_inventory.cjs');

// Exactly circular 30-day mock lunar orbit in the ecliptic plane.
const vectors = t => [[149597870,0,0],
  [380000*Math.cos(t*Math.PI/15),380000*Math.sin(t*Math.PI/15),0]];

test('daily and offset grids recover conjunctions and oppositions', () => {
  for (const fine of [false,true]) {
    const result = inventory(-10,52,vectors,fine);
    assert.deepEqual(result.events.map(r => [Math.round(r[0]) || 0,r[1]]),
      [[0,true],[15,false],[30,true],[45,false]]);
    assert(result.events.every(r => r[3] > 0));
  }
});

test('adjacent intervals retain each approach exactly once', () => {
  const first = inventory(-10,14.95,vectors).events;
  const second = inventory(14.95,21,vectors).events;
  assert.equal(first.length,1);
  assert.equal(second.length,1);
  assert(!second[0][1]);
});

test('invalid geometry and missing brackets fail closed', () => {
  assert.throws(() => inventory(0,10,() => [[125000000,0,0],[356000,0,0]]));
  assert.throws(() => refine(0,t => (t-4)**2),/missed bracket/);
  assert.throws(() => refine(0,t => -t*t),/nonconvex/);
});
