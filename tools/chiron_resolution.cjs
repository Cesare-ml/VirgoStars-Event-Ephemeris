/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
 * See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
 */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const crypto = require('node:crypto');
const { referenceCheck, stencil } = require('./generate_chiron.cjs');
const DAY = 86400;
const PARTNERS = ['Sun','Moon','Mercury','Venus','Mars','Jupiter','Saturn','Uranus','Neptune',
  'Pluto','true Node','true Node Sud','osc. Apogee','osc. Perigee'];
const IDS = [0,1,2,3,4,5,6,7,8,9,11,11,13,13];
const offset = x => ((x+180)%360+360)%360-180;
const midpoint = r => (r.start_jd_tt+r.end_jd_tt)*0.5;
const originalSha = 'b75605f58acb22071b335a7a291d6607495d0687bc01523e72c0e546ab5eebe1';

function equation(row, read) {
  const i=PARTNERS.indexOf(row.body_b);
  switch(row.family) {
    case 'aspect':
      assert.ok(i>=0);
      return jd=>offset(read(jd,IDS[i])[0]+([11,13].includes(i)?180:0)-read(jd,15)[0]-row.target_degrees);
    case 'ingress':
      return jd=>offset(read(jd,15)[0]-30*(row.sign_index+Number(row.motion_after==='retrograde')));
    case 'synod_phase':
      assert.ok(['D1','R3'].includes(row.phase));
      return jd=>offset(read(jd,0)[0]-read(jd,15)[0]-(row.phase==='R3'?180:0));
    case 'latitude_synod_phase':
      assert.ok(['D1','R3'].includes(row.phase));
      return jd=>read(jd,15)[1]-read(jd,0)[1];
    case 'speed_peak':
      return jd=>stencil(t=>read(t,15)[0],jd)[1];
    default: throw Error('unexpected disagreement');
  }
}

// Diagnostic search beyond the acceptance window. Never change the screen
// because a more distant root exists. Reject angular wraps and wrong senses.
function solve(fn,centre,sense,limitSeconds=172800) {
  const g=t=>sense*fn(t);
  let a=centre,b=centre,lo=g(a),hi=lo;
  if (!Number.isFinite(lo)) throw Error('nonfinite residual');
  if (Math.abs(lo)>=90) return null;
  if (lo===0 && !(g(centre-0.125/DAY)<0 && g(centre+0.125/DAY)>0)) return null;
  const bound=s=>s/DAY;
  let previous=0;
  for(let step=0.125;previous<limitSeconds;step=Math.min(step*2,limitSeconds)) {
    if(lo<=0 && hi>=0) break;
    const t=centre+(lo>0?-1:1)*bound(step);
    const v=g(t);
    if(!Number.isFinite(v) || Math.abs(v)>=90) return null;
    if(lo>0) { b=a; hi=lo; a=t; lo=v; }
    else { a=b; lo=hi; b=t; hi=v; }
    previous=step;
  }
  if(!(lo<=0 && hi>=0)) return null;
  while((b-a)*DAY>0.001) {
    const m=(a+b)*0.5, v=g(m);
    if(!Number.isFinite(v)||Math.abs(v)>=90) throw Error('invalid refinement');
    if(v<0) a=m;
    else b=m;
  }
  return (a+b)*0.5;
}

function analyse(index,row,providers,tdb,rawSwiss) {
  const jd=midpoint(row);
  const {v,s,j,h}=providers;
  const checks=Object.fromEntries(Object.entries(providers).map(([name,read])=>[name,referenceCheck(row,read)]));
  assert.equal(checks.s.pass,false);
  const f=equation(row,v);
  const isPeak=row.family==='speed_peak';
  const sense=isPeak?(row.direction==='direct'?-1:1):Math.sign(f(jd+30/DAY)-f(jd-30/DAY));
  assert.ok(sense);
  const refined=solve(f,jd,sense,2);
  if(!refined || refined<row.start_jd_tt-0.001/DAY || refined>row.end_jd_tt+0.001/DAY) throw Error('unconfirmed primary bracket '+index);
  const roots={};
  for (const [k,p] of Object.entries({s,j,h})) {
    const q=equation(row,p);
    const root=solve(q,jd,sense);
    if(root===null) throw Error('No corresponding '+k+' event at '+index);
    const probe=isPeak?900:1;
    if(!(sense*q(root-probe/DAY)<0 && sense*q(root+probe/DAY)>0)) throw Error('unconfirmed direction '+k+' '+index);
    roots[k]=root;
  }
  const angular = row.family==='latitude_synod_phase'?1:0;
  const vs=v(jd,15), common=j(jd,15);
  const delta=(x,y)=>(x-y)*DAY;
  const relative = jd=>offset(v(jd,15)[0]-v(jd,0)[0]);
  const result={
    source_index:index, family:row.family,
    start_jd_tt:row.start_jd_tt, end_jd_tt:row.end_jd_tt, original_jd_tt:jd,
    refined_jd_tt:refined, swiss_jd_tt:roots.s, swiss_delta_seconds:delta(roots.s,jd),
    swiss_de441_jd_tt:roots.j, swiss_de441_delta_seconds:delta(roots.j,jd),
    hybrid_jd_tt:roots.h, hybrid_delta_seconds:delta(roots.h,jd),
    primary_within_limits:checks.v.pass, swiss_within_limits:checks.s.pass,
    swiss_de441_within_limits:checks.j.pass, hybrid_within_limits:checks.h.pass,
    chiron_delta_arcsec:offset(common[angular]-vs[angular])*3600,
    solar_elongation_deg:Math.hypot(relative(jd),vs[1]-v(jd,0)[1]),
  };
  if(isPeak) {
    result.swiss_speed_error=checks.s.speed_error;
    result.swiss_peak_speed=stencil(t=>s(t,15)[0],roots.s)[0];
  } else {
    result.swiss_angular_error_arcsec=checks.s.angular_error_arcsec;
    result.swiss_crossing=checks.s.crosses;
    result.de441_angular_error_arcsec=checks.j.angular_error_arcsec;
    result.hybrid_angular_error_arcsec=checks.h.angular_error_arcsec;
  }
  const emitted=tdb(jd)-vs[2]*149597870.7/299792.458/DAY;
  return {result, geometric:{tdb:tdb(jd),emitted,swiss:rawSwiss(emitted)}};
}

