/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-29): terminate reliably after a fatal position error.
 * Modification (2026-11-29): explicitly opt in to direct local Chiron positions.
 * Modification (2026-11-29): honor an explicitly configured ephemeris path.
 */
// Local development adapter only. This file does not bundle Swiss Ephemeris,
// proprietary datasets, or private VirgoStars backend routines.
// Run it with the *owner's* authorized backend checkout and license in place.

'use strict';

const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const readline = require('node:readline');
const { createRequire } = require('node:module');

const sourceModule = process.env.VSEPH_LEGACY_FUNC_MODULE;
const sourceRevision = process.env.VSEPH_LEGACY_COMMIT;
if (!sourceModule || !path.isAbsolute(sourceModule) || !/^[0-9a-f]{40}$/.test(sourceRevision || '')) {
  process.stderr.write('Set VSEPH_LEGACY_FUNC_MODULE (absolute func.js path) and VSEPH_LEGACY_COMMIT (40-character source SHA)\n');
  process.exit(2);
}
const resolvedSourceModule = fs.realpathSync(sourceModule);
const directOption = process.env.VSEPH_LEGACY_CHIRON_DIRECT || '';
if (directOption !== '' && directOption !== '1') {
  throw new Error('VSEPH_LEGACY_CHIRON_DIRECT must be unset or 1');
}
const directChiron = directOption === '1';

// Swiss gives SE_EPHE_PATH precedence over swe_set_ephe_path. If the caller
// configures the backend's path explicitly, use it for both mechanisms in
// this child process; never change the caller's environment.
const configuredEphemeris = process.env.ASTRODIENST_EPHE_PATH;
if (configuredEphemeris) process.env.SE_EPHE_PATH = configuredEphemeris;

// Intercept the same Swiss module instance used by the supplied backend.
// A numeric result can otherwise silently come from a fallback ephemeris.
const backendRequire = createRequire(resolvedSourceModule);
const swiss = backendRequire('swisseph');
if (typeof swiss.swe_calc_ut !== 'function' || !Number.isInteger(swiss.SEFLG_SPEED)
    || !Number.isInteger(swiss.SEFLG_SWIEPH)) throw new Error('unsupported Swiss binding');
let directEphemerisPath;
if (directChiron) {
  const suppliedPath = process.env.ASTRODIENST_EPHE_PATH;
  if (!suppliedPath || !path.isAbsolute(suppliedPath) || !fs.statSync(suppliedPath).isDirectory()
      || typeof swiss.swe_julday !== 'function' || typeof swiss.swe_set_ephe_path !== 'function'
      || !Number.isInteger(swiss.SE_CHIRON) || !Number.isInteger(swiss.SE_GREG_CAL)) {
    throw new Error('direct Chiron mode requires an absolute ephemeris directory and supported Swiss binding');
  }
  directEphemerisPath = fs.realpathSync(suppliedPath);
  process.env.SE_EPHE_PATH = directEphemerisPath;
}
const calculateUt = swiss.swe_calc_ut;
swiss.swe_calc_ut = function checkedSwissPosition(jd, body, flags) {
  const result = calculateUt(jd, body, flags);
  if ((flags & swiss.SEFLG_SPEED) && (!result || result.error || !Number.isFinite(result.longitude)
      || !Number.isInteger(result.rflag) || !(result.rflag & swiss.SEFLG_SWIEPH))) {
    throw new Error('Swiss position failed or fell back from the requested ephemeris');
  }
  return result;
};

// Resolved in the original private backend, so its installed swisseph/luxon
// versions, kernel location and license remain controlled by that checkout.
const { getPianetiCaseByNomiElCelesti, nomeToIDElementoCeleste } = require(resolvedSourceModule);
if (typeof getPianetiCaseByNomiElCelesti !== 'function') {
  throw new Error('configured legacy func.js has no getPianetiCaseByNomiElCelesti');
}

// The backend explicitly derives these two positions from the corresponding
// north node / osculating apogee. Do not synthesize positions in the adapter.
const derivedBodies = Object.freeze({ 'true Node Sud': 'true Node', 'osc. Perigee': 'osc. Apogee' });
function supportedBody(body) {
  if (typeof body !== 'string') return false;
  if (Object.prototype.hasOwnProperty.call(nomeToIDElementoCeleste, body)) return true;
  const base = Object.prototype.hasOwnProperty.call(derivedBodies, body) ? derivedBodies[body] : null;
  return base !== null && Object.prototype.hasOwnProperty.call(nomeToIDElementoCeleste, base);
}

