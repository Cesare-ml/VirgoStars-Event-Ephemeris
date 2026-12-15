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

const test = require('node:test');
const assert = require('node:assert/strict');
const { solar, lunar, solve } = require('./eclipse_resolution.cjs');

const A = 6378.137;
const SUN = 696000;
const MOON = 1738.15;
const D = (SUN - MOON) * 400000 / MOON;
const scene = (y, apex) => [[D+400000+apex, y, 0], [400000+apex, y, 0]];

test('exact equatorial cone tangency when the shadow axis misses Earth', () => {
  const sine = (SUN - MOON) / D;
  const edge = (A + 18000 * sine) / Math.sqrt(1 - sine*sine);
  for (const delta of [-0.001, 0, 0.001]) {
    const s = solar(...scene(edge - delta, 18000));
    assert(s.central < 0);
    assert(Math.abs(s.umbral - delta) < 1e-8);
  }
});

test('a short annular phase can be missed by three samples', () => {
  const out = solve(0.01, true, t => scene(t * 100000, 20));
  assert.equal(out.kind, 'hybrid');
  assert(out.classification.limb_minimum < 0);
  assert(out.classification.legacy_samples.every(v => v > 0));
  assert(Math.abs(out.contacts.central_begin + A / 100000) < 1e-9);
  assert(Math.abs(out.contacts.central_end - A / 100000) < 1e-9);
  assert(out.contacts.umbral_begin < out.contacts.central_begin);
});

test('grazing near the antumbral limb remains non-central', () => {
  const out = solve(0, true, t => scene(Math.hypot(6450, t * 100000), 18000));
  assert.equal(out.kind, 'annular');
  assert(!out.central);
  assert(out.contacts.umbral_begin < 0 && out.contacts.umbral_end > 0);
  assert(!('central_begin' in out.contacts));
});

test('lunar contacts respect the enlarged spherical radius', () => {
  const earth = 6378.14 / 0.99;
  const sine = (SUN + earth) / D;
  const edge = (earth + 380000 * sine) / Math.sqrt(1 - sine*sine) + MOON;
  for (const delta of [-0.001, 0.001]) {
    const s = lunar([D,0,0], [-380000, edge - delta,0]);
    assert(Math.abs(s.penumbral - delta) < 1e-8);
  }
});