function sensitivity(rows,read,label) {
  const events=[];
  for(const [turn,jd] of [['R2',2469007.30320072],['D4',2461516.18514538]]) {
    const chosen=rows.findIndex(r=>r.phase===turn&&r.family==='latitude_synod_phase'&&Math.abs(midpoint(r)-jd)<700);
    assert.ok(chosen>=0);
    const step=1/1440, values=[];
    const rate=t=>read(t,15)[4];
    let last=jd-1, prev=rate(last);
    for(let i=1;i<=2880;i++) {
      const t=jd-1+i*step, val=rate(t);
      if(val*prev<0) {
        const sense=val>0?1:-1;
        const root=solve(rate,(last+t)*.5,sense,60);
        if(root===null) throw Error('turn refinement failed');
        const p=read(root,15), sun=read(root,0);
        values.push({jd_tt:root, phase:sense>0?'D4':'R2',
          solar_separation_deg:Math.hypot(offset(p[0]-sun[0]),p[1]-sun[1])});
      }
      last=t;prev=val;
    }
    events.push({model:label,source_index:chosen,centre_jd_tt:jd,turns:values});
  }
  return events;
}

// Refine each first sampled reversal, and separately bracket the extremum
// of the returned positions: the provider's deflection rate uses a finite step.
function localExtreme(f, start, end, sense) {
  while ((end-start)*DAY>0.02) {
    const left=start+(end-start)/3, right=end-(end-start)/3;
    if(sense*f(left)>sense*f(right)) start=left;
    else end=right;
  }
  return {start_jd_tt:start,end_jd_tt:end};
}

function latitude(rows, v, s) {
  const turns=[];
  let anchor;
  for (const [source_index,row] of rows.entries()) {
    if(row.family!=='latitude_synod_phase') continue;
    if(['D1','R3'].includes(row.phase)) { anchor=midpoint(row); continue; }
    const sense=row.phase==='R2'?-1:1;
    const prev=midpoint(row);
    function locate(read) {
      const rate=t=>read(t,15)[4];
      const coordinate=t=>read(t,15)[1];
      let a=anchor, last=rate(a);
      let steps=0;
      // Use 1-minute steps inside +/-1 degree of solar conjunction and
      // 15 minutes otherwise. Continue to the catalog turn plus two days.
      while(a<prev+2) {
        const c=read(a,15),sun=read(a,0);
        const sep=Math.hypot(offset(c[0]-sun[0]),c[1]-sun[1]);
        const b=a+(sep<=1?1:15)/1440;
        steps++;
        const value=rate(b);
        if(sense*last<0 && sense*value>=0) {
          const at=solve(rate,(a+b)*.5,sense,1200);
          assert.ok(at!==null && a<=at && at<=b);
          const range=localExtreme(coordinate,at-900/DAY,at+900/DAY,sense);
          const t=midpoint(range);
          const n=coordinate(t);
          const confirmed = sense*(coordinate(t-300/DAY)-n)>0 && sense*(coordinate(t+300/DAY)-n)>0;
          if(!confirmed && read===v) throw Error('unconfirmed primary turn '+source_index+' at '+t);
          const solar=read(t,0),chiron=read(t,15);
          return {steps,reported_rate_root_jd_tt:at,position_extremum:confirmed?range:null,
            separation_deg:Math.hypot(offset(chiron[0]-solar[0]),chiron[1]-solar[1])};
        }
        last=value;
        a=b;
      }
      throw Error('missing latitude turn '+source_index);
    }
    const primary=locate(v), swiss=locate(s);
    const at=primary.reported_rate_root_jd_tt;
    const bracket={start_jd_tt:at-0.01/DAY,end_jd_tt:at+0.01/DAY};
    const rate=t=>v(t,15)[4];
    assert.ok(sense*rate(bracket.start_jd_tt)<0 && sense*rate(bracket.end_jd_tt)>0);
    const revised={...row,...bracket};
    revised.reference_within_limits=referenceCheck(revised,s).pass;
    const decision=Math.abs(at-prev)*DAY>0.25?'earlier_rate_reversal':'original_bracket_confirmed';
    turns.push({source_index,phase:row.phase,original:row,primary,swiss,decision,
      recommended:decision==='earlier_rate_reversal'?revised:row,
      swiss_minus_primary_seconds:(swiss.reported_rate_root_jd_tt-at)*DAY,
      original_screen_at_position_extremum:referenceCheck({...row,...primary.position_extremum},s).pass});
  }
  return {source_sha256:originalSha,turns};
}

