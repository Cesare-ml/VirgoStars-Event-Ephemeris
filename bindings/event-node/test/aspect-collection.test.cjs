// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { mkdtempSync, writeFileSync, rmSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const { createHash } = require('node:crypto');
const { LegacyAspectCollection } = require('../index.js');

function fixture() {
  const dir = mkdtempSync(join(tmpdir(), 'vs-aspect-collection-'));
  const common = { aspetto:'congiunzione', elA:'Sun', elB:'Moon', dataIngresso:'1969-12-31 23:59:59',
    dataUscita:'1970-01-01 00:00:02', dateEffettive:['1970-01-01 00:00:00'] };
  const zero = { aspetto:'trigono', elA:'Mars', elB:'Moon', dataIngresso:'0000-01-01 00:00:00',
    dataUscita:'0000-01-01 00:00:01', dateEffettive:['0000-01-01 00:00:00'] };
  const files = [[common,zero], [{...common,elA:'Moon',elB:'Sun',dateEffettive:['1970-01-01 00:00:00','1970-01-01 00:00:01']},
    {...zero,elA:'Moon',elB:'Mars'}]].map((rows,i) => {
    const path = join(dir, `${i}.json`), data = Buffer.from(JSON.stringify(rows));
    writeFileSync(path, data);
    return {path,sha256:createHash('sha256').update(data).digest('hex')};
  });
  return {dir,files};
}

test('declared continuous pairs remain distinct from recorded source events', () => {
  const f = fixture();
  try {
    const row = {aspetto:'opposizione',elA:'true Node',elB:'true Node Sud',
      dataIngresso:'1969-12-31 23:59:59',dataUscita:'1970-01-01 00:00:02',dateEffettive:['1970-01-01 00:00:00']};
    const data = Buffer.from(JSON.stringify([row]));
    writeFileSync(f.files[0].path, data);
    f.files[0].sha256 = createHash('sha256').update(data).digest('hex');
    const c = new LegacyAspectCollection(f.files, {assumeUtcPosix:true});
    const options = {bodyA:'true Node Sud',bodyB:'true Node',aspect:'opposition',convention:'legacy_derived_opposites'};
    assert.equal(c.getAspectsBetweenMicros(0n,1n,options).events.length, 1);
    const result = c.classifyPairBetweenMicros(0n,1n,options);
    assert.equal(result.classification,'declared_continuous_opposition');
    assert.deepEqual([result.start_us,result.end_us,result.coverage_reviewed],['0','1',false]);
    assert.equal('events' in result,false);
    assert.equal(c.classifyPairBetweenMicros(0n,1n,{...options,bodyA:'osc. Apogee',bodyB:'osc. Perigee'}).classification,'declared_continuous_opposition');
    const discrete = c.classifyPairBetweenMicros(0n,1n,{...options,bodyA:'Sun',bodyB:'Moon',aspect:'conjunction'});
    assert.equal(discrete.classification,'recorded_events');
    assert.equal(discrete.result.events.length,1);
    assert.equal(c.classifyPairBetweenMicros(0n,1n,{...options,aspect:'trine'}).classification,'recorded_events');
    assert.throws(()=>c.classifyPairBetweenMicros(0n,1n,{...options,convention:''}),/convention/);
    assert.throws(()=>c.classifyPairBetweenMicros(0n,0n,options),/interval/);
    assert.throws(()=>c.classifyPairBetweenMicros(0n,1n,{...options,bodyA:'\u0001'}));
    c.close();
    assert.throws(()=>c.classifyPairBetweenMicros(0n,1n,options),/closed/);
  } finally { rmSync(f.dir,{recursive:true,force:true}); }
});

test('groups exact keys, preserves sources and supports year zero', () => {
  const f = fixture();
  try {
    const c = new LegacyAspectCollection([{...f.files[1],sha256:f.files[1].sha256.toUpperCase()},f.files[0]], {assumeUtcPosix:true});
    const result = c.getAspectsBetweenMicros(0n, 2_000_000n, {bodyA:'Sun',bodyB:'Moon',aspect:'conjunction'});
    assert.deepEqual(result.source_sha256, f.files.map(x=>x.sha256).sort());
    assert.equal(result.coverage_reviewed, false);
    assert.equal(result.time_interpretation, 'assumed_utc_posix');
    assert.deepEqual(result.events.map(e=>e.timestamp_us), ['0','1000000']);
    assert.deepEqual(result.events[0].sources.map(s=>s.sha256), f.files.map(x=>x.sha256).sort());
    assert.equal(result.events[1].sources[0].source_occurrence, 1);
    assert.equal(c.getAspectsBetweenMicros(0n, 1_000_000n).events.length, 1);
    const zero = -62167219200000000n;
    assert.equal(c.getAspectsBetweenMicros(zero, zero+1n).events[0].sources.length, 2);
    writeFileSync(f.files[0].path, 'changed');
    assert.equal(c.getAspectsBetweenMicros(0n, 1_000_000n).events[0].sources.length, 2);
    c.close();
    assert.throws(()=>c.getAspectsBetweenMicros(0n,1n),/closed/);
    assert.throws(()=>new LegacyAspectCollection(f.files,{assumeUtcPosix:true}),/SHA-256 mismatch/);
  } finally { rmSync(f.dir,{recursive:true,force:true}); }
});

