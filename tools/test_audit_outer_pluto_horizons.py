# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic reference and request tests; no network or astronomy validation."""
import copy
import unittest
from urllib.parse import parse_qs,urlsplit

import audit_outer_pluto_horizons as check
import audit_outer_pluto_tt as plan_tool
import audit_outer_pluto_controls as control
import fetch_outer_pluto_horizons as fetch
from test_audit_outer_pluto_tt import fixture


def response(body,samples):
    ident={'Uranus':7,'Neptune':8,'Pluto':9}[body]
    rows=[]
    for row in samples:
        lon=100 if body=='Pluto' else (100+row['target_degrees'])%360
        rows.append(f"{row['jd_tt']:.8f}, , , {lon:.7f}, 0.0,")
    text=(f'Target body name: {body} Barycenter ({ident}) {{source: DE441}}\n'
          'Center body name: Earth (399)\nCenter-site name: GEOCENTRIC\nAtmos refraction: NO (AIRLESS)\n'
          'JDTT ObsEcLon\n$$SOE\n'+'\n'.join(rows)+'\n$$EOE\n'
          'Observer-centered IAU76/80 ecliptic-of-date, stellar aberrations\n'
          'Terrestrial Time ("TT") output was requested\n')
    return {'signature':{'source':'NASA/JPL Horizons API'},'result':text}


def control_response(body,samples):
    ident={'Uranus':7,'Neptune':8,'Pluto':9}[body]
    rows=[]
    for i,row in enumerate(samples):
        lon=100 if body=='Pluto' else 99.9 if i%2==0 else 100.1
        rows.append(f"{row['jd_tt']:.8f}, , , {lon:.7f}, 0.0,")
    text=(f'Target body name: {body} Barycenter ({ident}) {{source: DE441}}\n'
          'Center body name: Earth (399)\nCenter-site name: GEOCENTRIC\nAtmos refraction: NO (AIRLESS)\n'
          'JDTT ObsEcLon\n$$SOE\n'+'\n'.join(rows)+'\n$$EOE\n'
          'Observer-centered IAU76/80 ecliptic-of-date, stellar aberrations\n'
          'Terrestrial Time ("TT") output was requested\n')
    return {'signature':{'source':'NASA/JPL Horizons API'},'result':text}


class PlutoReferenceTests(unittest.TestCase):
    def setUp(self):
        self.pair='uranus-pluto';self.daily=fixture(self.pair,1);self.half=fixture(self.pair,0.5)
        self.hashes={'daily':'a'*64,'halfday':'b'*64}
        self.plan=plan_tool.audit(self.daily,self.half,self.pair,self.hashes)
        self.first=response('Uranus',self.plan['reference_sample'])
        self.pluto=response('Pluto',self.plan['reference_sample'])

    def test_pinned_plan_and_matching_reference(self):
        result=check.audit(self.plan,self.daily,self.half,self.pair,self.hashes,self.first,self.pluto,{})
        self.assertEqual(result['sample_count'],9);self.assertEqual(result['above_triage'],0)
        self.assertIs(result['accuracy_verified'],False)
        pair,samples=fetch.validate_plan(self.plan)
        self.assertEqual(pair,self.pair)
        parsed=urlsplit(fetch.request_url('Pluto',samples));params=parse_qs(parsed.query)
        self.assertEqual(parsed.netloc,'ssd.jpl.nasa.gov');self.assertEqual(params['COMMAND'],["'9'"])
        self.assertEqual(params['TIME_TYPE'],["'TT'"]);self.assertEqual(params['CENTER'],["'500@399'"])

    def test_rejects_tampered_plan_missing_epoch_and_wrong_body(self):
        bad=copy.deepcopy(self.plan);bad['reference_sample'].pop()
        with self.assertRaises(ValueError):check.audit(bad,self.daily,self.half,self.pair,self.hashes,self.first,self.pluto,{})
        missing=response('Pluto',self.plan['reference_sample'][:-1])
        with self.assertRaises(ValueError):check.audit(self.plan,self.daily,self.half,self.pair,self.hashes,self.first,missing,{})
        with self.assertRaises(ValueError):check.audit(self.plan,self.daily,self.half,self.pair,self.hashes,self.pluto,self.first,{})
        bad=copy.deepcopy(self.plan);bad['reference_sample'][0]['jd_tt']=float('nan')
        with self.assertRaises(ValueError):fetch.validate_plan(bad)

    def test_control_sign_brackets_and_rejects_missing_crossing(self):
        epochs=fetch.control_samples(self.plan)
        first=control_response('Uranus',epochs);pluto=control_response('Pluto',epochs)
        result=control.audit(self.plan,self.daily,self.half,self.pair,self.hashes,first,pluto,{})
        self.assertEqual(len(result['brackets']),1)
        self.assertEqual(result['brackets'][0]['candidate_index'],8)
        with self.assertRaises(ValueError):control.audit(self.plan,self.daily,self.half,self.pair,self.hashes,
                                                         control_response('Uranus',epochs[:1]),pluto,{})
        bad=copy.deepcopy(self.plan);bad['modern_conjunction_control_indices']=[1]
        with self.assertRaises(ValueError):fetch.control_samples(bad)


if __name__=='__main__':
    unittest.main()
