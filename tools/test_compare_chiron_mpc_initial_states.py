# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic guards for the same-integrator diagnostic, not orbit validation."""
import copy
import hashlib
import json
import math
from pathlib import Path
import unittest

import compare_chiron_mpc_initial_states as check


def fixture():
    return [{'mpc_orb': [{'epoch_data': {'epoch': 61200.},
                          'CAR': {'coefficient_values': [1., 2., 3., 4., 5., 6.]},
                          'KEP': {'coefficient_names': ['a', 'e', 'i', 'node', 'argperi', 'mean_anomaly'],
                                  'coefficient_values': [13., .3, 6., 200., 300., 210.]},
                          'non_grav_booleans': {'non_gravs': False}}]}, 200]


class InitialStateTests(unittest.TestCase):
    def test_committed_summaries_keep_experiment_identity_and_unreviewed_status(self):
        root = Path(__file__).resolve().parents[1] / 'docs' / 'evidence'
        reports = {
            ('representation', '1e-21'): '9177e8f4e6eaecf92b6524168ba6bf9d5d2011b97794cc16dc0f2b6071aefef8',
            ('representation', '1e-25'): 'd8da93e62386d8ac8f064cae16c8b4597db425415b353e5818ee67f34f032dfe',
            ('asteroids', '1e-21'): '6a4be4e79c5294d31747eefb2c41acbcac93109989e60955eec7f1d371c120b6',
            ('asteroids', '1e-25'): '1c189cdcc7d0fbc7fafdaa79d274f2f5989e04ff47091e47d6495fbef7a0644e',
        }
        for (experiment, epsilon), digest in reports.items():
            with self.subTest(experiment=experiment, epsilon=epsilon):
                raw = (root / f'chiron-mpc-{experiment}-{epsilon}-2026-12-01.json').read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
                data = json.loads(raw)
                self.assertEqual(data['experiment'], experiment)
                kind = ('MPC_CHIRON_INITIAL_REPRESENTATION_SENSITIVITY_NOT_VALIDATION'
                        if experiment == 'representation' else 'MPC_CHIRON_ASTEROID_FORCE_SENSITIVITY_NOT_VALIDATION')
                self.assertEqual(data['kind'], kind)
                self.assertEqual(data['epsilon'], epsilon)
                self.assertEqual([x['jd_tt'] for x in data['epochs']], list(check.EPOCHS))
                self.assertTrue(data['kernel_use_not_independently_traced'])
                for flag in ('accuracy_verified', 'coverage_certified', 'safe_to_import'):
                    self.assertIs(data[flag], False)
                self.assertEqual(set(data['baseline_forces']), check.FORCES)
                expected = check.FORCES - {'ASTEROIDS'} if experiment == 'asteroids' else check.FORCES
                self.assertEqual(set(data['variant_forces']), expected)

    def test_requires_named_elements_elliptical_orbit_and_no_nongravitational_terms(self):
        value = fixture()
        self.assertEqual(check.elements(value), [13., .3, 6., 200., 300., 210.])
        for field, replacement in (('coefficient_names', ['e', 'a', 'i', 'node', 'argperi', 'mean_anomaly']),
                                   ('coefficient_values', [13., 1., 6., 200., 300., 210.]),
                                   ('coefficient_values', [13., .3, 6., 200., 300., math.nan])):
            bad = copy.deepcopy(value); bad[0]['mpc_orb'][0]['KEP'][field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError): check.elements(bad)
        bad = fixture(); bad[0]['mpc_orb'][0]['non_grav_booleans']['non_gravs'] = True
        with self.assertRaises(ValueError): check.elements(bad)

    def test_shortest_angle_and_vector_units(self):
        def state(degrees):
            angle = math.radians(degrees)
            return (math.cos(angle), math.sin(angle), 0., 0., 0., 0.)
        result = check.compare(state(359.), state(1.))
        self.assertAlmostEqual(result['variant_minus_baseline_longitude_deg'], 2.)
        self.assertAlmostEqual(result['position_difference_au'], 2*math.sin(math.radians(1.)))
        self.assertEqual(result['velocity_difference_au_per_day'], 0.)
        with self.assertRaises(ValueError): check.compare((0.,)*6, state(0.))
        with self.assertRaises(ValueError): check.compare((math.nan,)*6, state(0.))


if __name__ == '__main__': unittest.main()
