/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const {
  BODIES, DAY, ROOT_WIDTH, TANGENCY_REVIEW, january1, scanSegment, signedAngle,
} = require('./aspect_mvp_scan.cjs');

const BODY_IDS = BODIES.flatMap((_, id) => id === 11 || id === 13 ? [] : [id]);
const INGRESS = 0, STATION = 1, LUNAR = 2, SYNOD = 3, APSIS = 4;
const SPEED_PEAK = 5, LATITUDE_SYNOD = 6;
const PAD_YEARS = 3, LATITUDE_PAD_YEARS = 300;
const LATITUDE_STEP = DAY / 16; // 90 minutes.
const SPEED_STEP = DAY / 2; // 12 hours for the much smaller longitudinal acceleration.
const SPEED_SCALE = 1e9;

function opposite(a, b) {
  return (a < 0 && b > 0) || (a > 0 && b < 0);
}

function bisect(lo, hi, left, at) {
  while (hi - lo > ROOT_WIDTH) {
    const mid = lo + Math.floor((hi - lo) / 2);
    const value = at(mid);
    if (value === 0) return [mid, mid];
    if (opposite(left, value)) {
      hi = mid;
    } else {
      lo = mid;
      left = value;
    }
  }
  return [lo, hi];
}

function zeroCrossing(lo, hi, a, b, at) {
  if (opposite(a, b)) {
    return [...bisect(lo, hi, a, at), Number(b < 0)];
  }
  if (a === 0 && b !== 0 && opposite(at(lo - ROOT_WIDTH), b)) {
    return [lo, lo, Number(b < 0)];
  }
  return null;
}

function ingress(lo, hi, a, b, sample, emit, allowStart) {
  const change = signedAngle(b.longitude_deg - a.longitude_deg);
  if (Math.abs(change) >= 30) throw new Error('ambiguous zodiac step');
  if (change === 0) return;
  const direct = change > 0;
  const boundary = direct ? Math.ceil(a.longitude_deg / 30) : Math.floor(a.longitude_deg / 30);
  const target = boundary * 30;
  const offset = target - a.longitude_deg;
  if (direct ? offset >= change : offset <= change) return;
  const sign = (boundary + (direct ? 0 : 11)) % 12;
  // Ranges are half-open. Check both sides when a sample lands on a boundary.
  if (offset === 0) {
    const before = signedAngle(sample(lo - ROOT_WIDTH).longitude_deg - target);
    if (allowStart && (direct ? before < 0 : before > 0)) emit(lo, lo, sign, direct);
  } else {
    emit(...bisect(lo, hi, -offset, tick => signedAngle(sample(tick).longitude_deg - target)), sign, direct);
  }
}

function scanMotion(lo, hi, a, b, sample, emit) {
  const found = zeroCrossing(lo, hi, a.speed, b.speed, tick => sample(tick).speed);
  const recordIngress = (start, end, sign, direct) => emit(start, end, INGRESS, sign + (direct ? 0 : 12));
  if (found) {
    const [start, end, direction] = found;
    emit(start, end, STATION, direction);
    const mid = start + Math.floor((end - start) / 2);
    if (mid > lo) {
      const centre = sample(mid);
      ingress(lo, mid, a, centre, sample, recordIngress, true);
      ingress(mid, hi, centre, b, sample, recordIngress, false);
      return;
    }
  }
  ingress(lo, hi, a, b, sample, recordIngress, true);
}

function sunRelative(sun, body) {
  return { angle: signedAngle(sun.longitude_deg - body.longitude_deg), speed: sun.speed - body.speed };
}

