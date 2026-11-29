#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): audit four local batch reference samples.
"""Check selected batch samples, without certifying coverage or accuracy."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from audit_chiron_gap_years import identities
from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec

HASHES = {
    '1628': 'b77fd12c818de6f878b136f71b390b74e355e1e724ba16a025620e949bb1d2c6',
    '1630': '1bec7ff4d9a43792467fbec3f6c9f7bf06671146f3b7ae3af9983cee4444d989',
    '1845': '847ffa212800e8e483fc2e57a2811aa96adb19e9ba595ea5647baf5d12d6edbd',
    '1847': 'ccd9a93b978fabf4ec7d94d319c40849c7886f41fb208982c6f38d8ff9eadb71',
}
SUN_SHA = '7f4a97733fc80a8c6e157e695501cd4c5d3bcb34d27b9a557a65683947816d61'
CHIRON_SHA = '9abb5bdf8644169a6a7b67f0d0a570db75c0a251a0a1f9af95b07321cdacc6ec'
SAMPLES = (('1628', '1628-03-22 20:26:00', '1628-Mar-22 20:26:00.000'),
           ('1630', '1630-03-30 22:36:44', '1630-Mar-30 22:36:44.000'),
           ('1845', '1845-09-17 03:01:10', '1845-Sep-17 03:01:10.000'),
           ('1847', '1847-10-23 19:57:48', '1847-Oct-23 19:57:48.000'))


def compare(sources: dict, sun: dict, chiron: dict) -> list[dict]:
    result = []
    for year, time, label in SAMPLES:
        if ('Chiron', 'Sun', 'congiunzione', time) not in sources[year]:
            raise ValueError(f'missing selected conjunction for {year}')
        result.append({'year': year, 'numeric_time': time,
                       'chiron_minus_sun_arcsec': signed_residual_arcsec(chiron[label], sun[label])})
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('staged-directory', 'horizons-sun', 'horizons-chiron', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    sources = {year: identities(json.loads(pinned(args.staged_directory / (year + '.json'), digest)), year)
               for year, digest in HASHES.items()}
    sun = horizons_rows(pinned(args.horizons_sun, SUN_SHA))
    chiron = horizons_rows(pinned(args.horizons_chiron, CHIRON_SHA))
    report = {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
              'samples': compare(sources, sun, chiron),
              'limitations': 'Four samples; no predeclared tolerance, model independence or coverage certification.'}
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
