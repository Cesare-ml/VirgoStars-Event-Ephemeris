/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Local midpoint research probe; it does not certify coverage or occultation. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {solarProjection,circular}=require('./probe_outer_virgostars.cjs');
const PAIRS={
  'uranus-pluto':{first:'UranusBarycenter',count:634,hash:'0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10'},
  'neptune-pluto':{first:'NeptuneBarycenter',count:584,hash:'fc4e58c61aa2702005e1dfcb580256d1250d3c31faf100e7ad8d1d999eade498'},
};
const KERNEL='476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da';
const SOURCE='TT-only diagnostic; input labelled UT1 is artificial and not an estimate of UT1';
function scan(engine,candidates,pair){
  const config=PAIRS[pair];
  if(!config||!Array.isArray(candidates)||candidates.length!==config.count)throw Error('unexpected pair or candidate count');
  const bodies=['Sun',config.first,'PlutoBarycenter'];
  return candidates.map((candidate,index)=>{
    const jd=Number(((candidate.start_jd_tt+candidate.end_jd_tt)/2).toFixed(8));
    if(!Number.isFinite(jd)||!(candidate.start_jd_tt<=jd&&jd<=candidate.end_jd_tt))throw Error('invalid candidate interval');
    const result=engine.calculateUt1(bodies,{jdUt1:jd,deltaTSeconds:0,uncertaintySeconds:0,source:SOURCE});
    if(!result||!result.epoch||result.epoch.jdTt!==jd||!Number.isFinite(result.epoch.jdTdb)||
       !Array.isArray(result.positions)||result.positions.length!==3)throw Error('invalid planetary result epoch');
    const positions={};
    result.positions.forEach((row,i)=>{
      if(!row||row.target!==bodies[i]||![row.eclipticLongitudeDeg,row.eclipticLatitudeDeg,row.distanceAu].every(Number.isFinite)||
         row.eclipticLongitudeDeg<0||row.eclipticLongitudeDeg>=360||Math.abs(row.eclipticLatitudeDeg)>90||row.distanceAu<=0)throw Error('invalid planetary position');
      positions[bodies[i]]={longitude_deg:row.eclipticLongitudeDeg,latitude_deg:row.eclipticLatitudeDeg,distance_au:row.distanceAu};
    });
    return {candidate_index:index,target_degrees:candidate.target_degrees,jd_tt:jd,jd_tdb:result.epoch.jdTdb,positions,
      residual_arcsec:circular(positions[config.first].longitude_deg,positions.PlutoBarycenter.longitude_deg,candidate.target_degrees)*3600,
      solar_projection:{first:solarProjection(positions.Sun,positions[config.first]),second:solarProjection(positions.Sun,positions.PlutoBarycenter)}};
  });
}
async function digest(file){const h=crypto.createHash('sha256');for await(const chunk of fs.createReadStream(file))h.update(chunk);return h.digest('hex');}
async function main(){
  const args=process.argv.slice(2),opts={},names=['--pair','--module','--native-sha256','--module-sha256','--kernel','--scan','--source-revision','--output'];
  if(args.length!==names.length*2)throw Error('provide '+names.join(' '));
  for(let i=0;i<args.length;i+=2){if(!names.includes(args[i])||opts[args[i]])throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const name of names)if(!opts[name])throw Error('missing '+name);
  for(const name of ['--module','--kernel','--scan','--output'])if(!path.isAbsolute(opts[name]))throw Error('paths must be absolute');
  for(const name of ['--module-sha256','--native-sha256'])if(!/^[a-f0-9]{64}$/.test(opts[name]))throw Error('invalid digest');
  if(!/^[a-f0-9]{40}$/.test(opts['--source-revision'])||!PAIRS[opts['--pair']])throw Error('invalid revision or pair');
  const pair=opts['--pair'],config=PAIRS[pair],modulePath=fs.realpathSync(opts['--module']);
  const native=path.join(path.dirname(modulePath),'native','virgostars_planetary.node');
  if(await digest(modulePath)!==opts['--module-sha256']||await digest(native)!==opts['--native-sha256']||await digest(opts['--kernel'])!==KERNEL)throw Error('module, native or kernel digest mismatch');
  const stat=fs.statSync(opts['--scan']);if(stat.size>2*1024*1024)throw Error('scan too large');
  const bytes=fs.readFileSync(opts['--scan']);if(crypto.createHash('sha256').update(bytes).digest('hex')!==config.hash)throw Error('scan digest mismatch');
  const input=JSON.parse(bytes);
  if(input.kind!=='UNREVIEWED_OUTER_PLUTO_TT_CANDIDATE_BRACKETS'||input.pair!==pair||input.time_scale!=='TT'||
     input.coverage_certified!==false||input.accuracy_verified!==false||input.safe_to_import!==false)throw Error('invalid scan metadata');
  const {PlanetaryEngine}=require(modulePath),engine=new PlanetaryEngine(opts['--kernel']);
  try{
    const report={kind:'UNREVIEWED_OUTER_PLUTO_SOLAR_MIDPOINT_PROBE',pair,time_scale:'TT',input_scan_sha256:config.hash,
      kernel_sha256_observed:KERNEL,wrapper_sha256_observed:opts['--module-sha256'],native_sha256_observed:opts['--native-sha256'],
      source_revision_self_reported:opts['--source-revision'],native_build_attested:false,
      time_adapter:'Artificial UT1 label equals TT; deltaT=0 solely to address TT, not an actual UT1 or historical delta-T claim.',
      solar_projection_method:'Apparent-center spherical separation; nominal solar radius 695700 km; 30 arcsec limb guard is heuristic, not uncertainty or physical ray tracing.',
      samples:scan(engine,input.candidates,pair),accuracy_verified:false,coverage_certified:false,safe_to_import:false};
    const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
    console.log('probe SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
  }finally{engine.close();}
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={PAIRS,scan};
