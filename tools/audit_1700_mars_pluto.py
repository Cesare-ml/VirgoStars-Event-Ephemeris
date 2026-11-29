#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): compare independently requested reference samples.
"""Compare four recorded candidate times; never certify accuracy or coverage."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec
from audit_recovered_1700 import NEW_SHA, OLD_SHA, events

MARS_SHA = '7a032b1c0089cf324d81788de194968e6b4f48841c170be98dc51446bfedaf60'
PLUTO_SHA = 'cb47c68dc541519b97521359291356daef33ad17a06643e5ad34c04fd74e706a'
SAMPLES = (
    ('new', '1700-06-09 11:19:23', '1700-Jun-09 11:19:23.000'),
    ('old', '1700-06-09 11:35:41', '1700-Jun-09 11:35:41.000'),
    ('old', '1700-06-28 03:42:53', '1700-Jun-28 03:42:53.000'),
    ('new', '1700-06-28 03:59:45', '1700-Jun-28 03:59:45.000'),
)


def compare(old: set, new: set, mars: dict[str, float], pluto: dict[str, float]) -> list[dict]:
    result = []
    for source, timestamp, label in SAMPLES:
        candidate = ('Mars', 'Pluto', 'quadrato', timestamp)
        if candidate not in (old if source == 'old' else new):
            raise ValueError(f'missing {source} source candidate at {timestamp}')
        result.append({'source': source, 'numeric_time': timestamp,
                       'mars_minus_pluto_minus_90_arcsec':
                           signed_residual_arcsec(mars[label] - 90, pluto[label])})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('old-source', 'new-candidates', 'horizons-mars', 'horizons-pluto', 'output'):
        parser.add_argument('--' + arg, type=Path, required=True)
    args = parser.parse_args()
    old = events(json.loads(pinned(args.old_source, OLD_SHA)))
    new = events(json.loads(pinned(args.new_candidates, NEW_SHA)))
    mars = horizons_rows(pinned(args.horizons_mars, MARS_SHA))
    pluto = horizons_rows(pinned(args.horizons_pluto, PLUTO_SHA))
    result = {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
              'samples': compare(old, new, mars, pluto),
              'limitations': 'Small sample; input models may overlap; no predeclared tolerance or coverage certification.'}
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(result, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
