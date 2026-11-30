# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic independent-wire tests for the installed Rust compact reader."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

from virgostars_events import CompactAspectArchive


def fixture():
    records=b''.join(struct.pack('<qHIHBBB',t,s,row,occ,0,1,0) for t,s,row,occ in
                     [(0,0,0,0),(0,1,3,0),(1_000_000,0,0,1)])
    compressed=gzip.compress(records,mtime=0)
    head={'format':'VSE-AS02','time_interpretation':'assumed_utc_posix','coverage_certified':False,
          'accuracy_verified':False,'orb_windows_included':False,'source_generation_metadata_included':False,
          'bodies':['Moon','Sun'],'sources':['a'*64,'b'*64],
          'record_count':3,'chunks':[{'first_us':0,'last_us':1_000_000,'count':3,
                       'compressed_len':len(compressed),'record_sha256':hashlib.sha256(records).hexdigest()}]}
    header=json.dumps(head,separators=(',',':')).encode()
    return b'VSE-AS02'+struct.pack('<I',len(header))+header+compressed


class CompactNativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'a.vsa';self.data=fixture()
        self.path.write_bytes(self.data);self.sha=hashlib.sha256(self.data).hexdigest()
    def tearDown(self):self.tmp.cleanup()

    def test_roundtrip_filters_and_snapshot_integrity(self):
        with CompactAspectArchive.open(self.path,expected_sha256=self.sha.upper(),assume_utc_posix=True) as archive:
            result=archive.between(0,1_000_000,body_a='Sun',body_b='Moon',aspect='conjunction')
            self.assertEqual([x['source_sha256'] for x in result['events']],['a'*64,'b'*64])
            self.assertIs(result['coverage_reviewed'],False);self.assertIs(result['accuracy_verified'],False)
            self.assertIs(result['source_generation_metadata_included'],False)
            self.assertEqual(len(archive.between(1_000_000,2_000_000)['events']),1)
            self.path.write_bytes(b'changed');self.assertEqual(len(archive.between(0,1)['events']),2)
        with self.assertRaises(RuntimeError):archive.between(0,1)
        with self.assertRaises(ValueError):CompactAspectArchive.open(self.path,expected_sha256=self.sha,assume_utc_posix=True)

    def test_bad_inputs_and_corrupt_archive_fail(self):
        with self.assertRaises(ValueError):CompactAspectArchive.open(self.path,expected_sha256=self.sha,assume_utc_posix=False)
        with self.assertRaises(ValueError):CompactAspectArchive.open(self.path,expected_sha256='bad',assume_utc_posix=True)
        with CompactAspectArchive.open(self.path,expected_sha256=self.sha,assume_utc_posix=True) as a:
            with self.assertRaises(ValueError):a.between(0,0)
            with self.assertRaises(ValueError):a.between(0,1,body_a='Sun')
        bad=self.data+b'bad';self.path.write_bytes(bad)
        with self.assertRaises(ValueError):CompactAspectArchive.open(self.path,expected_sha256=hashlib.sha256(bad).hexdigest(),assume_utc_posix=True)

    def test_rejects_fabricated_native_provenance_and_status(self):
        class Fake:
            def __init__(self,payload):self.payload=payload
            def between_us(self,*args):return json.dumps(self.payload)
        base={'sha256':self.sha,'coverage_reviewed':False,'accuracy_verified':False,'orb_windows_included':False,
              'source_generation_metadata_included':False,'time_interpretation':'assumed_utc_posix',
              'source_sha256':['a'*64], 'events':[{'timestamp_us':0,'body_a':'Moon','body_b':'Sun','aspect':'conjunction',
              'source_sha256':'a'*64,'source_row':0,'source_occurrence':0}]}
        for mode in ('coverage','source','duplicate','range'):
            value=json.loads(json.dumps(base))
            if mode=='coverage':value['accuracy_verified']=True
            if mode=='source':value['events'][0]['source_sha256']='b'*64
            if mode=='duplicate':value['events'].append(dict(value['events'][0]))
            if mode=='range':value['events'][0]['timestamp_us']=1
            with self.subTest(mode=mode),self.assertRaises(ValueError):CompactAspectArchive(Fake(value),self.sha).between(0,1)


if __name__=='__main__':unittest.main()
