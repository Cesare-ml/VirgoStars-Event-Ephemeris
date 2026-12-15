# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
# See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
"""Synthetic fixtures only. No driver, credentials or database connection required."""
import contextlib
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from export_source_p0 import ARCHIVE, QUERIES, export, publish
from verify_csv_p0 import verify


class Cursor:
    def __init__(self, data, family):
        self.data = data
        self.family = family

    def execute(self, sql):
        assert self.itersize == 512 and sql == QUERIES[self.family]

    def __iter__(self):
        yield from self.data[self.family]


class Synthetic:
    def __init__(self):
        t = dt.datetime(1969, 12, 31, 23, 59, 59, 999999)
        us = dt.timedelta(microseconds=1)
        z = dt.datetime(1970, 1, 1, 1, tzinfo=dt.timezone(dt.timedelta(hours=1)))
        self.calls = []
        self.modes = ("repeatable read", "on")
        self.data = {
            "ingress": [(i + 1, 0, t + us*i, "Moon") for i in range(513)],
            "motion": [(1, "d", 0, t, "Mars"), (2, "r", 11, t + us, "Mars")],
            "synod": [(1, "Mercury", z, None), (2, "Moon", z, []),
                      (3, "Moon", z + us, [z + 2*us, z + 3*us])],
        }

    @contextlib.contextmanager
    def transaction(self, *, force_rollback):
        assert force_rollback
        self.calls.append("begin")
        try:
            yield
        finally:
            self.calls.append("rollback")

    def execute(self, sql):
        self.calls.append(sql)
        return self

    def fetchone(self):
        return self.modes

    def cursor(self, *, name):
        self.calls.append(name)
        return contextlib.nullcontext(Cursor(self.data, name.removeprefix("vseph_")))


class ExportTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.dest = self.directory / "result.zip"

    def test_exact_parity_determinism_and_no_clobber(self):
        source = Synthetic()
        result = export(source, self.dest, confirm_naive_utc=True)
        self.assertEqual(source.calls[0:2], ["begin", "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"])
        self.assertEqual(source.calls[-4:], ["vseph_ingress", "vseph_motion", "vseph_synod", "rollback"])
        self.assertEqual(result, export(Synthetic(), self.directory / "second.zip", confirm_naive_utc=True))
        with self.assertRaises(FileExistsError):
            export(Synthetic(), self.dest, confirm_naive_utc=True)
        self.assertEqual(hashlib.sha256(self.dest.read_bytes()).hexdigest(), result["bundle_sha256"])
        with zipfile.ZipFile(self.dest) as package:
            package.extractall(self.directory)
        manifest = (self.directory / "manifest.json").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(), result["manifest_sha256"])
        parity = json.loads(manifest)["parity"]
        self.assertEqual(parity["records_compared"], 518)
        self.assertEqual(parity["blocks_checked"], 5)
        self.assertEqual(verify(self.directory, self.directory / ARCHIVE, parity["archive_sha256"]), parity)
        synods = (self.directory / "sinodi.csv").read_text().splitlines()
        self.assertEqual(synods[1], "1,Mercury,1970-01-01 00:00:00.000000+00,")
        self.assertTrue(synods[2].endswith(",[]"))
        self.assertIn("1969-12-31 23:59:59.999999+00", (self.directory / "ingresso_segni.csv").read_text())

    def test_no_read_without_consent_or_read_only_snapshot(self):
        source = Synthetic()
        with self.assertRaises(ValueError):
            export(source, self.dest, confirm_naive_utc=False)
        self.assertEqual(source.calls, [])
        source.modes = ("repeatable read", "off")
        with self.assertRaises(ValueError):
            export(source, self.dest, confirm_naive_utc=True)
        self.assertEqual(source.calls[-1], "rollback")
        self.assertFalse(any(s.startswith("vseph_") for s in source.calls))

    def test_invalid_inputs_rollback_without_publication(self):
        for bad in ["empty", "duplicate", "sign", "timestamp", "anchor", "null_phase", "direction"]:
            with self.subTest(bad=bad):
                source = Synthetic()
                rows = source.data["ingress"]
                if bad == "empty":
                    rows.clear()
                elif bad == "duplicate":
                    rows.append((1, 3, dt.datetime(2000, 1, 1), "Sun"))
                elif bad == "sign":
                    rows.append((525, 12, dt.datetime(2000, 1, 1), "Sun"))
                elif bad == "timestamp":
                    rows.append((525, 5, dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc), "Sun"))
                elif bad == "anchor":
                    rows.append((526, *rows[-1][1:]))
                elif bad == "null_phase":
                    source.data["synod"][-1][-1].append(None)
                else:
                    source.data["motion"][0] = (1, "?", *source.data["motion"][0][2:])
                with self.assertRaises(ValueError):
                    export(source, self.dest, confirm_naive_utc=True)
                self.assertEqual(source.calls[-1], "rollback")
                self.assertEqual(list(self.directory.iterdir()), [])

    def test_concurrent_publication_cannot_replace_target(self):
        def collision(src, dst):
            dst.write_bytes(b"other")
            publish(src, dst)
        with patch("export_source_p0.publish", collision), self.assertRaises(FileExistsError):
            export(Synthetic(), self.dest, confirm_naive_utc=True)
        self.assertEqual(self.dest.read_bytes(), b"other")


