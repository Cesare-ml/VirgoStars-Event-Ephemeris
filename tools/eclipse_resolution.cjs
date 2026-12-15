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

// Independent contact solver for the released global eclipse conventions.
// TT input only. No solar or lunar eclipse search API is called.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');

const SUN = 696000;
const MOON = 1738.15;
const EARTH = 6378.14 / 0.99;
const A = 6378.137;
const B = A * (1 - 1 / 298.257223563);
const E = A * A - B * B;
const norm = v => Math.hypot(...v);
const scale = (v, s) => v.map(x => x * s);
const sub = (v, w) => v.map((x, i) => x - w[i]);
const dot = (v, w) => v.reduce((sum, x, i) => sum + x * w[i], 0);
const tan = sine => sine / Math.sqrt(1 - sine * sine);

function provider(packageFile, kernel) {
  const load = createRequire(path.resolve(packageFile));
  process.env.SE_EPHE_PATH = path.dirname(kernel);
  const swiss = load('swisseph');
  const addons = Object.keys(require.cache).filter(p => p.endsWith('.node'));
  assert.equal(addons.length, 1);
  const digest = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
  assert.equal(digest(addons[0]), '1e7af2ee626ed1e6aa2db77b6d1ee0a991beb06e6e51a14431c302084bdc4698');
  assert.equal(digest(load.resolve('swisseph')), '4ce82911ad64fb909a4dcc2210ee4176de26569e2b54885234faaf992ed7ff48');
  swiss.swe_set_ephe_path(path.dirname(kernel));
  swiss.swe_set_jpl_file(path.basename(kernel));
  const flags = swiss.SEFLG_JPLEPH | swiss.SEFLG_XYZ | swiss.SEFLG_EQUATORIAL;
  function vector(time, body) {
    const r = swiss.swe_calc(time, body, flags);
    assert.equal(r.rflag, flags, 'reference ephemeris fallback or wrong flags');
    const v = scale([r.rectAscension, r.declination, r.distance], 149597870.7);
    assert(v.every(Number.isFinite));
    return v;
  }
  return time => [vector(time, swiss.SE_SUN), vector(time, swiss.SE_MOON)];
}

function lunar(sun, moon) {
  const distance = norm(sun);
  const u = scale(sun, -1 / distance);
  const z = dot(moon, u);
  assert(z > 0);
  const rho = norm(sub(moon, scale(u, z)));
  const radius = side => {
    const sine = (SUN + side * EARTH) / distance;
    return (EARTH + side * z * sine) / Math.sqrt(1 - sine * sine);
  };
  const partial = radius(-1) + MOON - rho;
  return { rho, penumbral: radius(1) + MOON - rho, partial, total: partial - 2 * MOON };
}

// For a cone whose radius in plane z is r - k*z, maximize the separating
// gap n.w - h(n - k*u) - r over unit normals n perpendicular to u.
// h is the exact WGS84 support function. With an outside axis an opening
// of the gap separates the two convex sets. Unlike a surface fixed-point
// iteration, the maximizing normal is well-conditioned at grazing contact.
function solar(sun, moon) {
  const direction = sub(sun, moon);
  const distance = norm(direction);
  const u = scale(direction, 1 / distance);
  const z = dot(moon, u);
  assert(z > 0);
  const w = sub(moon, scale(u, z));
  const rho = norm(w);
  const zApex = z - distance * MOON / (SUN - MOON);
  const outer = tan((SUN + MOON) / distance);
  const inner = tan((SUN - MOON) / distance);
  const a = w[2] / rho;
  const b = (u[0] * w[1] - u[1] * w[0]) / rho;
  function clearance(k, r) {
    // At |w| > 500 km, |h'| < 44 km, hence all maxima are within
    // 0.1 radian of w. For deep interior points only the sign is used.
    if (rho < 500) return B - rho + r;
    let left = -0.1, right = 0.1;
    for (let i = 0; i < 38; i++) {
      const t = (left + right) / 2;
      const c = Math.cos(t), s = Math.sin(t);
      const q = a * c + b * s - k * u[2];
      const h = Math.sqrt(A*A*(1+k*k) - E*q*q);
      if (rho * s * h < E * q * (b*c - a*s)) left = t;
      else right = t;
    }
    const t = (left + right) / 2;
    const q = a * Math.cos(t) + b * Math.sin(t) - k * u[2];
    return r + Math.sqrt(A*A*(1+k*k) - E*q*q) - rho * Math.cos(t);
  }
  const ellipsoid = (v, p) => (v[0]*p[0] + v[1]*p[1])/(A*A) + v[2]*p[2]/(B*B);
  const q = ellipsoid(u, u);
  const zMid = -ellipsoid(w, u) / q;
  const half2 = zMid*zMid + (1 - ellipsoid(w, w)) / q;
  const total = clearance(-inner, -inner * zApex);
  const annular = clearance(inner, inner * zApex);
  return {
    rho, total, annular, central: clearance(0, 0), umbral: Math.max(total, annular),
    partial: clearance(outer, outer * (z + distance * MOON / (SUN + MOON))),
    apex_at_limb: zMid - zApex, apex_at_entry: zMid + Math.sqrt(Math.max(0, half2)) - zApex,
  };
}

