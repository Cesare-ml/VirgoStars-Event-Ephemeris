/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const { solarProjection } = require('./probe_outer_virgostars.cjs');

const BODIES = [
  'Sun', 'Moon', 'Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune', 'Pluto',
  'true Node', 'true Node Sud', 'osc. Apogee', 'osc. Perigee',
];
const SWISS_IDS = [
  'SE_SUN', 'SE_MOON', 'SE_MERCURY', 'SE_VENUS', 'SE_MARS', 'SE_JUPITER', 'SE_SATURN',
  'SE_URANUS', 'SE_NEPTUNE', 'SE_PLUTO', 'SE_TRUE_NODE', null, 'SE_OSCU_APOG', null,
];
const TARGETS = [0, 60, 90, 120, 180, 240, 270, 300];
const BASE_IDS = SWISS_IDS.flatMap((id, i) => id ? [i] : []);
const OPPOSITIONS = [[10, 11], [12, 13]];
const DAY = 8_640_000; // One tick is 0.01 seconds of TT.
const ROOT_WIDTH = 100;
const TANGENCY_DEGREES = 1 / 3600;
const SOLAR_REVIEW = 8;
const TANGENCY_REVIEW = 16;
const ASPECT_PAIRS = BASE_IDS.flatMap((a, i) => BASE_IDS.slice(i + 1).map(b => ({
  a, b,
  output: (a >= 10 ? [a, a + 1] : [a]).flatMap(first =>
    (b >= 10 ? [b, b + 1] : [b]).map(second => ({
      first, second, shifted: (first !== a) !== (second !== b),
    }))),
})));

function january1(year) {
  return 1721059.5 + 365 * year + Math.floor((year + 3) / 4)
    - Math.floor((year + 99) / 100) + Math.floor((year + 399) / 400);
}

function signedAngle(degrees) {
  // Inputs here are in (-720, 720). Avoid adding 540 to tiny residuals.
  const angle = degrees % 360;
  return angle >= 180 ? angle - 360 : angle < -180 ? angle + 360 : angle;
}

function relative(a, b) {
  return { angle: signedAngle(a.longitude_deg - b.longitude_deg), speed: a.speed - b.speed };
}

function oppositeSigns(a, b) {
  return (a < 0 && b > 0) || (a > 0 && b < 0);
}

function midpoint(lo, hi) {
  return lo + Math.floor((hi - lo) / 2);
}

// Keep opposite endpoint signs, or retain an exact numerical hit.
function bisect(lo, hi, x, f) {
  while (hi - lo > ROOT_WIDTH) {
    const mid = midpoint(lo, hi);
    const value = f(mid);
    if (value === 0) return [mid, mid];
    if (oppositeSigns(x, value)) {
      hi = mid;
    } else {
      lo = mid;
      x = value;
    }
  }
  return [lo, hi];
}

function crossings(lo, hi, first, last, at, emit, ignoreStartZero = false) {
  const travel = signedAngle(last.angle - first.angle);
  if (travel === 0) return;
  for (let index = 0; index < TARGETS.length; index++) {
    const target = TARGETS[index];
    const x = signedAngle(first.angle - target);
    const y = signedAngle(last.angle - target);
    if (Math.abs(x - y) >= 30) continue; // Wrapped at the antipode.
    if (x === 0 && !ignoreStartZero && Math.sign(first.speed) === Math.sign(travel)) {
      emit(lo, lo, index, 0);
    } else if (oppositeSigns(x, y)) {
      const bounds = bisect(lo, hi, x, tick => signedAngle(at(tick).angle - target));
      emit(...bounds, index, 0);
    }
  }
}

function scanSegment(lo, hi, first, last, at, emit) {
  const sweep = Math.abs(signedAngle(last.angle - first.angle));
  const estimated = Math.max(Math.abs(first.speed), Math.abs(last.speed)) * (hi - lo) / DAY;
  if (sweep >= 30 || estimated >= 30) throw new Error('ambiguous angular step');

  if (oppositeSigns(first.speed, last.speed)) {
    const window = 2 * Math.max(sweep, estimated) + TANGENCY_DEGREES;
    if (TARGETS.some(target => Math.abs(signedAngle(first.angle - target)) <= window)) {
      const station = bisect(lo, hi, first.speed, tick => at(tick).speed);
      const tick = midpoint(...station);
      const middle = at(tick);
      // Separate two crossings around a resolved reversal. An extremum on an
      // angle is a review item until its tangency can be confirmed.
      crossings(lo, tick, first, middle, at, emit);
      crossings(tick, hi, middle, last, at, emit, true);
      TARGETS.forEach((target, index) => {
        if (Math.abs(signedAngle(middle.angle - target)) <= TANGENCY_DEGREES) {
          emit(...station, index, TANGENCY_REVIEW);
        }
      });
      return;
    }
  }
  crossings(lo, hi, first, last, at, emit);
}

