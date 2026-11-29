#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): compare pinned local legacy samples to Horizons.
"""Compare selected local conjunctions; does not certify a dataset or provider."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

RESPONSE_HASHES = {
    'sun-jd': '46203220196c40bdf0980077b7f5f9ccda42c05638effe972def4e4f180ab052',
    'moon-jd': '99b262d91069cd9d1f9c1b94a734dd9f0f1dfbe4aba1058c6b886914eba71330',
    'chiron-multi': 'a922c95d52ddffef49cf250d73de9aeee2ef31213f498c833a32d6d2066daf76',
    'sun-grid': 'fa74838ac60915f5eeed96180ab72a2b2ad8838e0caad59f30325f28dacdf3fe',
    'moon-grid': 'c7c1a5411250d7dc5acef2b345e06289f02aea170d210cdcdac13521e4ab99ea',
}
SOURCE_HASHES = {
    1: '73ac1decb7ffbef276229c02edcc2812ad6aa749e120f6b33dc7f045ace17877',
    1626: 'ee96bd5768baf179d7f330aa968021f40c91f6e6cfd934cd5e8da7300592e45b',
    1850: '1e9ed0d140cc714bb7640caedc3fe9ffb1075419e74e1648c02b27f0d764718b',
    2026: '7d25fe073f07a3987b56182f5e8fe91b7c7abcefddee38b700a48aa3250edc68',
    2200: '1516273411421a95ae6071c0dad4d2ed9b23883b815a6a4006a9dd66deaf0ee5',
}
SAMPLES = (
    (1, 'Moon', '0001-01-11 11:02:06', '0001-Jan-11 11:02:06.000', 'moon-jd', 'sun-jd'),
    (1626, 'Chiron', '1626-03-15 19:29:17', '1626-Mar-15 19:29:17.000', 'chiron-multi', 'sun-jd'),
    (1850, 'Chiron', '1850-12-06 12:27:25', '1850-Dec-06 12:27:25.000', 'chiron-multi', 'sun-jd'),
    (2026, 'Chiron', '2026-04-16 15:10:24', '2026-Apr-16 15:10:24.000', 'chiron-multi', 'sun-jd'),
    (2200, 'Chiron', '2200-12-19 07:26:49', '2200-Dec-19 07:26:49.000', 'chiron-multi', 'sun-jd'),
    (2026, 'Moon', '2026-01-18 19:51:56', '2026-Jan-18 19:51:56.000', 'moon-grid', 'sun-grid'),
)


def pinned(path: Path, expected: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f'Unexpected input digest: {path.name}')
    return data


def signed_residual_arcsec(longitude_a: float, longitude_b: float) -> float:
    return ((longitude_a - longitude_b + 180.0) % 360.0 - 180.0) * 3600.0


def horizons_rows(data: bytes) -> dict[str, float]:
    payload = json.loads(data)
    if payload.get('error') or payload.get('signature', {}).get('source') != 'NASA/JPL Horizons API':
        raise ValueError('Unexpected Horizons response')
    text = payload['result']
    if 'Center-site name: GEOCENTRIC' not in text or text.count('$$SOE') != 1 or text.count('$$EOE') != 1:
        raise ValueError('Missing Horizons geometry or table boundaries')
    table = text.split('$$SOE', 1)[1].split('$$EOE', 1)[0]
    result = {}
    for row in csv.reader(io.StringIO(table)):
        if not row:
            continue
        if len(row) < 4 or row[0].strip() in result:
            raise ValueError('Invalid or duplicate Horizons sample')
        result[row[0].strip()] = float(row[3])
    return result


def audit(sources: Path, responses: Path) -> dict:
    tables = {key: horizons_rows(pinned(responses / (key + '.json'), digest))
              for key, digest in RESPONSE_HASHES.items()}
    originals = {year: json.loads(pinned(sources / f'tabella_aspetti_{year:04d}.json', digest))
                 for year, digest in SOURCE_HASHES.items()}
    results = []
    for year, body, date, label, target, sun in SAMPLES:
        matches = [r for r in originals[year]
                   if r['aspetto'] == 'congiunzione' and {r['elA'], r['elB']} == {'Sun', body}
                   and date in r['dateEffettive']]
        if len(matches) != 1:
            raise ValueError(f'Expected one recorded source conjunction: {date} {body}')
        results.append({'year': year, 'body': body, 'legacy_naive_time': date,
                        'horizons_signed_residual_arcsec': signed_residual_arcsec(
                            tables[target][label], tables[sun][label])})
    a, b = '2026-Jan-18 19:51:58.000', '2026-Jan-18 19:51:59.000'
    before = signed_residual_arcsec(tables['moon-grid'][a], tables['sun-grid'][a])
    after = signed_residual_arcsec(tables['moon-grid'][b], tables['sun-grid'][b])
    if not before < 0.0 < after:
        raise ValueError('Expected sampled Horizons new-moon sign change')
    return {'kind': 'SELECTED_COMPARISONS_NOT_COVERAGE_VALIDATION', 'source_sha256': SOURCE_HASHES,
            'horizons_response_sha256': RESPONSE_HASHES, 'samples': results,
            'sampled_new_moon_bracket': [a, b], 'bracket_residual_arcsec': [before, after],
            'limitations': 'Legacy UTC and model settings unverified; Horizons frame/time/model differences apply.'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', required=True, type=Path)
    parser.add_argument('--responses', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = audit(args.sources, args.responses)
    with args.output.open('x', encoding='utf-8', newline='\n') as output:
        json.dump(result, output, indent=2)
        output.write('\n')


if __name__ == '__main__':
    main()
