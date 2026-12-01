#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline cross-check of a pinned VirgoStars planetary TT diagnostic."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_full_horizons import strict_json
from audit_outer_tt_scans import HASHES as SCAN_HASHES, validate as validate_scan

HASHES = {'probe': '19f2346b8f40812a186fdb3664778224905a980a7a1f420374b6874b91474650',
          'horizons': 'b93a9449ba884785fb369e188415599313dca280bf091c1b700dc10c18689404',
          'refinement': '6ec39816fc028eab9deff88e079057fd63beea7991023e79952e220625d5226f',
          'daily': SCAN_HASHES['daily']}
AU_KM = 149597870.7
SOLAR_RADIUS_KM = 695700.0


def projection(sun, body):
    def vector(p):
        lon, lat = math.radians(p['longitude_deg']), math.radians(p['latitude_deg'])
        return (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))
    if any(not isinstance(p.get(k), (int, float)) or isinstance(p[k], bool) or not math.isfinite(p[k])
           for p in (sun, body) for k in ('longitude_deg', 'latitude_deg', 'distance_au')):
        raise ValueError('invalid planetary coordinates')
    if any(not 0 <= p['longitude_deg'] < 360 or abs(p['latitude_deg']) > 90 or p['distance_au'] <= 0
           for p in (sun, body)):
        raise ValueError('planetary coordinates outside allowed range')
    ratio = SOLAR_RADIUS_KM / (sun['distance_au'] * AU_KM)
    if not 0 < ratio < 1:
        raise ValueError('invalid solar distance')
    a, b = vector(sun), vector(body)
    cross = (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    sep = math.degrees(math.atan2(math.hypot(*cross), sum(x*y for x, y in zip(a, b))))
    radius = math.degrees(math.asin(ratio))
    limb = (sep - radius) * 3600
    if body['distance_au'] <= sun['distance_au'] + SOLAR_RADIUS_KM / AU_KM:
        status = 'not_certainly_behind_sun'
    elif abs(limb) <= 30:
        status = 'near_apparent_limb'
    else:
        status = 'inside_apparent_disk' if limb < 0 else 'outside_apparent_disk'
    return status, sep, radius, limb


def check_projection(source, computed):
    status, sep, radius, limb = computed
    if (source.get('status') != status or any(not isinstance(source.get(k), (int, float))
            or isinstance(source[k], bool) or not math.isfinite(source[k])
            for k in ('separation_degrees', 'apparent_solar_radius_degrees', 'limb_offset_arcsec'))
            or abs(source['separation_degrees'] - sep) > 1e-9
            or abs(source['apparent_solar_radius_degrees'] - radius) > 1e-9
            or abs(source['limb_offset_arcsec'] - limb) > 1e-5):
        raise ValueError('solar projection does not match positions')


def audit(data):
    probe, horizons, refinement = data['probe'], data['horizons'], data['refinement']
    scan = validate_scan(data['daily'], 1)
    if (probe.get('kind') != 'UNREVIEWED_VIRGOSTARS_PLANETARY_TT_MIDPOINT_PROBE'
            or probe.get('time_scale') != 'TT' or probe.get('input_scan_sha256') != HASHES['daily']
            or probe.get('kernel_sha256_observed') != '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da'
            or probe.get('wrapper_sha256_observed') != '5b0129b04876bfd18d214eb22862409ec71269250701980f4d359a476c1a46cc'
            or probe.get('native_sha256_observed') != '8b61d4c2784e250b83b41cd775f1a798cad7a05141e4038c638b82031d30759a'
            or probe.get('source_revision_self_reported') != 'f7df96fa600d4c14f9bae8ee812f91757b777aa1'
            or probe.get('native_build_attested') is not False
            or probe.get('modern_guard') != [
                {'label':'855','jd_tt':2033492.45911026,'result':'OUT_OF_RANGE'},
                {'label':'1993','jd_tt':2449020.83832169,'result':'returned'},
                {'label':'2150','jd_tt':2506331.5,'result':'OUT_OF_RANGE'}]
            or any(probe.get(k) is not False for k in ('accuracy_verified','coverage_certified','safe_to_import'))
            or horizons.get('sample_count') != 660 or len(probe.get('samples', [])) != 660
            or len(horizons.get('samples', [])) != 660 or len(scan) != 660):
        raise ValueError('unexpected pinned input metadata')
    samples=[]
    for i, (row, ref, candidate) in enumerate(zip(probe['samples'], horizons['samples'], scan)):
        jd = float(f"{(candidate['start_jd_tt'] + candidate['end_jd_tt']) / 2:.8f}")
        if (row.get('candidate_index') != i or ref.get('candidate_index') != i
                or row.get('jd_tt') != jd or ref.get('jd_tt') != jd
                or row.get('target_degrees') != candidate['target_degrees']
                or ref.get('target_degrees') != candidate['target_degrees']
                or not isinstance(row.get('jd_tdb'), (int, float)) or not math.isfinite(row['jd_tdb'])
                or abs(row['jd_tdb'] - jd) > 0.0001):
            raise ValueError('candidate identity or epoch mismatch')
        positions=row['positions']
        for body, label in (('UranusBarycenter', 'uranus'), ('NeptuneBarycenter', 'neptune')):
            check_projection(row['solar_projection'][label], projection(positions['Sun'], positions[body]))
        expected = ((positions['UranusBarycenter']['longitude_deg'] - positions['NeptuneBarycenter']['longitude_deg']
                     - candidate['target_degrees'] + 180) % 360 - 180) * 3600
        if (not math.isfinite(row['residual_arcsec']) or abs(row['residual_arcsec']-expected) > 1e-6
                or not math.isfinite(ref['horizons_residual_arcsec'])):
            raise ValueError('invalid residual')
        samples.append({'candidate_index':i,'jd_tt':jd,'target_degrees':candidate['target_degrees'],
                        'virgostars_residual_arcsec':row['residual_arcsec'],
                        'horizons_residual_arcsec':ref['horizons_residual_arcsec'],
                        'uranus_solar_status':row['solar_projection']['uranus']['status'],
                        'neptune_solar_status':row['solar_projection']['neptune']['status'],
                        'review_status':'solar_projection_needs_review' if any(
                            row['solar_projection'][body]['status'] != 'outside_apparent_disk'
                            for body in ('uranus','neptune')) else 'unreviewed_no_solar_flag'})
    bracket=probe['solar_refinement']['bracket']
    if (len(bracket)!=2 or not (bracket[0]['jd_tt'] < bracket[1]['jd_tt'])
            or (bracket[1]['jd_tt']-bracket[0]['jd_tt'])*86400 > 1.001
            or bracket[0]['residual_degrees']*bracket[1]['residual_degrees'] >= 0
            or abs(bracket[0]['residual_degrees']-bracket[1]['residual_degrees']) >= 180):
        raise ValueError('invalid VirgoStars solar-case bracket')
    h=refinement['horizons_bracket']
    swiss=refinement['swiss_bracket_jd_tt']
    if (len(h)!=2 or len(swiss)!=2 or not h[0]['jd_tt'] < h[1]['jd_tt'] < bracket[0]['jd_tt']
            or not bracket[1]['jd_tt'] < swiss[0] < swiss[1]):
        raise ValueError('unexpected solar-case bracket ordering')
    flagged=[s['candidate_index'] for s in samples if s['review_status']=='solar_projection_needs_review']
    return {'kind':'UNREVIEWED_PLANETARY_TT_CROSS_IMPLEMENTATION_DIAGNOSTIC', 'time_scale':'TT',
            'input_sha256':HASHES, 'sample_count':len(samples), 'limb_guard_arcsec':30,
            'modern_guard':probe['modern_guard'],
            'solar_projection_not_outside_indices':flagged,
            'virgostars_above_one_arcsec':sum(abs(s['virgostars_residual_arcsec'])>1 for s in samples),
            'horizons_above_one_arcsec':sum(abs(s['horizons_residual_arcsec'])>1 for s in samples),
            'virgostars_max_residual_arcsec':max(abs(s['virgostars_residual_arcsec']) for s in samples),
            'virgostars_max_residual_excluding_solar_flags_arcsec':max(abs(s['virgostars_residual_arcsec']) for s in samples if s['candidate_index'] not in flagged),
            'horizons_bracket_jd_tt':[h[0]['jd_tt'],h[1]['jd_tt']],
            'virgostars_bracket_jd_tt':[bracket[0]['jd_tt'],bracket[1]['jd_tt']],
            'swiss_bracket_jd_tt':swiss,
            'virgostars_minus_horizons_minutes_range':[(bracket[0]['jd_tt']-h[1]['jd_tt'])*1440,(bracket[1]['jd_tt']-h[0]['jd_tt'])*1440],
            'swiss_minus_virgostars_minutes_range':[(swiss[0]-bracket[1]['jd_tt'])*1440,(swiss[1]-bracket[0]['jd_tt'])*1440],
            'samples':samples,'accuracy_verified':False,'coverage_certified':False,'safe_to_import':False,
            'limitations':'Shared DE441; differing frame and deflection models; midpoint projection heuristic is not ray tracing; no event-time uncertainty or completeness.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        parser.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    data={name:strict_json(pinned(getattr(args,name),digest,8*1024*1024)) for name,digest in HASHES.items()}
    raw=(json.dumps(audit(data),indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as output:output.write(raw)
    print('SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    main()
