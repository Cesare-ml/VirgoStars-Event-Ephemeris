#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): selected Moon–Chiron Horizons comparisons.
"""Compare selected pinned samples; this does not certify accuracy or coverage."""
import argparse
import json
from pathlib import Path

from audit_aspect_residuals import residual_arcsec
from audit_chiron_gap_years import identities
from audit_horizons_legacy_aspect_samples import horizons_rows, pinned

CANDIDATE_SHA = 'a4fbca3352d2b390c0f1a1971d69f9143750a9452dec6fa0cacf24e1e4e402e9'
MOON_SHA = '7256cf78dc8de475da34aff68cfc929282c0956d062a14994cd739807d27b367'
CHIRON_SHA = 'e189a78b560b0357e3eb2f3710e7ee389f426d10ffde6e48fbda52d4be64dfc5'
SAMPLES = (('1665-06-11 02:43:49', '1665-Jun-11 02:43:49.000', 'quadrato'),
           ('1665-10-12 23:18:59', '1665-Oct-12 23:18:59.000', 'sestile'),
           ('1665-12-11 13:22:15', '1665-Dec-11 13:22:15.000', 'congiunzione'))


def compare(source: set, moon: dict, chiron: dict) -> list[dict]:
    results = []
    for time, label, aspect in SAMPLES:
        if ('Chiron', 'Moon', aspect, time) not in source:
            raise ValueError('missing selected source candidate')
        results.append({'numeric_time': time, 'aspect': aspect,
                        'separation_minus_aspect_arcsec': residual_arcsec(chiron[label], moon[label], aspect)})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'horizons-moon', 'horizons-chiron', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    source = identities(json.loads(pinned(args.candidate, CANDIDATE_SHA)), '1665')
    moon = horizons_rows(pinned(args.horizons_moon, MOON_SHA))
    chiron = horizons_rows(pinned(args.horizons_chiron, CHIRON_SHA))
    result = {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
              'samples': compare(source, moon, chiron),
              'limitations': 'No predeclared tolerance, model independence, time-scale verification or coverage certification.'}
    with args.output.open('x', encoding='utf8', newline='\n') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main()
