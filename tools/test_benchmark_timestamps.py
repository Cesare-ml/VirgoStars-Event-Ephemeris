# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
from importlib.util import find_spec
from pathlib import Path
import tempfile
import unittest

import benchmark_timestamps as bench


class BenchmarkTests(unittest.TestCase):
    def test_exact_lookup_across_blocks_and_groups(self):
        groups = [list(range(-512, 64, 2)), [-(2**63), 2**63 - 1], [12]]
        codecs = ["fixed", "varint"]
        if find_spec("zstandard") is not None:
            codecs.append("zstd")
        for kind in codecs:
            with self.subTest(codec=kind):
                index, data = bench.encode(groups, kind)
                self.assertEqual(len(index), 4 * 32)
                reader = bench.Reader(kind, index, data)
                self.assertIsNone(reader.lookup(0, -513))
                self.assertEqual(reader.lookup(0, -1), -2)
                self.assertEqual(reader.lookup(0, 0), 0)
                self.assertEqual(reader.lookup(0, 64), 62)
                self.assertEqual(reader.lookup(1, 0), -(2**63))
                self.assertEqual(reader.lookup(1, 2**63 - 1), 2**63 - 1)
                self.assertIsNone(reader.lookup(2, 11))
                self.assertEqual(reader.lookup(2, 12), 12)
                self.assertIsNone(reader.lookup(3, 12))
                changed = bytes([data[0] ^ 1]) + data[1:]
                with self.assertRaisesRegex(ValueError, "CRC"):
                    bench.Reader(kind, index, changed).block(0)

    def test_rejects_non_increasing_timestamps(self):
        for series in ([0, 0], [1, 0], list(range(256)) + [255]):
            with self.assertRaises(ValueError):
                bench.encode([series], "varint")

    def test_rejects_unknown_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in bench.FILES:
                (directory / name).write_bytes(b"synthetic")
            with self.assertRaisesRegex(ValueError, "unknown source"):
                bench.source(directory)

    def test_fixed_width_counts_and_wrong_lookup_guard(self):
        stats = bench.measure([[10, 20]], "fixed", [(0, 11, 10)])
        self.assertEqual(stats["total_bytes"], 32 + 16)
        with self.assertRaisesRegex(ValueError, "lookup mismatch"):
            bench.measure([[10, 20]], "fixed", [(0, 11, 20)])
