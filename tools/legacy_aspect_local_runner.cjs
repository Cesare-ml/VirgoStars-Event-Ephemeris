/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-29): allow long but bounded orb-window searches.
 * Modification (2026-11-29): bind Swiss lookup to the selected ephemeris path.
 */
// Local development only. The caller supplies the original backend, licensed
// Swiss installation and data. No source or kernel is bundled or downloaded.
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const Module = require('node:module');

// The transformations below apply only to the specific inspected user script.
const LEGACY_SCRIPT_SHA256 = '333c2fa389d4edaf9c0f395a0f15cfc354e336494d08a44a1b757aa023fcaf03';
const MAX_FILE_BYTES = 64 * 1024 * 1024;

function replaceExactlyOnce(source, oldText, newText) {
  const parts = source.split(oldText);
  if (parts.length !== 2) throw new Error(`expected exactly one source pattern: ${oldText}`);
  return parts[0] + newText + parts[1];
}

function transformSource(source, year, scope) {
  if (!Number.isInteger(year) || year < 676 || year > 2200) throw new Error('year must be 676..2200');
  if (scope !== 'all' && scope !== 'chiron') throw new Error('scope must be all or chiron');
  let code = source.replace(/\r\n/g, '\n');
  const replace = (before, after) => { code = replaceExactlyOnce(code, before, after); };
  replace('const ANNO_INIZIO = "0000";', `const ANNO_INIZIO = "${String(year).padStart(4, '0')}";`);
  replace('const ANNO_FINE = "0001";', `const ANNO_FINE = "${String(year + 1).padStart(4, '0')}";`);
  const filter = scope === 'chiron' ? "if (elA !== 'Chiron' && elB !== 'Chiron') continue;\n          " : '';
  const permanent = "if ((elA === 'true Node' && elB === 'true Node Sud') || (elB === 'true Node' && elA === 'true Node Sud') || (elA === 'osc. Apogee' && elB === 'osc. Perigee') || (elB === 'osc. Apogee' && elA === 'osc. Perigee')) continue;";
  replace('var dataora = dataora_iter;', `${filter}${permanent}\n          var dataora = dataora_iter;`);
  if (scope === 'chiron') {
    replace('var elB = PIANETI[b];', "var elB = PIANETI[b];\n      if (elA !== 'Chiron' && elB !== 'Chiron') continue;");
  }
  replace('var dt_iter_m = moment(dataora);\n  do {',
    'var dt_iter_m = moment(dataora);\n  var guard = 0;\n  do {\n    if (++guard > 100000) throw new Error("Legacy window search exceeded 100000 steps: " + elA + " / " + elB + " / " + aspetto + " from " + occorrenza.dataora + " step " + tmp_offs_secondi);');
  replace('if(t==0){', 'if(listaAspetti[t].dataora === listaAspetti[0].dataora){');
  replace('if(t==listaAspetti.length-1){',
    'if(listaAspetti[t].dataora === listaAspetti[listaAspetti.length-1].dataora){');
  // The original end-boundary check occurs only in the multi-sample branch.
  // A pair with a single sample at the end also needs its exit extended.
  replace('aInit = aCurr;\n          aPrec = aCurr;',
    'aInit = aCurr;\n          aPrec = aCurr;\n          if(listaAspetti[t].dataora === listaAspetti[listaAspetti.length-1].dataora){\n            aPrec = getUltimaOccorrenzaDellAspettoCorrente(listaAspetti[t],TEMPO_OFFS);\n          }');
  return code;
}

function checkSwissResult(result, flags, swissSpeed, swissEphemeris) {
  if ((flags & swissSpeed) && (!result || result.error || !Number.isFinite(result.longitude)
      || !Number.isInteger(result.rflag) || !(result.rflag & swissEphemeris))) {
    throw new Error('Swiss position failed or fell back from the requested ephemeris');
  }
  return result;
}

function within(child, parent) {
  const relative = path.relative(parent, child);
  return relative === '' || (relative !== '..' && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative));
}