function swissProvider(swiss) {
  const ids = BASE_IDS.map(index => swiss[SWISS_IDS[index]]);
  if (![swiss.SEFLG_JPLEPH, swiss.SEFLG_SPEED, ...ids].every(Number.isInteger)
      || swiss.SEFLG_JPLEPH !== 1 || swiss.SEFLG_SPEED !== 256) {
    throw new Error('unsupported Swiss binding');
  }
  const flags = swiss.SEFLG_JPLEPH | swiss.SEFLG_SPEED;
  const numericIds = SWISS_IDS.map(id => id ? swiss[id] : null);
  const at = (jdTt, id) => {
    const result = swiss.swe_calc(jdTt, numericIds[id], flags);
    if (!result || result.error || result.rflag !== flags
        || ![result.longitude, result.longitudeSpeed, result.latitude, result.distance].every(Number.isFinite)
        || !(result.longitude >= 0 && result.longitude < 360)
        || Math.abs(result.latitude) > 90 || result.distance <= 0) {
      throw new Error(`unusable JPL TT sample for ${BODIES[id]} at ${jdTt}: ${result?.error || result?.rflag}`);
    }
    return {
      longitude_deg: result.longitude, latitude_deg: result.latitude,
      distance_au: result.distance, speed: result.longitudeSpeed,
    };
  };
  return (jdTt, id) => {
    if (jdTt !== 0) return at(jdTt, id);
    // Swiss can reuse an unrelated lunar position at JD zero. Sample one
    // stored tick on each side so the interpolated centre has no cache sentinel.
    const before = at(-1 / DAY, id);
    const after = at(1 / DAY, id);
    const lon = before.longitude_deg + signedAngle(after.longitude_deg - before.longitude_deg) / 2;
    return {
      longitude_deg: lon < 0 ? lon + 360 : lon >= 360 ? lon - 360 : lon,
      latitude_deg: (before.latitude_deg + after.latitude_deg) / 2,
      distance_au: (before.distance_au + after.distance_au) / 2,
      speed: (before.speed + after.speed) / 2,
    };
  };
}

function solarReview(sample, tick, a, b) {
  const physical = [a, b].filter(id => id > 0 && id < 10);
  if (!physical.length) return false;
  const sun = sample(tick, 0);
  return physical.some(id => solarProjection(sun, sample(tick, id)).limb_offset_arcsec <= 30);
}

function compareRows(a, b) {
  return a.start - b.start || a.a - b.a || a.b - b.b || a.code - b.code || a.width - b.width;
}

function scanYear(provider, year, step, pairs = ASPECT_PAIRS) {
  const origin = january1(year);
  const limit = (january1(year + 1) - origin) * DAY;
  const sample = (tick, id) => provider(origin + tick / DAY, id);
  const grid = tick => {
    const result = [];
    for (const id of BASE_IDS) result[id] = sample(tick, id);
    return result;
  };

  const rows = [];
  let prev = grid(0);
  for (let lo = 0; lo < limit;) {
    const hi = Math.min(lo + step, limit);
    const next = grid(hi);
    for (const { a, b, output } of pairs) {
      const first = relative(prev[a], prev[b]);
      const last = relative(next[a], next[b]);
      scanSegment(lo, hi, first, last, tick => relative(sample(tick, a), sample(tick, b)),
        (start, end, index, review) => {
          const flags = review | (solarReview(sample, midpoint(start, end), a, b) ? SOLAR_REVIEW : 0);
          for (const { first: bodyA, second: bodyB, shifted } of output) {
            // The directed target table is closed under a 180° shift.
            const target = shifted ? (index + 4) % 8 : index;
            rows.push({ start, width: end - start, a: bodyA, b: bodyB, code: target | flags });
          }
        });
    }
    prev = next;
    lo = hi;
  }
  rows.sort(compareRows);
  for (let i = 1; i < rows.length; i++) {
    if (compareRows(rows[i - 1], rows[i]) === 0) throw new Error('duplicate numerical bracket');
  }
  return rows;
}

module.exports = {
  BODIES, TARGETS, OPPOSITIONS, DAY, ROOT_WIDTH, SOLAR_REVIEW, TANGENCY_REVIEW,
  january1, signedAngle, scanSegment, swissProvider, scanYear,
};