def pglite_check():
    """Execute the actual SELECTs with only the source tables replaced by VALUES."""
    js = """
const { PGlite } = require('@electric-sql/pglite');
(async () => {
  const db = new PGlite();
  try {
    await db.exec("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL search_path = pg_catalog; SET LOCAL TIME ZONE 'UTC'");
    const relations = {
      ingress: "(VALUES (2, 1, timestamp '1970-01-01', 'Moon'), (1, 0, timestamp '1969-12-31 23:59:59.999999', 'Moon')) AS f(id, segno, dataora, elemento_celeste)",
      motion: "(VALUES (1, 'r', 11, timestamp '1970-01-01', 'Mars')) AS f(id, moto, segno, dataora, elemento_celeste)",
      synod: "(VALUES (1, 'Moon', timestamptz '1970-01-01 01:00+01', ARRAY[timestamptz '1970-01-01 00:00:00.000001+00'])) AS f(id, elemento, dataora, dataora_extra)"
    };
    const result = {};
    for (const [family, sql] of Object.entries(JSON.parse(process.argv[1]))) {
      const q = sql.replace(/public\\.[a-z_]+/, relations[family]);
      const more = family === 'synod' ? ', dataora_extra[1]::text AS phase' : '';
      result[family] = (await db.query('SELECT *, dataora::text AS stamp' + more + ' FROM (' + q + ') AS z')).rows;
    }
    console.log(JSON.stringify(result));
  } finally { await db.close(); }
})().catch(() => process.exit(1));
"""
    rows = json.loads(subprocess.check_output(["node", "-e", js, json.dumps(QUERIES)]))
    source = Synthetic()
    stamp = dt.datetime.fromisoformat
    source.data = {
        "ingress": [(r["id"], r["segno"], stamp(r["stamp"]), r["elemento_celeste"]) for r in rows["ingress"]],
        "motion": [(r["id"], r["moto"], r["segno"], stamp(r["stamp"]), r["elemento_celeste"]) for r in rows["motion"]],
        "synod": [(r["id"], r["elemento"], stamp(r["stamp"]), [stamp(r["phase"])]) for r in rows["synod"]],
    }
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp) / "pglite.zip"
        export(source, dest, confirm_naive_utc=True)
        with zipfile.ZipFile(dest) as bundle:
            assert json.loads(bundle.read("manifest.json"))["parity"]["records_compared"] == 4
            assert b"00:00:00.000001+00" in bundle.read("sinodi.csv")
            assert b"23:59:59.999999+00" in bundle.read("ingresso_segni.csv")
    print("PGlite SELECT -> CSV -> P0 -> exact parity: 4 rows")


if __name__ == "__main__":
    if sys.argv[1:] == ["--pglite"]:
        pglite_check()
    else:
        unittest.main()
