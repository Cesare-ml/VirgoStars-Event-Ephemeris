# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): synthetic batch sample identity tests.
import unittest
from audit_chiron_batch_samples import SAMPLES, SAMPLES_SECOND, compare


class ChironBatchSamplesTests(unittest.TestCase):
    def test_requires_all_source_events_and_reference_rows(self):
        sources = {y: {('Chiron', 'Sun', 'congiunzione', t)} for y, t, _ in SAMPLES}
        sun = {label: 359 for _, _, label in SAMPLES}
        chiron = {label: 1 for _, _, label in SAMPLES}
        self.assertEqual(len(compare(sources, sun, chiron)), 4)
        sources['1628'] = set()
        with self.assertRaises(ValueError):
            compare(sources, sun, chiron)

    def test_second_sample_set_is_explicit(self):
        sources = {y: {('Chiron', 'Sun', 'congiunzione', t)} for y, t, _ in SAMPLES_SECOND}
        sun = {label: 359 for _, _, label in SAMPLES_SECOND}
        chiron = {label: 1 for _, _, label in SAMPLES_SECOND}
        self.assertEqual(len(compare(sources, sun, chiron, SAMPLES_SECOND)), 2)


if __name__ == '__main__':
    unittest.main()
