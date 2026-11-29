#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): diagnose scope-dependent candidate differences.
"""Compare two unreviewed local scopes and pinned Horizons samples offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from audit_horizons_legacy_aspect_samples import horizons_rows, pinned, signed_residual_arcsec
from audit_recovered_1700 import events

FULL_SHA = 'e3640451930d36a66dbcbebc317eaa2b4893865cf27813e12033b48f1cd44ecc'
FOCUSED_SHA = '612d213f467aecaf93aead1cb16bad2382b861116612666efae166eb123a6f77'
CHIRON_SHA = '735f44d625e3c35280eb18601857b97f8b3d1d7735afd7e2060fb01ecc436365'
URANUS_SHA = 'f32d8e7b7bb615fccb18cd27ef80eae9a7fc51eed98f9c170a140abd206677fb'
CHIRON_LATER_SHA = '6a2bf0c96581432771d998d37f3542102e9069e4df20bcd6b131a7672c3e2ed9'
URANUS_LATER_SHA = '1fa2a8827a4c848ac57f07f5a32ed9b33e3bde3d6895c6c49fe76cee6df733a1'
CANDIDATE = ('Chiron', 'Uranus', 'quadrato', '1700-11-23 15:28:39')


def compare(full: set, focused: set, early_chiron: dict, early_uranus: dict,
            late_chiron: dict, late_uranus: dict) -> dict:
    full_chiron = {row for row in full if 'Chiron' in row[:2]}
    focused_chiron = {row for row in focused if 'Chiron' in row[:2]}
    if len(focused_chiron) != len(focused) or CANDIDATE not in focused_chiron - full_chiron:
        raise ValueError('expected Chiron-only candidate missing or present in full scan')
    labels = ('1700-Nov-23 15:28:39.000', '1700-Nov-23 15:38:39.000',
              '1700-Nov-23 15:48:39.000')
    result = []
    for i, label in enumerate(labels):
        chiron, uranus = (early_chiron, early_uranus) if i < 2 else (late_chiron, late_uranus)
        result.append(signed_residual_arcsec(chiron[label] - 90, uranus[label]))
    if not result[1] < 0 < result[2]:
        raise ValueError('reference samples do not bracket the selected oriented target')
    return {'full_chiron_count': len(full_chiron), 'focused_chiron_count': len(focused_chiron),
            'exact_common': len(full_chiron & focused_chiron),
            'focused_only': [list(row) for row in sorted(focused_chiron - full_chiron)],
            'full_only': [list(row) for row in sorted(full_chiron - focused_chiron)],
            'reference_labels': list(labels), 'reference_residual_arcsec': result}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('full-source', 'focused-source', 'chiron', 'uranus',
                'chiron-later', 'uranus-later', 'output'):
        p.add_argument('--' + arg, type=Path, required=True)
    args = p.parse_args()
    report = compare(events(json.loads(pinned(args.full_source, FULL_SHA))),
                     events(json.loads(pinned(args.focused_source, FOCUSED_SHA))),
                     horizons_rows(pinned(args.chiron, CHIRON_SHA)),
                     horizons_rows(pinned(args.uranus, URANUS_SHA)),
                     horizons_rows(pinned(args.chiron_later, CHIRON_LATER_SHA)),
                     horizons_rows(pinned(args.uranus_later, URANUS_LATER_SHA)))
    report.update({'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION',
                   'limitations': 'No predeclared tolerances, full coverage proof, or model independence.'})
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
