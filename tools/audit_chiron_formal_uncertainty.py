#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Replay a pinned Horizons small-body formal-uncertainty response offline."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

from audit_horizons_chiron_samples import PLAN_SHA, pinned, reference_label

RESPONSE_SHA = '6ca70f43373019b2503eede5e006c49175566d4c1f6540db4f46ce694e5b5bae'


def summarize(plan, payload):
    if (plan.get('kind') != 'PREDECLARED_EXPLORATORY_REFERENCE_SAMPLE_PLAN_NOT_COVERAGE'
            or plan.get('coverage_certified') is not False or plan.get('accuracy_verified') is not False
            or not isinstance(plan.get('samples'), list) or len(plan['samples']) != 20):
        raise ValueError('unexpected sample plan')
    if payload.get('error') or payload.get('signature', {}).get('source') != 'NASA/JPL Horizons API':
        raise ValueError('unexpected Horizons response')
    text = payload.get('result', '')
    required = ('soln ref.= JPL#171', 'Center body name: Earth', 'ObsEcLon', 'RA_3sigma',
                'DEC_3sigma', 'SMAA_3sig', 'SMIA_3sig', 'Date__(UT)', '$$SOE', '$$EOE')
    if any(item not in text for item in required) or text.count('$$SOE') != 1 or text.count('$$EOE') != 1:
        raise ValueError('unexpected Horizons geometry or columns')
    samples = {reference_label(item['numeric_time']): item for item in plan['samples']}
    if len(samples) != 20:
        raise ValueError('duplicate plan time')
    table = text.split('$$SOE', 1)[1].split('$$EOE', 1)[0]
    records = []
    seen = set()
    for row in csv.reader(io.StringIO(table)):
        if not row or not any(x.strip() for x in row):
            continue
        row = [item.strip() for item in row]
        if len(row) != 12 or row[0] not in samples or row[0] in seen:
            raise ValueError('unexpected or duplicate Horizons time')
        seen.add(row[0])
        try:
            lon, lat, ra, dec, major, minor, angle, area = (float(x) for x in row[3:11])
        except ValueError as exc:
            raise ValueError('unavailable numeric uncertainty') from exc
        if (not all(math.isfinite(x) for x in (lon, lat, ra, dec, major, minor, angle, area))
                or not 0 <= lon < 360 or not -90 <= lat <= 90 or min(ra, dec, major, minor, area) < 0
                or minor > major):
            raise ValueError('invalid Horizons coordinate or uncertainty')
        records.append({'numeric_time': samples[row[0]]['numeric_time'],
                        'other_body': samples[row[0]]['body'],
                        'ra_3sigma_arcsec': ra, 'dec_3sigma_arcsec': dec,
                        'sky_ellipse_semimajor_3sigma_arcsec': major,
                        'sky_ellipse_semiminor_3sigma_arcsec': minor})
    if len(records) != 20 or seen != set(samples):
        raise ValueError('incomplete Horizons table')
    major = [row['sky_ellipse_semimajor_3sigma_arcsec'] for row in records]
    return {'kind':'EXPLORATORY_CHIRON_FORMAL_SKY_UNCERTAINTIES_NOT_COVERAGE',
            'sample_count':len(records), 'minimum_major_3sigma_arcsec':min(major),
            'maximum_major_3sigma_arcsec':max(major), 'samples':records,
            'plan_sha256':PLAN_SHA, 'response_sha256':RESPONSE_SHA,
            'coverage_certified':False, 'accuracy_verified':False, 'safe_to_import':False,
            'limitations':'JPL linearized formal sky-plane uncertainty, not ecliptic longitude or event-time uncertainty; potentially optimistic far from orbit epoch or near encounters.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--response', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(pinned(args.plan, PLAN_SHA))
    payload = json.loads(pinned(args.response, RESPONSE_SHA))
    result = summarize(plan, payload)
    raw = (json.dumps(result, indent=2, allow_nan=False) + '\n').encode('utf-8')
    with args.output.open('xb') as out:
        out.write(raw)
    print(f"{len(result['samples'])} samples; 3-sigma sky-plane semimajor axis "
          f"{result['minimum_major_3sigma_arcsec']}–{result['maximum_major_3sigma_arcsec']} arcsec; "
          f"report SHA-256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == '__main__':
    main()
