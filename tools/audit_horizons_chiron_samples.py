#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): replay selected Horizons comparisons offline.
"""Replay pinned exploratory samples; never certify scientific coverage."""
import argparse
import hashlib
import json
from pathlib import Path

from audit_aspect_residuals import load_candidates, residual_arcsec
from audit_horizons_legacy_aspect_samples import horizons_rows

PLAN_SHA = 'e49e5f9bf91f7967d02c48f9a4ff42ef6fd4e727bb286808a3f630fe0619e642'
INVENTORY_SHA = 'f9f5033f440b4b7ddf148b5c25bc59a3b2815452e33f342eef57bc59a8202140'
REFERENCE_SHA = {
    'Chiron':'4faeec8edd9b021bbf6d66dd4473a4eff495d664d9316230d0ca139f1de0a8ef',
    'Jupiter':'5f674a814e7b1a6f068af7f17862f3aa71765fb12a8b7f438cec360cbab3d842',
    'Mars':'5fe2b15368af437485ab54cd102c83b69a8200778605ddc323be2a4e1c9d1bab',
    'Mercury':'3b2734ee2f26ed8b1190668d9898ac92c3ad2b52eb061b1c6ac8389528bfec5d',
    'Moon':'b89056261462ba846b78c7a87be576003fe59b6e98a66b793e7ba8bbeb433a5a',
    'Neptune':'b56997539a916449279b38535c117c5f216eb2bee9b3fc82cfb675426ac6c7ea',
    'Pluto':'88757ba2e96128b6836e4705c08c7539ba57840a386157f1b4800ce0c820cad9',
    'Saturn':'e8a5cc7f0233ae9a46375e8e86edc9082e14662e5ee8f8deb025ee93dc3a32f6',
    'Sun':'37da35fdcd58952dd8648c295bdcd01d8fb7b21bb0a534ea07da656cdf448a84',
    'Uranus':'76be96697e57368ce6708f923cf11706c8954119c1516badaf5759e7db8c4eef',
    'Venus':'080094c9946aca0b746ce93009789a9929ce19cb2edbd1698c88988470292c93',
}
LATE_SHA = {
    'Saturn':'0c7f5dfb05ac252dc689aa35c9cbd33bcb85bd488d2dc0d194e7d55a18eb612d',
    'Neptune':'61d687f012e67799e07eb1d37c6bdc16c41d69b82a14840ad2b8bf52fb667f32',
    'Pluto':'ef100c83c7f9d87c6999ba99c5183bba435d4896c5cc24e5b2246ea25cbb77e4',
}
BARYCENTER_SHA = {
    'Saturn':'591b09c4c7d392e990eb1a51817529ed0bb1b646f2e4a12a50f4a2e50bc39f89',
    'Neptune':'e3cbef72308cc3db5cdeba5e3e1966a19d0f9031962ad97c51c223e57103a728',
    'Pluto':'2e99c67806103d2957ccf16044e9f29f605d77f5e3d182d09cc7ac06a9d0afa1',
}
BARYCENTER_IDS = {'Saturn':'6', 'Neptune':'8', 'Pluto':'9'}
TARGET_IDS = {'Moon':'301', 'Mercury':'199', 'Venus':'299', 'Sun':'10', 'Mars':'499',
              'Jupiter':'599', 'Saturn':'699', 'Uranus':'799', 'Neptune':'899', 'Pluto':'999'}
MONTHS = ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')


def pinned(path: Path, expected: str, limit: int = 8 * 1024 * 1024) -> bytes:
    with path.open('rb') as source:
        data = source.read(limit + 1)
    if len(data) > limit or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f'unexpected digest or size: {path.name}')
    return data


def reference_label(text: str) -> str:
    return text[:4] + '-' + MONTHS[int(text[5:7]) - 1] + '-' + text[8:10] + ' ' + text[11:] + '.000'


