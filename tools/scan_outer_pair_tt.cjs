/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Offline research only; this does not certify coverage or release events. */
'use strict';
const fs=require('node:fs');const path=require('node:path');const crypto=require('node:crypto');
const {createRequire}=require('node:module');
const START=1721059.5,END=2524958.5,PRECISION_DAYS=1/86400;
const TARGETS=[0,60,90,120,180,240,270,300];
function circular(a,b){
  if(!Number.isFinite(a)||!Number.isFinite(b)||a<0||a>=360||b<0||b>=360)throw Error('invalid longitude');
  return ((a-b+540)%360)-180;
}
function residual(a,b,target){
  if(!TARGETS.includes(target))throw Error('invalid aspect target');
  return ((circular(a,b)-target+540)%360)-180;
}
function opposite(a,b){return Number.isFinite(a)&&Number.isFinite(b)&&a*b<0&&Math.abs(a-b)<180;}
function refine(provider,lo,hi,target){
  let a=provider(lo),b=provider(hi),x=residual(a[0],a[1],target),y=residual(b[0],b[1],target);
  if(!opposite(x,y))throw Error('invalid initial bracket');
  while(hi-lo>PRECISION_DAYS){
    const mid=lo+(hi-lo)/2,zp=provider(mid),z=residual(zp[0],zp[1],target);
    if(z===0){
      const left=lo+(mid-lo)/2,right=mid+(hi-mid)/2,lp=provider(left),rp=provider(right);
      const l=residual(lp[0],lp[1],target),r=residual(rp[0],rp[1],target);
      if(!opposite(l,r))throw Error('ambiguous exact floating-point zero');
      lo=left;hi=right;x=l;y=r;
    }else if(opposite(x,z)){hi=mid;y=z;}else if(opposite(z,y)){lo=mid;x=z;}else throw Error('ambiguous refinement');
  }
  return {target_degrees:target,start_jd_tt:lo,end_jd_tt:hi,start_residual_degrees:x,end_residual_degrees:y};
}
function scan(provider,start,end,step){
  if(!Number.isFinite(start)||!Number.isFinite(end)||start>=end||![0.5,1].includes(step)||end-start>END-START)throw Error('invalid scan interval');
  const prior=new Map(),results=[];let zeros=0;
  for(let jd=start;;jd=Math.min(end,jd+step)){
    const sample=provider(jd);
    for(const target of TARGETS){
      const current=residual(sample[0],sample[1],target),old=prior.get(target);
      if(current===0){zeros++;continue;}
      if(old&&opposite(old.value,current))results.push(refine(provider,old.jd,jd,target));
      prior.set(target,{jd,value:current});
    }
    if(jd===end)break;
  }
  results.sort((a,b)=>a.start_jd_tt-b.start_jd_tt||a.target_degrees-b.target_degrees);
  return {candidates:results,exact_zero_samples:zeros};
}
function providerFor(s){
  const flags=s.SEFLG_JPLEPH|s.SEFLG_SPEED;
  return jd=>{
    const a=s.swe_calc(jd,s.SE_URANUS,flags),b=s.swe_calc(jd,s.SE_NEPTUNE,flags);
    if(!a||!b||a.error||b.error||!Number.isInteger(a.rflag)||!Number.isInteger(b.rflag)||!(a.rflag&s.SEFLG_JPLEPH)||!(b.rflag&s.SEFLG_JPLEPH))throw Error('ephemeris fallback or error');
    return [a.longitude,b.longitude];
  };
}
async function main(){
  const args=process.argv.slice(2),opts={};if(args.length!==10)throw Error('provide --backend --ephe-dir --kernel-sha256 --step-days --output');
  for(let i=0;i<args.length;i+=2){if(!/^--[a-z0-9-]+$/.test(args[i])||Object.hasOwn(opts,args[i]))throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const key of ['--backend','--ephe-dir','--kernel-sha256','--step-days','--output'])if(!opts[key])throw Error('missing '+key);
  const step=Number(opts['--step-days']);
  if(!path.isAbsolute(opts['--backend'])||!path.isAbsolute(opts['--ephe-dir'])||!/^[a-f0-9]{64}$/.test(opts['--kernel-sha256'])||![0.5,1].includes(step))throw Error('invalid paths, digest or step');
  const hash=crypto.createHash('sha256');for await(const chunk of fs.createReadStream(path.join(opts['--ephe-dir'],'de441.eph')))hash.update(chunk);
  const digest=hash.digest('hex');if(digest!==opts['--kernel-sha256'])throw Error('kernel digest mismatch');
  const s=createRequire(opts['--backend'])('swisseph');process.env.SE_EPHE_PATH=opts['--ephe-dir'];s.swe_set_ephe_path(opts['--ephe-dir']);s.swe_set_jpl_file('de441.eph');
  const result=scan(providerFor(s),START,END,step);
  const report={kind:'UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS',start_jd_tt:START,end_jd_tt:END,step_days:step,
    frame:'Swiss apparent geocentric true ecliptic of date',targets:'DE441 Uranus and Neptune system barycenters',
    time_scale:'TT',swiss_version:s.swe_version(),kernel_sha256_observed:digest,file_use_not_independently_verified:true,
    flags:'SEFLG_JPLEPH | SEFLG_SPEED',...result,accuracy_verified:false,coverage_certified:false,safe_to_import:false,
    limitations:'Finite sampling can miss multiple crossings or tangencies; DE441 and TT must not be interpreted as source-validated UTC.'};
  const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
  console.log('candidates',result.candidates.length,'exact-zero grid samples',result.exact_zero_samples,'report SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={circular,residual,opposite,refine,scan,providerFor};
