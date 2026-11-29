# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
import json
import unittest

from audit_miriade_chiron_epochs import audit


class EpochAuditTests(unittest.TestCase):
    def setUp(self):
        self.inputs={}
        for year,jd in ((700,1976729.5),(1000,2086302.5),(1700,2341972.5)):
            for source in ('ASTORB','MPCORB'):
                self.inputs[f'y{year}_{source.lower()}']={
                    'sso':{'name':'Chiron','num':2060,'parameters':{'source':source}},
                    'ephemeris':{'time_scale':'TT','planetary_theory':'DE431',
                                 'reference_frame':{'center':'geocenter','plane':'ecliptic','type':'apparent of date'}},
                    'data':[{'Date':jd,'Longitude':'+100:00:00.000'}]}
        self.inputs['swiss']={'swiss_version':'2.09.03','flags':258,'samples':[
            {'body':'Chiron','jd_tt':jd,'result':{'rflag':258,'longitude':100.0}}
            for jd in (1976729.5,2086302.5,2341972.5)]}
        self.inputs['horizons']=json.dumps({'signature':{'source':'NASA/JPL Horizons API'},
            'result':'Target body name: 2060 Chiron soln ref.= JPL#171 Date__(TT) SMAA_3sig Center-site name: GEOCENTRIC\n$$SOE\n'
                     '1700-Jan-01 00:00:00.000, , , 100, 0, 1, 1, 3.652, 0, 0, 0,\n'
                     '2000-Jan-01 00:00:00.000, , , 100, 0, 1, 1, 0.059, 0, 0, 0,\n$$EOE'}).encode()

    def test_three_comparisons_and_formal_uncertainty(self):
        out=audit(self.inputs)
        self.assertEqual([s['year'] for s in out['samples']],[700,1000,1700])
        self.assertEqual(out['samples'][-1]['horizons_sky_ellipse_semimajor_3sigma_arcsec'],3.652)
        self.assertIs(out['coverage_certified'],False)

    def test_rejects_wrong_scale_source_and_fallback(self):
        for mode in ('time','source','fallback','missing','nonfinite'):
            data=copy.deepcopy(self.inputs)
            if mode=='time':data['horizons']=data['horizons'].replace(b'Date__(TT)',b'Date__(UT)')
            if mode=='source':data['y700_mpcorb']['sso']['parameters']['source']='ASTORB'
            if mode=='fallback':data['swiss']['samples'][0]['result']['rflag']=4
            if mode=='missing':data['horizons']=data['horizons'].replace(b'1700-Jan-01',b'1701-Jan-01')
            if mode=='nonfinite':data['horizons']=data['horizons'].replace(b'100, 0, 1, 1, 3.652',b'NaN, 0, 1, 1, 3.652')
            with self.subTest(mode=mode),self.assertRaises(ValueError):audit(data)


if __name__=='__main__':unittest.main()