function maximize(f, lo, hi) {
  for (let i = 0; i < 65 && hi - lo > 1e-8; i++) {
    const a = (2 * lo + hi) / 3, b = (lo + 2 * hi) / 3;
    if (f(a) > f(b)) hi = b;
    else lo = a;
  }
  return (lo + hi) / 2;
}

function boundary(f, inside, outside) {
  assert(f(inside) > 0 && f(outside) < 0);
  for (let i = 0; i < 46 && Math.abs(inside - outside) > 5e-10; i++) {
    const mid = (inside + outside) / 2;
    if (f(mid) > 0) inside = mid;
    else outside = mid;
  }
  return inside;
}

function solve(time, isSolar, coordinates) {
  const shape = isSolar ? solar : lunar;
  const cache = new Map();
  function at(t) {
    if (!cache.has(t)) cache.set(t, shape(...coordinates(t)));
    return cache.get(t);
  }
  const maximum = maximize(t => -at(t).rho, time - 0.45, time + 0.45);
  const peak = at(maximum);
  const phases = isSolar ? ['partial', 'umbral', 'central'] : ['penumbral', 'partial', 'total'];
  const contacts = {}, margins = {};
  for (const phase of phases) {
    const overlap = t => at(t)[phase];
    let inside = maximum;
    if (peak[phase] < 50) inside = maximize(overlap, maximum - 0.1, maximum + 0.1);
    margins[phase] = overlap(inside);
    if (margins[phase] <= 0) continue;
    contacts[phase + '_begin'] = boundary(overlap, inside, maximum - 0.4);
    contacts[phase + '_end'] = boundary(overlap, inside, maximum + 0.4);
  }
  let kind;
  const central = margins.central > 0;
  let classification;
  if (!isSolar) {
    kind = margins.total > 0 ? 'total' : margins.partial > 0 ? 'partial'
      : margins.penumbral > 0 ? 'penumbral' : 'none';
  } else if (central) {
    const { central_begin: start, central_end: end } = contacts;
    const entry = t => at(t).apex_at_entry;
    const minimum = Math.min(at(start).apex_at_limb, at(end).apex_at_limb);
    const largest = entry(maximize(entry, start, end));
    kind = minimum >= 0 ? 'total' : largest <= 0 ? 'annular' : 'hybrid';
    classification = {limb_minimum: minimum, entry_maximum: largest,
      legacy_samples: [entry(start + 2e-6), entry(maximum), entry(end - 2e-6)]};
  } else {
    kind = margins.umbral > 0 ? (peak.total > peak.annular ? 'total' : 'annular')
      : margins.partial > 0 ? 'partial' : 'none';
  }
  assert(Math.abs(maximum - time) < 0.4);
  const magnitudes = isSolar ? {} : {
    penumbral_magnitude: peak.penumbral / (2 * MOON),
    umbral_magnitude: Math.max(0, peak.partial / (2 * MOON)),
  };
  return {maximum, kind, contacts, margins, classification, central, ...magnitudes};
}

module.exports = {solar, lunar, solve, maximize, boundary};
if (require.main === module) {
  const [packageFile, kernel] = process.argv.slice(2);
  const coordinates = provider(packageFile, path.resolve(kernel));
  const queries = JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(queries.map(([t, solar]) => solve(t, solar, coordinates))));
}
