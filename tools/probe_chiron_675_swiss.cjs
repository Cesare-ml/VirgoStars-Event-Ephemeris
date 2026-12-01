/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Local development probe; the Swiss library and ephemeris are not included. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{createRequire}=require('node:module');
const START=1967598.5,END=1967602.5,STEP=0.5,BOUNDARY=1967601.5;
function probe(s){
  if(![s.SE_CHIRON,s.SE_SUN,s.SEFLG_SWIEPH,s.SEFLG_SPEED].every(Number.isInteger))throw Error('missing Swiss constants');
  const flags=s.SEFLG_SWIEPH|s.SEFLG_SPEED,rows=[];
  for(let jd=START;jd<=END;jd+=STEP){
    const sun=s.swe_calc(jd,s.SE_SUN,flags);
    if(!sun||sun.error||!Number.isInteger(sun.rflag)||!(sun.rflag&s.SEFLG_SWIEPH)||
       !Number.isFinite(sun.longitude)||sun.longitude<0||sun.longitude>=360)throw Error('Sun provider error or ephemeris fallback');
    const r=s.swe_calc(jd,s.SE_CHIRON,flags);
    if(jd<BOUNDARY){
      if(!r||typeof r.error!=='string'||!r.error.includes('restricted to JD 1967601.5'))throw Error('unexpected pre-boundary result');
      rows.push({jd_tt:jd,status:'provider_out_of_range',sun_longitude_deg:sun.longitude,sun_rflag:sun.rflag});
    }else{
      if(!r||r.error||!Number.isInteger(r.rflag)||!(r.rflag&s.SEFLG_SWIEPH)||
         ![r.longitude,r.latitude,r.distance,r.longitudeSpeed].every(Number.isFinite)||r.longitude<0||r.longitude>=360||r.distance<=0)
        throw Error('provider error or ephemeris fallback');
      rows.push({jd_tt:jd,status:'returned',sun_longitude_deg:sun.longitude,sun_rflag:sun.rflag,longitude_deg:r.longitude,latitude_deg:r.latitude,
        distance_au:r.distance,longitude_speed_deg_day:r.longitudeSpeed,rflag:r.rflag});
    }
  }
  return rows;
}
function digest(file){return crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');}
function main(){
  const args=process.argv.slice(2),opts={},names=['--backend','--ephe-dir','--seas-sha256','--output'];
  if(args.length===1&&args[0]==='--help'){console.log('Provide '+names.join(' '));return;}
  if(args.length!==names.length*2)throw Error('provide '+names.join(' '));
  for(let i=0;i<args.length;i+=2){if(!names.includes(args[i])||opts[args[i]])throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const name of names)if(!opts[name])throw Error('missing '+name);
  for(const name of ['--backend','--ephe-dir','--output'])if(!path.isAbsolute(opts[name]))throw Error('paths must be absolute');
  if(!/^[a-f0-9]{64}$/.test(opts['--seas-sha256']))throw Error('invalid expected hash');
  const file=path.join(opts['--ephe-dir'],'seas_06.se1'),hash=digest(file);
  if(hash!==opts['--seas-sha256'])throw Error('local asteroid file hash mismatch');
  const s=createRequire(opts['--backend'])('swisseph');process.env.SE_EPHE_PATH=opts['--ephe-dir'];s.swe_set_ephe_path(opts['--ephe-dir']);
  const result={kind:'LOCAL_CHIRON_675_SWISS_TT_BOUNDARY_NOT_VALIDATION',time_scale:'TT',
    observer:'Earth geocenter',coordinates:'apparent tropical ecliptic of date',swiss_version:s.swe_version(),
    seas_06_sha256_observed:hash,file_use_not_independently_verified:true,flags:'SEFLG_SWIEPH | SEFLG_SPEED',
    samples:probe(s),accuracy_verified:false,coverage_certified:false,safe_to_import:false,
    limitations:'Local provider boundary and matched samples only; files actually opened, historical accuracy, uncertainty and event completeness are unverified.'};
  const raw=Buffer.from(JSON.stringify(result,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
  console.log('probe SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module){try{main();}catch(e){console.error(e.message);process.exitCode=1;}}
module.exports={probe};
