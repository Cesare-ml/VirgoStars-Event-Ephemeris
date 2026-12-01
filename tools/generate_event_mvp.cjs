/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
'use strict';

const { fork } = require('node:child_process');
const { createHash, randomUUID } = require('node:crypto');
const fs = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const { parseArgs } = require('node:util');
const { gunzipSync, gzipSync } = require('node:zlib');
const { FIRST_YEAR, LAST_YEAR, MAX_MANIFEST, openReuse, yearLabel } = require('./tt_mvp_reuse.cjs');
const { DAY, swissProvider } = require('./aspect_mvp_scan.cjs');
const { PAD_YEARS, LATITUDE_PAD_YEARS, scanYear } = require('./event_mvp_scan.cjs');

const FORMAT = 'VSE-TE01-raw';
const EXTENDED = 'VSE-TE02-raw';
const MAX_BYTES = 512 * 1024;
const SHA = /^[a-f0-9]{64}$/;
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const json = value => Buffer.from(JSON.stringify(value) + '\n');

function bounded(file, limit) {
  const fd = fs.openSync(file, 'r');
  try {
    const size = fs.fstatSync(fd).size;
    if (size <= 0 || size > limit) throw new Error('invalid size for ' + file);
    const bytes = fs.readFileSync(fd);
    if (bytes.length !== size) throw new Error('file changed while reading ' + file);
    return bytes;
  } finally {
    fs.closeSync(fd);
  }
}

function writeOnce(file, bytes, limit = MAX_BYTES) {
  const partial = file + '.' + randomUUID() + '.tmp';
  fs.writeFileSync(partial, bytes, { flag: 'wx', flush: true });
  try {
    fs.linkSync(partial, file);
  } catch (error) {
    if (error.code !== 'EEXIST') throw error;
    if (!bounded(file, limit).equals(bytes)) throw new Error('existing file differs: ' + file);
  } finally {
    fs.unlinkSync(partial);
  }
}

async function fileDigest(file) {
  const hash = createHash('sha256');
  for await (const chunk of fs.createReadStream(file)) hash.update(chunk);
  return hash.digest('hex');
}

function openSwiss(backend) {
  const load = createRequire(backend);
  const entry = fs.realpathSync(load.resolve('swisseph'));
  const swiss = load('swisseph');
  const dir = path.dirname(path.dirname(entry)) + path.sep;
  const addons = Object.keys(require.cache).filter(file => file.startsWith(dir) && file.endsWith('.node'));
  if (addons.length !== 1) throw new Error('could not identify the loaded Swiss native addon');
  return {
    swiss,
    provider: {
      engine: 'Swiss Ephemeris',
      version: swiss.swe_version(),
      addon_sha256: sha(bounded(addons[0], 24 * 1024 * 1024)),
      wrapper_sha256: sha(bounded(entry, 1024 * 1024)),
    },
  };
}

function shardName(year) {
  return yearLabel(year) + '.json.gz';
}

function decodeShard(bytes, year, runSha, format) {
  const part = JSON.parse(gunzipSync(bytes, { maxOutputLength: MAX_BYTES }));
  if (part.format !== format || part.year !== year || part.run_sha256 !== runSha
      || !Array.isArray(part.rows) || part.rows.length < 1 || part.rows.length > 10_000) {
    throw new Error('invalid annual checkpoint: ' + year);
  }
  return part;
}

function inspectShard(file, year, runSha, format) {
  const bytes = bounded(file, MAX_BYTES);
  return { year, sha256: sha(bytes), count: decodeShard(bytes, year, runSha, format).rows.length };
}

function latitudeOnly(year, first, last) {
  return year < first - PAD_YEARS || year > last + PAD_YEARS;
}

function generate(task, progress) {
  const dir = path.dirname(task.kernel);
  process.env.SE_EPHE_PATH = dir;
  const { swiss, provider } = openSwiss(task.backend);
  if (JSON.stringify(provider) !== JSON.stringify(task.provider)) {
    throw new Error('Swiss installation changed before the scan');
  }
  swiss.swe_set_ephe_path(dir);
  swiss.swe_set_jpl_file(path.basename(task.kernel));
  const position = swissProvider(swiss);
  for (const year of task.years) {
    const extended = task.format === EXTENDED;
    const rows = scanYear(position, year, task.step, {
      extended, latitudeOnly: latitudeOnly(year, task.first, task.last),
    });
    const part = { format: task.format, year, run_sha256: task.runSha, rows };
    writeOnce(path.join(task.output, shardName(year)), gzipSync(json(part)));
    progress(year);
  }
}

async function runWorkers(task, missing, jobs, progress) {
  const groups = Array.from({ length: Math.min(missing.length, jobs) }, () => []);
  missing.forEach((year, index) => groups[index % groups.length].push(year));
  const children = [];
  const workers = groups.map(years => new Promise((resolve, reject) => {
    const child = fork(__filename, ['--worker'], { stdio: ['ignore', 'inherit', 'inherit', 'ipc'] });
    children.push(child);
    child.once('error', reject);
    child.once('exit', (code, signal) =>
      code === 0 ? resolve() : reject(new Error('worker stopped: ' + (signal || code))));
    child.on('message', progress);
    child.send({ ...task, years });
  }));
  try {
    await Promise.all(workers);
  } catch (error) {
    for (const child of children) if (child.exitCode === null && child.signalCode === null) child.kill();
    await Promise.allSettled(workers);
    throw error;
  }
}