def compare(plan: dict, inventory: dict, tables: dict, barycenters: dict | None = None) -> dict:
    if (plan.get('kind') != 'PREDECLARED_EXPLORATORY_REFERENCE_SAMPLE_PLAN_NOT_COVERAGE'
            or plan.get('exploratory_abs_arcsec_threshold') != 30
            or plan.get('coverage_certified') is not False or plan.get('accuracy_verified') is not False
            or plan.get('safe_to_import') is not False or len(plan.get('samples', [])) != 20):
        raise ValueError('invalid sample plan')
    if (inventory.get('kind') != 'LOCAL_UNREVIEWED_CANDIDATE_FILE_INVENTORY_NOT_COVERAGE'
            or inventory.get('coverage_certified') is not False or inventory.get('accuracy_verified') is not False
            or inventory.get('safe_to_import') is not False):
        raise ValueError('invalid source inventory')
    files = {row['year']:row for row in inventory['files']}
    if len(files) != len(inventory['files']):
        raise ValueError('duplicate inventory years')
    samples, cache, seen = [], {}, set()
    for sample in plan['samples']:
        body, period, year = sample['body'], sample['period'], sample['candidate_year']
        identity = (body, period)
        if (identity in seen or body not in TARGET_IDS or period not in ('early','late')
                or sample.get('horizons_command') != TARGET_IDS[body] or type(year) is not int
                or not (1627 <= year <= 1699 if period == 'early' else 1700 <= year <= 1849)):
            raise ValueError('duplicate or invalid sample selection')
        seen.add(identity)
        record = files[year]
        if record.get('status') != 'unreviewed' or record['candidate_sha256'] != sample['candidate_sha256']:
            raise ValueError('sample source does not match inventory')
        if year not in cache:
            cache[year] = set(load_candidates(Path(record['path']), record['candidate_sha256'], f'{year:04}'))
        key = tuple(sorted(('Chiron',body))) + (sample['aspect'], sample['numeric_time'])
        if key not in cache[year]:
            raise ValueError('selected event is absent from pinned candidate source')
        row = dict(sample)
        if body in LATE_SHA and period == 'early':
            row['status'] = 'reference_unavailable'
            if barycenters is not None:
                label = reference_label(sample['numeric_time'])
                row['barycenter_diagnostic'] = {
                    'target': f'{body} system barycenter ({BARYCENTER_IDS[body]})',
                    'separation_minus_aspect_arcsec': residual_arcsec(
                        tables['Chiron'][label], barycenters[body][label], sample['aspect']),
                }
        else:
            label = reference_label(sample['numeric_time'])
            table = tables['late:'+body] if body in LATE_SHA else tables[body]
            residual = residual_arcsec(tables['Chiron'][label], table[label], sample['aspect'])
            row.update(status='measured', separation_minus_aspect_arcsec=residual,
                       exceeds_exploratory_30_arcsec=abs(residual) > 30)
        samples.append(row)
    measured = [row for row in samples if row['status'] == 'measured']
    return {'kind':'SELECTED_HORIZONS_EXPLORATORY_COMPARISONS_NOT_COVERAGE',
            'plan_sha256':PLAN_SHA, 'inventory_sha256':INVENTORY_SHA,
            'samples':samples, 'measured_count':len(measured), 'reference_unavailable_count':len(samples)-len(measured),
            'barycenter_diagnostic_count':sum('barycenter_diagnostic' in row for row in samples),
            'over_exploratory_30_arcsec':sum(row['exceeds_exploratory_30_arcsec'] for row in measured),
            'maximum_absolute_arcsec':max((abs(row['separation_minus_aspect_arcsec']) for row in measured), default=None),
            'coverage_certified':False, 'accuracy_verified':False, 'safe_to_import':False,
            'limitations':'Selected samples only. Threshold is exploratory, UT and corrections unverified, models may share ephemerides; no event-time accuracy or completeness certification.'}


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('plan','inventory','references','late-references','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--barycenter-references', type=Path)
    args=parser.parse_args()
    plan=json.loads(pinned(args.plan,PLAN_SHA))
    inventory=json.loads(pinned(args.inventory,INVENTORY_SHA))
    tables={}
    for body,digest in REFERENCE_SHA.items():
        raw=pinned(args.references/(body+'.json'),digest)
        if body in LATE_SHA:
            payload=json.loads(raw)
            if payload.get('signature',{}).get('source') != 'NASA/JPL Horizons API' or 'No ephemeris for target' not in payload.get('result',''):
                raise ValueError('unexpected unavailable center response')
        else:
            tables[body]=horizons_rows(raw)
    for body,digest in LATE_SHA.items():
        tables['late:'+body]=horizons_rows(pinned(args.late_references/(body+'.json'),digest))
    barycenters = None
    if args.barycenter_references is not None:
        barycenters = {body:horizons_rows(pinned(args.barycenter_references/(body+'.json'), digest))
                       for body, digest in BARYCENTER_SHA.items()}
    report=compare(plan,inventory,tables,barycenters)
    with args.output.open('x',encoding='utf8',newline='\n') as output:
        json.dump(report,output,indent=2,allow_nan=False)
        output.write('\n')


if __name__ == '__main__': main()
