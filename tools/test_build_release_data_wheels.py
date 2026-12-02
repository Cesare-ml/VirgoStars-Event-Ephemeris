# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Exercise the data-wheel partition and integrity checks with tiny fixtures."""

import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from wheel.wheelfile import WheelFile

import build_release_data_wheels as builder


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Aspects:
    def __init__(self, directory):
        self.directory = directory
        self.data = {-1: b"ancient aspect", 0: b"modern aspect"}
        self.manifest = {
            "run_sha256": sha(b"run"),
            "years": [{"year": year, "sha256": sha(data)} for year, data in self.data.items()],
        }
        (directory / "manifest.json").write_bytes(b"aspects manifest")
        (directory / "run.json").write_bytes(b"run")

    def rows(self, entry):
        return []

    def shard_bytes(self, entry):
        return self.data[entry["year"]]


class ReleaseDataWheelsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.aspects = Aspects(self.root)
        self.event_data = {-1: b"ancient event", 0: b"modern event"}
        self.events = {
            "format": "VSE-TE02",
            "years": [{"year": year, "sha256": sha(data)} for year, data in self.event_data.items()],
        }
        self.patches = [
            patch.object(builder, "ASPECTS_SHA", sha(b"aspects manifest")),
            patch.object(builder, "EVENTS_SHA", sha(b"events manifest")),
            patch.object(builder, "read_year", side_effect=self.read_year),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def read_year(self, directory, entry, event_format, first_year):
        self.assertEqual(event_format, "VSE-TE02")
        self.assertEqual(first_year, -5000)
        return self.event_data[entry["year"]], []

    def build(self, part):
        builder.build_one(self.root, part, self.aspects, self.root, b"events manifest", self.events)
        return self.root / builder.wheel_filename(part)

    def test_partitions_are_disjoint_and_manifest_is_in_modern(self):
        ancient, modern = self.build("ancient"), self.build("modern")
        with WheelFile(ancient) as first, WheelFile(modern) as second:
            a = {name for name in first.namelist() if name.startswith(builder.DATA_ROOT)}
            b = {name for name in second.namelist() if name.startswith(builder.DATA_ROOT)}
            self.assertFalse(a & b)
            self.assertEqual(len(a), 2)
            self.assertTrue(any("-0001" in name for name in a))
            self.assertIn(builder.DATA_ROOT + "event-mvp/manifest.json", b)
            for archive in (first, second):
                wheel = archive.read(archive.dist_info_path + "/WHEEL")
                self.assertIn(b"Root-Is-Purelib: false", wheel)
                self.assertIn(b"Tag: py3-none-any", wheel)

    def test_rejects_mismatched_years(self):
        self.events["years"][0]["year"] = -2
        with self.assertRaisesRegex(ValueError, "years do not agree"):
            self.build("ancient")
        self.assertFalse((self.root / builder.wheel_filename("ancient")).exists())

    def test_rejects_corrupted_shard_before_publishing_wheel(self):
        self.event_data[-1] = b"corrupted event"
        with self.assertRaisesRegex(ValueError, "does not match manifest"):
            self.build("ancient")
        self.assertFalse((self.root / builder.wheel_filename("ancient")).exists())

    def test_refuses_to_replace_existing_output(self):
        result = self.build("ancient")
        original = result.read_bytes()
        with self.assertRaises(FileExistsError):
            self.build("ancient")
        self.assertEqual(result.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
