# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic geometry and transport tests, not scientific validation."""
import copy
import math
import unittest
from unittest.mock import patch

import audit_planetary_tt_probe as check


def point(lon, distance, lat=0.0):
    return {'longitude_deg':lon,'latitude_deg':lat,'distance_au':distance}


def projection_record(sun, body):
    state, sep, radius, limb = check.projection(sun,body)
    return {'status':state,'separation_degrees':sep,'apparent_solar_radius_degrees':radius,'limb_offset_arcsec':limb}


def fixture():
    sun,uranus,neptune=point(68,1),point(60,20),point(300,30)
    positions={'Sun':sun,'UranusBarycenter':uranus,'NeptuneBarycenter':neptune}
    projection={'uranus':projection_record(sun,uranus),'neptune':projection_record(sun,neptune)}
    scan=[{'start_jd_tt':1722000.0+i,'end_jd_tt':1722000.0+i+0.000005,'target_degrees':120} for i in range(660)]
    probes=[]
    refs=[]
    for i,c in enumerate(scan):
        jd=float(f"{(c['start_jd_tt']+c['end_jd_tt'])/2:.8f}")
        probes.append({'candidate_index':i,'jd_tt':jd,'jd_tdb':jd,'target_degrees':120,
                       'positions':positions,'solar_projection':projection,'residual_arcsec':0})
        refs.append({'candidate_index':i,'jd_tt':jd,'target_degrees':120,'horizons_residual_arcsec':0})
    probe={'kind':'UNREVIEWED_VIRGOSTARS_PLANETARY_TT_MIDPOINT_PROBE','time_scale':'TT',
           'input_scan_sha256':check.HASHES['daily'],
           'kernel_sha256_observed':'476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da',
           'wrapper_sha256_observed':'5b0129b04876bfd18d214eb22862409ec71269250701980f4d359a476c1a46cc',
           'native_sha256_observed':'8b61d4c2784e250b83b41cd775f1a798cad7a05141e4038c638b82031d30759a',
           'source_revision_self_reported':'f7df96fa600d4c14f9bae8ee812f91757b777aa1','native_build_attested':False,
           'modern_guard':[{'label':'855','jd_tt':2033492.45911026,'result':'OUT_OF_RANGE'},
                           {'label':'1993','jd_tt':2449020.83832169,'result':'returned'},
                           {'label':'2150','jd_tt':2506331.5,'result':'OUT_OF_RANGE'}],
           'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,'samples':probes,
           'solar_refinement':{'bracket':[{'jd_tt':2033492.42,'residual_degrees':-0.1},
                                          {'jd_tt':2033492.42001,'residual_degrees':0.1}]}}
    data={'probe':probe,'daily':{},'horizons':{'sample_count':660,'samples':refs},
          'refinement':{'horizons_bracket':[{'jd_tt':2033492.4},{'jd_tt':2033492.41}],
                        'swiss_bracket_jd_tt':[2033492.43,2033492.44]}}
    return data,scan


class PlanetaryCrosscheckTests(unittest.TestCase):
    def test_solar_geometry_wrap_pole_and_invalid(self):
        sun=point(359.99,1)
        state,sep,radius,_=check.projection(sun,point(0.01,20))
        self.assertEqual(state,'inside_apparent_disk');self.assertAlmostEqual(sep,0.02,places=9)
        self.assertEqual(check.projection(sun,point(90,20))[0],'outside_apparent_disk')
        self.assertEqual(check.projection(sun,point((359.99+radius)%360,20))[0],'near_apparent_limb')
        self.assertEqual(check.projection(sun,point(0.01,0.5))[0],'not_certainly_behind_sun')
        with self.assertRaises(ValueError):check.projection(sun,point(math.nan,20))
        with self.assertRaises(ValueError):check.projection(point(0,0),point(0,20))

    def test_all_samples_and_false_status_are_checked(self):
        data,scan=fixture()
        with patch.object(check,'validate_scan',return_value=scan):
            result=check.audit(data)
            self.assertEqual(result['sample_count'],660)
            self.assertEqual(result['solar_projection_not_outside_indices'],[])
            self.assertEqual(result['samples'][0]['review_status'],'unreviewed_no_solar_flag')
            self.assertIs(result['accuracy_verified'],False)
            inside=copy.deepcopy(data);row=inside['probe']['samples'][40]
            row['positions']=copy.deepcopy(row['positions']);row['solar_projection']=copy.deepcopy(row['solar_projection'])
            row['positions']['UranusBarycenter']=point(68.04,20)
            row['solar_projection']['uranus']=projection_record(row['positions']['Sun'],row['positions']['UranusBarycenter'])
            row['residual_arcsec']=((68.04-300-120+180)%360-180)*3600
            classified=check.audit(inside)
            self.assertEqual(classified['solar_projection_not_outside_indices'],[40])
            self.assertEqual(classified['samples'][40]['review_status'],'solar_projection_needs_review')
            bad=copy.deepcopy(data);bad['probe']['samples'][40]['candidate_index']=41
            with self.assertRaises(ValueError):check.audit(bad)
            bad=copy.deepcopy(data);bad['probe']['samples'][40]['solar_projection']['uranus']['status']='inside_apparent_disk'
            with self.assertRaises(ValueError):check.audit(bad)
            bad=copy.deepcopy(data);bad['probe']['safe_to_import']=True
            with self.assertRaises(ValueError):check.audit(bad)
            bad=copy.deepcopy(data);bad['probe']['solar_refinement']['bracket'][1]['residual_degrees']=-0.1
            with self.assertRaises(ValueError):check.audit(bad)


if __name__=='__main__':
    unittest.main()
