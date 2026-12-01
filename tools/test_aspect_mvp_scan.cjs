/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const assert = require('node:assert/strict');
const { test } = require('node:test');
const { DAY, january1, scanSegment, swissProvider } = require('./aspect_mvp_scan.cjs');

function scan(at, left, right) {
  const rows = [];
  scanSegment(left, right, at(left), at(right), at, (...row) => rows.push(row));
  return rows;
}

test('calendar spans year 0000, Gregorian centuries and the end of 2200', () => {
  assert.equal(january1(0), 1721059.5);
  assert.equal(january1(1) - january1(0), 366);
  assert.equal(january1(1901) - january1(1900), 365);
  assert.equal(january1(2001) - january1(2000), 366);
  assert.equal(january1(2201), 2524958.5);
});

test('exact boundary belongs to its right segment and a longitude wrap is not a conjunction', () => {
  const at = tick => ({ angle: (tick - 1000) / 1000, speed: DAY / 1000 });
  assert.deepEqual(scan(at, 0, 1000), []);
  assert.deepEqual(scan(at, 1000, 2000), [[1000, 1000, 0, 0]]);
  const wrap = tick => ({ angle: tick < 1000 ? 179 + tick / 1000 : -181 + tick / 1000, speed: DAY / 1000 });
  assert.deepEqual(scan(wrap, 0, 2000), [[1000, 1000, 4, 0]]);
});

test('resolving a reversal detects two crossings and keeps a numerical tangency separate', () => {
  const at = (tick, level) => ({
    angle: ((tick - 1000) / 1000) ** 2 + level, speed: DAY * 2 * (tick - 1000) / 1e6,
  });
  const rows = scan(tick => at(tick, -0.25), 0, 2000);
  assert.deepEqual(rows, [[500, 500, 0, 0], [1500, 1500, 0, 0]]);
  assert.deepEqual(scan(tick => at(tick, 0), 0, 2000), [[1000, 1000, 0, 16]]);
});

test('position calls fail if Swiss falls back or drops the requested speed flag', () => {
  const fake = {
    SEFLG_JPLEPH: 1, SEFLG_SPEED: 256, SE_SUN: 0, SE_MOON: 1, SE_MERCURY: 2, SE_VENUS: 3,
    SE_MARS: 4, SE_JUPITER: 5, SE_SATURN: 6, SE_URANUS: 7, SE_NEPTUNE: 8, SE_PLUTO: 9,
    SE_TRUE_NODE: 11, SE_OSCU_APOG: 13,
  };
  for (const rflag of [258, 1, 257]) {
    fake.swe_calc = () => ({ rflag, longitude: 0, latitude: 0, distance: 1, longitudeSpeed: 1 });
    const position = swissProvider(fake);
    if (rflag === 257) assert.equal(position(1721059.5, 0).longitude_deg, 0);
    else assert.throws(() => position(1721059.5, 0), /unusable JPL/);
  }
});
