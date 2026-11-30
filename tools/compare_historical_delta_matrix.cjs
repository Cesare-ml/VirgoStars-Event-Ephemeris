/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Offline diagnostic only; the user supplies a separately installed binding. */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {createRequire} = require('node:module');
const REFERENCE_SHA = '9941a819e14baf34a7ae0d1d6d6a6af89555611ab9603855067dca2ce45422bc';
const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];

function parseLabel(label) {
  const m = /^(b0001|\d{4})-([A-Z][a-z]{2})-(\d\d) (\d\d):(\d\d):(\d\d)\.000$/.exec(label);
  if (!m) throw Error('invalid reference timestamp');
  const year = m[1] === 'b0001' ? 0 : Number(m[1]);
  const month = MONTHS.indexOf(m[2]) + 1, day = Number(m[3]);
  const hour = Number(m[4]), minute = Number(m[5]), second = Number(m[6]);
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  const lengths = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  if (!month || day < 1 || day > lengths[month - 1] || hour > 23 || minute > 59 || second > 59) throw Error('invalid calendar date');
  return {year, month, day, decimalHour: hour + minute / 60 + second / 3600};
}

function compare(swiss, report) {
  if (report.kind !== 'SELECTED_REFERENCES_AND_BRACKET_NOT_FULL_VALIDATION' || report.coverage_certified !== false ||
      report.accuracy_verified !== false || !Array.isArray(report.samples) || report.samples.length !== 90) throw Error('invalid reference report');
  const samples = report.samples.map(item => {
    const time = parseLabel(item.label_ut_assumed);
    if (time.year !== item.year || !Number.isFinite(item.tdb_minus_ut_seconds) || !Number.isFinite(item.residual_arcsec)) throw Error('invalid sample');
    const jd = swiss.swe_julday(time.year, time.month, time.day, time.decimalHour, swiss.SE_GREG_CAL);
    const delta = swiss.swe_deltat(jd)?.delta * 86400;
    if (!Number.isFinite(jd) || !Number.isFinite(delta)) throw Error('invalid local Delta T');
    return {year: time.year, partner: item.partner, aspect: item.aspect, label: item.label_ut_assumed,
      horizons_tdb_minus_ut_seconds: item.tdb_minus_ut_seconds, swiss_tt_minus_ut_seconds: delta,
      horizons_minus_swiss_seconds: item.tdb_minus_ut_seconds - delta, residual_arcsec: item.residual_arcsec};
  });
  const groups = {};
  for (const year of [0, 900, 2000]) {
    const values = samples.filter(row => row.year === year).map(row => row.horizons_minus_swiss_seconds);
    if (values.length !== 30) throw Error('incomplete year');
    groups[year] = {count: values.length, min_delta_difference_seconds: Math.min(...values), max_delta_difference_seconds: Math.max(...values)};
  }
  return {kind:'LOCAL_DELTAT_COMPARISON_NOT_TIME_PROVENANCE', reference_report_sha256:REFERENCE_SHA,
    swiss_version:swiss.swe_version(), groups, samples, accuracy_verified:false, coverage_certified:false, safe_to_import:false,
    limitations:'TDB-UT approximated as TT-UT; local current Swiss model not proven to be source model; source offsets unknown.'};
}

function main() {
  const args=process.argv.slice(2), options={};
  if (args.length !== 8) throw Error('provide --reference --backend --ephe-dir --output');
  for (let i=0;i<args.length;i+=2) { if (!/^--[a-z-]+$/.test(args[i]) || Object.hasOwn(options,args[i])) throw Error('invalid argument'); options[args[i]]=args[i+1]; }
  for (const key of ['--reference','--backend','--ephe-dir','--output']) if (!options[key]) throw Error('missing '+key);
  if (!path.isAbsolute(options['--backend']) || !path.isAbsolute(options['--ephe-dir'])) throw Error('absolute backend and ephemeris paths required');
  const raw=fs.readFileSync(options['--reference']);
  if(raw.length > 8*1024*1024 || crypto.createHash('sha256').update(raw).digest('hex')!==REFERENCE_SHA) throw Error('reference digest mismatch');
  const swiss=createRequire(options['--backend'])('swisseph');
  process.env.SE_EPHE_PATH=options['--ephe-dir']; swiss.swe_set_ephe_path(options['--ephe-dir']);
  const result=compare(swiss,JSON.parse(raw));
  const bytes=Buffer.from(JSON.stringify(result,null,2)+'\n');fs.writeFileSync(options['--output'],bytes,{flag:'wx'});
  console.log('report SHA-256 '+crypto.createHash('sha256').update(bytes).digest('hex'));
}
if (require.main===module) { try {main();} catch (error) {console.error(error.message);process.exitCode=1;} }
module.exports={parseLabel,compare};
