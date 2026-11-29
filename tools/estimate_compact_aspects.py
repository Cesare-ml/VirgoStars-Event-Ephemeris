#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Measure a non-shipping compact projection; do not save or certify data."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib

from virgostars_events import LegacyAspectArchive
from verify_historical_collection import read_pinned

BODIES = ('Chiron','Jupiter','Mars','Mercury','Moon','Neptune','Pluto','Saturn',
          'Sun','Uranus','Venus','osc. Apogee','osc. Perigee','true Node','true Node Sud')
ASPECTS = ('conjunction','sextile','square','trine','opposition')
BODY_IDS = {name:i for i,name in enumerate(BODIES)}
ASPECT_IDS = {name:i for i,name in enumerate(ASPECTS)}
RECORD = struct.Struct('<qHIHBBB')


def estimate(sources, progress=False):
    if not isinstance(sources,list) or not 1 <= len(sources) <= 65536:
        raise ValueError('requires 1 to 65536 sources')
    compressor=zlib.compressobj(6,zlib.DEFLATED,31)
    digest=hashlib.sha256()
    uncompressed=compressed=count=0
    seen=set()
    for index,source in enumerate(sources):
        if not isinstance(source,dict) or not isinstance(source.get('sha256'),str) or source['sha256'] in seen:
            raise ValueError('invalid or duplicate source')
        seen.add(source['sha256'])
        with LegacyAspectArchive.open(source['path'],expected_sha256=source['sha256'],assume_utc_posix=True) as archive:
            events=archive.between(-(1<<63),(1<<63)-1)['events']
        if type(source.get('expected_count')) is not int or len(events)!=source['expected_count']:
            raise ValueError('source count mismatch')
        block=bytearray()
        for event in events:
            try:
                block.extend(RECORD.pack(event['timestamp_us'],index,event['source_row'],event['source_occurrence'],
                                         BODY_IDS[event['body_a']],BODY_IDS[event['body_b']],ASPECT_IDS[event['aspect']]))
            except (KeyError,struct.error) as exc:
                raise ValueError('record cannot be represented in this projection') from exc
        digest.update(block);uncompressed+=len(block);count+=len(events);compressed+=len(compressor.compress(block))
        if progress and (index+1)%250==0:print(f'Estimated {index+1}/{len(sources)} sources',flush=True)
    compressed+=len(compressor.flush())
    return {'kind':'EXPERIMENTAL_SIZE_PROJECTION_NOT_DATASET', 'source_count':len(sources),
            'source_occurrences':count,'bytes_per_record':RECORD.size,'raw_bytes':uncompressed,
            'gzip_bytes':compressed,'raw_projection_sha256':digest.hexdigest(),
            'coverage_certified':False,'accuracy_verified':False,'safe_to_import':False,
            'limitations':'No header, catalog, source digests, orb windows or provenance sidecar are included. Not a specified, queryable or distributable format.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--sha256',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();manifest=read_pinned(args.manifest,args.sha256)
    if (manifest.get('kind')!='LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE'
            or manifest.get('coverage_certified') is not False or manifest.get('accuracy_verified') is not False
            or manifest.get('safe_to_import') is not False or manifest.get('source_count')!=len(manifest.get('sources',[]))):
        raise ValueError('unexpected manifest')
    report=estimate(manifest['sources'],progress=True)
    if report['source_occurrences']!=manifest.get('source_occurrences'):
        raise ValueError('manifest occurrence count mismatch')
    report['manifest_sha256']=args.sha256
    raw=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:f.write(raw)
    print(f"{report['source_occurrences']} records, {report['raw_bytes']} raw bytes, {report['gzip_bytes']} gzip bytes; report SHA-256 {hashlib.sha256(raw).hexdigest()}")


if __name__=='__main__':main()