function options(args) {
  const { values } = parseArgs({ args, options: {
    backend: { type: 'string' }, kernel: { type: 'string' },
    'kernel-sha256': { type: 'string' }, 'output-dir': { type: 'string' },
    'start-year': { type: 'string', default: '0' }, 'end-year': { type: 'string', default: '2200' },
    'extended': { type: 'boolean' },
    'reuse-dir': { type: 'string' }, 'reuse-sha256': { type: 'string' },
    'step-hours': { type: 'string', default: '1.5' }, jobs: { type: 'string', default: '4' },
  } });
  for (const name of ['backend', 'kernel', 'output-dir']) {
    if (!path.isAbsolute(values[name] || '')) throw new Error('--' + name + ' requires an absolute path');
  }
  const integers = ['start-year', 'end-year', 'jobs'].map(name => {
    if (!/^-?\d+$/.test(values[name])) throw new Error('invalid --' + name);
    return Number(values[name]);
  });
  const [first, last, jobs] = integers;
  const step = { '3': DAY / 8, '1.5': DAY / 16, '0.75': DAY / 32, '0.375': DAY / 64 }[values['step-hours']];
  if (!SHA.test(values['kernel-sha256'] || '') || path.basename(values.kernel).toLowerCase() !== 'de441.eph'
      || !(FIRST_YEAR <= first && first <= last && last <= LAST_YEAR && 1 <= jobs && jobs <= 16) || !step) {
    throw new Error('invalid kernel identity, range, grid or job count');
  }
  return { ...values, first, last, step, jobs };
}

async function main(args) {
  const cli = options(args);
  const backend = fs.realpathSync(cli.backend);
  const kernel = fs.realpathSync(cli.kernel);
  const kernelHash = await fileDigest(kernel);
  if (kernelHash !== cli['kernel-sha256']) throw new Error('ephemeris file SHA-256 mismatch');
  const { provider } = openSwiss(backend);
  const extended = cli.extended || cli.first < 0 || cli.last > 2200;
  const format = extended ? EXTENDED : FORMAT;
  const pad = extended ? LATITUDE_PAD_YEARS : PAD_YEARS;
  const run = {
    format, time_scale: 'TT', start_year: cli.first, end_year: cli.last,
    pad_years: pad, step_centiseconds: cli.step,
    provider: { ...provider, kernel_sha256: kernelHash },
    runtime: { node: process.version, zlib: process.versions.zlib, platform: process.platform, arch: process.arch },
    generator_sha256: Object.fromEntries(
      ['generate_event_mvp.cjs', 'event_mvp_scan.cjs', 'aspect_mvp_scan.cjs', 'probe_outer_virgostars.cjs', 'tt_mvp_reuse.cjs']
        .map(name => [name, sha(bounded(path.join(__dirname, name), MAX_BYTES))])),
  };
  const reuse = openReuse(cli, run, bounded, 'generate_event_mvp.cjs');
  const output = cli['output-dir'];
  fs.mkdirSync(output, { recursive: true });
  const runBytes = json(run);
  const runSha = sha(runBytes);
  writeOnce(path.join(output, 'run.json'), runBytes);
  const years = Array.from({ length: cli.last - cli.first + 1 + 2 * pad },
    (_, index) => cli.first - pad + index);
  let reused = 0;
  const missing = years.filter(year => {
    const filename = shardName(year);
    const file = path.join(output, filename);
    if (fs.existsSync(file)) {
      inspectShard(file, year, runSha, format);
      return false;
    }
    if (!reuse || latitudeOnly(year, cli.first, cli.last)
        !== latitudeOnly(year, reuse.run.start_year, reuse.run.end_year)) return true;
    const source = reuse.read(year, filename, MAX_BYTES);
    if (!source) return true;
    const part = decodeShard(source.bytes, year, reuse.runSha, format);
    if (part.rows.length !== source.count) throw new Error('reusable event count mismatch: ' + year);
    part.run_sha256 = runSha;
    writeOnce(file, gzipSync(json(part)));
    reused++;
    return false;
  });
  if (reused) console.log('Reused ' + reused + ' authenticated event years.');
  let done = years.length - missing.length;
  console.log('TT event scan, ' + done + '/' + years.length + ' checkpoint years already present.');
  if (missing.length) {
    await runWorkers({ backend, kernel, output, provider, runSha, format, step: cli.step, first: cli.first, last: cli.last }, missing, cli.jobs, year => {
      done++;
      if (done === years.length || done % 100 === 0) console.log(done + '/' + years.length + ' saved, latest year ' + year);
    });
  }
  const manifest = {
    format, run_sha256: runSha,
    years: years.map(year => inspectShard(path.join(output, shardName(year)), year, runSha, format)),
  };
  const bytes = json(manifest);
  writeOnce(path.join(output, 'manifest.json'), bytes, MAX_MANIFEST);
  console.log('Manifest SHA-256: ' + sha(bytes));
}

function fail(error) {
  console.error(error.message);
  process.exitCode = 1;
}

if (process.argv[2] === '--worker') {
  process.once('message', task => {
    try {
      generate(task, year => process.send(year));
    } catch (error) {
      fail(error);
    } finally {
      process.disconnect();
    }
  });
} else {
  main(process.argv.slice(2)).catch(fail);
}
