#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare pinned exploratory Miriade Chiron outputs with local controls."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from audit_horizons_legacy_aspect_samples import pinned

HASHES = {
    'year0_astorb':'7884b6fec6a4301ffb6ca609303cc0eaa2997c8679254e7d363b9295a8cf7466',
    'year0_mpcorb':'a95be89b7c5add46037205d8af59ce7f733afade75a3035b6c44e522080b6cce',
    'ancient_astorb':'cff030665bb97cb6ccd4a36959d34ee2988570c73cd642ed9afe823e47433e12',
    'ancient_mpcorb':'fdfda542e7a7b6546789616d409a888e841844ad4f19fb671fc1fd96577454d9',
    'overlap_astorb':'323fc20965d3154c4470ac1e36940da655b8ba0b1a665e50ec50f38f9c0c7d23',
    'modern_astorb':'1efe5b55c5686fe8ba9884a2f52ca905980236d1b185c9dbdd7824c24ba4fc76',
    'modern_mpcorb':'251b68747a1c09f1944281aa12794161fac353a03ea8d01b8a6383e20dfa58ac',
    'sun_overlap':'0e71736c2950dbffc178ff46af2d47a279fd69fb36c5d88cb0d9d6455902a32d',
    'swiss':'d183cd830ab699992eb2026e0f761c81ed408cff26bbe1974b9369d69ccab351',
}


def longitude(text):
    if not isinstance(text, str) or re.fullmatch(r'\+\d{3}:\d{2}:\d{2}\.\d+', text) is None:
        raise ValueError('invalid sexagesimal longitude')
    degree, minute, second = map(float, text[1:].split(':'))
    if degree >= 360 or minute >= 60 or second >= 60:
        raise ValueError('longitude components out of range')
    return degree + minute / 60 + second / 3600


def position(payload, body, source, jd):
    obj, eph = payload.get('sso', {}), payload.get('ephemeris', {})
    frame = eph.get('reference_frame', {})
    if (obj.get('name') != body or (body == 'Chiron' and obj.get('num') != 2060)
            or (source is not None and obj.get('parameters', {}).get('source') != source)
            or eph.get('time_scale') != 'TT' or eph.get('planetary_theory') != 'DE431'
            or frame.get('center') != 'geocenter' or frame.get('plane') != 'ecliptic'
            or not frame.get('type', '').startswith('apparent')
            or len(payload.get('data', [])) != 1 or payload['data'][0].get('Date') != jd):
        raise ValueError('unexpected Miriade target, epoch, model or frame')
    return longitude(payload['data'][0].get('Longitude'))


def swiss_position(payload, body, jd):
    if payload.get('swiss_version') != '2.09.03' or payload.get('flags') != 258:
        raise ValueError('unexpected Swiss version or flags')
    matches = [x for x in payload.get('samples', []) if x.get('body') == body and x.get('jd_tt') == jd]
    if len(matches) != 1:
        raise ValueError('missing or duplicate Swiss control')
    result = matches[0].get('result', {})
    value = result.get('longitude')
    if (result.get('error') or not isinstance(result.get('rflag'), int) or not result['rflag'] & 2
            or isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            or not 0 <= value < 360):
        raise ValueError('invalid Swiss longitude or fallback')
    return value


def signed_difference(a, b):
    return (a - b + 180) % 360 - 180


def audit(inputs):
    p = lambda name, body, source, jd: position(inputs[name], body, source, jd)
    year0_a = p('year0_astorb','Chiron','ASTORB',1721059.5)
    year0_b = p('year0_mpcorb','Chiron','MPCORB',1721059.5)
    ancient_a = p('ancient_astorb','Chiron','ASTORB',1967233.5)
    ancient_b = p('ancient_mpcorb','Chiron','MPCORB',1967233.5)
    overlap_a = p('overlap_astorb','Chiron','ASTORB',1967607.5)
    modern_a = p('modern_astorb','Chiron','ASTORB',2451544.5)
    modern_b = p('modern_mpcorb','Chiron','MPCORB',2451544.5)
    sun = p('sun_overlap','Sun',None,1967607.5)
    swiss = inputs['swiss']
    overlap_swiss = swiss_position(swiss,'Chiron',1967607.5)
    modern_swiss = swiss_position(swiss,'Chiron',2451544.5)
    sun_swiss = swiss_position(swiss,'Sun',1967607.5)
    return {'kind':'EXPLORATORY_CHIRON_MODEL_COMPARISON_NOT_VALIDATION',
            'year0_astorb_minus_mpcorb_deg':signed_difference(year0_a,year0_b),
            'ancient_674_astorb_minus_mpcorb_deg':signed_difference(ancient_a,ancient_b),
            'overlap_675_astorb_minus_swiss_deg':signed_difference(overlap_a,overlap_swiss),
            'modern_2000_astorb_minus_mpcorb_arcsec':signed_difference(modern_a,modern_b)*3600,
            'modern_2000_astorb_minus_swiss_arcsec':signed_difference(modern_a,modern_swiss)*3600,
            'overlap_675_sun_miriade_minus_swiss_arcsec':signed_difference(sun,sun_swiss)*3600,
            'input_sha256':HASHES, 'accuracy_verified':False, 'coverage_certified':False, 'safe_to_import':False,
            'limitations':'Single samples, not independent orbit uncertainty; differing inputs, frames, corrections and models; Miriade coosys J2000 and apparent-of-date descriptions require reconciliation.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        parser.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    inputs={name:json.loads(pinned(getattr(args,name),digest)) for name,digest in HASHES.items()}
    report=audit(inputs);raw=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    with args.output.open('xb') as out:out.write(raw)
    print(json.dumps(report,indent=2));print('report SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
