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
const JD_ZERO_YEAR = -4713;
// Exact LF and CRLF hashes of the two reviewed position samplers. The repair
// changes only samples at JD zero, well inside the year even with the motion stencil.
const BEFORE_JD_ZERO_FIX = new Set([
  'ffe2717bc7cc2dee2bf1ee6ec130e7591d77338ba887c2fcda774044566fa70e',
  '98a1ee65595e02a85d2b3373b82384bfa3f877c42bb2772db21ee9cbea29d31b',
]);
const AFTER_JD_ZERO_FIX = new Set([
  '84e219eaa778254a91c54e50233f016510b2611130176ea2e6cad239fb7484db',
  'bddb22b105f649c5e1b03724f8f46dc8a647464213910f68e4e43f546cbd1079',
]);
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
  const sourceIdentity = scanIdentity(source, generator);
  const targetIdentity = scanIdentity(run, generator);
  const positionScanner = 'aspect_mvp_scan.cjs';
  const repaired = BEFORE_JD_ZERO_FIX.has(sourceIdentity.generator_sha256[positionScanner])
    && AFTER_JD_ZERO_FIX.has(targetIdentity.generator_sha256[positionScanner]);
  if (repaired) sourceIdentity.generator_sha256[positionScanner] = targetIdentity.generator_sha256[positionScanner];
  if (manifest.format !== run.format || !isDeepStrictEqual(sourceIdentity, targetIdentity)) {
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
      if (repaired && year === JD_ZERO_YEAR) return null;
      const entry = entries.get(year);
      if (!entry) return null;
      const bytes = readPinned(path.join(root, filename), entry.sha256, limit, read);
      return { bytes, count: entry.count };
    },
  };
}

module.exports = { FIRST_YEAR, LAST_YEAR, MAX_MANIFEST, openReuse, yearLabel };
