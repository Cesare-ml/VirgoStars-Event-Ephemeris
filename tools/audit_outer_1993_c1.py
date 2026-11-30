#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Check three C1 TT brackets against pinned 1993 Horizons UTC brackets."""
import argparse
import calendar
import datetime as dt
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_scans import validate, year_jd

HASHES = {'scan':'40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494',
          'reference':'b459f3986e982a9faa2895af710df08aabd048093dbea64ed85001d4f3193eb6'}
DATES = ('1993-02-02', '1993-08-20', '1993-10-24')


def utc_1993_to_jd_tt(value):
    if not isinstance(value, str) or not value.endswith('Z'):
        raise ValueError('UTC label required')
    instant = dt.datetime.fromisoformat(value[:-1] + '+00:00')
    date = instant.date().isoformat()
    # Restricted to the sampled dates; TAI−UTC was 27 s in February,
    # 28 s after the 1993-07-01 leap second. TT−TAI is exactly 32.184 s.
    if date not in DATES or instant.microsecond:
        raise ValueError('unsupported UTC date or precision')
    offset = Decimal('59.184') if date == DATES[0] else Decimal('60.184')
    seconds = Decimal(calendar.timegm(instant.utctimetuple()))
    return Decimal('2440587.5') + (seconds + offset) / Decimal(86400)


def audit(scan, reference):
    candidates = validate(scan, 1)
    selected = [r for r in candidates if r['target_degrees'] == 0
                and year_jd(1993) <= r['start_jd_tt'] < year_jd(1994)]
    if (len(selected) != 3 or reference.get('kind') != 'UNREVIEWED_1993_OUTER_CONJUNCTION_CANDIDATES'
            or any(reference.get(k) is not False for k in ('accuracy_verified', 'coverage_certified', 'safe_to_import'))
            or len(reference.get('candidates', [])) != 3):
        raise ValueError('unexpected candidate inputs')
    samples = []
    for date, local, ref in zip(DATES, selected, reference['candidates']):
        if ref.get('date') != date:
            raise ValueError('reference dates mismatch')
        bracket = ref['jpl_system_barycenters']
        lo, hi = utc_1993_to_jd_tt(bracket['lower_utc']), utc_1993_to_jd_tt(bracket['upper_utc'])
        a, b = Decimal(str(local['start_jd_tt'])), Decimal(str(local['end_jd_tt']))
        if lo >= hi or a > hi or lo > b:
            raise ValueError('TT and converted UTC brackets do not overlap')
        residuals = [bracket['lower_residual_deg'], bracket['upper_residual_deg']]
        if (any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in residuals)
                or residuals[0] * residuals[1] >= 0 or abs(residuals[0] - residuals[1]) >= 180):
            raise ValueError('reference is not a strict sign bracket')
        samples.append({'date':date, 'scan_tt_lower':float(a), 'scan_tt_upper':float(b),
                        'horizons_utc_lower':bracket['lower_utc'], 'horizons_utc_upper':bracket['upper_utc'],
                        'brackets_overlap':True})
    return {'kind':'THREE_C1_1993_NUMERICAL_CROSSCHECKS_NOT_PHYSICAL_CERTIFICATION',
            'input_sha256':HASHES, 'time_conversion':'1993 UTC + (TAI-UTC) + 32.184 s = TT',
            'target':'Uranus and Neptune system barycenters', 'samples':samples,
            'numerical_crosscheck_passed':True, 'accuracy_verified':False,
            'coverage_certified':False, 'safe_to_import':False,
            'limitations':'JPL Horizons and Swiss share DE441; differing apparent-frame conventions and physical/model uncertainty are not bounded.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    payload = {name:json.loads(pinned(getattr(args,name),digest,2*1024*1024)) for name,digest in HASHES.items()}
    raw = (json.dumps(audit(payload['scan'],payload['reference']), indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    with args.output.open('xb') as f:
        f.write(raw)
    print('1993 cross-check SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
