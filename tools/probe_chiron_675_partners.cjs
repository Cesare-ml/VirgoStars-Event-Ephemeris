/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Local finite-grid diagnostic. It does not certify aspect coverage. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{createRequire}=require('node:module');
const BODIES={Sun:'SE_SUN',Moon:'SE_MOON',Mercury:'SE_MERCURY',Venus:'SE_VENUS',Mars:'SE_MARS',
  Jupiter:'SE_JUPITER',Saturn:'SE_SATURN',Uranus:'SE_URANUS',Neptune:'SE_NEPTUNE',Pluto:'SE_PLUTO',
  'true Node':'SE_TRUE_NODE','osc. Apogee':'SE_OSCU_APOG'};
function probe(s,grid='coarse'){
  if(!['coarse','refined'].includes(grid))throw Error('invalid grid');
  const flags=s.SEFLG_SWIEPH|s.SEFLG_SPEED;
  if(![s.SEFLG_SWIEPH,s.SEFLG_SPEED,...Object.values(BODIES).map(k=>s[k])].every(Number.isInteger))throw Error('missing Swiss constants');
  const rows=[];
  const [start,end,step]=grid==='coarse'?[1967598.5,1967602.5,0.5]:[1967599,1967600.5,0.125];
  for(let jd=start;jd<=end;jd+=step){
    const positions={};
    for(const [name,id] of Object.entries(BODIES)){
      const r=s.swe_calc(jd,s[id],flags);
      if(!r||r.error||!Number.isInteger(r.rflag)||!(r.rflag&s.SEFLG_SWIEPH)||
         !Number.isFinite(r.longitude)||r.longitude<0||r.longitude>=360)throw Error('provider error or ephemeris fallback');
      positions[name]=r.longitude;
    }
    positions['true Node Sud']=(positions['true Node']+180)%360;
    positions['osc. Perigee']=(positions['osc. Apogee']+180)%360;
    rows.push({jd_tt:jd,longitudes_deg:positions});
  }
  return rows;
}
function main(){
  const args=process.argv.slice(2),opts={},names=['--backend','--ephe-dir','--output','--grid'];
  if(args.length===1&&args[0]==='--help'){console.log('Provide '+names.join(' '));return;}
  if(args.length!==6&&args.length!==8)throw Error('provide --backend --ephe-dir --output and optional --grid');
  for(let i=0;i<args.length;i+=2){if(!names.includes(args[i])||opts[args[i]])throw Error('invalid option');opts[args[i]]=args[i+1];}
  for(const name of ['--backend','--ephe-dir','--output'])if(!opts[name]||!path.isAbsolute(opts[name]))throw Error('all paths must be absolute');
  const grid=opts['--grid']||'coarse';if(!['coarse','refined'].includes(grid))throw Error('invalid grid');
  const s=createRequire(opts['--backend'])('swisseph');process.env.SE_EPHE_PATH=opts['--ephe-dir'];s.swe_set_ephe_path(opts['--ephe-dir']);
  const report={kind:grid==='coarse'?'LOCAL_CHIRON_PARTNER_675_GRID_NOT_COVERAGE':'LOCAL_CHIRON_PARTNER_675_REFINED_GRID_NOT_COVERAGE',time_scale:'TT',observer:'Earth geocenter',
    coordinates:'apparent tropical ecliptic of date',swiss_version:s.swe_version(),flags:'SEFLG_SWIEPH | SEFLG_SPEED',
    file_use_not_independently_verified:true,derived_points:'south true node and osculating perigee are antipodes of north true node and osculating apogee',
    samples:probe(s,grid),accuracy_verified:false,coverage_certified:false,safe_to_import:false,
    limitations:'Finite samples, local Swiss and lunar-point conventions; source files actually opened and all physical events remain unverified.'};
  const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');fs.writeFileSync(opts['--output'],raw,{flag:'wx'});
  console.log('probe SHA-256',crypto.createHash('sha256').update(raw).digest('hex'));
}
if(require.main===module){try{main();}catch(e){console.error(e.message);process.exitCode=1;}}
module.exports={BODIES,probe};
