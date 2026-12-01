# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline URL and validation tests. No network request is made."""
import unittest
from urllib.parse import parse_qs, urlsplit

import fetch_outer_tt_horizons as fetch
from test_audit_outer_tt_full_horizons import candidates, response
from audit_outer_tt_full_horizons import plan


class FetchPlanTests(unittest.TestCase):
    def test_explicit_coordinates_and_tt(self):
        samples = plan(candidates())['samples'][:2]
        url = urlsplit(fetch.request_url('uranus', samples))
        self.assertEqual((url.scheme, url.netloc, url.path), ('https', 'ssd.jpl.nasa.gov', '/api/horizons.api'))
        params = parse_qs(url.query)
        self.assertEqual(params['COMMAND'], ["'7'"])
        self.assertEqual(params['CENTER'], ["'500@399'"])
        self.assertEqual(params['TIME_TYPE'], ["'TT'"])
        self.assertEqual(params['QUANTITIES'], ["'31'"])
        self.assertEqual(len(params['TLIST'][0].split()), 2)

    def test_rejects_mismatched_response_and_invalid_requests(self):
        samples = plan(candidates())['samples'][:2]
        fetch.validate(response(samples, 'uranus', 10), 'uranus', samples)
        with self.assertRaises(ValueError):
            fetch.validate(response(samples[:1], 'uranus', 10), 'uranus', samples)
        with self.assertRaises(ValueError):
            fetch.request_url('chiron', samples)


if __name__ == '__main__':
    unittest.main()
