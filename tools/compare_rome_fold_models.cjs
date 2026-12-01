/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Local alternative-time diagnostic, not validation of source provenance. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{createRequire}=require('node:module');
const AUDIT='ba3f049cbf01bf207c1db326a10793d473d3e27cc312fe0ad4f06fcd7a25f068';
const PLAN='2819f1c50556471a2367f47467c55d4550ea2ed37ec2ddcfef2030bc920f80ef';
const MANIFEST='e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb';
const KERNEL='476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da';
const BODIES={Sun:'SE_SUN',Moon:'SE_MOON',Mercury:'SE_MERCURY',Venus:'SE_VENUS',Mars:'SE_MARS',Jupiter:'SE_JUPITER',Saturn:'SE_SATURN',Uranus:'SE_URANUS',Neptune:'SE_NEPTUNE',Pluto:'SE_PLUTO'};
const ASPECTS={congiunzione:0,sestile:60,quadrato:90,trigono:120,opposizione:180};
function readPinned(file,expected,max=32*1024*1024){
  const b=fs.readFileSync(file);if(b.length>max||crypto.createHash('sha256').update(b).digest('hex')!==expected)throw Error('input hash or size mismatch');return JSON.parse(b);
}
function distance(a,b,angle){
  if(![a,b,angle].every(Number.isFinite)||angle<0||angle>180)throw Error('invalid angle');
  const delta=((a-b+540)%360+360)%360-180;
  return Math.min(Math.abs(delta-angle),Math.abs(delta+angle))*3600;
}
function residual(s,row,jd){
  const flags=s.SEFLG_JPLEPH|s.SEFLG_SPEED;
  const values=[row.elA,row.elB].map(name=>{
    const result=s.swe_calc_ut(jd,s[BODIES[name]],flags);
    if(!result||result.error||!Number.isInteger(result.rflag)||!(result.rflag&s.SEFLG_JPLEPH)||
       !Number.isFinite(result.longitude)||result.longitude<0||result.longitude>=360)throw Error('ephemeris fallback or invalid position');
    return result.longitude;
  });
  return distance(values[0],values[1],ASPECTS[row.aspetto]);
}
function compare(s,audit,plan,manifest,loadSource){
  if(audit.kind!=='HISTORICAL_WALL_LABELS_AGAINST_HYPOTHETICAL_ROME_TRANSITIONS'||
     audit.transition_plan_sha256!==PLAN||audit.manifest_sha256!==MANIFEST||
     audit.counts?.['historical:fold']!==9||audit.counts?.['recovered:fold']!==3||audit.first_examples?.length!==12||
     plan.kind!=='HYPOTHETICAL_ROME_WALL_TRANSITIONS_NOT_SOURCE_PROVENANCE'||plan.tzdb_version!=='2025b'||
     !Array.isArray(manifest.sources)||[audit,plan,manifest].some(x=>x.accuracy_verified!==false||x.coverage_certified!==false||x.safe_to_import!==false))throw Error('invalid pinned evidence');
  const sources=new Map(manifest.sources.map(x=>[x.sha256,x])),samples=[],skipped=[];
  for(const sample of audit.first_examples){
    const source=sources.get(sample.source_sha256);
    if(!source||source.origin!==sample.origin||sample.kind!=='fold'||!Number.isSafeInteger(sample.time_us_numeric_label)||
       !Number.isInteger(sample.source_row)||!Number.isInteger(sample.source_occurrence))throw Error('invalid sample provenance');
    const rows=loadSource(source),row=rows[sample.source_row];
    const label=new Date(sample.time_us_numeric_label/1000).toISOString().replace('T',' ').replace('.000Z','');
    if(!row||row.dateEffettive?.[sample.source_occurrence]!==label)throw Error('source sample mismatch');
    const wall=sample.time_us_numeric_label/1e6;
    const window=plan.windows.filter(w=>w.kind==='fold'&&w.start_wall_seconds<=wall&&wall<w.end_wall_seconds);
    if(window.length!==1)throw Error('sample outside unique fold window');
    if(!Object.hasOwn(BODIES,row.elA)||!Object.hasOwn(BODIES,row.elB)||!Object.hasOwn(ASPECTS,row.aspetto)){
      skipped.push({label,origin:sample.origin,reason:'body or aspect not in selected planetary control set'});continue;
    }
    const jd=2440587.5+sample.time_us_numeric_label/86400000000;
    const offsets=[0,window[0].offset_before_seconds,window[0].offset_after_seconds];
    if(new Set(offsets).size!==3||offsets.some(x=>!Number.isInteger(x)))throw Error('invalid fold offsets');
    samples.push({label,origin:sample.origin,body_a:row.elA,body_b:row.elB,aspect:row.aspetto,
      source_sha256:sample.source_sha256,source_row:sample.source_row,source_occurrence:sample.source_occurrence,
      hypotheses:offsets.map(offset=>({subtract_seconds_from_numeric_label:offset,
        swiss_jpl_angular_residual_arcsec:residual(s,row,jd-offset/86400)}))});
  }
  if(samples.length!==6||skipped.length!==6)throw Error('unexpected planetary control count');
  return {kind:'LOCAL_ROME_FOLD_ALTERNATIVES_NOT_TIME_PROVENANCE',audit_sha256:AUDIT,plan_sha256:PLAN,manifest_sha256:MANIFEST,
    kernel_sha256_observed:KERNEL,swiss_version:s.swe_version(),samples,skipped,accuracy_verified:false,coverage_certified:false,safe_to_import:false,
    limitations:'Local Swiss/DE441 model only; the UT-like numeric labels and two hypothetical Rome offsets are comparisons, not source time-zone evidence. This does not certify event timing or all historical records.'};
}
async function digest(file){const h=crypto.createHash('sha256');for await(const chunk of fs.createReadStream(file))h.update(chunk);return h.digest('hex');}
async function main(){
  const args=process.argv.slice(2),opts={},names=['--audit','--plan','--manifest','--backend','--ephe-dir','--output'];
  if(args.length===1&&args[0]==='--help'){console.log('Provide absolute paths for '+names.join(' '));return;}
  if(args.length!==names.length*2)throw Error('provide '+names.join(' '));
  for(let i=0;i<args.length;i+=2){if(!names.includes(args[i])||opts[args[i]])throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const n of names)if(!opts[n]||!path.isAbsolute(opts[n]))throw Error('all paths must be supplied and absolute');
  const kernel=path.join(opts['--ephe-dir'],'de441.eph');if(await digest(kernel)!==KERNEL)throw Error('kernel hash mismatch');
  const audit=readPinned(opts['--audit'],AUDIT),plan=readPinned(opts['--plan'],PLAN),manifest=readPinned(opts['--manifest'],MANIFEST);
  const s=createRequire(opts['--backend'])('swisseph');process.env.SE_EPHE_PATH=opts['--ephe-dir'];s.swe_set_ephe_path(opts['--ephe-dir']);s.swe_set_jpl_file('de441.eph');
  const report=compare(s,audit,plan,manifest,x=>readPinned(x.path,x.sha256));
  const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
  console.log('report SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={distance,residual,compare};