const protocol = {
  protocol: 'virgostars.longitude.v2',
  provider: directChiron ? 'legacy-virgostars-swiss-direct-chiron-development-only' : 'legacy-virgostars-swiss-development-only',
  version: sourceRevision,
  frame: 'geocentric-tropical-ecliptic-degrees',
  input_time_scale: 'utc-posix-microseconds',
  flags: (directChiron
    ? 'legacy func.js except direct Chiron SWIEPH+SPEED; Gregorian UTC rounded down to seconds'
    : 'legacy func.js; speed calls require SWIEPH result; UTC rounded down to seconds')
    + (configuredEphemeris ? '; ephemeris path explicitly configured' : '; ephemeris path inherited or default'),
  kernel_digest: process.env.VSEPH_LEGACY_KERNEL_SHA256 || null,
  source_digest: crypto.createHash('sha256').update(fs.readFileSync(resolvedSourceModule)).digest('hex'),
};
process.stdout.write(`${JSON.stringify(protocol)}\n`);

const usPerSecond = 1_000_000n;
function utcSecondsText(microseconds) {
  // BigInt makes ancient/future epochs exact even beyond JS Number.MAX_SAFE_INTEGER.
  const seconds = microseconds >= 0n
    ? microseconds / usPerSecond
    : -((-microseconds + usPerSecond - 1n) / usPerSecond);
  const milliseconds = seconds * 1_000n;
  const ms = Number(milliseconds);
  if (!Number.isSafeInteger(ms)) {
    throw new Error('epoch is outside JavaScript Date safe range');
  }
  const iso = new Date(ms).toISOString();
  if (!/^\d{4}-\d{2}-\d{2}T/.test(iso)) {
    throw new Error('legacy Luxon yyyy parser does not support this epoch');
  }
  return iso.slice(0, 19).replace('T', ' ');
}

const lines = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
let failed = false;
lines.on('line', (raw) => {
  if (failed) return;
  try {
    const request = JSON.parse(raw);
    if (!supportedBody(request.body)
      || typeof request.utc_microseconds !== 'string'
      || !/^-?(0|[1-9]\d*)$/.test(request.utc_microseconds)) {
      throw new Error('invalid body or exact UTC/POSIX microsecond string');
    }
    const dateUtc = utcSecondsText(BigInt(request.utc_microseconds));
    let data;
    if (directChiron && request.body === 'Chiron') {
      const year = Number(dateUtc.slice(0, 4)), month = Number(dateUtc.slice(5, 7));
      const day = Number(dateUtc.slice(8, 10)), hour = Number(dateUtc.slice(11, 13));
      const minute = Number(dateUtc.slice(14, 16)), second = Number(dateUtc.slice(17, 19));
      const jd = swiss.swe_julday(year, month, day, hour + minute / 60 + second / 3600, swiss.SE_GREG_CAL);
      if (!Number.isFinite(jd)) throw new Error('invalid Julian day');
      swiss.swe_set_ephe_path(directEphemerisPath);
      data = swiss.swe_calc_ut(jd, swiss.SE_CHIRON, swiss.SEFLG_SWIEPH | swiss.SEFLG_SPEED);
    } else {
      const result = getPianetiCaseByNomiElCelesti(dateUtc, 0, 0, [request.body], false, false);
      data = result?.planets?.[request.body];
    }
    if (!data || !Number.isFinite(data.longitude) || !Number.isFinite(data.longitudeSpeed)) {
      throw new Error('legacy Swiss returned missing or invalid longitude/speed');
    }
    process.stdout.write(`${JSON.stringify({
      body: request.body,
      utc_microseconds: request.utc_microseconds,
      longitude_degrees: data.longitude,
      longitude_speed_degrees_per_day: data.longitudeSpeed,
    })}\n`);
  } catch (error) {
    // Fatal: never output a plausible sample after any failed request.
    failed = true;
    process.stderr.write(`legacy Swiss position error: ${error.message}\n`);
    process.exitCode = 2;
    lines.close();
    // Closing readline alone leaves a still-open caller pipe keeping Node alive.
    process.stdin.destroy();
  }
});
