/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-29): inspect historical time and ephemeris differences.
 */
// Offline development diagnostic. The caller supplies an installed Swiss
// binding and a separately obtained DE441 file; neither is bundled here.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { createRequire } = require('node:module');

const PLAN_SHA = '69ce739c136aa5f5f4f1453d37924ac101b0f3abd67c38c66a51d4690bd918d4';
const SUN_SHA = 'ceaa8ec1a21d317bd5bc3c32bb21e43fc9635c004d31860d86d4051136d07ec2';
const MOON_SHA = '225e664d02317751ec2a1bf39f521a9965b07b8a717c6d21c2012b228d042fef';
const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];

function signedArcsec(a, b) { return ((a - b + 540) % 360 - 180) * 3600; }
function referenceLabel(time) {
  if (typeof time !== 'string' || !/^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$/.test(time)) throw Error('invalid plan timestamp');
  const month = Number(time.slice(5,7));
  if (month < 1 || month > 12) throw Error('invalid plan month');
  const year = time.slice(0,4) === '0000' ? 'b0001' : time.slice(0,4);
  return `${year}-${MONTHS[month-1]}-${time.slice(8,10)} ${time.slice(11)}.000`;
}
function readPinned(file, expected) {
  const bytes = fs.readFileSync(file);
  if (bytes.length > 8 * 1024 * 1024 || crypto.createHash('sha256').update(bytes).digest('hex') !== expected) throw Error('input digest or size mismatch');
  return JSON.parse(bytes.toString('utf8'));
}
function table(payload, target, delta) {
  const text = payload?.result;
  if (payload?.error || payload?.signature?.source !== 'NASA/JPL Horizons API' || typeof text !== 'string' ||
      !text.includes(`Target body name: ${target}`) || !text.includes('Center-site name: GEOCENTRIC') ||
      !text.includes('ObsEcLon') || !text.includes('Date__(UT)') || (delta && !text.includes('TDB-UT')) ||
      text.split('$$SOE').length !== 2 || text.split('$$EOE').length !== 2) throw Error('unexpected Horizons response');
  const out = new Map();
  for (const line of text.split('$$SOE')[1].split('$$EOE')[0].split('\n')) {
    if (!line.trim()) continue;
    const row = line.split(',').map(x => x.trim()), key = row[0], lon = Number(row[delta ? 4 : 3]);
    const dt = delta ? Number(row[3]) : null;
    if (out.has(key) || !row[delta ? 4 : 3] || (delta && !row[3]) || !Number.isFinite(lon) || lon < 0 || lon >= 360 || (delta && !Number.isFinite(dt))) throw Error('invalid Horizons row');
    out.set(key, {lon, dt});
  }
  return out;
}
function checked(result, flag) {
  if (!result || result.error || !Number.isInteger(result.rflag) || !(result.rflag & flag) ||
      !Number.isFinite(result.longitude) || result.longitude < 0 || result.longitude >= 360) throw Error('ephemeris error or fallback');
  return result.longitude;
}
function compute(s, plan, sunTable, moonTable) {
  if (plan?.kind !== 'STRATIFIED_SUN_MOON_CONJUNCTION_SAMPLES_NOT_COVERAGE' || plan.coverage_certified !== false ||
      plan.accuracy_verified !== false || !Array.isArray(plan.samples) || plan.samples.length !== 23 || sunTable.size !== 23 || moonTable.size !== 23) throw Error('invalid sample plan');
  const samples=[];
  for (let i=0;i<23;i++) {
    const p=plan.samples[i], key=referenceLabel(p.numeric_time), sunRef=sunTable.get(key), moonRef=moonTable.get(key);
    if (p.year !== i*100 || !sunRef || !moonRef || !Number.isInteger(p.timestamp_us) || p.timestamp_us % 1000000 !== 0) throw Error('missing reference or invalid time');
    const jd=2440587.5+p.timestamp_us/86400000000, flags=s.SEFLG_SWIEPH|s.SEFLG_SPEED;
    const moonUt=checked(s.swe_calc_ut(jd,s.SE_MOON,flags),s.SEFLG_SWIEPH);
    const sunUt=checked(s.swe_calc_ut(jd,s.SE_SUN,flags),s.SEFLG_SWIEPH);
    const dt=s.swe_deltat(jd)?.delta;
    if (!Number.isFinite(dt)) throw Error('invalid Swiss Delta T');
    const moonTt=checked(s.swe_calc(jd+dt,s.SE_MOON,flags),s.SEFLG_SWIEPH);
    const sunTt=checked(s.swe_calc(jd+dt,s.SE_SUN,flags),s.SEFLG_SWIEPH);
    const moonAtRef=checked(s.swe_calc(jd+moonRef.dt/86400,s.SE_MOON,flags),s.SEFLG_SWIEPH);
    const sunAtRef=checked(s.swe_calc(jd+moonRef.dt/86400,s.SE_SUN,flags),s.SEFLG_SWIEPH);
    samples.push({year:p.year,numeric_time:p.numeric_time,jd_ut:jd,
      horizons_tdb_minus_ut_seconds:moonRef.dt,swiss_tt_minus_ut_seconds:dt*86400,
      horizons_residual_arcsec:signedArcsec(moonRef.lon,sunRef.lon),
      swiss_ut_residual_arcsec:signedArcsec(moonUt,sunUt),
      swiss_tt_replay_difference_arcsec:signedArcsec(moonUt,sunUt)-signedArcsec(moonTt,sunTt),
      swiss_with_horizons_delta_residual_arcsec:signedArcsec(moonAtRef,sunAtRef)});
  }
  return samples;
}
function addJplComparison(s, samples) {
  for (const row of samples) {
    const jd=row.jd_ut+row.horizons_tdb_minus_ut_seconds/86400, flags=s.SEFLG_JPLEPH|s.SEFLG_SPEED;
    const moon=checked(s.swe_calc(jd,s.SE_MOON,flags),s.SEFLG_JPLEPH);
    const sun=checked(s.swe_calc(jd,s.SE_SUN,flags),s.SEFLG_JPLEPH);
    row.de441_at_horizons_delta_residual_arcsec=signedArcsec(moon,sun);
    row.horizons_minus_de441_arcsec=row.horizons_residual_arcsec-row.de441_at_horizons_delta_residual_arcsec;
  }
}
async function digestFile(file) {
  const hash=crypto.createHash('sha256');
  for await (const chunk of fs.createReadStream(file)) hash.update(chunk);
  return hash.digest('hex');
}
async function main() {
  const args=process.argv.slice(2), options={};
  if (args.length !== 14) throw Error('provide --plan --sun --moon --backend --ephe-dir --jpl-sha256 --output');
  for(let i=0;i<args.length;i+=2){if(!/^--[a-z0-9-]+$/.test(args[i])||Object.hasOwn(options,args[i]))throw Error('invalid argument');options[args[i]]=args[i+1];}
  for(const key of ['--plan','--sun','--moon','--backend','--ephe-dir','--jpl-sha256','--output'])if(!options[key])throw Error('missing '+key);
  if(!path.isAbsolute(options['--backend'])||!path.isAbsolute(options['--ephe-dir'])||!/^[0-9a-f]{64}$/.test(options['--jpl-sha256']))throw Error('absolute backend and ephemeris directory plus lowercase SHA-256 required');
  const kernel=path.join(options['--ephe-dir'],'de441.eph'), hash=await digestFile(kernel);
  if(hash!==options['--jpl-sha256'])throw Error('DE441 digest mismatch');
  const plan=readPinned(options['--plan'],PLAN_SHA), sun=table(readPinned(options['--sun'],SUN_SHA),'Sun (10)',false), moon=table(readPinned(options['--moon'],MOON_SHA),'Moon (301)',true);
  const s=createRequire(options['--backend'])('swisseph');process.env.SE_EPHE_PATH=options['--ephe-dir'];s.swe_set_ephe_path(options['--ephe-dir']);
  const samples=compute(s,plan,sun,moon);s.swe_set_jpl_file('de441.eph');addJplComparison(s,samples);
  const report={kind:'HISTORICAL_DELTAT_AND_EPHEMERIS_DIAGNOSTIC_NOT_COVERAGE',
    plan_sha256:PLAN_SHA,sun_sha256:SUN_SHA,moon_sha256:MOON_SHA,de441_sha256:hash,swiss_version:s.swe_version(),
    coverage_certified:false,accuracy_verified:false,safe_to_import:false,
    limitations:'Single samples; TT approximated from Horizons TDB-UT; source time scale, frame and kernel provenance unverified; same DE441 is not independent validation.',samples};
  const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(options['--output'],raw,{flag:'wx'});
  console.log(`Compared ${samples.length} samples; report SHA-256 ${crypto.createHash('sha256').update(raw).digest('hex')}`);
}
if (require.main===module) main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={signedArcsec,referenceLabel,table,checked,compute,addJplComparison};
