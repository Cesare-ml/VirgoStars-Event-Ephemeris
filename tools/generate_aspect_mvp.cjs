/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const { createHash, randomUUID } = require('node:crypto');
const { availableParallelism } = require('node:os');
const { createRequire } = require('node:module');
const { fork } = require('node:child_process');
const { parseArgs } = require('node:util');
const { FIRST_YEAR, LAST_YEAR, MAX_MANIFEST, openReuse, yearLabel } = require('./tt_mvp_reuse.cjs');
const { BODIES, TARGETS, OPPOSITIONS, DAY, january1, scanYear, swissProvider } = require('./aspect_mvp_scan.cjs');

const FORMAT = 'VSE-TT01';
const MAX_ROWS = 50_000;
const MAX_SHARD = 512 * 1024;
const HEADER = 44;
const RECORD = 8;
const SHA = /^[a-f0-9]{64}$/;
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const json = value => Buffer.from(JSON.stringify(value, null, 2) + '\n');
const shardName = year => yearLabel(year) + '.vst';
const unreviewed = { accuracy_verified: false, coverage_certified: false, safe_to_import: false };

function readBounded(file, limit) {
  const fd = fs.openSync(file, 'r');
  try {
    const bytes = Buffer.alloc(limit + 1);
    let size = 0;
    while (size < bytes.length) {
      const read = fs.readSync(fd, bytes, size, bytes.length - size, null);
      if (!read) break;
      size += read;
    }
    if (size > limit) throw new Error(`file too large: ${file}`);
    return bytes.subarray(0, size);
  } finally {
    fs.closeSync(fd);
  }
}

function writeOnce(file, bytes) {
  // Publish only a fully written file, with an atomic no-overwrite operation.
  const temporary = file + '.' + randomUUID() + '.tmp';
  fs.writeFileSync(temporary, bytes, { flag: 'wx', flush: true });
  try {
    fs.linkSync(temporary, file);
  } finally {
    fs.unlinkSync(temporary);
  }
}

function retainOrWrite(file, bytes, limit) {
  try {
    writeOnce(file, bytes);
  } catch (error) {
    if (error.code !== 'EEXIST') throw error;
    if (!readBounded(file, limit).equals(bytes)) throw new Error(`existing ${file} has different contents`);
  }
}

function makeShard(year, rows, runSha) {
  if (rows.length === 0 || rows.length > MAX_ROWS) throw new Error(`unexpected row count for ${year}`);
  const records = Buffer.alloc(rows.length * RECORD);
  rows.forEach(({ start, width, a, b, code }, index) => {
    const offset = index * RECORD;
    records.writeUInt32LE(start, offset);
    records[offset + 4] = width;
    records[offset + 5] = a;
    records[offset + 6] = b;
    records[offset + 7] = code;
  });
  const header = Buffer.alloc(HEADER);
  header.write(FORMAT, 0, 'ascii');
  Buffer.from(runSha, 'hex').copy(header, 8);
  header.writeInt16LE(year, 40);
  header.writeUInt16LE(rows.length, 42);
  return Buffer.concat([header, zlib.gzipSync(records, { level: 6 })]);
}

function checkShard(bytes, year, runSha) {
  if (bytes.length <= HEADER || bytes.toString('ascii', 0, 8) !== FORMAT
      || bytes.toString('hex', 8, 40) !== runSha || bytes.readInt16LE(40) !== year) {
    throw new Error(`invalid checkpoint for year ${year}`);
  }
  const count = bytes.readUInt16LE(42);
  if (count === 0 || count > MAX_ROWS
      || zlib.gunzipSync(bytes.subarray(HEADER), { maxOutputLength: count * RECORD }).length !== count * RECORD) {
    throw new Error(`invalid checkpoint count for year ${year}`);
  }
  return count;
}

function inspectShard(file, year, runSha) {
  const bytes = readBounded(file, MAX_SHARD);
  return { year, sha256: sha(bytes), count: checkShard(bytes, year, runSha) };
}

