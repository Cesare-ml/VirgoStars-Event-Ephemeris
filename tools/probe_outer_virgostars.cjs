/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Explicit local cross-project research probe; no kernel or addon is bundled. */
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');

const SCAN='40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494';
const KERNEL='476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da';
const TARGETS=[0,60,90,120,180,240,270,300];
const bodies=['Sun','UranusBarycenter','NeptuneBarycenter'];
const source='TT-only diagnostic; input labelled UT1 is artificial and not an estimate of UT1';
const SUN_RADIUS_KM=695700,AU_KM=149597870.7,LIMB_GUARD_ARCSEC=30;

function circular(a,b,target){
  if(![a,b].every(Number.isFinite)||!TARGETS.includes(target))throw Error('invalid longitude or target');
  return ((a-b-target+540)%360+360)%360-180;
}
function positions(engine,jd){
  if(!Number.isFinite(jd))throw Error('invalid JD TT');
  const result=engine.calculateUt1(bodies,{jdUt1:jd,deltaTSeconds:0,uncertaintySeconds:0,source});
  if(!result||!result.epoch||result.epoch.jdTt!==jd||!Number.isFinite(result.epoch.jdTdb)||
     !Array.isArray(result.positions)||result.positions.length!==3)throw Error('invalid planetary result epoch');
  const out={};
  for(let i=0;i<3;i++){
    const r=result.positions[i];
    if(!r||r.target!==bodies[i]||![r.eclipticLongitudeDeg,r.eclipticLatitudeDeg,r.distanceAu].every(Number.isFinite)||
       r.eclipticLongitudeDeg<0||r.eclipticLongitudeDeg>=360||Math.abs(r.eclipticLatitudeDeg)>90||r.distanceAu<=0)throw Error('invalid planetary position');
    out[bodies[i]]={longitude_deg:r.eclipticLongitudeDeg,latitude_deg:r.eclipticLatitudeDeg,distance_au:r.distanceAu};
  }
  return {jd_tt:jd,jd_tdb:result.epoch.jdTdb,positions:out};
}
function residual(row,target){return circular(row.positions.UranusBarycenter.longitude_deg,row.positions.NeptuneBarycenter.longitude_deg,target);}
function solarProjection(sun,target){
  const ratio=SUN_RADIUS_KM/(sun.distance_au*AU_KM);
  if(!(ratio>0&&ratio<1)||!(target.distance_au>0))throw Error('invalid solar projection geometry');
  const vector=p=>{const lon=p.longitude_deg*Math.PI/180,lat=p.latitude_deg*Math.PI/180;
    return [Math.cos(lat)*Math.cos(lon),Math.cos(lat)*Math.sin(lon),Math.sin(lat)];};
  const a=vector(sun),b=vector(target),dot=a.reduce((sum,v,i)=>sum+v*b[i],0);
  const cross=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const separation=Math.atan2(Math.hypot(...cross),dot)*180/Math.PI;
  const radius=Math.asin(ratio)*180/Math.PI,offset=(separation-radius)*3600;
  let status;
  if(target.distance_au<=sun.distance_au+SUN_RADIUS_KM/AU_KM)status='not_certainly_behind_sun';
  else if(Math.abs(offset)<=LIMB_GUARD_ARCSEC)status='near_apparent_limb';
  else status=offset<0?'inside_apparent_disk':'outside_apparent_disk';
  return {status,separation_degrees:separation,apparent_solar_radius_degrees:radius,limb_offset_arcsec:offset};
}
function signChange(a,b){return Number.isFinite(a)&&Number.isFinite(b)&&a*b<0&&Math.abs(a-b)<180;}
function scan(engine,candidates){
  if(!Array.isArray(candidates)||candidates.length!==660)throw Error('expected 660 pinned scan candidates');
  return candidates.map((c,index)=>{
    const jd=Number(((c.start_jd_tt+c.end_jd_tt)/2).toFixed(8));
    if(!TARGETS.includes(c.target_degrees)||!(c.start_jd_tt<=jd&&jd<=c.end_jd_tt))throw Error('invalid candidate');
    const row=positions(engine,jd);
    return {candidate_index:index,target_degrees:c.target_degrees,...row,residual_arcsec:residual(row,c.target_degrees)*3600,
      solar_projection:{uranus:solarProjection(row.positions.Sun,row.positions.UranusBarycenter),
                        neptune:solarProjection(row.positions.Sun,row.positions.NeptuneBarycenter)}};
  });
}
function solarRefine(engine){
  const grid=[];
  for(let i=0;i<37;i++){
    const jd=Number((2033492.41744359+i*100/86400).toFixed(8)),row=positions(engine,jd);
    grid.push({jd_tt:jd,residual_degrees:residual(row,120)});
  }
  const pairs=[];
  for(let i=1;i<grid.length;i++)if(signChange(grid[i-1].residual_degrees,grid[i].residual_degrees))pairs.push([grid[i-1],grid[i]]);
  if(pairs.length!==1||grid.some(x=>x.residual_degrees===0))throw Error('ambiguous solar-case grid');
  let [lo,hi]=pairs[0];
  while((hi.jd_tt-lo.jd_tt)*86400>1){
    const mid=lo.jd_tt+(hi.jd_tt-lo.jd_tt)/2,row=positions(engine,mid),value=residual(row,120);
    if(value===0)throw Error('exact zero requires separate handling');
    const sample={jd_tt:mid,residual_degrees:value};
    if(signChange(lo.residual_degrees,value))hi=sample;
    else if(signChange(value,hi.residual_degrees))lo=sample;
    else throw Error('ambiguous solar-case bisection');
  }
  return {grid,bracket:[lo,hi]};
}
function modernGuard(engine){
  const cases=[{label:'855',jd_tt:2033492.45911026,expected:'OUT_OF_RANGE'},
               {label:'1993',jd_tt:2449020.83832169,expected:'returned'},
               {label:'2150',jd_tt:2506331.5,expected:'OUT_OF_RANGE'}];
  return cases.map(({label,jd_tt,expected})=>{
    let result,code;
    try{result=engine.calculateModernPlanetsUt1(['UranusBarycenter'],{jdUt1:jd_tt,deltaTSeconds:0,uncertaintySeconds:0,source});}
    catch(error){code=error&&error.code;}
    if(expected==='returned'){
      if(code||!result||!result.epoch||result.epoch.jdTt!==jd_tt||!Array.isArray(result.positions)||result.positions.length!==1||
         result.positions[0].target!=='UranusBarycenter')throw Error('unexpected modern-epoch behavior');
    }else if(code!==expected)throw Error('unexpected modern-epoch error');
    return {label,jd_tt,result:expected};
  });
}
async function digest(file){const h=crypto.createHash('sha256');for await(const chunk of fs.createReadStream(file))h.update(chunk);return h.digest('hex');}
function readBounded(file,limit){
  const fd=fs.openSync(file,'r'),buffer=Buffer.alloc(limit+1);let length=0;
  try{while(length<buffer.length){const n=fs.readSync(fd,buffer,length,buffer.length-length,null);if(n===0)break;length+=n;}}
  finally{fs.closeSync(fd);}
  if(length>limit)throw Error('scan exceeds size limit');return buffer.subarray(0,length);
}
async function main(){
  const argv=process.argv.slice(2), opts={};
  const names=['--module','--native-sha256','--module-sha256','--kernel','--scan','--source-revision','--output'];
  if(argv.length!==names.length*2)throw Error('provide '+names.join(' '));
  for(let i=0;i<argv.length;i+=2){if(!names.includes(argv[i])||opts[argv[i]])throw Error('invalid option');opts[argv[i]]=argv[i+1];}
  for(const name of names)if(!opts[name])throw Error('missing '+name);
  for(const name of ['--module','--kernel','--scan','--output'])if(!path.isAbsolute(opts[name]))throw Error('paths must be absolute');
  for(const name of ['--module-sha256','--native-sha256'])if(!/^[a-f0-9]{64}$/.test(opts[name]))throw Error('expected lowercase SHA-256');
  if(!/^[a-f0-9]{40}$/.test(opts['--source-revision']))throw Error('source revision must be 40 lowercase hex digits');
  const modulePath=fs.realpathSync(opts['--module']);
  if(await digest(modulePath)!==opts['--module-sha256'])throw Error('module digest mismatch');
  const nativeDir=path.join(path.dirname(modulePath),'native');
  const platform=path.join(nativeDir,`${process.platform}-${process.arch}`,'virgostars_planetary.node');
  const native=fs.existsSync(platform)?platform:path.join(nativeDir,'virgostars_planetary.node');
  if(await digest(native)!==opts['--native-sha256'])throw Error('native digest mismatch');
  if(await digest(opts['--kernel'])!==KERNEL)throw Error('kernel digest mismatch');
  const bytes=readBounded(opts['--scan'],2*1024*1024);if(crypto.createHash('sha256').update(bytes).digest('hex')!==SCAN)throw Error('scan digest mismatch');
  const input=JSON.parse(bytes);
  if(input.kind!=='UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS'||input.time_scale!=='TT'||
     input.coverage_certified!==false||input.accuracy_verified!==false||input.safe_to_import!==false)throw Error('invalid scan metadata');
  const {PlanetaryEngine}=require(modulePath),engine=new PlanetaryEngine(opts['--kernel']);
  try{
    const samples=scan(engine,input.candidates),solar_refinement=solarRefine(engine),modern_guard=modernGuard(engine);
    const report={kind:'UNREVIEWED_VIRGOSTARS_PLANETARY_TT_MIDPOINT_PROBE',time_scale:'TT',
      input_scan_sha256:SCAN,kernel_sha256_observed:KERNEL,wrapper_sha256_observed:opts['--module-sha256'],
      native_sha256_observed:opts['--native-sha256'],source_revision_self_reported:opts['--source-revision'],
      native_build_attested:false,time_adapter:'Artificial UT1 label equals TT; deltaT=0 solely to address TT, not an actual UT1 or historical delta-T claim.',
      solar_projection_method:'Apparent-center spherical separation; nominal solar radius 695700 km; 30 arcsec limb guard is heuristic, not uncertainty or physical ray tracing.',
      samples,solar_refinement,modern_guard,accuracy_verified:false,coverage_certified:false,safe_to_import:false};
    const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
    console.log('probe SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
  }finally{engine.close();}
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={circular,positions,residual,solarProjection,signChange,scan,solarRefine,modernGuard};
