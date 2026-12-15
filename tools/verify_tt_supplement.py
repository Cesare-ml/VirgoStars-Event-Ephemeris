# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Exercise installed TT readers against every ordered row of VSE-TS01."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from virgostars_events import TtSupplement

PIN = "afe15b5ec76166db4d2cc489f966526bf8e4925155d7341d962ea5ff2d1aba60"
JS = r"""
const fs = require('node:fs'), path = require('node:path');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
(async () => {
  const [pkg,file,wasmDir] = process.argv.slice(1);
  const {TtSupplement,TtEventDataset} = require(pkg);
  const bytes = fs.readFileSync(file);
  const options = {allowUnreviewed:true};
  assert.throws(() => new TtSupplement(bytes, {}));
  assert.throws(() => new TtSupplement(bytes.subarray(1), options));
  const native = new TtSupplement(bytes, options);
  const {loadEventWasm} = await import(pathToFileURL(path.join(wasmDir,'index.mjs')));
  const wasm = await loadEventWasm(fs.readFileSync(path.join(wasmDir,'events.wasm')),
      name => fs.readFileSync(path.join(pkg,'data',name)));
  const web = wasm.openSupplement(new Uint8Array(bytes), options);
  assert.deepEqual(web.info(),native.info());
  const queries = JSON.parse(fs.readFileSync(0,'utf8'));
  for (const q of queries) {
    const result = native.query(q);
    assert.deepEqual(web.query(q),result);
    process.stdout.write(JSON.stringify(result)+'\n');
  }
  for(const db of [native,web]){
    assert.throws(() => db.query({family:'ingress',next:0}));
    assert.throws(() => db.query({start_jd_tt:2415020.5,end_jd_tt:2488069.5}));
    db.close();
    assert.throws(() => db.info());
  }
  const base = TtEventDataset.openBundled('793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377',options);
  const events = wasm.openEvents('793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377',options);
  for (const [family,start_jd_tt,end_jd_tt,n] of [
    ['lunar_phase',2421960,2422344,52], ['lunar_phase',2458135,2458489,48],
    ['ingress',2488069.5,2488079.5,4], ['ingress',2458135,2458489,0]
  ]) {
    const q={family,start_jd_tt,end_jd_tt};
    const result=base.moonRecovery(q);
    assert.equal(result.events.length,n);
    assert.deepEqual(events.moonRecovery(q),result);
  }
  base.close(); events.close();
})().catch(err => {console.error(err); process.exitCode = 1;});
"""


def rejected(call):
    try:
        call()
    except (ValueError, RuntimeError):
        return
    raise AssertionError("request should have failed")


def verify(source, path, package, wasm):
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != PIN:
        raise ValueError("unexpected supplement")
    with gzip.open(path) as f:
        header = json.loads(next(f))
        actual = list(map(json.loads, f))
    rows = []
    for name, digest in header["source_sha256"].items():
        raw = (source / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("wrong generator output")
        rows.extend(map(json.loads, raw.splitlines()))
    rows.sort(key=lambda r: (r["start_jd_tt"], r["family"], r.get("body_b", "")))
    if (actual != rows or Counter(r["family"] for r in rows) != header["families"]
            or Counter(r["family"] for r in rows if r["reference_within_limits"]) != header["within_swiss_limits"]):
        raise ValueError("source mismatch")
    rejected(lambda: TtSupplement(payload, allow_unreviewed=False))
    rejected(lambda: TtSupplement(payload[:-1], allow_unreviewed=True))
    boundaries = [rows[0]["start_jd_tt"]]
    for i in range(5000, len(rows), 5000):
        boundaries.append(rows[i]["start_jd_tt"])
    boundaries.append(rows[-1]["start_jd_tt"]+1)
    queries = [dict(start_jd_tt=a, end_jd_tt=b) for a,b in zip(boundaries,boundaries[1:])]
    count = len(queries)
    queries += [dict(previous=2460400, body="Chiron", family="station"),
                dict(family="solar_eclipse", next=2460400),
                dict(next=2460400, body_b="Sun", target_degrees=180),
                dict(next=2460400, family="lunar_eclipse", kind="total"),
                dict(previous=2460400, family="ingress", reference_within_limits=False)]
    with TtSupplement.open(path, allow_unreviewed=True) as db:
        if db.info() != dict(header, supplement_sha256=PIN):
            raise ValueError("header mismatch")
        rejected(lambda: db.query(next=0, family="station"))
        rejected(lambda: db.query(start_jd_tt=2415020.5, end_jd_tt=2488069.5))
        pages = [db.query(**query) for query in queries]
        if [r for p in pages[:count] for r in p["events"]] != rows:
            raise ValueError("Python supplement parity")
        for q,page in zip(queries[count:],pages[count:],strict=True):
            matches = [r for r in rows if all(r.get(k)==v for k,v in q.items() if k not in ("next","previous"))
                       and q.get("next",float("-inf")) < r["start_jd_tt"] < q.get("previous",float("inf"))]
            if page["events"] != [matches[-1 if "previous" in q else 0]]:
                raise ValueError("incorrect navigation")
    rejected(db.info)
    out = subprocess.check_output(["node","-e",JS,str(package.resolve()),str(path.resolve()),str(wasm.resolve())],
                                  input=json.dumps(queries).encode())
    for i,(page,line) in enumerate(zip(pages,out.splitlines(),strict=True)):
        if page != json.loads(line):
            raise ValueError(f"Node/Python mismatch on page {i}")
    print(f"PASS {len(rows)} source rows, {len(pages)} queries across Python, Node and WASM")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","path","package","wasm"):
        cli.add_argument(name,type=Path)
    verify(**vars(cli.parse_args()))
