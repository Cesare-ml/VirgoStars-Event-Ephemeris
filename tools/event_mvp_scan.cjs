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
const PAD_YEARS = 3;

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

function station(lo, hi, a, b, sample) {
  if (opposite(a, b)) {
    return [...bisect(lo, hi, a, tick => sample(tick).speed), Number(b < 0)];
  }
  if (a === 0 && b !== 0 && opposite(sample(lo - ROOT_WIDTH).speed, b)) {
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
  const found = station(lo, hi, a.speed, b.speed, sample);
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

function compareRows(a, b) {
  return a[0] - b[0] || a[2] - b[2] || a[3] - b[3] || a[4] - b[4] || a[1] - b[1];
}

function scanYear(provider, year, step) {
  const origin = january1(year);
  const limit = (january1(year + 1) - origin) * DAY;
  const sample = (tick, id) => provider(origin + tick / DAY, id);
  const grid = tick => {
    const result = [];
    for (const id of BODY_IDS) result[id] = sample(tick, id);
    return result;
  };
  const rows = [];
  const emit = (start, end, id, kind, value) => rows.push([start, end - start, id, kind, value]);
  let a = grid(0);
  for (let lo = 0; lo < limit;) {
    const hi = Math.min(lo + step, limit);
    const b = grid(hi);
    for (const body of BODY_IDS) {
      scanMotion(lo, hi, a[body], b[body], tick => sample(tick, body), (start, end, kind, code) => {
        emit(start, end, body, kind, code);
        if (body >= 10) {
          const antipodal = kind === INGRESS ? (code + 6) % 12 + 12 * Number(code >= 12) : code;
          emit(start, end, body + 1, kind, antipodal);
        }
      });
      if (body !== 0) scanSolar(lo, hi, a, b, sample, body, emit);
    }
    a = b;
    lo = hi;
  }
  rows.sort(compareRows);
  for (let i = 1; i < rows.length; i++) {
    if (compareRows(rows[i - 1], rows[i]) === 0) throw new Error('duplicate numerical bracket');
  }
  return rows;
}

module.exports = {
  INGRESS, STATION, LUNAR, SYNOD, APSIS, PAD_YEARS, compareRows, scanMotion, scanYear,
};
