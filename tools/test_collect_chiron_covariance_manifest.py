# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
import copy
from pathlib import Path
import tempfile
import unittest

import collect_chiron_covariance_manifest as tool
from test_audit_chiron_covariance import inputs


class CollectManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); self.plan, self.manifest, self.data = inputs()
        self.roots = {year: self.root / year for year in tool.EPOCHS}
        for path in self.roots.values(): path.mkdir()
        for (year, label), raw in self.data.items(): (self.roots[year] / (label + ".json")).write_bytes(raw)

    def test_partial_must_be_explicit_and_missing_are_named(self):
        with self.assertRaisesRegex(ValueError, "allow-partial"):
            tool.collect(self.plan, self.roots, False)
        result = tool.collect(self.plan, self.roots, True)
        self.assertTrue(result["incomplete"])
        self.assertEqual(len(result["missing_labels"]["0000"]), 0)
        self.assertEqual(len(result["missing_labels"]["0674"]), 10)
        self.assertEqual(len(result["missing_labels"]["2000"]), 10)
        self.assertEqual(len(result["responses"]), 19)

    def test_rejects_wrong_identity_and_missing_nominal(self):
        (self.roots["0674"] / "nominal.json").unlink()
        with self.assertRaisesRegex(ValueError, "nominal"):
            tool.collect(self.plan, self.roots, True)
        (self.roots["0674"] / "nominal.json").write_bytes(self.data[("0000", "nominal")])
        with self.assertRaises(ValueError):
            tool.collect(self.plan, self.roots, True)

    def test_rejects_unknown_plan_label(self):
        altered = copy.deepcopy(self.plan); altered["samples"][1]["label"] = "../escape"
        with self.assertRaisesRegex(ValueError, "plan labels"):
            tool.collect(altered, self.roots, True)


if __name__ == "__main__":
    unittest.main()
