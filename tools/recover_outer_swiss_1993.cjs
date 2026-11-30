/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Local research only: requires a separately installed Swiss Ephemeris binding. */
'use strict';
const fs=require('node:fs');const path=require('node:path');const crypto=require('node:crypto');
const {createRequire}=require('node:module');
const WINDOWS=[
  ['1993-02-02T08:04:00Z','1993-02-02T08:09:00Z'],
  ['1993-08-20T07:51:00Z','1993-08-20T07:56:00Z'],
  ['1993-10-24T20:06:00Z','1993-10-24T20:11:00Z'],
];
function circular(a,b){if(!Number.isFinite(a)||!Number.isFinite(b)||a<0||a>=360||b<0||b>=360)throw Error('invalid longitude');return ((a-b+540)%360)-180;}
function bisectSeconds(fn,lower,upper){
  if(!Number.isSafeInteger(lower)||!Number.isSafeInteger(upper)||lower>=upper)throw Error('invalid bracket');
  let a=fn(lower),b=fn(upper);
  const opposite=(x,y)=>Number.isFinite(x)&&Number.isFinite(y)&&x*y<0&&Math.abs(x-y)<180;
  if(!opposite(a,b))throw Error('no strict bracket or ambiguous wrap');
  while(upper-lower>1){
    const mid=Math.floor((lower+upper)/2),value=fn(mid);
    if(!Number.isFinite(value))throw Error('nonfinite residual');
    if(value===0){
      const before=fn(mid-1),after=fn(mid+1);
      if(!opposite(before,after))throw Error('ambiguous exact zero');
      return {lower:mid-1,upper:mid+1,lowerResidual:before,upperResidual:after};
    }
    if(opposite(a,value)){upper=mid;b=value;}
    else if(opposite(value,b)){lower=mid;a=value;}
    else throw Error('ambiguous crossing');
  }
  return {lower,upper,lowerResidual:a,upperResidual:b};
}
function residual(swiss,second,sourceFlag=swiss.SEFLG_SWIEPH){
  const date=new Date(second*1000),hour=date.getUTCHours()+date.getUTCMinutes()/60+date.getUTCSeconds()/3600;
  const jd=swiss.swe_julday(date.getUTCFullYear(),date.getUTCMonth()+1,date.getUTCDate(),hour,swiss.SE_GREG_CAL);
  const flags=sourceFlag|swiss.SEFLG_SPEED;
  const a=swiss.swe_calc_ut(jd,swiss.SE_URANUS,flags),b=swiss.swe_calc_ut(jd,swiss.SE_NEPTUNE,flags);
  if(!a||!b||a.error||b.error||!Number.isInteger(a.rflag)||!Number.isInteger(b.rflag)||!(a.rflag&sourceFlag)||!(b.rflag&sourceFlag))throw Error('ephemeris fallback or error');
  return circular(a.longitude,b.longitude);
}
function recover(swiss,sourceFlag=swiss.SEFLG_SWIEPH){
  return WINDOWS.map(([lo,hi])=>{
    const result=bisectSeconds(t=>residual(swiss,t,sourceFlag),Date.parse(lo)/1000,Date.parse(hi)/1000);
    return {lower_utc:new Date(result.lower*1000).toISOString(),upper_utc:new Date(result.upper*1000).toISOString(),
      lower_residual_degrees:result.lowerResidual,upper_residual_degrees:result.upperResidual};
  });
}
async function main(){
  const args=process.argv.slice(2),opts={};if(args.length!==10)throw Error('provide --backend --ephe-dir --mode --data-sha256 --output');
  for(let i=0;i<args.length;i+=2){if(!/^--[a-z0-9-]+$/.test(args[i])||Object.hasOwn(opts,args[i]))throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const key of ['--backend','--ephe-dir','--mode','--data-sha256','--output'])if(!opts[key])throw Error('missing '+key);
  if(!path.isAbsolute(opts['--backend'])||!path.isAbsolute(opts['--ephe-dir'])||!/^[a-f0-9]{64}$/.test(opts['--data-sha256'])||!['swiss','de441'].includes(opts['--mode']))throw Error('expected absolute paths, mode and lowercase SHA-256');
  const filename=opts['--mode']==='swiss'?'sepl_18.se1':'de441.eph',file=path.join(opts['--ephe-dir'],filename),hash=crypto.createHash('sha256');
  for await(const chunk of fs.createReadStream(file))hash.update(chunk);
  const digest=hash.digest('hex');if(digest!==opts['--data-sha256'])throw Error('ephemeris file hash mismatch');
  const s=createRequire(opts['--backend'])('swisseph');process.env.SE_EPHE_PATH=opts['--ephe-dir'];s.swe_set_ephe_path(opts['--ephe-dir']);
  const sourceFlag=opts['--mode']==='swiss'?s.SEFLG_SWIEPH:s.SEFLG_JPLEPH;
  if(opts['--mode']==='de441')s.swe_set_jpl_file(filename);
  const report={kind:'UNREVIEWED_SWISS_1993_OUTER_CONJUNCTION_BRACKETS',time_scale:'UTC fields passed as UT to swe_calc_ut',
    year:1993,target:'Uranus-Neptune apparent geocentric ecliptic longitude',swiss_version:s.swe_version(),
    mode:opts['--mode'],data_file_sha256_observed:digest,file_use_not_independently_verified:true,source_flags:opts['--mode']==='swiss'?'SEFLG_SWIEPH | SEFLG_SPEED':'SEFLG_JPLEPH | SEFLG_SPEED',
    windows:WINDOWS,candidates:recover(s,sourceFlag),accuracy_verified:false,coverage_certified:false,safe_to_import:false,
    limitations:'Local model diagnostic; no global completeness, JPL parity, physical uncertainty or automatic publication.'};
  const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
  console.log('report SHA-256 '+crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={circular,bisectSeconds,residual,recover};
