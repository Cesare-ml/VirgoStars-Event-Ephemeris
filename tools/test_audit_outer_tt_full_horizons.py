# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Synthetic offline tests; no astronomical validation is implied."""
import json
import unittest

import audit_outer_tt_full_horizons as check


def candidates():
    return [{"start_jd_tt": 1722000.0 + i, "end_jd_tt": 1722000.0 + i + 0.000005,
             "target_degrees": 0} for i in range(660)]


def response(batch, body, longitude):
    label = "Uranus Barycenter (7)" if body == "uranus" else "Neptune Barycenter (8)"
    lines = [f"{item['jd_tt']:.8f}, , , {longitude:.7f}, 0.0," for item in batch]
    text = (f"Target body name: {label} {{source: DE441}}\n"
            "Center body name: Earth (399) {source: DE441}\nCenter-site name: GEOCENTRIC\n"
            "Atmos refraction: NO (AIRLESS)\n JDTT ObsEcLon\n$$SOE\n"
            + "\n".join(lines) + "\n$$EOE\n"
            "Observer-centered IAU76/80 ecliptic-of-date; stellar aberrations\n"
            'Terrestrial Time ("TT") output was requested\n')
    return json.dumps({"signature": {"source": "NASA/JPL Horizons API"}, "result": text}).encode()


def responses(plan):
    samples = plan['samples']
    return [(response(samples[i:i+check.CHUNK_SIZE], 'uranus', 10.0001),
             response(samples[i:i+check.CHUNK_SIZE], 'neptune', 10.0)) for i in range(0, 660, check.CHUNK_SIZE)]


class FullReferenceAuditTests(unittest.TestCase):
    def setUp(self):
        self.plan = check.plan(candidates())
        self.responses = responses(self.plan)

    def test_all_epochs_and_explicit_noncertification(self):
        report = check.audit(self.plan, self.responses)
        self.assertEqual(report['sample_count'], 660)
        self.assertAlmostEqual(report['max_absolute_residual_arcsec'], 0.36, places=5)
        self.assertEqual(report['above_triage'], 0)
        self.assertIs(report['accuracy_verified'], False)
        self.assertIs(report['coverage_certified'], False)
        self.assertEqual(len(report['reference_response_sha256']), 17)

    def test_missing_extra_or_swapped_reference_fails(self):
        with self.assertRaises(ValueError):
            check.audit(self.plan, self.responses[:-1])
        bad = list(self.responses)
        bad[0] = (bad[0][1], bad[0][0])
        with self.assertRaises(ValueError):
            check.audit(self.plan, bad)
        batch = self.plan['samples'][:check.CHUNK_SIZE - 1]
        bad = list(self.responses)
        bad[0] = (response(batch, 'uranus', 10.0), bad[0][1])
        with self.assertRaises(ValueError):
            check.audit(self.plan, bad)

    def test_wrong_frame_and_duplicate_json_key_fail(self):
        bad = list(self.responses)
        bad[0] = (bad[0][0].replace(b'IAU76/80', b'ICRF    '), bad[0][1])
        with self.assertRaises(ValueError):
            check.audit(self.plan, bad)
        with self.assertRaises(ValueError):
            check.strict_json(b'{"key":1,"key":2}')

    def test_rejects_duplicate_or_omitted_candidates(self):
        with self.assertRaises(ValueError):
            check.plan(candidates()[:-1])
        duplicate = candidates()
        duplicate[1] = duplicate[0]
        with self.assertRaises(ValueError):
            check.plan(duplicate)


if __name__ == '__main__':
    unittest.main()
