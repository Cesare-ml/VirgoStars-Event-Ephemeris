# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
import copy
import json
from pathlib import Path
import tempfile
import unittest

import check_chiron_horizons as h
import reconcile_tt_supplement as rec
import verify_reconciliation as audit


class HorizonsTests(unittest.TestCase):
    def setUp(self):
        self.stamps = ["2451545.00000000"]
        self.fixture = {
            "signature": {"source": "NASA/JPL Horizons API"},
            "result": ("Target body name: Sun (10) {source: DE441}\nCenter body name: Earth (399)\n"
                       "JDTT, , ,delta, deldot, ObsEcLon,   ObsEcLat\n$$SOE\n"
                       "2451545, , ,1.0,0.0,279.9,0.002,\n$$EOE"),
        }

    def test_response_identity(self):
        raw = json.dumps(self.fixture)
        self.assertEqual(h.parse(raw, "Sun", self.stamps, False)[self.stamps[0]], (279.9, .002, 1.))
        for name in ("Moon", "Chiron"):
            with self.assertRaises(ValueError):
                h.parse(raw, name, self.stamps, False)
        for old, new in (("JDTT", "JDTDB"), ("DE441", "DE440"), ("2451545", "2451546"),
                         ("279.9", "NaN"), ("279.9", "360"), ("$$EOE", ""),
                         ("2451545", "inf"), ("Earth (399)", "Moon (301)")):
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                h.parse(raw.replace(old, new), "Sun", self.stamps, False)

    def test_missing_and_duplicate_epochs(self):
        for stamps in ([], self.stamps * 2, self.stamps + ["2451546.00000000"]):
            with self.assertRaises(ValueError):
                h.parse(json.dumps(self.fixture), "Sun", stamps, False)

    def test_ingress_rejects_wrap_wrong_direction_and_large_residual(self):
        row = dict(family="ingress", start_jd_tt=2451545., end_jd_tt=2451545.,
                   sign_index=0, motion_after="direct")
        for lon, expected in (((359.99, .0001, .01), True), ((179.99, 0, 180.01), False),
                              ((.01, 0, 359.99), False), ((359.99, .001, .01), False)):
            tables = {"Chiron": dict(zip(h.dates(row), [(x, 0, 1) for x in lon]))}
            self.assertEqual(h.assess(row, tables, rotate=False)["within_limits"], expected)


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(body="Sun", family="solar_eclipse", start_jd_tt=42, end_jd_tt=42,
                        reference_within_limits=False, kind="partial", central=False,
                        contacts_jd_tt={"partial_begin": 41.9, "partial_end": 42.1})
        self.proof = dict(family="solar_eclipse", original_kind="partial", kind="total",
                          original_reference_within_limits=False, reference_within_limits=True,
                          original_swiss_failure_reasons=["kind"], decision="corrected",
                          kind_matches=True, central_matches=True, contact_keys_match=True,
                          maximum_error_seconds=30, max_contact_error_seconds=180)
        contacts = dict(self.row["contacts_jd_tt"], umbral_begin=41.99, umbral_end=42.01)
        self.proof["contact_error_seconds"] = dict.fromkeys(contacts, 180)
        self.proof["replacement"] = dict(contacts_jd_tt=contacts, reference_within_limits=True, kind="total")

    def test_inclusive_thresholds(self):
        new, detail = rec.apply_eclipse(self.row, self.proof)
        new.update(source_index=0, original_reference_within_limits=False, reconciliation=detail)
        self.assertEqual(audit.compare(self.row, new), ("eclipses", 0))
        for key, value in (("start_jd_tt", 43), ("original_reference_within_limits", True),
                           ("reference_within_limits", False), ("body", "Moon")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit.compare(self.row, {**new, key: value})

    def test_wrong_contacts_and_residual(self):
        for key, value in (("maximum_error_seconds", 30.0001), ("kind_matches", False),
                           ("max_contact_error_seconds", 181), ("central_matches", False),
                           ("original_kind", "total"), ("maximum_error_seconds", float("nan"))):
            with self.subTest(key=key), self.assertRaises(ValueError):
                rec.apply_eclipse(self.row, {**self.proof, key: value})
        for time in (41.89, 42.05, float("nan")):
            proof = copy.deepcopy(self.proof)
            proof["replacement"]["contacts_jd_tt"]["umbral_begin"] = time
            with self.assertRaises(ValueError):
                rec.apply_eclipse(self.row, proof)
        self.proof["replacement"]["start_jd_tt"] = 42.1
        with self.assertRaises(ValueError):
            rec.apply_eclipse(self.row, self.proof)

    def test_inventory_must_recover_every_row(self):
        def read(name):
            return json.loads((audit.EVIDENCE / name).read_bytes())
        geo, scan = map(read, audit.FILES[5:7])
        families = read(audit.FILES[1])["families"]
        audit.check_inventory(scan, geo, families)
        scan["results"]["solar_eclipse"]["one_to_one"] -= 1
        with self.assertRaises(ValueError):
            audit.check_inventory(scan, geo, families)

    def test_modified_input_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "chiron.jsonl"
            path.write_bytes(b"{}\n")
            with self.assertRaises(ValueError):
                rec.indexed(path, set())


if __name__ == "__main__":
    unittest.main()