function scanSolar(lo, hi, a, b, sample, body, emit) {
  scanSegment(lo, hi, sunRelative(a[0], a[body]), sunRelative(b[0], b[body]),
    tick => sunRelative(sample(tick, 0), sample(tick, body)),
    (start, end, angle, flags) => {
      if (flags & TANGENCY_REVIEW) return;
      if (body === 1) {
        if (angle % 2 === 0) emit(start, end, body, LUNAR, (4 - angle / 2) % 4);
      } else if (body <= 3 && angle === 0) {
        const mid = start + Math.floor((end - start) / 2);
        // The planet is closer than the Sun at inferior conjunction.
        const inferior = sample(mid, body).distance_au < sample(mid, 0).distance_au;
        emit(start, end, body, SYNOD, inferior ? 2 : 0);
      } else if (body >= 4 && body <= 9 && (angle === 0 || angle === 4)) {
        emit(start, end, body, SYNOD, angle === 0 ? 0 : 2);
      } else if (body >= 10 && (angle === 0 || angle === 4)) {
        emit(start, end, body + Number(angle === 4), body === 10 ? SYNOD : APSIS, 0);
      }
    });
}

// Five-point centered derivatives of apparent ecliptic position. A fixed
// stencil gives grid-independent motion definitions and avoids locating peaks
// by comparing nearly equal floating-point speeds.
function motion(tick, at, longitude) {
  const latitudeSpeed = (8 * (at(tick + LATITUDE_STEP).latitude_deg - at(tick - LATITUDE_STEP).latitude_deg)
    - (at(tick + 2 * LATITUDE_STEP).latitude_deg - at(tick - 2 * LATITUDE_STEP).latitude_deg))
    / (12 * LATITUDE_STEP / DAY);
  if (!longitude) return { latitudeSpeed };
  const centre = at(tick).longitude_deg;
  const x = signedAngle(at(tick - 2 * SPEED_STEP).longitude_deg - centre);
  const y = signedAngle(at(tick - SPEED_STEP).longitude_deg - centre);
  const z = signedAngle(at(tick + SPEED_STEP).longitude_deg - centre);
  const w = signedAngle(at(tick + 2 * SPEED_STEP).longitude_deg - centre);
  const divisor = 12 * SPEED_STEP / DAY;
  return {
    latitudeSpeed,
    speed: (8 * (z - y) - (w - x)) / divisor,
    // A positive divisor would convert this to degrees/day² without
    // changing the zero or its sign.
    acceleration: 16 * (y + z) - (x + w),
  };
}

function scanSpeedPeak(lo, hi, a, b, at, emit) {
  const root = zeroCrossing(lo, hi, a.acceleration, b.acceleration, tick => at(tick).acceleration);
  if (!root) return;
  const [start, end, falling] = root;
  const mid = midpoint(start, end);
  const before = at(mid - SPEED_STEP).acceleration;
  const after = at(mid + SPEED_STEP).acceleration;
  if (falling ? !(before > 0 && after < 0) : !(before < 0 && after > 0)) return;
  const speed = Math.round(at(mid).speed * SPEED_SCALE);
  if ((falling && speed > 0) || (!falling && speed < 0)) {
    emit(start, end, SPEED_PEAK, Number(speed < 0), speed);
  }
}

function midpoint(start, end) {
  return start + Math.floor((end - start) / 2);
}

function scanLatitude(lo, hi, a, b, at, relative, relativeSpeed, emit) {
  const turn = zeroCrossing(lo, hi, a.latitudeSpeed, b.latitudeSpeed, tick => at(tick).latitudeSpeed);
  if (turn) emit(turn[0], turn[1], LATITUDE_SYNOD, turn[2] ? 1 : 3);

  const crossing = (start, end, first, last) => {
    const found = zeroCrossing(start, end, first, last, relative);
    if (found) emit(found[0], found[1], LATITUDE_SYNOD, found[2] ? 2 : 0);
  };
  const left = relative(lo), right = relative(hi);
  const relA = relativeSpeed(lo), relB = relativeSpeed(hi);
  if (opposite(relA, relB)) {
    // When the relative latitude turns inside the cell, test both sides
    // for a close pair of crossings.
    const mid = midpoint(...bisect(lo, hi, relA, relativeSpeed));
    if (lo < mid && mid < hi) {
      const centre = relative(mid);
      crossing(lo, mid, left, centre);
      crossing(mid, hi, centre, right);
      return;
    }
  }
  crossing(lo, hi, left, right);
}

