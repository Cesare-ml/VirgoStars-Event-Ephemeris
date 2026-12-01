/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const { INGRESS, STATION, scanMotion } = require('./event_mvp_scan.cjs');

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
