# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic solar-case checks, not independent scientific validation."""
import copy
import unittest

import audit_outer_tt_solar_case as check


def reference(name, diameter=False):
    label = {'sun': 'Sun (10)', 'uranus': 'Uranus Barycenter (7)', 'neptune': 'Neptune Barycenter (8)'}[name]
    epochs = [check.MIDPOINT] if diameter else check.EPOCHS
    rows = [f'{jd}, , , 1887.150, 68.6301072, 0.0,' if diameter
            else f'{jd}, , , 0.0427, /L, {60 if name == "uranus" else 300 if name == "neptune" else 60}, 0.0,'
            for jd in epochs]
    text = (f'Target body name: {label} {{source: DE441}}\nCenter body name: Earth (399)\n'
            'Center-site name: GEOCENTRIC\nAtmos refraction: NO (AIRLESS)\nJDTT\n'
            + ('Ang-diam\n' if diameter else 'S-O-T\n') + '$$SOE\n' + '\n'.join(rows)
            + '\n$$EOE\nObserver-centered IAU76/80 ecliptic-of-date')
    return {'signature': {'source': 'NASA/JPL Horizons API'}, 'result': text}


def fixture():
    position = lambda flag, lon: {'longitude': lon, 'latitude': 0.0, 'longitude_speed': 0.01, 'rflag': flag}
    records = [{'jd_tt': jd, 'mode': mode, 'sun': position(flag, 60),
                'uranus': position(flag, 60), 'neptune': position(flag, 300)}
               for jd in check.EPOCHS for mode, flag in (('apparent', 257), ('no_gravitational_deflection', 769))]
    rows = [{} for _ in range(660)]
    rows[261] = {'jd_tt': check.MIDPOINT, 'target_degrees': 120}
    return {'full_audit': {'sample_count': 660, 'above_triage': 1, 'samples': rows},
            'swiss': {'kind': 'UNREVIEWED_SWISS_SOLAR_CASE_DIAGNOSTIC', 'time_scale': 'TT',
                      'swiss_version': '2.09.03', 'file_use_not_independently_verified': True,
                      'accuracy_verified': False, 'coverage_certified': False, 'safe_to_import': False,
                      'records': records},
            'sun': reference('sun'), 'uranus': reference('uranus'), 'neptune': reference('neptune'),
            'diameter': reference('sun', diameter=True)}


class SolarCaseTests(unittest.TestCase):
    def test_computes_paired_residuals_and_preserves_uncertainty(self):
        result = check.audit(fixture())
        self.assertEqual(len(result['samples']), 5)
        self.assertAlmostEqual(result['samples'][2]['horizons_residual_arcsec'], 0.0)
        self.assertEqual(result['solar_diameter_arcsec_at_midpoint'], 1887.15)
        self.assertIs(result['accuracy_verified'], False)

    def test_rejects_missing_epoch_provider_fallback_and_certification(self):
        for mutate in ('missing', 'fallback', 'certified', 'target'):
            data = copy.deepcopy(fixture())
            if mutate == 'missing': data['swiss']['records'].pop()
            elif mutate == 'fallback': data['swiss']['records'][0]['uranus']['rflag'] = 256
            elif mutate == 'certified': data['swiss']['accuracy_verified'] = True
            else: data['uranus'] = data['neptune']
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                check.audit(data)


if __name__ == '__main__':
    unittest.main()
