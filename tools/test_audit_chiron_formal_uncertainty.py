# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
import unittest

from audit_chiron_formal_uncertainty import summarize


class FormalUncertaintyTests(unittest.TestCase):
    def setUp(self):
        self.samples = [{'numeric_time':f'1700-01-{day:02} 00:00:00', 'body':'Sun'} for day in range(1, 21)]
        self.plan = {'kind':'PREDECLARED_EXPLORATORY_REFERENCE_SAMPLE_PLAN_NOT_COVERAGE',
                     'coverage_certified':False, 'accuracy_verified':False, 'samples':self.samples}
        rows = '\n'.join(f'1700-Jan-{day:02} 00:00:00.000, , , 181.1, -3.8, 3.4, 1.0, 3.6, 0.1, -17, 0.8,' for day in range(1, 21))
        self.payload = {'signature':{'source':'NASA/JPL Horizons API'},
                        'result':'soln ref.= JPL#171 Center body name: Earth Date__(UT) ObsEcLon RA_3sigma DEC_3sigma SMAA_3sig SMIA_3sig\n$$SOE\n'+rows+'\n$$EOE'}

    def test_parses_only_declared_samples_without_certifying_coverage(self):
        report = summarize(self.plan, self.payload)
        self.assertEqual(report['sample_count'], 20)
        self.assertEqual(report['maximum_major_3sigma_arcsec'], 3.6)
        self.assertIs(report['coverage_certified'], False)

    def test_missing_duplicate_invalid_and_wrong_source_fail(self):
        for mode in ('missing', 'duplicate', 'nonfinite', 'badellipse', 'source', 'misleading'):
            plan, payload = copy.deepcopy(self.plan), copy.deepcopy(self.payload)
            if mode == 'missing': payload['result'] = payload['result'].replace('1700-Jan-01 00:00:00.000', '1701-Jan-01 00:00:00.000')
            if mode == 'duplicate': payload['result'] = payload['result'].replace('1700-Jan-02 00:00:00.000', '1700-Jan-01 00:00:00.000')
            if mode == 'nonfinite': payload['result'] = payload['result'].replace('181.1', 'nan', 1)
            if mode == 'badellipse': payload['result'] = payload['result'].replace('3.6, 0.1', '0.01, 0.1', 1)
            if mode == 'source': payload['signature']['source'] = 'other'
            if mode == 'misleading': plan['coverage_certified'] = True
            with self.subTest(mode=mode), self.assertRaises(ValueError): summarize(plan, payload)


if __name__ == '__main__':
    unittest.main()
