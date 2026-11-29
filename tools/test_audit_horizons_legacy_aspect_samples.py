# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic parser and residual tests.
import json
from pathlib import Path
import tempfile
import unittest

import audit_horizons_legacy_aspect_samples as subject


class HorizonsLegacySampleTests(unittest.TestCase):
    def test_signed_residual_wrap_and_equality(self):
        self.assertAlmostEqual(subject.signed_residual_arcsec(0.001, 359.999), 7.2)
        self.assertAlmostEqual(subject.signed_residual_arcsec(359.999, 0.001), -7.2)
        self.assertEqual(subject.signed_residual_arcsec(40.0, 40.0), 0.0)

    def test_parser_rejects_non_geocentric_and_duplicate_times(self):
        def response(site, rows):
            return json.dumps({'signature': {'source': 'NASA/JPL Horizons API'},
                               'result': 'Center-site name: ' + site + '\n$$SOE\n' + rows + '\n$$EOE'}).encode()
        row = '2026-Jan-18 19:51:58.000, , , 123.456, 0.0,'
        self.assertEqual(subject.horizons_rows(response('GEOCENTRIC', row)),
                         {'2026-Jan-18 19:51:58.000': 123.456})
        with self.assertRaises(ValueError):
            subject.horizons_rows(response('OTHER', row))
        with self.assertRaises(ValueError):
            subject.horizons_rows(response('GEOCENTRIC', row + '\n' + row))

    def test_unexpected_hash_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.json'
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                subject.pinned(path, '0' * 64)


if __name__ == '__main__':
    unittest.main()