function loadSwiss(backend) {
  const backendRequire = createRequire(backend);
  const entry = fs.realpathSync(backendRequire.resolve('swisseph'));
  const swiss = backendRequire('swisseph');
  const dir = path.dirname(path.dirname(entry));
  const addons = Object.keys(require.cache).filter(file =>
    file.startsWith(dir + path.sep) && file.endsWith('.node'));
  if (addons.length !== 1) throw new Error('could not identify the loaded Swiss native addon');
  return {
    swiss,
    fingerprint: {
      engine: 'Swiss Ephemeris',
      version: swiss.swe_version(),
      addon_sha256: sha(readBounded(addons[0], 24 * 1024 * 1024)),
      wrapper_sha256: sha(readBounded(entry, 1024 * 1024)),
    },
  };
}

async function fileDigest(file) {
  const hash = createHash('sha256');
  for await (const chunk of fs.createReadStream(file)) hash.update(chunk);
  return hash.digest('hex');
}

function integer(text, min, max, name) {
  const number = Number(text);
  if (!/^-?\d+$/.test(text) || !Number.isInteger(number) || number < min || number > max) {
    throw new Error(`invalid ${name}`);
  }
  return number;
}

function argumentsFor(args) {
  const { values } = parseArgs({ args, options: {
    backend: { type: 'string' }, kernel: { type: 'string' }, 'kernel-sha256': { type: 'string' },
    'output-dir': { type: 'string' }, 'start-year': { type: 'string', default: '0' },
    'end-year': { type: 'string', default: '2200' }, 'step-hours': { type: 'string', default: '3' },
    jobs: { type: 'string', default: String(Math.min(4, availableParallelism())) },
    'reuse-dir': { type: 'string' }, 'reuse-sha256': { type: 'string' },
    help: { type: 'boolean' },
  }});
  if (values.help) return null;
  for (const key of ['backend', 'kernel', 'output-dir']) {
    if (!values[key] || !path.isAbsolute(values[key])) throw new Error(`--${key} requires an absolute path`);
  }
  if (!SHA.test(values['kernel-sha256'] ?? '') || path.basename(values.kernel).toLowerCase() !== 'de441.eph') {
    throw new Error('provide the SHA-256 of the classic de441.eph file');
  }
  const first = integer(values['start-year'], FIRST_YEAR, LAST_YEAR, 'start year');
  const last = integer(values['end-year'], first, LAST_YEAR, 'end year');
  if (!['3', '1.5'].includes(values['step-hours'])) throw new Error('--step-hours must be 3 or 1.5');
  return { ...values, first, last, step: DAY * Number(values['step-hours']) / 24,
    jobs: integer(values.jobs, 1, 16, 'jobs') };
}

function generateYears(task, progress) {
  // The Swiss library has process-global settings. Each worker uses a
  // separate process and resolves the installed addon from the same package.
  const dir = path.dirname(task.kernel);
  process.env.SE_EPHE_PATH = dir;
  const { swiss, fingerprint } = loadSwiss(task.backend);
  if (JSON.stringify(fingerprint) !== JSON.stringify(task.fingerprint)) {
    throw new Error('Swiss installation changed before the scan');
  }
  swiss.swe_set_ephe_path(dir);
  swiss.swe_set_jpl_file(path.basename(task.kernel));
  const provider = swissProvider(swiss);
  for (const year of task.years) {
    const rows = scanYear(provider, year, task.step);
    const file = path.join(task.output, shardName(year));
    retainOrWrite(file, makeShard(year, rows, task.runSha), MAX_SHARD);
    progress({ year, count: rows.length });
  }
}

async function runWorkers(task, years, jobs, progress) {
  const groups = Array.from({ length: Math.min(years.length, jobs) }, () => []);
  years.forEach((year, index) => groups[index % groups.length].push(year));
  const children = [];
  const workers = groups.map(group => new Promise((resolve, reject) => {
    const child = fork(__filename, ['--worker'], { stdio: ['ignore', 'inherit', 'inherit', 'ipc'] });
    children.push(child);
    child.on('message', progress);
    child.once('error', reject);
    child.once('exit', (code, signal) =>
      code === 0 ? resolve() : reject(new Error(`scan worker stopped (${signal || code})`)));
    child.send({ ...task, years: group });
  }));
  try {
    await Promise.all(workers);
  } catch (error) {
    for (const child of children) if (child.exitCode === null && child.signalCode === null) child.kill();
    await Promise.allSettled(workers);
    throw error;
  }
}

