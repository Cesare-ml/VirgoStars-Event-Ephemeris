# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic Horizons guards and committed diagnostic evidence checks."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
import audit_rome_fold_horizons as check

ROOT=Path(__file__).resolve().parents[1]/'docs'/'evidence'


def reference(target):
    rows='\n'.join(f'{jd},,, 100.0, 0.0,' for jd in check.EPOCHS)
    return {'signature':{'source':'NASA/JPL Horizons API'}, 'result':
            f'Target body name: {target} {{source: DE441}}\nCenter-site name: GEOCENTRIC\n'
            'Atmos refraction: NO (AIRLESS)\nObserver-centered IAU76/80 ecliptic-of-date\n'
            f'Date_________JDUT, ObsEcLon\n$$SOE\n{rows}\n$$EOE'}


class FoldReferenceTests(unittest.TestCase):
    def test_reference_checks_target_epochs_and_metadata(self):
        value=reference('Moon (301)')
        self.assertEqual(len(check.reference(value,'Moon (301)')),3)
        for old,new in [('Moon (301)','Mars (499)'),('JDUT','JDTT'),('AIRLESS','REFRACTED'),(check.EPOCHS[0],'2448890.53362269')]:
            damaged=copy.deepcopy(value);damaged['result']=damaged['result'].replace(old,new)
            with self.subTest(old=old),self.assertRaises(ValueError):check.reference(damaged,'Moon (301)')

    def test_committed_evidence_is_pinned_and_remains_unreviewed(self):
        for name,digest in [('rome-wall-audit-1970-2025-2026-12-01.json','ba3f049cbf01bf207c1db326a10793d473d3e27cc312fe0ad4f06fcd7a25f068'),
                            ('rome-fold-models-2026-12-01.json',check.MODEL),
                            ('rome-fold-1992-horizons-audit-2026-12-01.json','2c44f9d6b1d55d0dd333d8486cf44cc7b3e963efba08dd8e9915615e9bd2adca')]:
            raw=(ROOT/name).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            data=json.loads(raw)
            for flag in ('accuracy_verified','coverage_certified','safe_to_import'):self.assertIs(data[flag],False)
        result=json.loads((ROOT/'rome-fold-1992-horizons-audit-2026-12-01.json').read_bytes())
        self.assertEqual(result['model_sha256'],check.MODEL)
        self.assertEqual([x['subtract_seconds_from_numeric_label'] for x in result['samples']],[7200,3600,0])


if __name__=='__main__':unittest.main()
