# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
import unittest

from audit_miriade_chiron import longitude, position, signed_difference, swiss_position


class MiriadeAuditTests(unittest.TestCase):
    def setUp(self):
        self.payload={'sso':{'name':'Chiron','num':2060,'parameters':{'source':'ASTORB'}},
                      'ephemeris':{'time_scale':'TT','planetary_theory':'DE431',
                                   'reference_frame':{'center':'geocenter','plane':'ecliptic','type':'apparent of date'}},
                      'data':[{'Date':1967233.5,'Longitude':'+307:18:47.57660'}]}
        self.swiss={'swiss_version':'2.09.03','flags':258,'samples':[{'body':'Chiron','jd_tt':1967607.5,
                     'result':{'rflag':258,'longitude':302.0}}]}

    def test_angle_wrap_and_source_metadata(self):
        self.assertAlmostEqual(position(self.payload,'Chiron','ASTORB',1967233.5),307.3132157222222)
        self.assertAlmostEqual(signed_difference(1,359),2)
        self.assertEqual(swiss_position(self.swiss,'Chiron',1967607.5),302)

    def test_rejects_invalid_coordinates_wrong_epoch_and_swiss_fallback(self):
        for angle in ('NaN','+360:00:00.0','+010:60:00.0','+010:00:60.0'):
            with self.subTest(angle=angle),self.assertRaises(ValueError):longitude(angle)
        for key,value in [('time_scale','UTC'),('planetary_theory','DE440')]:
            data=copy.deepcopy(self.payload);data['ephemeris'][key]=value
            with self.assertRaises(ValueError):position(data,'Chiron','ASTORB',1967233.5)
        with self.assertRaises(ValueError):position(self.payload,'Chiron','ASTORB',1967234.5)
        data=copy.deepcopy(self.swiss);data['samples'][0]['result']['rflag']=4
        with self.assertRaises(ValueError):swiss_position(data,'Chiron',1967607.5)


if __name__=='__main__': unittest.main()
