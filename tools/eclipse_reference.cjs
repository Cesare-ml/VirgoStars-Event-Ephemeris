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
// Development-only reference. The caller verifies de441.eph before invoking
// this command. No provider, kernel or reference events are packaged.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');

const [backend, kernel] = process.argv.slice(2);
const load = createRequire(path.resolve(backend));
process.env.SE_EPHE_PATH = path.dirname(kernel);
const swiss = load('swisseph');
const addons = Object.keys(require.cache).filter(p => p.endsWith('.node'));
if (addons.length !== 1) throw Error('expected one reference addon');
const hash = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const flags = swiss.SEFLG_JPLEPH;
swiss.swe_set_ephe_path(path.dirname(kernel));
swiss.swe_set_jpl_file(path.basename(kernel));
const jan = y => 1721059.5 + 365*y + Math.floor((y+3)/4) - Math.floor((y+99)/100)
  + Math.floor((y+399)/400);
const jdTT = ut => {
  const offset = swiss.swe_deltat(ut).delta;
  if (!Number.isFinite(ut) || !Number.isFinite(offset)) throw Error('invalid reference time');
  return ut + offset;
};
const kindByBit = {4:'total', 8:'annular', 16:'partial', 32:'hybrid', 64:'penumbral'};
// Re-query both search directions and compare the underlying JPL position
// calls separately, using the candidate's specified lunar shadow convention.
function diagnose(jd) {
  function vector(body) {
    const wanted = flags | swiss.SEFLG_XYZ | swiss.SEFLG_EQUATORIAL;
    const pos = swiss.swe_calc(jd, body, wanted);
    if (pos.rflag !== wanted) throw Error('reference ephemeris fallback');
    return [pos.rectAscension, pos.declination, pos.distance].map(x => x * 149597870.7);
  }
  const sun = vector(swiss.SE_SUN);
  const moon = vector(swiss.SE_MOON);
  const distance = Math.hypot(...sun);
  const axis = sun.map(x => -x / distance);
  const along = axis.reduce((sum,x,i) => sum + x * moon[i], 0);
  const separation = Math.hypot(...moon.map((x,i) => x - along * axis[i]));
  const earth = 6378.14 / 0.99;
  function radius(side) {
    const sine = (696000 + side * earth) / distance;
    return (earth + side * along * sine) / Math.sqrt(1 - sine*sine);
  }
  const penumbral = radius(1) + 1738.15 - separation;
  const umbral = radius(-1) + 1738.15 - separation;
  const kind = penumbral < 0 ? 'none' : umbral < 0 ? 'penumbral'
    : umbral < 3476.30 ? 'partial' : 'total';
  const matches = [false,true].map(backward => {
    const pos = swiss.swe_lun_eclipse_when(jd + (backward ? 5 : -5), flags, 0, Number(backward));
    if (!(pos.rflag > 0)) throw Error('failed local replay');
    return Math.abs(jdTT(pos.maximum) - jd) < 1;
  });
  return { kind, penumbral_margin_km: penumbral, matches };
}
if (process.argv[4] === 'diagnose') {
  const tests = JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tests.map(diagnose)));
  return;
}
const events = [];
for (const solar of [true, false]) {
  const search = solar ? swiss.swe_sol_eclipse_when_glob : swiss.swe_lun_eclipse_when;
  let at = jan(-5000) - 5;
  for (;;) {
    const row = search(at, flags, 0, 0);
    const kind = kindByBit[row.rflag & 124];
    // Keep discontinuities visible to the all-event comparison. The reference
    // sometimes skips lunar events for more than a year.
    if (!kind || !(row.maximum > at) || row.maximum - at > 1100) {
      throw Error('failed eclipse search at ' + at + ': ' + (row.error || 'invalid result'));
    }
    const maximum = jdTT(row.maximum);
    at = row.maximum + 1;
    if (maximum >= jan(5001)) break;
    if (maximum < jan(-5000)) continue;
    // The global eclipse functions report type bits, not ephemeris flags.
    // Check nearby direct calls for both targets and record this limitation.
    for (const body of [swiss.SE_SUN, swiss.SE_MOON]) {
      const probe = swiss.swe_calc(maximum, body, flags);
      if ((probe.rflag & 7) !== flags) throw Error('reference ephemeris fallback');
    }
    const contacts = {};
    const keys = solar
      ? { partial: ['begin','end'], umbral: ['totalBegin','totalEnd'], central: ['centerBegin','centerEnd'] }
      : { penumbral: ['penumbralBegin','penumbralEnd'], partial: ['partialBegin','partialEnd'],
          total: ['totalBegin','totalEnd'] };
    for (const [phase, [first,last]] of Object.entries(keys)) {
      if (row[first] !== 0) contacts[phase + '_begin'] = jdTT(row[first]);
      if (row[last] !== 0) contacts[phase + '_end'] = jdTT(row[last]);
    }
    events.push({family:solar ? 'solar_eclipse' : 'lunar_eclipse', kind,
      ...(solar ? {central:Boolean(row.rflag & 1)} : {}),
      start_jd_tt: maximum, contacts_jd_tt: contacts});
  }
}
process.stdout.write(JSON.stringify({
  version: swiss.swe_version(), addon_sha256: hash(addons[0]),
  wrapper_sha256: hash(load.resolve('swisseph')), events,
}));
