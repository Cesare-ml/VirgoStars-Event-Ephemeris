# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
import unittest

import audit_outer_tt_horizons as horizons
import audit_outer_tt_scans as scans


def fixture():
    candidates = []
    for first, last in scans.BANDS:
        for i, target in enumerate(scans.TARGETS):
            jd = scans.year_jd(first) + 10 + i
            candidates.append({'target_degrees':target, 'start_jd_tt':jd, 'end_jd_tt':jd+0.5/86400,
                               'start_residual_degrees':-1e-7, 'end_residual_degrees':1e-7})
    for i in range(3):
        jd = scans.year_jd(1993) + 5 + i
        candidates.append({'target_degrees':0, 'start_jd_tt':jd, 'end_jd_tt':jd+0.5/86400,
                           'start_residual_degrees':-1e-7, 'end_residual_degrees':1e-7})
    candidates.sort(key=lambda x:(x['start_jd_tt'],x['target_degrees']))
    common = {'kind':'UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS',
              'start_jd_tt':scans.START, 'end_jd_tt':scans.END, 'time_scale':'TT',
              'frame':'Swiss apparent geocentric true ecliptic of date',
              'targets':'DE441 Uranus and Neptune system barycenters',
              'kernel_sha256_observed':scans.KERNEL, 'swiss_version':'2.09.03',
              'flags':'SEFLG_JPLEPH | SEFLG_SPEED', 'file_use_not_independently_verified':True,
              'accuracy_verified':False, 'coverage_certified':False, 'safe_to_import':False,
              'exact_zero_samples':0, 'candidates':candidates}
    return dict(common, step_days=1), dict(copy.deepcopy(common), step_days=0.5)


def reference(target, samples, is_uranus):
    lines = []
    for sample in samples:
        lon = sample['target_degrees'] if is_uranus else 0
        lines.append(f"{sample['jd_tt']:.8f}, , , {lon:.7f}, 0.0,")
    text = (f'Target body name: {target} {{source: DE441}}\nCenter body name: Earth (399)\n'
            'Center-site name: GEOCENTRIC\nDate_________JDTT, ObsEcLon\n$$SOE\n'
            + '\n'.join(lines) + '\n$$EOE')
    return {'signature':{'source':'NASA/JPL Horizons API'}, 'result':text}


class ScanAuditTests(unittest.TestCase):
    def test_comparison_builds_preselected_43_sample_plan(self):
        daily, half = fixture()
        result = scans.audit(daily, half)
        self.assertEqual(len(result['reference_sample']), 43)
        self.assertEqual(result['reference_triage_arcsec'], 1.0)
        self.assertFalse(result['safe_to_import'])

    def test_rejects_mismatched_metadata_or_brackets(self):
        daily, half = fixture()
        half['targets'] = 'planet centers'
        with self.assertRaises(ValueError):
            scans.audit(daily, half)
        daily, half = fixture()
        half['candidates'][0]['start_jd_tt'] += 2
        with self.assertRaises(ValueError):
            scans.audit(daily, half)

    def test_horizons_tt_check_requires_matching_targets_and_epochs(self):
        plan = scans.audit(*fixture())
        u = reference('Uranus Barycenter (7)', plan['reference_sample'], True)
        n = reference('Neptune Barycenter (8)', plan['reference_sample'], False)
        result = horizons.audit(plan, u, n)
        self.assertEqual(result['sample_count'], 43)
        self.assertEqual(result['above_triage'], 0)
        self.assertFalse(result['coverage_certified'])
        u['result'] = u['result'].replace('JDTT', 'JDUT')
        with self.assertRaises(ValueError):
            horizons.audit(plan, u, n)

    def test_wrong_center_or_duplicate_epoch_fails(self):
        plan = scans.audit(*fixture())
        u = reference('Uranus Barycenter (7)', plan['reference_sample'], True)
        n = reference('Neptune Barycenter (8)', plan['reference_sample'], False)
        n['result'] = n['result'].replace('Earth (399)', 'Sun (10)')
        with self.assertRaises(ValueError):
            horizons.audit(plan, u, n)
        plan['reference_sample'][1]['jd_tt'] = plan['reference_sample'][0]['jd_tt']
        with self.assertRaises(ValueError):
            horizons.audit(plan, u, reference('Neptune Barycenter (8)', plan['reference_sample'], False))


if __name__ == '__main__':
    unittest.main()
