#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare a local VSE-AS01 archive with a separately pinned local manifest."""
import argparse
from itertools import groupby
from pathlib import Path

from virgostars_events import CompactAspectArchive
from verify_historical_collection import read_pinned
from verify_recovered_collection import year_start_us


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True);p.add_argument('--sha256',required=True)
    p.add_argument('--manifest',type=Path,required=True);p.add_argument('--manifest-sha256',required=True)
    args=p.parse_args();m=read_pinned(args.manifest,args.manifest_sha256)
    if (m.get('kind')!='LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE'
            or m.get('coverage_certified') is not False or m.get('accuracy_verified') is not False
            or m.get('safe_to_import') is not False or len(m.get('interval_summary',[]))!=2203):
        raise ValueError('invalid manifest')
    expected_sources=sorted(s['sha256'] for s in m['sources'])
    total=grouped=0
    with CompactAspectArchive.open(args.archive,expected_sha256=args.sha256,assume_utc_posix=True) as archive:
        for i,row in enumerate(m['interval_summary']):
            label=row['interval']
            if label=='before':lo,hi=-(1<<63),year_start_us(0)
            elif label=='after':lo,hi=year_start_us(2201),(1<<63)-1
            else:lo,hi=year_start_us(label),year_start_us(label+1)
            result=archive.between(lo,hi);events=result['events']
            n=sum(1 for _ in groupby(events,key=lambda e:(e['timestamp_us'],e['body_a'],e['body_b'],e['aspect'])))
            if (result['source_sha256']!=expected_sources or len(events)!=row['source_occurrences']
                    or n!=row['exact_grouped_records']):raise ValueError(f'parity failed: {label}')
            total+=len(events);grouped+=n
            if (i+1)%250==0:print(f'Validated {i+1}/2203 intervals',flush=True)
    if total!=m['source_occurrences'] or grouped!=m['exact_grouped_records']:raise ValueError('total parity failed')
    print(f'PASS unreviewed compact archive: {total} occurrences, {grouped} groups, 2203 intervals')


if __name__=='__main__':main()
