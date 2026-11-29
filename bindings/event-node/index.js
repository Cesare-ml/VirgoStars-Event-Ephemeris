// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
'use strict';
const { NativeReader, NativeAspectReader } = require('./native/virgostars_events.node');

class VirgoStarsEvents {
  #reader;
  constructor(path, expectedSha256) {
    if (typeof path !== 'string' || !path) throw new TypeError('path must be a nonempty string');
    if (typeof expectedSha256 !== 'string' || !/^[0-9a-fA-F]{64}$/.test(expectedSha256)) {
      throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
    }
    this.#reader = new NativeReader(path, expectedSha256.toLowerCase());
  }
  getSynodsAtMicros(instant) {
    if (!this.#reader) throw new Error('reader is closed');
    if (typeof instant !== 'bigint') throw new TypeError('instant must be a bigint of POSIX UTC microseconds');
    return JSON.parse(this.#reader.getSynodsAtUs(instant.toString()));
  }
  close() { this.#reader = null; }
}
const ASPECTS = ['conjunction', 'sextile', 'square', 'trine', 'opposition'];
const MIN_I64 = -(2n ** 63n);
const MAX_I64 = 2n ** 63n - 1n;
const cmpText = (a, b) => Buffer.compare(Buffer.from(a, 'utf8'), Buffer.from(b, 'utf8'));

/** One caller-supplied recorded aspect file; no scientific coverage is certified. */
class LegacyAspectArchive {
  #reader;
  #sha256;
  constructor(path, expectedSha256, options) {
    if (typeof path !== 'string' || !path) throw new TypeError('path must be a nonempty string');
    if (typeof expectedSha256 !== 'string' || !/^[0-9a-fA-F]{64}$/.test(expectedSha256)) {
      throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
    }
    if (!options || options.assumeUtcPosix !== true) throw new TypeError('explicit assumeUtcPosix: true is required');
    this.#sha256 = expectedSha256.toLowerCase();
    this.#reader = new NativeAspectReader(path, this.#sha256, true);
  }
  getAspectsBetweenMicros(start, end, options = {}) {
    if (!this.#reader) throw new Error('reader is closed');
    if (typeof start !== 'bigint' || typeof end !== 'bigint') throw new TypeError('bounds must be bigint microseconds');
    if (start < MIN_I64 || end > MAX_I64 || start >= end) throw new RangeError('invalid i64 half-open interval');
    if (!options || typeof options !== 'object') throw new TypeError('options must be an object');
    const { bodyA, bodyB, aspect } = options;
    if ((bodyA === undefined) !== (bodyB === undefined)) throw new TypeError('supply both bodies or neither');
    if (bodyA !== undefined && (typeof bodyA !== 'string' || typeof bodyB !== 'string' ||
        !bodyA || !bodyB || bodyA.trim() !== bodyA || bodyB.trim() !== bodyB || bodyA === bodyB)) {
      throw new TypeError('body names must be distinct nonempty strings');
    }
    if (aspect !== undefined && !ASPECTS.includes(aspect)) throw new TypeError('unknown aspect type');
    const result = JSON.parse(this.#reader.betweenUs(start.toString(), end.toString(), bodyA, bodyB, aspect));
    if (!result || result.sha256 !== this.#sha256 || result.coverage_reviewed !== false ||
        result.time_interpretation !== 'assumed_utc_posix' || !Array.isArray(result.events) || result.events.length > 10000) {
      throw new Error('invalid native aspect response or coverage metadata');
    }
    const pair = bodyA === undefined ? null : [bodyA, bodyB].sort(cmpText);
    let previous = null;
    for (const event of result.events) {
      if (!event || typeof event.timestamp_us !== 'string' || !/^-?(0|[1-9][0-9]*)$/.test(event.timestamp_us) ||
          typeof event.body_a !== 'string' || typeof event.body_b !== 'string' || cmpText(event.body_a, event.body_b) >= 0 ||
          !ASPECTS.includes(event.aspect) || !Number.isSafeInteger(event.source_row) || event.source_row < 0 ||
          !Number.isSafeInteger(event.source_occurrence) || event.source_occurrence < 0) throw new Error('invalid native aspect event');
      const timestamp = BigInt(event.timestamp_us);
      if (timestamp.toString() !== event.timestamp_us || timestamp < start || timestamp >= end ||
          (pair && (event.body_a !== pair[0] || event.body_b !== pair[1])) ||
          (aspect !== undefined && event.aspect !== aspect)) throw new Error('native aspect event violates query');
      const key = [timestamp, event.body_a, event.body_b, ASPECTS.indexOf(event.aspect)];
      if (previous) {
        const order = key[0] < previous[0] ? -1 : key[0] > previous[0] ? 1 :
          cmpText(key[1], previous[1]) || cmpText(key[2], previous[2]) || key[3] - previous[3];
        if (order <= 0) throw new Error('native aspect events are duplicated or out of time order');
      }
      previous = key;
    }
    return result;
  }
  close() { this.#reader = null; }
}
module.exports = { VirgoStarsEvents, LegacyAspectArchive };
