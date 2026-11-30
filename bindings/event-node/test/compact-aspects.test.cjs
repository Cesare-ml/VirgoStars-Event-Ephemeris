// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {tmpdir}=require('node:os'),{join}=require('node:path'),{createHash}=require('node:crypto'),{gzipSync}=require('node:zlib');
const {CompactAspectArchive}=require('../index.js');
const digest=data=>createHash('sha256').update(data).digest('hex');
function fixture(){
  const records=Buffer.alloc(57);
  for(const [i,t,source,row,occ] of [[0,0n,0,0,0],[1,0n,1,3,0],[2,1000000n,0,0,1]]){
    const o=i*19;records.writeBigInt64LE(t,o);records.writeUInt16LE(source,o+8);records.writeUInt32LE(row,o+10);
    records.writeUInt16LE(occ,o+14);records[o+16]=0;records[o+17]=1;records[o+18]=0;
  }
  const compressed=gzipSync(records);
  const head=Buffer.from(JSON.stringify({format:'VSE-AS02',time_interpretation:'assumed_utc_posix',coverage_certified:false,
    accuracy_verified:false,orb_windows_included:false,source_generation_metadata_included:false,bodies:['Moon','Sun'],
    sources:['a'.repeat(64),'b'.repeat(64)],record_count:3,chunks:[{first_us:0,last_us:1000000,count:3,compressed_len:compressed.length,record_sha256:digest(records)}]}));
  const len=Buffer.alloc(4);len.writeUInt32LE(head.length);return Buffer.concat([Buffer.from('VSE-AS02'),len,head,compressed]);
}
test('reads independently produced compact records and keeps source occurrences',()=>{
  const dir=fs.mkdtempSync(join(tmpdir(),'vseph-compact-'));
  try{
    const file=join(dir,'a.vsa'),data=fixture(),sha=digest(data);fs.writeFileSync(file,data);
    const a=new CompactAspectArchive(file,sha.toUpperCase(),{assumeUtcPosix:true});
    const r=a.getAspectsBetweenMicros(0n,1000000n,{bodyA:'Sun',bodyB:'Moon',aspect:'conjunction'});
    assert.deepEqual(r.events.map(e=>e.source_sha256),['a'.repeat(64),'b'.repeat(64)]);
    assert.equal(r.coverage_reviewed,false);assert.equal(r.accuracy_verified,false);
    assert.equal(r.source_generation_metadata_included,false);
    assert.equal(a.getAspectsBetweenMicros(1000000n,2000000n).events.length,1);
    fs.writeFileSync(file,'changed');assert.equal(a.getAspectsBetweenMicros(0n,1n).events.length,2);
    a.close();assert.throws(()=>a.getAspectsBetweenMicros(0n,1n),/closed/);
    assert.throws(()=>new CompactAspectArchive(file,sha,{assumeUtcPosix:true}),/SHA-256 mismatch/);
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
});
test('rejects invalid assumptions, query bounds and rehashed trailing bytes',()=>{
  const dir=fs.mkdtempSync(join(tmpdir(),'vseph-compact-'));
  try{
    const file=join(dir,'a.vsa'),data=fixture(),sha=digest(data);fs.writeFileSync(file,data);
    assert.throws(()=>new CompactAspectArchive(file,sha,{}),/assumeUtcPosix/);
    const a=new CompactAspectArchive(file,sha,{assumeUtcPosix:true});
    assert.throws(()=>a.getAspectsBetweenMicros(0,1n),/bigint/);
    assert.throws(()=>a.getAspectsBetweenMicros(0n,0n),/interval/);
    assert.throws(()=>a.getAspectsBetweenMicros(0n,1n,{bodyA:'Sun'}),/both/);a.close();
    const corrupt=Buffer.concat([data,Buffer.from('bad')]);fs.writeFileSync(file,corrupt);
    assert.throws(()=>new CompactAspectArchive(file,digest(corrupt),{assumeUtcPosix:true}));
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
});
test('rejects malformed native provenance and status',()=>{
  const indexPath=require.resolve('../index.js'),nativePath=require.resolve('../native/virgostars_events.node');
  const oldIndex=require.cache[indexPath],oldNative=require.cache[nativePath],sha='c'.repeat(64);let payload;
  class FakeReader{betweenUs(){return JSON.stringify(payload);}}
  try{
    delete require.cache[indexPath];require.cache[nativePath]={id:nativePath,filename:nativePath,loaded:true,exports:{NativeCompactAspectReader:FakeReader}};
    const Reader=require('../index.js').CompactAspectArchive;const a=new Reader('ignored',sha,{assumeUtcPosix:true});
    const valid=()=>({sha256:sha,source_sha256:['a'.repeat(64)],coverage_reviewed:false,accuracy_verified:false,orb_windows_included:false,
      source_generation_metadata_included:false,time_interpretation:'assumed_utc_posix',events:[{timestamp_us:'0',body_a:'Moon',body_b:'Sun',
        aspect:'conjunction',source_sha256:'a'.repeat(64),source_row:0,source_occurrence:0}]});
    for(const mode of ['coverage','source','duplicate','range']){
      payload=valid();if(mode==='coverage')payload.accuracy_verified=true;if(mode==='source')payload.events[0].source_sha256='b'.repeat(64);
      if(mode==='duplicate')payload.events.push({...payload.events[0]});if(mode==='range')payload.events[0].timestamp_us='1';
      assert.throws(()=>a.getAspectsBetweenMicros(0n,1n),undefined,mode);
    }
    a.close();
  }finally{require.cache[indexPath]=oldIndex;require.cache[nativePath]=oldNative;}
});
