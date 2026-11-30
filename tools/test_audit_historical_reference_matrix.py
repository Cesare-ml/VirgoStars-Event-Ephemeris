# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
import math
import unittest

import audit_historical_reference_matrix as ref
from audit_aspect_observation_matrix import DAY_US, year_bounds


def payload(target, data, delta=True):
    header = (f'Target body name: {target}\nCenter-site name: GEOCENTRIC\n'
              'Date__(UT) ObsEcLon ' + ('TDB-UT' if delta else '') + '\n$$SOE\n')
    lines = []
    for label, lon in data:
        value = f'{label}, , , 60.0, {lon}, 0.0,' if delta else f'{label}, , , {lon}, 0.0,'
        lines.append(value)
    return {'signature': {'source': 'NASA/JPL Horizons API'}, 'result': header + '\n'.join(lines) + '\n$$EOE'}


def fixture():
    plan, entries = [], {key: [] for key in ref.SOURCES}
    for year in ref.SAMPLE_YEARS:
        start = year_bounds(year, year)[0]
        index = 0
        for partner in ref.SAMPLE_PARTNERS:
            for aspect in ref.KINDS:
                t = start + index * 1_000_000
                index += 1
                label = ref.label_from_time(year, t)
                plan.append({'year': year, 'partner': partner, 'aspect': aspect, 'time_us_assumed_ut': t})
                entries[f'Moon_{year:04d}'].append((label, 0.0))
                entries[partner].append((label, 0.0))
    endpoints = ['1993-Feb-01 00:00:00.000', '1993-Feb-03 00:00:00.000']
    entries['outer_Uranus'] = [(endpoints[0], 359.9), (endpoints[1], 0.1)]
    entries['outer_Neptune'] = [(endpoints[0], 0.0), (endpoints[1], 0.0)]
    minute = ['1993-Feb-02 08:05:00.000', '1993-Feb-02 08:08:00.000']
    entries['outer_minute_Uranus'] = [(minute[0], 359.9), (minute[1], 0.1)]
    entries['outer_minute_Neptune'] = [(minute[0], 0.0), (minute[1], 0.0)]
    responses = {name: payload(target, entries[name], not name.startswith('outer_'))
                 for name, (_, target) in ref.SOURCES.items()}
    matrix = {'kind': 'OBSERVED_OCCURRENCE_MATRIX_NOT_SCIENTIFIC_COVERAGE', 'coverage_certified': False,
              'accuracy_verified': False, 'sample_plan_complete': True, 'sample_plan': plan,
              'pairs_aspects': [{'body_a': 'Neptune', 'body_b': 'Uranus', 'aspect': 'conjunction', 'occurrences': 0}]}
    return matrix, responses


class ReferenceMatrixTests(unittest.TestCase):
    def test_calendar_labels_cover_year_zero_and_leap_day(self):
        begin = year_bounds(0, 0)[0]
        self.assertEqual(ref.label_from_time(0, begin), 'b0001-Jan-01 00:00:00.000')
        self.assertEqual(ref.label_from_time(0, begin + 59 * DAY_US), 'b0001-Feb-29 00:00:00.000')
        with self.assertRaises(ValueError):
            ref.label_from_time(0, begin - 1_000_000)

    def test_aspect_residual_wraps_and_checks_both_orientations(self):
        self.assertAlmostEqual(ref.aspect_residual(359.9, 59.9, 60), 0.0, places=7)
        self.assertAlmostEqual(ref.aspect_residual(60, 0, 60), 0.0, places=7)
        self.assertAlmostEqual(ref.aspect_residual(180, 0, 180), 0.0, places=7)

    def test_full_selection_and_bracket_are_not_certification(self):
        matrix, responses = fixture()
        result = ref.audit(matrix, responses)
        self.assertEqual(len(result['samples']), 90)
        self.assertFalse(result['coverage_certified'])
        self.assertLess(result['outer_bracket']['uranus_minus_neptune_degrees'][0], 0)
        self.assertGreater(result['outer_bracket']['uranus_minus_neptune_degrees'][1], 0)

    def test_rejects_duplicate_samples_and_mismatched_target(self):
        matrix, responses = fixture()
        matrix['sample_plan'][0] = copy.deepcopy(matrix['sample_plan'][1])
        with self.assertRaises(ValueError):
            ref.audit(matrix, responses)
        matrix, responses = fixture()
        responses['Sun']['result'] = responses['Sun']['result'].replace('Sun (10)', 'Moon (301)')
        with self.assertRaises(ValueError):
            ref.audit(matrix, responses)

    def test_nonfinite_reference_or_missing_bracket_fails(self):
        bad = payload('Sun (10)', [('2000-Jan-01 00:00:00.000', math.nan)])
        with self.assertRaises(ValueError):
            ref.rows(bad, 'Sun (10)')
        matrix, responses = fixture()
        responses['outer_Uranus'] = payload('Uranus (799)', [('1993-Feb-01 00:00:00.000', 0.1),
                                                            ('1993-Feb-03 00:00:00.000', 0.2)], False)
        with self.assertRaises(ValueError):
            ref.audit(matrix, responses)


if __name__ == '__main__':
    unittest.main()
