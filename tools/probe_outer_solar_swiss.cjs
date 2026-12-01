/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Explicit local research probe; neither Swiss software nor a kernel is bundled. */
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {createRequire}=require('node:module');

const EPOCHS=[2033491.45911026,2033492.41744359,2033492.45911026,2033492.50077693,2033493.45911026];
const EXPECTED='476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da';

function probe(s){
  for(const name of ['SEFLG_JPLEPH','SEFLG_SPEED','SEFLG_NOGDEFL','SE_SUN','SE_URANUS','SE_NEPTUNE'])
    if(!Number.isInteger(s[name]))throw Error('missing Swiss flag or body '+name);
  const records=[];
  for(const jd of EPOCHS) for(const [mode,extra] of [['apparent',0],['no_gravitational_deflection',s.SEFLG_NOGDEFL]]){
    const flag=s.SEFLG_JPLEPH|s.SEFLG_SPEED|extra,result={jd_tt:jd,mode};
    for(const [name,id] of [['sun',s.SE_SUN],['uranus',s.SE_URANUS],['neptune',s.SE_NEPTUNE]]){
      const r=s.swe_calc(jd,id,flag);
      if(!r||r.error||!Number.isInteger(r.rflag)||(r.rflag&flag)!==flag||
         ![r.longitude,r.latitude,r.longitudeSpeed].every(Number.isFinite))throw Error(name+' fallback or invalid result');
      result[name]={longitude:r.longitude,latitude:r.latitude,longitude_speed:r.longitudeSpeed,rflag:r.rflag};
    }
    records.push(result);
  }
  return records;
}
async function main(){
  const args=process.argv.slice(2), opts={};
  if(args.length!==6)throw Error('provide --backend --ephe-dir --output');
  for(let i=0;i<args.length;i+=2){if(!['--backend','--ephe-dir','--output'].includes(args[i])||opts[args[i]])throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const name of ['--backend','--ephe-dir','--output'])if(!opts[name]||!path.isAbsolute(opts[name]))throw Error('absolute paths are required');
  const hash=crypto.createHash('sha256');
  for await(const chunk of fs.createReadStream(path.join(opts['--ephe-dir'],'de441.eph')))hash.update(chunk);
  if(hash.digest('hex')!==EXPECTED)throw Error('kernel digest mismatch');
  const s=createRequire(opts['--backend'])('swisseph');process.env.SE_EPHE_PATH=opts['--ephe-dir'];
  s.swe_set_ephe_path(opts['--ephe-dir']);s.swe_set_jpl_file('de441.eph');
  const report={kind:'UNREVIEWED_SWISS_SOLAR_CASE_DIAGNOSTIC',time_scale:'TT',swiss_version:s.swe_version(),
    kernel_sha256_observed:EXPECTED,file_use_not_independently_verified:true,accuracy_verified:false,coverage_certified:false,safe_to_import:false,records:probe(s)};
  const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
  console.log('probe SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={EPOCHS,probe};
