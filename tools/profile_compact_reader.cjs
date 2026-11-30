// SPDX-License-Identifier: CPAL-1.0
// Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
// Local, non-scientific performance measurement for an explicitly trusted archive.
'use strict';
const {performance} = require('node:perf_hooks');
const {CompactAspectArchive} = require(process.argv[2]);
const [archive, sha] = process.argv.slice(3);
if (!archive || !/^[0-9a-f]{64}$/.test(sha || '')) throw new Error('module path, archive path and trusted SHA-256 required');
const begin = performance.now();
const reader = new CompactAspectArchive(archive, sha, {assumeUtcPosix:true});
const opened = performance.now();
const first = reader.getAspectsBetweenMicros(1767225600000000n, 1767312000000000n);
const queried = performance.now();
for (let i=0;i<10;i++) reader.getAspectsBetweenMicros(1767225600000000n, 1767312000000000n);
const done = performance.now();
console.log(JSON.stringify({open_ms:opened-begin,first_query_ms:queried-opened,
  repeated_queries:10,repeated_query_total_ms:done-queried,records:first.events.length,
  rss_bytes:process.memoryUsage().rss}));
reader.close();
