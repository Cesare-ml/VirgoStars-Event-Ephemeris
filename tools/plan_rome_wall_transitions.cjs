/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Generate a reproducible hypothetical wall-clock diagnostic, not source provenance. */
'use strict';
const fs=require('node:fs'),crypto=require('node:crypto');
const START=Date.UTC(1970,0,1)/1000,END=Date.UTC(2026,0,1)/1000,STEP=6*3600;
const fmt=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Rome',year:'numeric',month:'2-digit',day:'2-digit',
  hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
function offsetAt(t){
  if(!Number.isSafeInteger(t))throw Error('invalid epoch');
  const p=Object.fromEntries(fmt.formatToParts(new Date(t*1000)).filter(x=>x.type!=='literal').map(x=>[x.type,Number(x.value)]));
  const wall=Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute,p.second)/1000;
  const offset=wall-t;if(!Number.isSafeInteger(offset)||Math.abs(offset)>86400)throw Error('invalid time-zone offset');return offset;
}
function transitions(offset,start,end,step){
  if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||!(start<end)||!Number.isSafeInteger(step)||step<1)throw Error('invalid interval');
  const windows=[];let left=start,old=offset(left);
  while(left<end){
    const right=Math.min(left+step,end),now=offset(right);
    if(now!==old){
      let a=left,b=right;
      while(b-a>1){const mid=a+Math.floor((b-a)/2);if(offset(mid)===old)a=mid;else b=mid;}
      if(offset(b)!==now||offset(b-1)!==old)throw Error('ambiguous transition');
      const before=b+old,after=b+now;
      windows.push({transition_utc_seconds:b,offset_before_seconds:old,offset_after_seconds:now,
        kind:now>old?'gap':'fold',start_wall_seconds:Math.min(before,after),end_wall_seconds:Math.max(before,after)});
    }
    left=right;old=now;
  }
  return windows;
}
function plan(){
  const windows=transitions(offsetAt,START,END,STEP);
  return {kind:'HYPOTHETICAL_ROME_WALL_TRANSITIONS_NOT_SOURCE_PROVENANCE',zone:'Europe/Rome',
    node_version:process.version,icu_version:process.versions.icu,tzdb_version:process.versions.tz,
    start_utc_seconds:START,end_utc_seconds:END,probe_step_seconds:STEP,windows,
    accuracy_verified:false,coverage_certified:false,safe_to_import:false,
    limitations:'A six-hour probe grid assumes no two offset changes between probes; timezone rules and execution zone used by historical generators are unverified.'};
}
function main(){
  const args=process.argv.slice(2);if(args.length!==4||args[0]!=='--expected-tzdb'||args[2]!=='--output'||!args[1]||!args[3])throw Error('provide --expected-tzdb VERSION --output NEW_FILE');
  if(process.versions.tz!==args[1])throw Error('time-zone database version mismatch');
  const raw=Buffer.from(JSON.stringify(plan(),null,2)+'\n');fs.writeFileSync(args[3],raw,{flag:'wx'});
  console.log('plan SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module){try{main();}catch(e){console.error(e.message);process.exitCode=1;}}
module.exports={offsetAt,transitions,plan};
