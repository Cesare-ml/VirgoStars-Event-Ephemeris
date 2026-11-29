#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): audit small recovered-event reference samples.
"""Reproduce selected comparisons, not a coverage or accuracy certification."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec

SOURCES = {
    '1919': '0051c9ac3d194f08e50c25fd190123747d88d84794c320ca66976eb7a8f70fff',
    '0000': 'ed2f92ad54bf94b52411239f78ceb998201dd2ee88879aec2eaa7f31e0b4013d',
    '0000-first': '05d635aa5b0ab9e7f1b6a7840959ce515282301e488709426e5bc7dd67f49b92',
}
RESPONSES = {
    ('1919', 'sun'): '0fb9b3fa21fe40205748e62f3c4beff09ff267b5924c6fbf341dfd6723a36c64',
    ('1919', 'moon'): '6863b9d5542a566896feed054e36b0f333530b398d9d010338378daa6dfb55ed',
    ('1919', 'chiron'): '5acb1a56d168276fa4480a8ea5f911dc205498aabc5d0730dcb7daf391cca9a3',
    ('1919', 'mars'): 'fe862e47a6c468d61ce9323bdfdbecb1bbd96a33a95c7e5a597ea22e2f68ab8e',
    ('0000', 'sun'): '62be34fa5a27e6d0006e45ad602638876a3e126f61604d24d37d8272e0f8f419',
    ('0000', 'moon'): 'e800bc6c8b65a19fa7f52558e61a7bd3b68672817d0df8c139fbe781740c750d',
    ('0000-first', 'sun'): '1e75cbbb5e34c3c8dfc7433055ab73e6ec75511d4d382701f80489fda77898ed',
    ('0000-first', 'moon'): '2366c044ac787aaa810c0db7229bf6744b7fba670732ca485d82c401d58a7920',
}
# target minus Sun, then subtract the selected oriented angle.
SAMPLES = (
    ('1919', 'Moon', 'moon', 'congiunzione', '1919-01-02 08:23:40', '1919-Jan-02 08:23:40.000', 0),
    ('1919', 'Chiron', 'chiron', 'congiunzione', '1919-03-24 14:27:53', '1919-Mar-24 14:27:53.000', 0),
    ('1919', 'Mars', 'mars', 'congiunzione', '1919-05-09 18:13:11', '1919-May-09 18:13:11.000', 0),
    ('0000', 'Moon', 'moon', 'trigono', '0000-01-03 14:31:38', 'b0001-Jan-03 14:31:38.000', 120),
    ('0000-first', 'Moon', 'moon', 'quadrato', '0000-01-01 07:46:10', 'b0001-Jan-01 07:46:10.000', 90),
)


def find_one(rows: list, body: str, kind: str, time: str) -> None:
    matches = [row for row in rows if row.get('aspetto') == kind
               and {row.get('elA'), row.get('elB')} == {'Sun', body}
               and row.get('dateEffettive') == [time]]
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one candidate for {body} at {time}')


def audit(candidate_paths: dict[str, Path], response_dirs: dict[str, Path]) -> dict:
    candidates = {year: json.loads(pinned(candidate_paths[year], digest))
                  for year, digest in SOURCES.items()}
    tables = {(year, name): horizons_rows(pinned(response_dirs[year] / (name + '.json'), digest))
              for (year, name), digest in RESPONSES.items()}
    results = []
    for year, body, target, kind, time, label, angle in SAMPLES:
        find_one(candidates[year], body, kind, time)
        value = signed_residual_arcsec(tables[(year, target)][label] - angle,
                                       tables[(year, 'sun')][label])
        results.append({'year': year, 'body': body, 'aspect': kind,
                        'numeric_time': time, 'oriented_angle_degrees': angle,
                        'signed_residual_arcsec': value})
    return {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
            'source_sha256': SOURCES,
            'samples': results,
            'limitations': 'No predeclared tolerance; time and model conventions differ; independence and coverage are unproved.'}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('candidates-1919', 'candidates-0000', 'candidates-0000-first',
                 'responses-1919', 'responses-0000', 'responses-0000-first', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    report = audit({'1919': args.candidates_1919, '0000': args.candidates_0000,
                    '0000-first': args.candidates_0000_first},
                   {'1919': args.responses_1919, '0000': args.responses_0000,
                    '0000-first': args.responses_0000_first})
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
