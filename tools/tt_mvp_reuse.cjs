/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { isDeepStrictEqual } = require('node:util');

const FIRST_YEAR = -5000;
const LAST_YEAR = 5000;
const MAX_MANIFEST = 2 * 1024 * 1024;
const SHA = /^[a-f0-9]{64}$/;
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const yearLabel = year => (year < 0 ? '-' : '') + String(Math.abs(year)).padStart(4, '0');

function readPinned(file, digest, limit, read) {
  if (typeof digest !== 'string' || !SHA.test(digest)) throw new Error('invalid reusable SHA-256');
  const bytes = read(file, limit);
  if (sha(bytes) !== digest) throw new Error('reusable input changed: ' + file);
  return bytes;
}

function scanIdentity(run, generator) {
  const identity = structuredClone(run);
  delete identity.start_year;
  delete identity.end_year;
  delete identity.reused_manifest_sha256;
  // The range and checkpoint writer can change without changing the annual scan.
  delete identity.generator_sha256[generator];
  delete identity.generator_sha256['tt_mvp_reuse.cjs'];
  return identity;
}

function openReuse(cli, run, read, generator) {
  const directory = cli['reuse-dir'];
  const digest = cli['reuse-sha256'];
  if (directory === undefined && digest === undefined) return null;
  if (!path.isAbsolute(directory || '') || !SHA.test(digest || '')) {
    throw new Error('provide an absolute --reuse-dir and its --reuse-sha256');
  }
  const root = fs.realpathSync(directory);
  const manifest = JSON.parse(readPinned(path.join(root, 'manifest.json'), digest, MAX_MANIFEST, read));
  const source = JSON.parse(readPinned(path.join(root, 'run.json'), manifest.run_sha256, 16 * 1024, read));
  if (manifest.format !== run.format || !isDeepStrictEqual(scanIdentity(source, generator), scanIdentity(run, generator))) {
    throw new Error('reusable scan has a different format, cadence, kernel, runtime or algorithm');
  }
  if (![source.start_year, source.end_year].every(Number.isInteger)
      || !(FIRST_YEAR <= source.start_year && source.start_year <= source.end_year && source.end_year <= LAST_YEAR)) {
    throw new Error('invalid reusable year range');
  }
  const first = source.start_year - (source.pad_years ?? 0);
  const last = source.end_year + (source.pad_years ?? 0);
  if (!Array.isArray(manifest.years) || manifest.years.length !== last - first + 1
      || manifest.years.some((entry, i) => entry?.year !== first + i || !Number.isInteger(entry.count)
        || entry.count <= 0 || !SHA.test(entry.sha256 || ''))) {
    throw new Error('invalid reusable annual manifest');
  }
  const entries = new Map(manifest.years.map(entry => [entry.year, entry]));
  run.reused_manifest_sha256 = digest;
  return {
    run: source,
    runSha: manifest.run_sha256,
    read(year, filename, limit) {
      const entry = entries.get(year);
      if (!entry) return null;
      const bytes = readPinned(path.join(root, filename), entry.sha256, limit, read);
      return { bytes, count: entry.count };
    },
  };
}

module.exports = { FIRST_YEAR, LAST_YEAR, MAX_MANIFEST, openReuse, yearLabel };
