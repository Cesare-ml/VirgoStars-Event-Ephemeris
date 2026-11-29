#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): audit two boundary-recovered Chiron candidates.
"""Compare two candidate timestamps; not a proof of accuracy or completeness."""
import argparse
import json
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec
from audit_recovered_1700 import events

PRIOR_SHA = 'e3640451930d36a66dbcbebc317eaa2b4893865cf27813e12033b48f1cd44ecc'
CORRECTED_SHA = '47e3991dc29361485a3a00f1b8bf3d7d72b909a49724846e18d0a40bdb11882b'
CHIRON_SHA = '7ea414b90ad149d93c9ceb11e6a18576f52e3f2f9d5d9b7ee9642cfdb3d5d790'
MERCURY_SHA = '6d66c3838af6ab3e8548205a07edb1ad7f06127714a41e70611ea1b449ae54f9'
SAMPLES = (('1700-01-02 09:58:49', '1700-Jan-02 09:58:49.000'),
           ('1700-01-11 05:30:14', '1700-Jan-11 05:30:14.000'))


def compare(prior: set, corrected: set, chiron: dict, mercury: dict) -> list[dict]:
    result = []
    for time, label in SAMPLES:
        identity = ('Chiron', 'Mercury', 'trigono', time)
        if identity in prior or identity not in corrected:
            raise ValueError('selected candidate must be new in the corrected search')
        result.append({'numeric_time': time,
                       'chiron_minus_mercury_minus_240_arcsec':
                           signed_residual_arcsec(chiron[label] - 240, mercury[label])})
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('prior', 'corrected', 'chiron', 'mercury', 'output'):
        p.add_argument('--' + arg, type=Path, required=True)
    args = p.parse_args()
    old = events(json.loads(pinned(args.prior, PRIOR_SHA)))
    new = events(json.loads(pinned(args.corrected, CORRECTED_SHA)))
    c = horizons_rows(pinned(args.chiron, CHIRON_SHA))
    m = horizons_rows(pinned(args.mercury, MERCURY_SHA))
    report = {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
              'samples': compare(old, new, c, m),
              'limitations': 'No predeclared tolerance, full coverage proof or model independence.'}
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