test('rejects invalid inputs and fails rather than silently truncating', () => {
  const f = fixture();
  try {
    assert.throws(()=>new LegacyAspectCollection([],{assumeUtcPosix:true}),/1 to 4096/);
    assert.throws(()=>new LegacyAspectCollection(Array(4097).fill(f.files[0]),{assumeUtcPosix:true}),/1 to 4096/);
    assert.throws(()=>new LegacyAspectCollection(f.files,{}),/assumeUtcPosix/);
    assert.throws(()=>new LegacyAspectCollection([f.files[0],f.files[0]],{assumeUtcPosix:true}),/duplicate/);
    const c = new LegacyAspectCollection(f.files,{assumeUtcPosix:true});
    assert.throws(()=>c.getAspectsBetweenMicros(0,1n),/bigint/);
    assert.throws(()=>c.getAspectsBetweenMicros(0n,0n),/interval/);
    assert.throws(()=>c.getAspectsBetweenMicros(0n,1n,{bodyA:'Sun'}),/both bodies/);
    assert.throws(()=>c.getAspectsBetweenMicros(0n,1n,{aspect:'unknown'}),/unknown aspect/);
    c.close();
    const times = Array.from({length:10001},(_,i)=>new Date(i*1000).toISOString().replace('T',' ').replace('.000Z',''));
    const data = Buffer.from(JSON.stringify([{aspetto:'sestile',elA:'Mars',elB:'Venus',dataIngresso:'1970-01-01 00:00:00',
      dataUscita:'1970-01-01 03:00:00',dateEffettive:times}]));
    writeFileSync(f.files[0].path,data);
    const large = new LegacyAspectCollection([{path:f.files[0].path,sha256:createHash('sha256').update(data).digest('hex')}],{assumeUtcPosix:true});
    assert.throws(()=>large.getAspectsBetweenMicros(0n,10_001_000_000n),/10000/);
    assert.equal(large.getAspectsBetweenMicros(0n,1_000_000n).events.length,1);
    large.close();
  } finally { rmSync(f.dir,{recursive:true,force:true}); }
});

test('rejects malformed native collection metadata and provenance', () => {
  const indexPath = require.resolve('../index.js');
  const nativePath = require.resolve('../native/virgostars_events.node');
  const oldIndex = require.cache[indexPath], oldNative = require.cache[nativePath];
  const hashes = ['a'.repeat(64), 'b'.repeat(64)];
  let payload;
  class FakeReader { betweenUs() { return JSON.stringify(payload); } }
  try {
    delete require.cache[indexPath];
    require.cache[nativePath] = { id:nativePath, filename:nativePath, loaded:true,
      exports:{NativeAspectCollectionReader:FakeReader} };
    const FakeCollection = require('../index.js').LegacyAspectCollection;
    const collection = new FakeCollection([{path:'a',sha256:hashes[0]},{path:'b',sha256:hashes[1]}],{assumeUtcPosix:true});
    function valid() { return {source_sha256:hashes,coverage_reviewed:false,time_interpretation:'assumed_utc_posix',
      events:[{timestamp_us:'0',body_a:'Moon',body_b:'Sun',aspect:'conjunction',
        sources:[{sha256:hashes[0],source_row:0,source_occurrence:0}]}]}; }
    for (const mode of ['coverage','hashes','unknown','duplicate','empty','ordinal','range','eventorder']) {
      payload = valid();
      if (mode === 'coverage') payload.coverage_reviewed = true;
      if (mode === 'hashes') payload.source_sha256 = [...hashes].reverse();
      if (mode === 'unknown') payload.events[0].sources[0].sha256 = '0'.repeat(64);
      if (mode === 'duplicate') payload.events[0].sources.push({...payload.events[0].sources[0]});
      if (mode === 'empty') payload.events[0].sources = [];
      if (mode === 'ordinal') payload.events[0].sources[0].source_row = true;
      if (mode === 'range') payload.events[0].timestamp_us = '1';
      if (mode === 'eventorder') payload.events.push({...payload.events[0]});
      assert.throws(() => collection.getAspectsBetweenMicros(0n,1n), undefined, mode);
    }
    collection.close();
  } finally {
    require.cache[indexPath] = oldIndex;
    require.cache[nativePath] = oldNative;
  }
});
