// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
'use strict';
const { NativeReader } = require('./native/virgostars_events.node');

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
module.exports = { VirgoStarsEvents };
