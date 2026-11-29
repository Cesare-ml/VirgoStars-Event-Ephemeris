// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
// Compare an explicitly supplied experimental archive with a pinned manifest.
'use strict';
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const [archive,sha,manifest,manifestSha,installedModule]=process.argv.slice(2);
if(!archive||!/^[0-9a-f]{64}$/.test(sha||'')||!manifest||!/^[0-9a-f]{64}$/.test(manifestSha||'')||![6,7].includes(process.argv.length)||(installedModule&&!path.isAbsolute(installedModule)))throw Error('usage: node verify_compact_node.cjs ARCHIVE SHA256 MANIFEST MANIFEST_SHA256 [ABSOLUTE_INSTALLED_MODULE]');
const {CompactAspectArchive}=require(installedModule||'../bindings/event-node/index.js');
const raw=fs.readFileSync(manifest);if(raw.length>16*1024*1024||createHash('sha256').update(raw).digest('hex')!==manifestSha)throw Error('manifest mismatch');
const m=JSON.parse(raw);
if(m.kind!=='LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE'||m.coverage_certified!==false||m.accuracy_verified!==false||m.safe_to_import!==false||!Array.isArray(m.interval_summary)||m.interval_summary.length!==2203)throw Error('invalid manifest');
const expected=m.sources.map(s=>s.sha256).sort();
const days=y=>365n*y+(y+3n)/4n-(y+99n)/100n+(y+399n)/400n,start=y=>(days(BigInt(y))-days(1970n))*86400000000n;
const reader=new CompactAspectArchive(archive,sha,{assumeUtcPosix:true});let total=0,grouped=0,index=0;
try{
  for(const row of m.interval_summary){
    const label=row.interval,lo=label==='before'?-(1n<<63n):label==='after'?start(2201):start(label),hi=label==='before'?start(0):label==='after'?(1n<<63n)-1n:start(label+1);
    const result=reader.getAspectsBetweenMicros(lo,hi);let groups=0,prev=null;
    for(const e of result.events){const key=JSON.stringify([e.timestamp_us,e.body_a,e.body_b,e.aspect]);if(key!==prev)groups++;prev=key;}
    if(result.source_sha256.length!==expected.length||result.source_sha256.some((x,i)=>x!==expected[i])||result.events.length!==row.source_occurrences||groups!==row.exact_grouped_records)throw Error('parity failed: '+label);
    total+=result.events.length;grouped+=groups;if(++index%250===0)console.log(`Validated ${index}/2203 intervals`);
  }
  if(total!==m.source_occurrences||grouped!==m.exact_grouped_records)throw Error('total parity failed');
  console.log(`PASS unreviewed compact archive: ${total} occurrences, ${grouped} groups, 2203 intervals`);
}finally{reader.close();}
