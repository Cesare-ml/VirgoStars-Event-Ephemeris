/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
 * See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
 */
'use strict';


const { Worker, isMainThread, parentPort, workerData } = require('node:worker_threads');
const { execFileSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

const START = 2415020.5;
const END = 2488069.5;
const PARTNERS = ['Sun','Moon','Mercury','Venus','Mars','Jupiter','Saturn','Uranus','Neptune',
  'Pluto','true Node','true Node Sud','osc. Apogee','osc. Perigee'];
const IDS = [0,1,2,3,4,5,6,7,8,9,11,11,13,13];
const ASPECTS = {0:'conjunction', 60:'sextile', 90:'square', 120:'trine', 180:'opposition',
  240:'trine', 270:'square', 300:'sextile'};
const DAY = 86400;
const wrap = x => ((x % 360) + 360) % 360;
const signed = x => wrap(x + 180) - 180;
const midpoint = row => (row.start_jd_tt + row.end_jd_tt) / 2;
const direction = v => v < 0 ? 'retrograde' : 'direct';
const key = r => JSON.stringify([r.family, r.body_b, r.target_degrees, r.sign_index, r.phase, r.motion_after, r.direction]);
const order = (a,b) => a.start_jd_tt - b.start_jd_tt || (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0);

function crossing(x, y) {
  return (x === 0 && y !== 0) || x*y < 0;
}

function root(a, b, x, y, f) {
  if (!crossing(x,y) || ![a,b,x,y].every(Number.isFinite) || a >= b) throw Error('unbracketed root');
  if (x === 0) return {start_jd_tt:a, end_jd_tt:a};
  while ((b - a) * DAY > 0.25) {
    const m = (a + b)/2, z = f(m);
    if (!Number.isFinite(z)) throw Error('invalid refinement');
    if (z === 0) return {start_jd_tt:m, end_jd_tt:m};
    if (x*z > 0) { a = m; x = z; } else { b = m; }
  }
  return {start_jd_tt:a, end_jd_tt:b};
}

// One stencil for both implementations. Sign changes in acceleration must
// persist across a half day, as in the main TT longitudinal peak catalog.
function stencil(lon, t, h = 0.5) {
  const centre = lon(t);
  const a = signed(lon(t-2*h)-centre), b = signed(lon(t-h)-centre);
  const d = signed(lon(t+h)-centre), e = signed(lon(t+2*h)-centre);
  return [(8*(d-b) - (e-a))/(12*h), (16*(b+d) - (a+e))/(12*h*h)];
}

function angular(a,b,x,y,fn,emit,split=true) {
  if (![...x,...y].every(Number.isFinite)) throw Error('nonfinite relative coordinate');
  const delta = signed(y[0]-x[0]);
  if (Math.abs(delta) > 12) throw Error('ambiguous grid step');
  const target = wrap(Math.round(x[0]/30)*30);
  if (!Object.hasOwn(ASPECTS, target)) return;
  const u = signed(x[0]-target), v = u + delta;
  // Split near reversals to recover a possible double transit even when
  // both endpoints are on the same side of the directed target.
  if (split && x[1]*y[1] < 0 && Math.min(Math.abs(u), Math.abs(v)) <= 1) {
    const turn = midpoint(root(a,b,x[1],y[1],t => fn(t)[1]));
    if (a < turn && turn < b) {
      const state = fn(turn);
      angular(a,turn,x,state,fn,emit,false);
      angular(turn,b,state,y,fn,emit,false);
      return;
    }
  }
  if (crossing(u,v)) emit(target, root(a,b,u,v,t => signed(fn(t)[0]-target)));
}

function scan({moduleDir,kernel,spk,offsets,first,last,step}) {
  const engine = new (require(moduleDir).Engine)(kernel);
  engine.loadChiron(spk);
  // Geocentric ERFA TT→TDB offsets sampled at six-hour intervals.
  const table = new Float64Array(offsets);
  function state(t,id) {
    const index = (t - START + 3)*4, i = Math.floor(index);
    const tdb = t + (table[i] + (index-i)*(table[i+1]-table[i]))/DAY;
    if (!Number.isFinite(tdb)) throw Error('missing TT offset');
    const p = engine.calcTdb(tdb,id,257);
    if (p.rflag !== 257 || p.xx.length !== 6 || !p.xx.every(Number.isFinite)) throw Error('provider result');
    return p.xx;
  }
  const out = [];
  const emit = (family, bracket, fields) => out.push({body:'Chiron',family,...bracket,...fields});
  const cache = new Map();
  function chiron(t) {
    if (!Number.isInteger(16*t)) return state(t,15);
    if (!cache.has(t)) cache.set(t,state(t,15));
    return cache.get(t);
  }
  const peak = t => stencil(x => chiron(x)[0], t);
  const lat = t => chiron(t)[1] - state(t,0)[1];
  const relative = (p, c) => [wrap(p[0]-c[0]), p[3]-c[3]];
  function sample(t) {
    const c = chiron(t);
    const partners = IDS.map((id,i) => [11,13].includes(i) ? null : state(t,id));
    return { c, partners, accel:t>=START+1 && t<=END-1 ? peak(t)[1] : null, lat:c[1] - partners[0][1] };
  }
  let prev = sample(first);
  for (let a = first; a < last; a += step) {
    const b = a + step, now = sample(b);
    const x = prev.c, y = now.c;
    const sign = wrap(Math.round(x[0]/30)*30);
    const u = signed(x[0]-sign), v = u + signed(y[0]-x[0]);
    if (crossing(u,v)) {
      const bracket = root(a,b,u,v,t => signed(chiron(t)[0]-sign));
      emit('ingress', bracket, {sign_index:(sign/30+(v>u?0:11))%12, motion_after:direction(v-u)});
    }
    if (crossing(x[3],y[3])) {
      const bracket = root(a,b,x[3],y[3],t => chiron(t)[3]);
      emit('station', bracket, {motion_after:direction(y[3])});
      emit('synod_phase', bracket, {phase:y[3]<0?'R2':'D4'});
    }
    if (prev.accel!==null && now.accel!==null && crossing(prev.accel,now.accel)) {
      const bracket = root(a,b,prev.accel,now.accel,t => peak(t)[1]);
      const t = midpoint(bracket), speed = peak(t)[0];
      if (speed*now.accel<0 && speed*peak(t-0.5)[1]>0 && speed*peak(t+0.5)[1]<0) {
        emit('speed_peak', bracket, {direction:direction(speed), speed_degrees_per_day:speed});
      }
    }
    if (crossing(prev.lat, now.lat)) {
      emit('latitude_synod_phase',root(a,b,prev.lat,now.lat,lat),{phase:now.lat>0?'D1':'R3'});
    }
    if (crossing(x[4],y[4])) {
      const rate = t=>chiron(t)[4];
      const bracket = root(a,b,x[4],y[4],rate);
      emit('latitude_synod_phase',bracket,{phase:y[4]<0?'R2':'D4'});
    }
    for (let i=0; i<PARTNERS.length; i++) {
      if (!now.partners[i]) continue;
      angular(a,b,relative(prev.partners[i],x),relative(now.partners[i],y),
        t => relative(state(t,IDS[i]),chiron(t)), (target,bracket) => {
          emit('aspect',bracket,{body_b:PARTNERS[i],target_degrees:target,aspect:ASPECTS[target]});
          if (i===0 && (target===0 || target===180)) {
            emit('synod_phase',bracket,{phase:target===0?'D1':'R3'});
          }
          if (i===10 || i===12) {
            const opposite = wrap(target+180);
            if (Object.hasOwn(ASPECTS, opposite)) {
              emit('aspect',bracket,{body_b:PARTNERS[i+1],target_degrees:opposite,aspect:ASPECTS[opposite]});
            }
          }
        });
    }
    prev = now;
  }
  return out;
}

function latitudeCycles(input) {
  const phases = input.filter(r => r.family==='latitude_synod_phase').sort(order);
  const result = input.filter(r => r.family!=='latitude_synod_phase');
  let i = phases.findIndex(r=>r.phase==='D1');
  while (i >= 0) {
    const end = phases.findIndex((r,k)=>k>i && r.phase==='D1');
    if (end < 0) break;
    const cycle = phases.slice(i,end);
    const r3 = cycle.findIndex(r=>r.phase==='R3');
    const r2 = cycle.slice(1,r3).find(r=>r.phase==='R2');
    const d4 = cycle.slice(r3+1).find(r=>r.phase==='D4');
    if (r3 < 0 || !r2 || !d4 || cycle.filter(r=>r.phase==='R3').length!==1) throw Error('incomplete latitude cycle');
    for (const phase of [cycle[0],r2,cycle[r3],d4]) {
      result.push({...phase,cycle_start_jd_tt:cycle[0].start_jd_tt});
    }
    i=end;
  }
  return result.sort(order);
}

async function hash(file) {
  const h = createHash('sha256');
  for await (const chunk of fs.createReadStream(file)) h.update(chunk);
  return h.digest('hex');
}

async function generate(moduleDir,kernel,spk,python,step) {
  assert.ok([0.25,0.125,0.0625].includes(step));
  const paths = [kernel,spk,path.join(moduleDir,'native','virgostars_ephemeris.node'),path.join(moduleDir,'index.js')];
  const ids = await Promise.all(paths.map(hash));
  assert.deepEqual(ids, [
    '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da',
    '3bf6d28397afd4fdda6634cfc3d0601cdf0ff7a945f08028b4a440820cf73ace',
    'e23fb0e695ad418106d12ffebb4fab58f17fa704e44be3c840ae28d7f48a509b',
    '6d21342856d1554db20e2f5e4159def9a962d75ac7ed3ff050757d9e968c76b7'
  ]);
  const py = 'import sys,numpy as np,erfa;assert erfa.__version__=="2.0.1.5";t=np.arange(2415017.5,2488073,.25);sys.stdout.buffer.write(erfa.dtdb(2451545,t-2451545,0,0,0,0).astype("<f8").tobytes())';
  const raw = execFileSync(python,['-c',py],{maxBuffer:4000000});
  const offsets = new SharedArrayBuffer(raw.length);
  new Uint8Array(offsets).set(raw);
  const jobs = 8;
  const parts = Array.from({length:jobs},(_,i) => new Promise((resolve,reject) => {
    const first = START+Math.floor(i*(END-START)/jobs), last = START+Math.floor((i+1)*(END-START)/jobs);
    const worker = new Worker(__filename,{workerData:{moduleDir,kernel,spk,first,last,step,offsets}});
    worker.on('error',reject);
    worker.on('message',resolve);
    worker.on('exit',code=>{if(code!==0)reject(Error('worker failed'));});
  }));
  const rows = latitudeCycles((await Promise.all(parts)).flat());
  for (const [index,row] of rows.entries()) {
    assert.ok(START<=row.start_jd_tt && row.start_jd_tt<END && row.end_jd_tt>=row.start_jd_tt);
    assert.ok((row.end_jd_tt-row.start_jd_tt)*DAY<=0.25);
    if (index>0) assert.ok(order(rows[index-1],row)<0);
  }
  for (const body of PARTNERS) assert.ok(rows.some(r=>r.body_b===body));
  const sequence = rows.filter(r=>r.family==='synod_phase').map(r=>r.phase);
  const stages = ['D1','R2','R3','D4'];
  if (!sequence.every((x,i)=> i===0 || x===stages[(stages.indexOf(sequence[i-1])+1)%4])) throw Error('unexpected synod order');
  return rows;
}

if (!isMainThread) parentPort.postMessage(scan(workerData));

function discrepancies(primary, reference) {
  const sortBySeries = rows => [...rows].sort((a,b) => key(a)<key(b)?-1:key(a)>key(b)?1:order(a,b));
  const a = sortBySeries(primary), b = sortBySeries(reference);
  assert.equal(a.length, b.length);
  const disjoint = [];
  for (let i=0; i<a.length; i++) {
    assert.equal(key(a[i]),key(b[i]));
    if (Math.max(a[i].start_jd_tt,b[i].start_jd_tt)>Math.min(a[i].end_jd_tt,b[i].end_jd_tt)) {
      disjoint.push({primary:a[i],reference:b[i]});
    }
  }
  return disjoint;
}

function compareScans(primary, reference) {
  assert.deepEqual(discrepancies(primary,reference),[]);
}

function referenceCheck(row, read) {
  const t = midpoint(row);
  const position = (jd,i=15) => read(jd,i)[0];
  const turn = row.family==='station' || (row.family.includes('synod') && ['R2','D4'].includes(row.phase));
  if (row.family==='speed_peak') {
    const direct = row.direction==='direct';
    const before = stencil(position,t-1800/DAY)[1], after = stencil(position,t+1800/DAY)[1];
    const v = stencil(position,t)[0], error = Math.abs(v-row.speed_degrees_per_day);
    return {pass:(direct ? v>0 && before>0 && after<0 : v<0 && before<0 && after>0)
             && error<=0.0002, speed_error:error};
  }
  if (turn) {
    const coordinate = row.family==='latitude_synod_phase' ? 1 : 0;
    const decreasing = row.phase==='R2' || row.motion_after==='retrograde';
    const slope = jd=>signed(read(jd+300/DAY,15)[coordinate]-read(jd-300/DAY,15)[coordinate]);
    const a=slope(t-3600/DAY), b=slope(t+3600/DAY);
    return {pass:decreasing ? a>0 && b<0 : a<0 && b>0};
  }
  const i = PARTNERS.indexOf(row.body_b);
  const lunarPoint = i>=10;
  const margin = (lunarPoint ? 600 : 120)/DAY;
  function residual(jd) {
    switch (row.family) {
      case 'aspect':
        assert.ok(i>=0);
        return signed(position(jd,IDS[i]) + ([11,13].includes(i)?180:0) - position(jd) - row.target_degrees);
      case 'synod_phase':
        return signed(position(jd,0)-position(jd)-(row.phase==='D1'?0:180));
      case 'latitude_synod_phase':
        return read(jd,15)[1]-read(jd,0)[1];
      case 'ingress':
        return signed(position(jd) - (row.sign_index+(row.motion_after==='retrograde'?1:0))*30);
      default: throw Error('unexpected family');
    }
  }
  const left = residual(row.start_jd_tt-margin), right = residual(row.end_jd_tt+margin);
  const error = Math.abs(residual(t))*3600;
  let opposite = left*right < 0 && Math.abs(left-right)<180;
  if (row.family==='ingress') opposite &&= direction(right-left)===row.motion_after;
  if (row.family==='latitude_synod_phase') opposite &&= (right>left)===(row.phase==='D1');
  return {pass:opposite && error<=(lunarPoint?5:1), angular_error_arcsec:error, crosses:opposite};
}

async function validate(rows,swissDir,epheDir) {
  const files = ['seas_18.se1','semo_18.se1','sepl_18.se1'].map(f=>path.join(epheDir,f));
  files.push(path.join(swissDir,'build','Release','swisseph.node'));
  assert.deepEqual(await Promise.all(files.map(hash)),[
    '0afe3f94769b6718082411c2c4fb06bf9d1aaa6c0bc1bad8f8b8725421ef8748',
    'ecfa54dbf5bc0b5a9bc3e04ed28629a821e98625eacae38f4070593bba0e2980',
    '0b7e416e3c1be9e6a0dd1d711dae7f7685793a0e7df13f76363a493dc27b6ea1',
    '1e7af2ee626ed1e6aa2db77b6d1ee0a991beb06e6e51a14431c302084bdc4698',
  ]);
  const swiss = require(swissDir);
  process.env.SE_EPHE_PATH = epheDir;
  swiss.swe_set_ephe_path(epheDir);
  assert.equal(swiss.swe_version(),'2.09.03');
  function read(jd,id) {
    const r = swiss.swe_calc(jd,id,258);
    if (!r || r.error || r.rflag!==258 || ![r.longitude,r.latitude].every(Number.isFinite)) {
      throw Error('Swiss fallback or unavailable result');
    }
    return [r.longitude,r.latitude];
  }
  const totals = {};
  for (const row of rows) {
    const result = referenceCheck(row,read);
    const group = row.family;
    const stats = totals[group] ??= {records:0,passes:0};
    stats.records++;
    row.reference_within_limits = result.pass;
    if (result.pass) stats.passes++;
    if (result.crosses===false) stats.no_crossing = (stats.no_crossing??0)+1;
    for(const field of ['angular_error_arcsec','speed_error']) {
      if (field in result) stats[field]=Math.max(stats[field]??0,result[field]);
    }
  }
  console.log('Swiss comparison',JSON.stringify(totals));
  return rows;
}

module.exports={generate,compareScans,referenceCheck,validate,latitudeCycles,angular,root,stencil,discrepancies};

async function main() {
  const [m,k,s,p,swiss,output,audit] = process.argv.slice(2);
  if (audit !== undefined && audit !== '--audit-90min') throw Error('expected --audit-90min');
  if (!output || fs.existsSync(output)) throw Error('Provide new output filename');
  if (![m,k,s,swiss].every(file=>path.isAbsolute(file))) throw Error('Provide absolute provider and kernel paths');
  const fine = await generate(m,k,s,p,0.125);
  console.log('Three-hour scan',fine.length);
  const coarse = await generate(m,k,s,p,0.25);
  console.log('Six-hour scan',coarse.length);
  compareScans(fine,coarse);
  if (audit) {
    const finer = await generate(m,k,s,p,0.0625);
    console.log('Ninety-minute sensitivity study',finer.length,discrepancies(fine,finer));
  }
  await validate(fine,swiss,path.dirname(k));
  fs.writeFileSync(output,fine.map(r=>JSON.stringify(r)+'\n').join(''),{flag:'wx'});
}
if (isMainThread && require.main===module) main().catch(e=>{console.error(e);process.exitCode=1;});
