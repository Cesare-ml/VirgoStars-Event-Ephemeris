# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Finite-grid, boundary and provenance controls; not astronomical validation."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from urllib.parse import parse_qs, urlparse
import audit_chiron_675_models as check
import fetch_chiron_675_miriade as fetch


def miriade():
    return {'sso':{'num':2060,'name':'Chiron','parameters':{'source':'ASTORB'}},
            'coosys':{'system':'ec_ICRF'},'ephemeris':{'time_scale':'TT','planetary_theory':'DE431',
            'relativistic_perturbations':'yes','reference_frame':{'center':'geocenter','plane':'ecliptic','type':'apparent of date'}},
            'data':[{'Date':t,'Longitude':'+100:00:00.00000'} for t in check.EPOCHS]}


class BoundaryModelTests(unittest.TestCase):
    def test_request_pins_grid_scale_frame_and_ephemeris(self):
        q=parse_qs(urlparse(fetch.request_url('MPCORB','refined')).query)
        for key,value in [('-name','a:2060'),('-ep','1967599.0'),('-nbd','13'),('-step','3h'),
                          ('-tscale','TT'),('-observer','500'),('-theory','DE431'),('-teph','2'),('-rplane','2'),('-oscelem','MPCORB')]:
            self.assertEqual(q[key],[value])
        with self.assertRaises(ValueError):fetch.request_url('Sun','refined')

    def test_requires_matching_epochs_frame_and_source(self):
        value=miriade();self.assertEqual(check.miriade(value,'Chiron','ASTORB'),[100.]*9)
        for field in ('time_scale','planetary_theory','reference_frame'):
            bad=copy.deepcopy(value);bad['ephemeris'][field]='invalid'
            with self.subTest(field=field),self.assertRaises(ValueError):check.miriade(bad,'Chiron','ASTORB')
        bad=copy.deepcopy(value);bad['sso']['parameters']['source']='MPCORB'
        with self.assertRaises(ValueError):check.miriade(bad,'Chiron','ASTORB')
        bad=copy.deepcopy(value);bad['data'][0]['Date']+=0.1
        with self.assertRaises(ValueError):check.miriade(bad,'Chiron','ASTORB')

    def test_distinguishes_crossings_wrap_and_excluded_boundary_zero(self):
        positions=[{body:0. for body in check.BODIES} for _ in check.EPOCHS]
        values=[1.,359.,359.,359.,359.,359.,0.,0.,0.]
        rows,zero=check.brackets(values,positions)
        selected=[x for x in rows if x['body']=='Moon' and x['directed_target_deg']==0]
        self.assertEqual(len(selected),1);self.assertEqual(selected[0]['start_jd_tt'],check.EPOCHS[0])
        self.assertEqual(zero,[])
        rows,_=check.brackets([179.,181.,181.,181.,181.,181.,181.,181.,181.],positions)
        self.assertEqual([x for x in rows if x['body']=='Moon' and x['directed_target_deg']==0],[])

    def test_committed_derived_evidence_digest_and_noncertification(self):
        p=Path(__file__).resolve().parents[1]/'docs/evidence/chiron-675-model-grid-audit-2026-12-01.json'
        raw=p.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'f77c4d6407488ceaa34cf1a1edaec9cdcc4ca7f1fdbeee161385cca5fb92ec09')
        data=json.loads(raw);self.assertEqual(data['input_sha256'],check.HASHES)
        self.assertEqual([data['models'][x]['bracket_count'] for x in ('ASTORB','MPCORB')],[3,1])
        for key in ('accuracy_verified','coverage_certified','safe_to_import'):self.assertIs(data[key],False)


if __name__=='__main__':unittest.main()
