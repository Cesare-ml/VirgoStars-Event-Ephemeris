# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Independent synthetic checks for the offline AS02 audit."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from unittest.mock import patch

from audit_compact_overlaps import audit


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make(records, *, change_header=None):
    sources = ["a" * 64, "b" * 64]
    chunks, payload = [], b""
    for group in (records[:2], records[2:]):
        if not group:
            continue
        raw = b"".join(struct.pack("<qHIHBBB", *r) for r in group)
        compressed = gzip.compress(raw, mtime=0)
        chunks.append({"first_us": group[0][0], "last_us": group[-1][0],
            "count": len(group), "compressed_len": len(compressed), "record_sha256": sha(raw)})
        payload += compressed
    h = {"format": "VSE-AS02", "time_interpretation": "assumed_utc_posix",
         "coverage_certified": False, "accuracy_verified": False,
         "orb_windows_included": False, "source_generation_metadata_included": False,
         "bodies": ["Moon", "Sun"], "sources": sources, "record_count": len(records), "chunks": chunks}
    if change_header:
        change_header(h)
    head = json.dumps(h, separators=(",", ":")).encode()
    data = b"VSE-AS02" + struct.pack("<I", len(head)) + head + payload
    count = [sum(r[1] == n for r in records) for n in (0, 1)]
    groups = len(set((r[0], r[4], r[5], r[6]) for r in records))
    m = {"kind": "LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE",
         "coverage_certified": False, "accuracy_verified": False, "safe_to_import": False,
         "source_count": 2, "source_occurrences": len(records), "exact_grouped_records": groups,
         "sources": [{"sha256": sources[i], "origin": ("historical", "recovered")[i],
                      "expected_count": count[i]} for i in (0, 1)]}
    return data, json.dumps(m, separators=(",", ":")).encode()


class CompactAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.archive = Path(self.tmp.name) / "input.vsa"
        self.manifest = Path(self.tmp.name) / "manifest.json"
        self.records = [(0, 0, 0, 0, 0, 1, 0), (0, 1, 0, 0, 0, 1, 0),
                        (1_000_000, 0, 1, 0, 0, 1, 0), (31_000_000, 1, 1, 0, 0, 1, 0),
                        (421_000_000, 0, 2, 0, 0, 1, 0)]

    def run_audit(self, data, manifest):
        self.archive.write_bytes(data)
        self.manifest.write_bytes(manifest)
        return audit(self.archive, self.manifest, sha(data), sha(manifest))

    def test_checks_cross_source_neighbors_across_chunks(self):
        data, manifest = make(self.records)
        result = self.run_audit(data, manifest)
        self.assertEqual(result["occurrences"], 5)
        self.assertEqual(result["exact_key_groups"], 4)
        self.assertEqual(result["chunks"], 2)
        self.assertEqual(result["adjacent_cross_source_counts"], {
            "historical+recovered:0": 1, "historical+recovered:1-30s": 2,
            "historical+recovered:5m-1h": 1})
        self.assertEqual(result["within_hour_cross_source_counts"], {
            "historical+recovered:0": 1, "historical+recovered:1-30s": 2,
            "historical+recovered:30s-5m": 1, "historical+recovered:5m-1h": 2})
        self.assertEqual(len(result["first_near_samples"]), 5)
        self.assertFalse(result["accuracy_verified"])

    def test_rejects_incorrect_hashes_and_unreviewed_flags(self):
        data, manifest = make(self.records)
        self.archive.write_bytes(data)
        self.manifest.write_bytes(manifest)
        with self.assertRaises(ValueError):
            audit(self.archive, self.manifest, "0" * 64, sha(manifest))
        m = json.loads(manifest)
        m["coverage_certified"] = True
        with self.assertRaises(ValueError):
            self.run_audit(data, json.dumps(m).encode())
        m["coverage_certified"] = False
        m["sources"][0]["expected_count"] += 1
        with self.assertRaises(ValueError):
            self.run_audit(data, json.dumps(m).encode())

    def test_rejects_rehashed_corruption_trailing_bytes_and_false_index(self):
        data, manifest = make(self.records)
        corrupt = bytearray(data)
        corrupt[-1] ^= 0x80
        for changed in (bytes(corrupt), data + b"trailing",
                        make(self.records, change_header=lambda h: h["chunks"][0].update(first_us=-1))[0]):
            with self.subTest(size=len(changed)), self.assertRaises((ValueError, zlib.error)):
                self.run_audit(changed, manifest)

    def test_rejects_duplicate_order_and_invalid_ids_even_when_rehashed(self):
        for records in (self.records[:2] + [self.records[1]] + self.records[3:],
                        self.records[:2] + [(1_000_000, 2, 1, 0, 0, 1, 0)] + self.records[3:]):
            with self.subTest(records=records), self.assertRaises((ValueError, IndexError)):
                self.run_audit(*make(records))

    def test_cli_never_overwrites_a_report(self):
        data, manifest = make(self.records)
        self.archive.write_bytes(data)
        self.manifest.write_bytes(manifest)
        output = Path(self.tmp.name) / "report.json"
        output.write_text("existing", encoding="utf-8")
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name("audit_compact_overlaps.py")),
            "--archive", str(self.archive), "--sha256", sha(data),
            "--manifest", str(self.manifest), "--manifest-sha256", sha(manifest),
            "--output", str(output)], capture_output=True, check=False)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(output.read_text(encoding="utf-8"), "existing")

    def test_window_limit_fails_without_truncation(self):
        with patch("audit_compact_overlaps.MAX_WINDOW_COMPARISONS", 0):
            with self.assertRaisesRegex(ValueError, "comparison limit"):
                self.run_audit(*make(self.records))


if __name__ == "__main__":
    unittest.main()
