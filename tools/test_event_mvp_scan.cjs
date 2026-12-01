/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const { DAY, january1 } = require('./aspect_mvp_scan.cjs');
const { INGRESS, STATION, SPEED_PEAK, LATITUDE_SYNOD, scanMotion, scanYear } = require('./event_mvp_scan.cjs');

function motion(sample, lo, hi) {
  const values = [];
  scanMotion(lo, hi, sample(lo), sample(hi), sample, (...event) => values.push(event));
  return values.sort((a, b) => a[0] - b[0]);
}

test('retains a retrograde reentry and a direct entry around a station', () => {
  const model = tick => {
    const t = (tick - 20000) / 20000;
    return { longitude_deg: 29.75 + t * t, speed: 2 * t };
  };
  const events = motion(model, 0, 40000);
  assert.deepEqual(events.map(([, , family, code]) => [family, code]),
    [[INGRESS, 12], [STATION, 0], [INGRESS, 1]]);
  for (const [index, root] of [10000, 20000, 30000].entries()) {
    assert(events[index][0] <= root && root <= events[index][1]);
    assert(events[index][1] - events[index][0] <= 100);
  }
});

test('wraps Pisces into Aries and owns an exact grid root once', () => {
  const model = tick => ({ longitude_deg: (360 + (tick - 20000) / 20000) % 360, speed: 1 });
  assert.deepEqual(motion(model, 0, 20000), []);
  assert.deepEqual(motion(model, 20000, 40000), [[20000, 20000, INGRESS, 0]]);
});

test('finds signed longitude peaks and the four latitude boundaries', () => {
  const year = 5000;
  const start = january1(year);
  const peak = 0.53125;
  const ascending = 0.625;
  const provider = (jd, id) => {
    const day = jd - start;
    const t = day - peak;
    const direction = id === 2 ? 1 : id === 3 ? -1 : 0;
    return {
      longitude_deg: (720 + (id === 2 ? 0 : 29 * id) + direction * Math.atan(t)) % 360,
      speed: direction / (1 + t * t),
      latitude_deg: id === 2 ? Math.sin((day - ascending) * Math.PI / 10) : id === 0 ? 0 : 1,
      distance_au: 1 + id,
    };
  };
  const rows = scanYear(provider, year, DAY / 8, { extended: true });
  const peaks = rows.filter(row => row[3] === SPEED_PEAK);
  assert.deepEqual(peaks.map(([, , body, , direction]) => [body, direction]), [[2, 0], [3, 1]]);
  for (const [lo, width, , , direction, speed] of peaks) {
    assert(lo <= peak * DAY && peak * DAY <= lo + width);
    assert(width <= 100);
    assert.equal(speed < 0, Boolean(direction));
  }
  const phases = rows.filter(row => row[2] === 2 && row[3] === LATITUDE_SYNOD).slice(0, 4);
  assert.deepEqual(phases.map(row => row[4]), [0, 1, 2, 3]);
  phases.forEach(([lo, width], i) => {
    const exact = (ascending + i * 5) * DAY;
    assert(lo <= exact && exact <= lo + width);
    assert(width <= 100);
  });
  const legacy = scanYear(provider, year, DAY / 8);
  assert.deepEqual(rows.filter(row => row[3] < SPEED_PEAK), legacy);
});
