# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from audit_stratified_sun_moon import audit, label


class StratifiedComparisonTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'source.json'
        self.times = [f'{year:04}-01-01 00:00:00' for year in range(0,2201,100)]
        raw = json.dumps([{'aspetto':'congiunzione','elA':'Sun','elB':'Moon','dateEffettive':[t]} for t in self.times]).encode()
        self.path.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        self.plan = {'kind':'STRATIFIED_SUN_MOON_CONJUNCTION_SAMPLES_NOT_COVERAGE',
                     'coverage_certified':False,'accuracy_verified':False,'samples':[
                         {'year':y,'numeric_time':t,'source_path':str(self.path),'source_sha256':digest,
                          'source_row':i,'source_occurrence':0} for i,(y,t) in enumerate(zip(range(0,2201,100),self.times))]}

    def tearDown(self): self.temp.cleanup()

    def response(self, target, lon):
        lines='\n'.join(label(t)+f', , , {lon}, 0.0,' for t in self.times)
        return json.dumps({'signature':{'source':'NASA/JPL Horizons API'},
                           'result':f'Target body name: {target} Center-site name: GEOCENTRIC Date__(UT) ObsEcLon\n$$SOE\n{lines}\n$$EOE'}).encode()

    def test_signed_residual_and_astronomical_year_zero(self):
        report=audit(self.plan,self.response('Sun (10)',10),self.response('Moon (301)',10.0001))
        self.assertEqual(label(self.times[0]),'b0001-Jan-01 00:00:00.000')
        self.assertEqual(report['sample_count'],23)
        self.assertAlmostEqual(report['samples'][0]['moon_minus_sun_arcsec'],.36,places=7)
        self.assertIs(report['coverage_certified'],False)

    def test_wrong_target_missing_epoch_bad_source_and_nan_fail(self):
        for mode in ('target','missing','wrongrow','nan','claim'):
            plan=copy.deepcopy(self.plan)
            sun=self.response('Sun (10)',10)
            moon=self.response('Moon (301)',10.0001)
            if mode=='target': moon=self.response('Sun (10)',10)
            if mode=='missing': moon=moon.replace(b'0100-Jan-01',b'0101-Jan-01')
            if mode=='wrongrow': plan['samples'][0]['source_row']=1
            if mode=='nan': moon=moon.replace(b'10.0001',b'NaN',1)
            if mode=='claim': plan['coverage_certified']=True
            with self.subTest(mode=mode),self.assertRaises(ValueError): audit(plan,sun,moon)


if __name__=='__main__': unittest.main()
