/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Offline research only; no result is a certified or released event. */
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {createRequire}=require('node:module');
const {scan}=require('./scan_outer_pair_tt.cjs');
const START=1721059.5,END=2524958.5;
const PAIRS={
  'uranus-pluto':{first:'Uranus',firstId:'SE_URANUS',second:'Pluto',secondId:'SE_PLUTO'},
  'neptune-pluto':{first:'Neptune',firstId:'SE_NEPTUNE',second:'Pluto',secondId:'SE_PLUTO'},
};
function providerFor(s,pair){
  const ids=PAIRS[pair];
  if(!ids||![s.SEFLG_JPLEPH,s.SEFLG_SPEED,s[ids.firstId],s[ids.secondId]].every(Number.isInteger))throw Error('unsupported pair or flags');
  const flags=s.SEFLG_JPLEPH|s.SEFLG_SPEED;
  return jd=>[ids.firstId,ids.secondId].map(key=>{
    const r=s.swe_calc(jd,s[key],flags);
    if(!r||r.error||!Number.isInteger(r.rflag)||!(r.rflag&s.SEFLG_JPLEPH))throw Error('ephemeris fallback or error');
    return r.longitude;
  });
}
async function main(){
  const args=process.argv.slice(2),opts={};
  const names=['--pair','--backend','--ephe-dir','--kernel-sha256','--step-days','--output'];
  if(args.length!==names.length*2)throw Error('provide '+names.join(' '));
  for(let i=0;i<args.length;i+=2){if(!names.includes(args[i])||opts[args[i]])throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const name of names)if(!opts[name])throw Error('missing '+name);
  for(const name of ['--backend','--ephe-dir','--output'])if(!path.isAbsolute(opts[name]))throw Error('paths must be absolute');
  const pair=opts['--pair'],step=Number(opts['--step-days']);
  if(!PAIRS[pair]||![0.5,1].includes(step)||!/^[a-f0-9]{64}$/.test(opts['--kernel-sha256']))throw Error('invalid pair, step or kernel digest');
  const hash=crypto.createHash('sha256');for await(const chunk of fs.createReadStream(path.join(opts['--ephe-dir'],'de441.eph')))hash.update(chunk);
  const digest=hash.digest('hex');if(digest!==opts['--kernel-sha256'])throw Error('kernel digest mismatch');
  const s=createRequire(opts['--backend'])('swisseph');process.env.SE_EPHE_PATH=opts['--ephe-dir'];
  s.swe_set_ephe_path(opts['--ephe-dir']);s.swe_set_jpl_file('de441.eph');
  const result=scan(providerFor(s,pair),START,END,step),ids=PAIRS[pair];
  const report={kind:'UNREVIEWED_OUTER_PLUTO_TT_CANDIDATE_BRACKETS',pair,start_jd_tt:START,end_jd_tt:END,step_days:step,
    frame:'Swiss apparent geocentric true ecliptic of date',targets:`DE441 ${ids.first} and ${ids.second} system barycenters`,
    time_scale:'TT',swiss_version:s.swe_version(),kernel_sha256_observed:digest,file_use_not_independently_verified:true,
    flags:'SEFLG_JPLEPH | SEFLG_SPEED',...result,accuracy_verified:false,coverage_certified:false,safe_to_import:false,
    limitations:'Finite sampling can miss multiple crossings or tangencies; DE441 and TT must not be interpreted as source-validated UTC.'};
  const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
  console.log('pair',pair,'candidates',result.candidates.length,'exact-zero grid samples',result.exact_zero_samples,
    'report SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={PAIRS,providerFor};
