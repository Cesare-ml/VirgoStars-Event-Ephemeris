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

// Blind inventory. This worker receives TT boundaries and a pinned position
// provider. No source event times, eclipse search APIs or catalog inputs.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const { solar, lunar, maximize } = require('./eclipse_resolution.cjs');

const norm = v => Math.hypot(...v);
const dot = (v, w) => v[0]*w[0] + v[1]*w[1] + v[2]*w[2];
const cross = (a,b) => [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]];
const sub = (v, w) => v.map((x, i) => x - w[i]);

function provider(backend, kernel) {
  const load = createRequire(path.resolve(backend));
  process.env.SE_EPHE_PATH = path.dirname(kernel);
  const swiss = load('swisseph');
  const addons = Object.keys(require.cache).filter(p => p.endsWith('.node'));
  const hash = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
  assert.equal(addons.length, 1);
  assert.equal(hash(addons[0]), '1e7af2ee626ed1e6aa2db77b6d1ee0a991beb06e6e51a14431c302084bdc4698');
  assert.equal(hash(load.resolve('swisseph')), '4ce82911ad64fb909a4dcc2210ee4176de26569e2b54885234faaf992ed7ff48');
  swiss.swe_set_ephe_path(path.dirname(kernel));
  swiss.swe_set_jpl_file(path.basename(kernel));
  const flags = swiss.SEFLG_JPLEPH | swiss.SEFLG_XYZ | swiss.SEFLG_EQUATORIAL;
  function vector(t, body) {
    const p = swiss.swe_calc(t, body, flags);
    assert.equal(p.rflag, flags);
    return [p.rectAscension, p.declination, p.distance].map(x => x * 149597870.7);
  }
  return t => [vector(t, swiss.SE_SUN), vector(t, swiss.SE_MOON)];
}

function refine(center, squaredDistance) {
  let t = center;
  for (const h of [1.25, 0.25, 0.05, 0.01, 0.002, 0.0004]) {
    const a = squaredDistance(t - h), b = squaredDistance(t), c = squaredDistance(t + h);
    const bend = a + c - 2*b;
    assert(bend > 0, 'nonconvex approach');
    const shift = h * 0.5 * (a-c) / bend;
    assert(Math.abs(shift) < h, 'missed bracket');
    t += shift;
  }
  return t;
}

function inventory(begin, end, coordinates, fine = false) {
  let minDistance = Infinity, maxMoon = 0, calls = 0;
  function at(t) {
    const [sun, moon] = coordinates(t);
    const distance = Math.min(norm(sun), norm(sub(sun, moon)));
    const radius = norm(moon);
    assert(distance > 130000000 && radius < 500000 && radius > 300000);
    minDistance = Math.min(minDistance, distance);
    maxMoon = Math.max(maxMoon, radius);
    calls++;
    return [sun, moon];
  }
  function cosine(t) {
    const [sun, moon] = at(t);
    return dot(sun, moon) / (norm(sun) * norm(moon));
  }
  const events = [];
  const step = fine ? 0.5 : 1;
  const first = begin - 2 + (fine ? 0.25 : 0);
  let previous = cosine(first - step), current = cosine(first);
  for (let day = first; day <= end + 2; day += step) {
    const next = cosine(day + step);
    if (Math.abs(current) > Math.abs(previous) && Math.abs(current) >= Math.abs(next)) {
      const isSolar = current > 0;
      const squaredDistance = t => {
        const [sun, moon] = at(t);
        const axis = isSolar ? sub(sun, moon) : sun;
        const perpendicular = cross(axis, moon);
        return dot(perpendicular, perpendicular) / dot(axis, axis);
      };
      const t = refine(day, squaredDistance);
      if (begin <= t && t < end) {
        const rho = Math.sqrt(squaredDistance(t));
        const approach = [t, isSolar, rho];
        // Under the guarded distances each outer eclipse radius including
        // the target's radius is below 11,500 km. Only reject wider misses.
        if (rho <= 11500) {
          const margin = isSolar ? x => solar(...at(x)).partial : x => lunar(...at(x)).penumbral;
          let gap = margin(t);
          if (gap <= 0) gap = Math.max(gap, margin(maximize(margin, t - 0.4, t + 0.4)));
          approach.push(gap);
        }
        events.push(approach);
      }
    }
    previous = current;
    current = next;
  }
  return {events, minDistance, maxMoon, calls};
}

module.exports = {refine, inventory};
if (require.main === module) {
  const [backend, kernel, start, end, mode] = process.argv.slice(2);
  assert(['daily','offset'].includes(mode));
  process.stdout.write(JSON.stringify(inventory(Number(start), Number(end),
    provider(backend, path.resolve(kernel)), mode === 'offset')));
}
