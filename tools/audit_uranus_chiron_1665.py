#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): reproducible selected long-window comparisons.
"""Compare three pinned local candidates; never certify accuracy or coverage."""
import argparse
import json
import math
from pathlib import Path

from audit_chiron_gap_years import identities
from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec

CANDIDATE_SHA = 'a4fbca3352d2b390c0f1a1971d69f9143750a9452dec6fa0cacf24e1e4e402e9'
URANUS_SHA = 'b6131aa87eeae921fb7f52f981ddac46c923d0c1ea1b92dfeb88a32542a40d01'
CHIRON_SHA = 'aed6e7e276dd617f474aa1883eceee5fb73d6cdc133df03a4a641035a7cb6c67'
SAMPLES = (('1665-02-26 08:20:51', '1665-Feb-26 08:20:51.000'),
           ('1665-08-28 16:08:29', '1665-Aug-28 16:08:29.000'),
           ('1665-12-21 04:59:04', '1665-Dec-21 04:59:04.000'))


def compare(source: set, uranus: dict, chiron: dict) -> list[dict]:
    results = []
    for time, label in SAMPLES:
        if ('Chiron', 'Uranus', 'congiunzione', time) not in source:
            raise ValueError('missing selected conjunction')
        u, c = uranus[label], chiron[label]
        if not math.isfinite(u) or not math.isfinite(c):
            raise ValueError('non-finite longitude')
        results.append({'numeric_time': time,
                        'chiron_minus_uranus_arcsec': signed_residual_arcsec(c, u)})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'horizons-uranus', 'horizons-chiron', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    source = identities(json.loads(pinned(args.candidate, CANDIDATE_SHA)), '1665')
    uranus = horizons_rows(pinned(args.horizons_uranus, URANUS_SHA))
    chiron = horizons_rows(pinned(args.horizons_chiron, CHIRON_SHA))
    report = {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
              'samples': compare(source, uranus, chiron),
              'limitations': 'No predeclared tolerance, model independence, time-scale verification or coverage certification.'}
    with args.output.open('x', encoding='utf8', newline='\n') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main()