function compareRows(a, b) {
  return a[0] - b[0] || a[2] - b[2] || a[3] - b[3] || a[4] - b[4] || a[1] - b[1];
}

function scanYear(provider, year, step, { extended = false, latitudeOnly = false } = {}) {
  const origin = january1(year);
  const limit = (january1(year + 1) - origin) * DAY;
  const ids = latitudeOnly ? BODY_IDS.filter(id => id <= 9) : BODY_IDS;
  const sample = (tick, id) => provider(origin + tick / DAY, id);
  const cache = new Map();
  const grid = tick => {
    if (!cache.has(tick)) {
      const result = [];
      for (const id of ids) result[id] = sample(tick, id);
      cache.set(tick, result);
    }
    return cache.get(tick);
  };
  const position = (tick, id) => tick % step === 0 ? grid(tick)[id] : sample(tick, id);
  const at = (tick, id) => motion(tick, point => position(point, id), !latitudeOnly);
  const motionGrid = tick => {
    const result = [];
    if (extended) for (const id of ids) if (id <= 9) result[id] = at(tick, id);
    return result;
  };
  const rows = [];
  const emit = (start, end, id, kind, value, ...extra) => {
    rows.push([start, end - start, id, kind, value, ...extra]);
  };
  const cacheLookback = extended ? 2 * (latitudeOnly ? LATITUDE_STEP : SPEED_STEP) : 0;
  let a = grid(0);
  let am = motionGrid(0);
  for (let lo = 0; lo < limit;) {
    const hi = Math.min(lo + step, limit);
    const b = grid(hi);
    const bm = motionGrid(hi);
    for (const body of ids) {
      const record = (start, end, kind, code, ...extra) => emit(start, end, body, kind, code, ...extra);
      if (!latitudeOnly) {
        scanMotion(lo, hi, a[body], b[body], tick => sample(tick, body), (start, end, kind, code) => {
          record(start, end, kind, code);
          if (body >= 10) {
            const antipodal = kind === INGRESS ? (code + 6) % 12 + 12 * Number(code >= 12) : code;
            emit(start, end, body + 1, kind, antipodal);
          }
        });
        if (body !== 0) scanSolar(lo, hi, a, b, sample, body, emit);
      }
      if (!extended || body > 9) continue;
      const bodyMotion = tick => at(tick, body);
      if (!latitudeOnly) scanSpeedPeak(lo, hi, am[body], bm[body], bodyMotion, record);
      if (body !== 0) {
        const relative = tick => position(tick, body).latitude_deg - position(tick, 0).latitude_deg;
        const relativeSpeed = tick => {
          if (tick === lo) return am[body].latitudeSpeed - am[0].latitudeSpeed;
          if (tick === hi) return bm[body].latitudeSpeed - bm[0].latitudeSpeed;
          return bodyMotion(tick).latitudeSpeed - at(tick, 0).latitudeSpeed;
        };
        scanLatitude(lo, hi, am[body], bm[body], bodyMotion, relative, relativeSpeed, record);
      }
    }
    cache.delete(lo - cacheLookback);
    a = b;
    am = bm;
    lo = hi;
  }
  rows.sort(compareRows);
  for (let i = 1; i < rows.length; i++) {
    if (compareRows(rows[i - 1], rows[i]) === 0) throw new Error('duplicate numerical bracket');
  }
  return rows;
}

module.exports = {
  INGRESS, STATION, LUNAR, SYNOD, APSIS, SPEED_PEAK, LATITUDE_SYNOD,
  PAD_YEARS, LATITUDE_PAD_YEARS, compareRows, motion, scanMotion, scanYear,
};
