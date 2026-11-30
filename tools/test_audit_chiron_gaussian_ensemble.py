# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import math
import unittest
from unittest.mock import patch

import audit_chiron_gaussian_ensemble as audit
import plan_chiron_covariance as base
import plan_chiron_gaussian_sample as generator
from test_plan_chiron_covariance import fixture as orbit_fixture


def fixture():
    with patch.object(base, 'MPC_SHA256', audit.MPC):
        plan = generator.plan(orbit_fixture(), audit.MPC)
    reports = {}
    for name, epsilon in (('e19',1e-19),('e21',1e-21),('e23',1e-23),('e25',1e-25)):
        epochs = []
        for jd in audit.EPOCHS:
            samples = [{'label':label, 'longitude_deg':0.0} for label in sorted(audit.LABELS)]
            epochs.append({'jd_tt':jd, 'samples':samples})
        reports[name] = {'kind':'GAUSSIAN_ORBIT_ENSEMBLE_NOT_HISTORICAL_VALIDATION',
                         'plan_sha256':audit.HASHES['plan'], 'epsilon':epsilon, 'adaptive_mode':2,
                         'simultaneous_massless_particles':65,
                         'coordinate':'heliocentric geometric ecliptic J2000 longitude degrees',
                         'accuracy_verified':False, 'coverage_certified':False, 'safe_to_import':False,
                         'epochs':epochs}
    return plan, reports


class EnsembleAuditTests(unittest.TestCase):
    def test_compares_all_samples_and_keeps_status_uncertified(self):
        plan, reports = fixture()
        for row in reports['e25']['epochs'][-1]['samples']:
            if row['label'] == 'draw039':
                row['longitude_deg'] = 40
        result = audit.audit(plan, reports)
        sample = result['samples'][-1]
        self.assertEqual(sample['draws_above_30_deg'], 1)
        self.assertEqual(sample['convergence']['e23_e25']['sample'], 'draw039')
        self.assertEqual(sample['convergence']['e23_e25']['max_abs_degrees'], 40)
        self.assertFalse(result['coverage_certified'])

    def test_missing_draw_or_claimed_certification_fails(self):
        plan, reports = fixture()
        reports['e21']['epochs'][0]['samples'].pop()
        with self.assertRaises(ValueError):
            audit.audit(plan, reports)
        plan, reports = fixture()
        reports['e25']['accuracy_verified'] = True
        with self.assertRaises(ValueError):
            audit.audit(plan, reports)

    def test_nan_and_wrong_epoch_rejected(self):
        plan, reports = fixture()
        reports['e19']['epochs'][0]['samples'][0]['longitude_deg'] = math.nan
        with self.assertRaises(ValueError):
            audit.audit(plan, reports)
        plan, reports = fixture()
        reports['e23']['epochs'][0]['jd_tt'] += 1
        with self.assertRaises(ValueError):
            audit.audit(plan, reports)


if __name__ == '__main__':
    unittest.main()
