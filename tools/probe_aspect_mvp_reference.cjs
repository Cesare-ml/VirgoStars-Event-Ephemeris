/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

// Local test oracle. The supplied VirgoStars-Ephemeris development addon is
// independent of the Swiss library. Both implementations read classic DE441.
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { solarProjection } = require('./probe_outer_virgostars.cjs');

const PLANETS = ['Sun', 'Moon', 'Mercury', 'Venus', 'MarsBarycenter', 'JupiterBarycenter',
  'SaturnBarycenter', 'UranusBarycenter', 'NeptuneBarycenter', 'PlutoBarycenter'];
const C_KM_DAY = 299792.458 * 86400;
const digest = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');

function moonAtEmission(engine, tdb) {
  let epoch = tdb;
  for (let i = 0; i < 4; i++) {
    const state = engine.geometricStateTdb(epoch, 1);
    if (state.target !== 'Moon' || state.center !== 'Earth' || state.frame !== 'ICRF'
        || state.jdTdb !== epoch || ![state.positionKm, state.velocityKmPerDay]
          .every(vector => vector.length === 3 && vector.every(Number.isFinite))) {
      throw new Error('incompatible Moon geometric state');
    }
    const retarded = tdb - Math.hypot(...state.positionKm) / C_KM_DAY;
    if (retarded === epoch) return [state.positionKm, state.velocityKmPerDay];
    epoch = retarded;
  }
  throw new Error('lunar light-time iteration did not converge');
}

function planet(engine, tdb, id, directObliquity) {
  const row = directObliquity ? engine.experimentalLongTermDirectObliquityTdb(tdb, id)
    : engine.experimentalLongTermApparentTdb(tdb, id);
  const [longitude_deg, latitude_deg, distance_au, longitude_speed, latitude_speed] = row.xx;
  if (row.target !== PLANETS[id] || row.timeSource !== 'TDB_INPUT'
      || ![longitude_deg, latitude_deg, distance_au, longitude_speed, latitude_speed].every(Number.isFinite)
      || !(longitude_deg >= 0 && longitude_deg < 360)
      || Math.abs(latitude_deg) > 90 || distance_au <= 0) {
    throw new Error('incompatible planetary reference');
  }
  return { longitude_deg, latitude_deg, distance_au, longitude_speed, latitude_speed };
}

function probe(engine, tdb, a, b, directObliquity, reviewMotion) {
  const physical = [a, b].filter(id => id < PLANETS.length);
  const planets = Object.fromEntries(physical.map(id => [id, planet(engine, tdb, id, directObliquity)]));
  const screened = physical.filter(id => id !== 0);
  const sun = screened.length ? planets[0] ?? planet(engine, tdb, 0, directObliquity) : null;
  return {
    tdb,
    direct_obliquity: directObliquity,
    planets: Object.fromEntries(physical.map(id => [id, planets[id].longitude_deg])),
    latitudes: Object.fromEntries(physical.map(id => [id, planets[id].latitude_deg])),
    moon: b >= PLANETS.length ? moonAtEmission(engine, tdb) : null,
    solar: screened.some(id => solarProjection(sun, planets[id]).limb_offset_arcsec <= 30),
    ...(reviewMotion ? { motion: {
      longitude_speed: planets[b].longitude_speed,
      latitude_speed: planets[b].latitude_speed,
      solar_projection: solarProjection(sun, planets[b]),
    } } : {}),
  };
}

function main() {
  const [entry, kernel] = process.argv.slice(2);
  if (!path.isAbsolute(entry) || !path.isAbsolute(kernel)) throw new Error('absolute reference module and kernel required');
  const { Engine } = require(entry);
  const engine = new Engine(kernel);
  const nativePath = path.join(path.dirname(entry), 'native', 'virgostars_ephemeris.node');
  const rows = JSON.parse(fs.readFileSync(0, 'utf8'));
  if (!Array.isArray(rows) || rows.length < 1 || rows.length > 3640) throw new Error('invalid reference sample count');
  const samples = rows.map(({ a, b, tdb, direct_obliquity = false, review_motion = false }) => {
    if (!Number.isInteger(a) || !Number.isInteger(b) || a < 0 || a >= b || b >= 14
        || typeof direct_obliquity !== 'boolean' || typeof review_motion !== 'boolean'
        || review_motion && (a !== 0 || b >= PLANETS.length) || !Array.isArray(tdb) || ![3, 5].includes(tdb.length) || !tdb.every(Number.isFinite)) {
      throw new Error('invalid reference sample');
    }
    return tdb.map(jd => probe(engine, jd, a, b, direct_obliquity, review_motion));
  });
  console.log(JSON.stringify({ module_sha256: digest(entry), native_sha256: digest(nativePath), samples }));
}

if (require.main === module) {
  try { main(); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