async function hash(file) {
  const h=crypto.createHash('sha256');
  for await (const chunk of fs.createReadStream(file)) h.update(chunk);
  return h.digest('hex');
}

async function main() {
  const [file, moduleDir, kernel, spk, swissDir]=process.argv.slice(2);
  const ephe=path.dirname(kernel);
  const inputs=[file, kernel, spk, path.join(moduleDir,'native','virgostars_ephemeris.node'),
    path.join(moduleDir,'index.js'),path.join(swissDir,'build','Release','swisseph.node'),
    ...['seas_18.se1','semo_18.se1','sepl_18.se1'].map(f=>path.join(ephe,f))];
  const hashes=await Promise.all(inputs.map(hash));
  assert.deepEqual(hashes,[originalSha,
    '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da',
    '3bf6d28397afd4fdda6634cfc3d0601cdf0ff7a945f08028b4a440820cf73ace',
    'e23fb0e695ad418106d12ffebb4fab58f17fa704e44be3c840ae28d7f48a509b',
    '6d21342856d1554db20e2f5e4159def9a962d75ac7ed3ff050757d9e968c76b7',
    '1e7af2ee626ed1e6aa2db77b6d1ee0a991beb06e6e51a14431c302084bdc4698',
    '0afe3f94769b6718082411c2c4fb06bf9d1aaa6c0bc1bad8f8b8725421ef8748',
    'ecfa54dbf5bc0b5a9bc3e04ed28629a821e98625eacae38f4070593bba0e2980',
    '0b7e416e3c1be9e6a0dd1d711dae7f7685793a0e7df13f76363a493dc27b6ea1']);
  const rows=fs.readFileSync(file,'utf8').trim().split('\n').map(JSON.parse);
  const offsets=fs.readFileSync(0);
  function tdb(tt) {
    const x=(tt-2415017.5)*4, i=Math.floor(x);
    return tt+(offsets.readDoubleLE(8*i)*(1-(x-i))+offsets.readDoubleLE(8*i+8)*(x-i))/DAY;
  }
  const engine=new (require(moduleDir).Engine)(kernel);
  engine.loadChiron(spk);
  process.env.SE_EPHE_PATH=ephe;
  const swiss=require(swissDir);
  swiss.swe_set_ephe_path(ephe);
  swiss.swe_set_jpl_file(path.basename(kernel));
  assert.equal(swiss.swe_version(),'2.09.03');
  const vs=flags=>(tt,id)=>{
    const row=engine.calcTdb(tdb(tt),id,flags);
    if(row.rflag!==flags||!row.xx.every(Number.isFinite)) throw Error('primary fallback');
    return row.xx;
  };
  const sw=flags=>(tt,id)=>{
    const row=swiss.swe_calc(tt,id,flags);
    const a=[row.longitude,row.latitude,row.distance,row.longitudeSpeed,row.latitudeSpeed];
    if(row.rflag!==flags||!a.every(Number.isFinite)) throw Error('Swiss fallback');
    return a;
  };
  const v=vs(257), s=sw(258), j=sw(257);
  if (process.argv[7]==='--latitude') {
    process.stdout.write(JSON.stringify(latitude(rows,v,s)));
    return;
  }
  const h=(tt,id)=>id===15?v(tt,id):j(tt,id);
  function rawSwiss(emission) {
    const pos=swiss.swe_calc(emission,15,139129);
    const r=[pos.rectAscension,pos.declination,pos.distance];
    if(pos.rflag!==139129||!r.every(Number.isFinite)) throw Error('geometric fallback');
    return r;
  }
  const controls=[];
  for(const [name,read] of [['VS',v],['VS_no_deflection',vs(769)],['Swiss',s],['Swiss_no_deflection',sw(770)]]) {
    controls.push(...sensitivity(rows,read,name));
  }
  const data=[];
  for(const [i,row] of rows.entries()) {
    if(!row.reference_within_limits) data.push(analyse(i,row,{v,s,j,h},tdb,rawSwiss));
  }
  assert.equal(data.length,1562);
  process.stdout.write(JSON.stringify({data,controls,hashes}));
}

module.exports={solve,equation};
if(require.main===module) main().catch(e=>{console.error(e);process.exitCode=1;});