async function main(args) {
  const cli = argumentsFor(args);
  if (cli === null) {
    console.log('node tools/generate_aspect_mvp.cjs --backend ABS_PACKAGE_JSON --kernel ABS_DE441_EPH --kernel-sha256 HEX --output-dir ABS_DIRECTORY [--jobs 4] [--start-year=-5000] [--end-year 5000] [--step-hours 3|1.5] [--reuse-dir DIRECTORY --reuse-sha256 HEX]');
    return;
  }
  const backend = fs.realpathSync(cli.backend);
  const kernel = fs.realpathSync(cli.kernel);
  if (await fileDigest(kernel) !== cli['kernel-sha256']) throw new Error('ephemeris file SHA-256 mismatch');
  const { fingerprint } = loadSwiss(backend);
  const run = {
    format: FORMAT, time_scale: 'TT', start_year: cli.first, end_year: cli.last,
    step_centiseconds: cli.step, bodies: BODIES, targets_degrees: TARGETS,
    continuous_oppositions: OPPOSITIONS, ...unreviewed,
    provider: {
      ...fingerprint, kernel_sha256: cli['kernel-sha256'],
      frame: 'Swiss apparent geocentric ecliptic of date for physical bodies; Swiss osculating lunar points',
      kernel_use_independently_traced: false,
    },
    runtime: { node: process.version, zlib: process.versions.zlib, platform: process.platform, arch: process.arch },
    generator_sha256: Object.fromEntries(
      ['generate_aspect_mvp.cjs', 'aspect_mvp_scan.cjs', 'probe_outer_virgostars.cjs', 'tt_mvp_reuse.cjs']
        .map(name => [name, sha(fs.readFileSync(path.join(__dirname, name)))])),
  };
  const reuse = openReuse(cli, run, readBounded, 'generate_aspect_mvp.cjs');
  fs.mkdirSync(cli['output-dir'], { recursive: true });
  const output = fs.realpathSync(cli['output-dir']);
  const runBytes = json(run);
  const runSha = sha(runBytes);
  retainOrWrite(path.join(output, 'run.json'), runBytes, 16 * 1024);
  const years = Array.from({ length: cli.last - cli.first + 1 }, (_, index) => cli.first + index);
  let reused = 0;
  const missing = years.filter(year => {
    const filename = shardName(year);
    const file = path.join(output, filename);
    if (fs.existsSync(file)) {
      inspectShard(file, year, runSha);
      return false;
    }
    const source = reuse?.read(year, filename, MAX_SHARD);
    if (!source) return true;
    if (checkShard(source.bytes, year, reuse.runSha) !== source.count) {
      throw new Error(`reusable aspect count mismatch for year ${year}`);
    }
    Buffer.from(runSha, 'hex').copy(source.bytes, 8);
    retainOrWrite(file, source.bytes, MAX_SHARD);
    reused++;
    return false;
  });
  if (reused) console.log(`Reused ${reused} authenticated aspect years.`);
  let done = years.length - missing.length;
  console.log(`TT scan ${cli.first}–${cli.last}. ${done}/${years.length} annual files already present.`);
  if (missing.length) {
    await runWorkers({ backend, kernel, output, fingerprint, runSha, step: cli.step }, missing, cli.jobs,
      ({ year, count }) => {
        done++;
        if (done === years.length || done % 10 === 0 || years.length <= 10) {
          console.log(`${done}/${years.length}: ${year} (${count} samples to review)`);
        }
      });
  }
  const manifest = {
    format: FORMAT, run_sha256: runSha,
    years: years.map(year => inspectShard(path.join(output, shardName(year)), year, runSha)),
  };
  const bytes = json(manifest);
  retainOrWrite(path.join(output, 'manifest.json'), bytes, MAX_MANIFEST);
  console.log(`Saved ${manifest.years.reduce((total, entry) => total + entry.count, 0)} records. Manifest SHA-256: ${sha(bytes)}`);
}

if (require.main === module) {
  const fail = error => { console.error(error.message); process.exitCode = 1; };
  if (process.argv[2] === '--worker' && process.send) {
    process.once('message', task => {
      try {
        generateYears(task, progress => process.send(progress));
      } catch (error) {
        fail(error);
      } finally {
        process.disconnect();
      }
    });
  } else {
    main(process.argv.slice(2)).catch(fail);
  }
}