function parseArgs(args) {
  const values = {};
  for (let i = 0; i < args.length; i += 2) {
    const key = args[i];
    if (!['--backend', '--ephemeris', '--output', '--year', '--scope'].includes(key)
        || i + 1 >= args.length || Object.hasOwn(values, key)) throw new Error('invalid or duplicate option');
    values[key] = args[i + 1];
  }
  if (Object.keys(values).length !== 5 || !/^\d{4}$/.test(values['--year'])) throw new Error('all five options are required');
  const year = Number(values['--year']);
  if (year < 676 || year > 2200 || !['all', 'chiron'].includes(values['--scope'])) throw new Error('invalid year or scope');
  for (const key of ['--backend', '--ephemeris', '--output']) {
    if (!path.isAbsolute(values[key])) throw new Error(`${key} must be absolute`);
  }
  return { backend: values['--backend'], ephemeris: values['--ephemeris'],
    output: values['--output'], year, scope: values['--scope'] };
}

function sha256(bytes) { return crypto.createHash('sha256').update(bytes).digest('hex'); }

function configureEphemerisEnvironment(environment, ephemeris) {
  // Swiss gives SE_EPHE_PATH precedence over swe_set_ephe_path.
  environment.TZ = 'UTC';
  environment.ASTRODIENST_EPHE_PATH = ephemeris;
  environment.SE_EPHE_PATH = ephemeris;
}

function run(args) {
  const options = parseArgs(args);
  const backend = fs.realpathSync(options.backend);
  const ephemeris = fs.realpathSync(options.ephemeris);
  const sourcePath = path.join(backend, 'routines', 'calcolo-aspetti-per-db.js');
  const source = fs.readFileSync(sourcePath);
  if (sha256(source) !== LEGACY_SCRIPT_SHA256) throw new Error('unsupported legacy calculator SHA-256');
  const code = transformSource(source.toString('utf8'), options.year, options.scope);
  const parent = fs.realpathSync(path.dirname(options.output));
  const output = path.join(parent, path.basename(options.output));
  if (within(output, backend) || within(output, ephemeris)) throw new Error('output must be outside backend and ephemeris directories');
  // Exclusive mkdir prevents overwriting an existing file or another run.
  fs.mkdirSync(output);
  configureEphemerisEnvironment(process.env, ephemeris);
  process.chdir(output);

  const backendRequire = Module.createRequire(sourcePath);
  const swiss = backendRequire('swisseph');
  const calculate = swiss.swe_calc_ut;
  if (typeof calculate !== 'function' || !Number.isInteger(swiss.SEFLG_SPEED)
      || !Number.isInteger(swiss.SEFLG_SWIEPH)) throw new Error('unsupported Swiss binding');
  swiss.swe_calc_ut = function checked(jd, body, flags) {
    return checkSwissResult(calculate(jd, body, flags), flags, swiss.SEFLG_SPEED, swiss.SEFLG_SWIEPH);
  };
  const moduleInstance = new Module(sourcePath, module);
  moduleInstance.filename = sourcePath;
  moduleInstance.paths = Module._nodeModulePaths(path.dirname(sourcePath));
  moduleInstance._compile(code, sourcePath);

  const resultPath = path.join(output, 'out', 'y', '6', `tabella_aspetti_${String(options.year).padStart(4, '0')}.json`);
  const stat = fs.lstatSync(resultPath);
  if (!stat.isFile() || stat.isSymbolicLink() || stat.size > MAX_FILE_BYTES) throw new Error('invalid output file');
  const result = fs.readFileSync(resultPath);
  if (!Array.isArray(JSON.parse(result))) throw new Error('legacy output must be an array');
  const manifest = {
    kind: 'LOCAL_UNREVIEWED_CANDIDATES', year: options.year, scope: options.scope,
    source_sha256: LEGACY_SCRIPT_SHA256, source_output_sha256: sha256(result),
    source_output_bytes: result.length, node_version: process.version,
    swiss_engine_version: typeof swiss.swe_version === 'function' ? swiss.swe_version() : null,
    source_dependencies_and_kernels_pinned: false, coverage_certified: false,
    accuracy_verified: false, safe_to_import: false,
    limitations: 'Experimental boundary fix, six-hour sampling and UTC assumption; source dependencies and ephemerides need independent review.',
  };
  fs.writeFileSync(path.join(output, 'local-run-manifest.json'), `${JSON.stringify(manifest, null, 2)}\n`, { flag: 'wx' });
  process.stdout.write(`\n${JSON.stringify(manifest)}\n`);
}

if (require.main === module) {
  try { run(process.argv.slice(2)); } catch (error) { process.stderr.write(`local recovery failed: ${error.message}\n`); process.exitCode = 1; }
}

module.exports = { checkSwissResult, configureEphemerisEnvironment, parseArgs, replaceExactlyOnce, transformSource, within };
