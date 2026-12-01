# SPDX-License-Identifier: CPAL-1.0
# Powered by VirgoStars — https://www.virgostars.it/
# Modification (2026-11-28): verify safe, reproducible sdist lock reduction.
from __future__ import annotations

import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import prepare_locked_sdist as subject

LOCK = b'''version = 4
[[package]]
name = "example"
version = "1.0.0"
source = "registry+https://example.invalid/index"
checksum = "abc"
dependencies = ["dep"]
'''
REDUCED = LOCK.replace(b'dependencies = ["dep"]', b'dependencies = []')
NAME = "vs_event_ephemeris-0.1.0"


class PrepareLockedSdistTests(unittest.TestCase):
    def test_lock_validation_rejects_new_versions_checksums_edges_and_sources(self):
        subject.validate_locks(LOCK, REDUCED)
        for bad in (LOCK.replace(b'1.0.0', b'2.0.0'), LOCK.replace(b'"abc"', b'"xyz"'),
                    LOCK.replace(b'["dep"]', b'["dep", "new"]'),
                    LOCK.replace(b'registry+', b'git+'), b'version = 4\n'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                subject.validate_locks(LOCK, bad)

    def test_repackages_only_reduced_lock_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'Cargo.lock').write_bytes(LOCK)
            (root / 'NOTICE').write_bytes(b'project notice')
            notice = root / 'python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt'
            notice.parent.mkdir(parents=True)
            notice.write_bytes(b'upstream notices\r\n')
            source = root / f'{NAME}.tar.gz'
            with tarfile.open(source, 'w:gz') as archive:
                for name, data in ((f'{NAME}/Cargo.lock', LOCK),
                                   (f'{NAME}/NOTICE', b'project notice'),
                                   (f'{NAME}/python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt', notice.read_bytes()),
                                   (f'{NAME}/Cargo.toml', b'[workspace]\n')):
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            output = root / 'candidate' / source.name

            def fake_cargo(command, *, cwd, **kwargs):
                if '--locked' not in command:
                    (Path(cwd) / 'Cargo.lock').write_bytes(REDUCED)

            with patch.object(subject, 'ROOT', root), patch.object(subject.subprocess, 'run', side_effect=fake_cargo):
                subject.prepare(source, output)
                with self.assertRaisesRegex(ValueError, 'new file'):
                    subject.prepare(source, output)
            self.assertEqual((root / 'Cargo.lock').read_bytes(), LOCK)
            with tarfile.open(output, 'r:gz') as archive:
                self.assertEqual(archive.extractfile(f'{NAME}/Cargo.lock').read(), REDUCED)
                self.assertEqual(archive.extractfile(f'{NAME}/NOTICE').read(), b'project notice')
                self.assertEqual(archive.extractfile(f'{NAME}/python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt').read(), notice.read_bytes())

    def test_rejects_unsafe_tar_member_before_cargo_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'Cargo.lock').write_bytes(LOCK)
            (root / 'NOTICE').write_bytes(b'project notice')
            notice = root / 'python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt'
            notice.parent.mkdir(parents=True)
            notice.write_bytes(b'notice')
            source = root / f'{NAME}.tar.gz'
            with tarfile.open(source, 'w:gz') as archive:
                info = tarfile.TarInfo(f'{NAME}/../escape')
                info.size = 1
                archive.addfile(info, io.BytesIO(b'x'))
            with patch.object(subject, 'ROOT', root), patch.object(subject.subprocess, 'run') as runner:
                with self.assertRaisesRegex(ValueError, 'unsafe'):
                    subject.prepare(source, root / 'output' / source.name)
                runner.assert_not_called()

    def test_rejects_missing_declared_license_before_cargo_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "Cargo.lock").write_bytes(LOCK)
            (root / "NOTICE").write_bytes(b"notice")
            notice = root / "python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt"
            notice.parent.mkdir(parents=True)
            notice.write_bytes(b"dependency notices")
            source = root / f"{NAME}.tar.gz"
            with tarfile.open(source, "w:gz") as archive:
                metadata = b"Metadata-Version: 2.4\nLicense-File: LICENSE-DATA.md\n\n"
                member = tarfile.TarInfo(f"{NAME}/PKG-INFO")
                member.size = len(metadata)
                archive.addfile(member, io.BytesIO(metadata))
            with patch.object(subject, "ROOT", root), patch.object(subject.subprocess, "run") as cargo:
                with self.assertRaisesRegex(ValueError, "missing declared license file: LICENSE-DATA.md"):
                    subject.prepare(source, root / "output" / source.name)
                cargo.assert_not_called()

    def test_rejects_missing_or_changed_project_notice(self):
        for included in (None, b'changed'):
            with self.subTest(included=included), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / 'Cargo.lock').write_bytes(LOCK)
                (root / 'NOTICE').write_bytes(b'project notice')
                notice = root / 'python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt'
                notice.parent.mkdir(parents=True)
                notice.write_bytes(b'notice')
                source = root / f'{NAME}.tar.gz'
                members = [(f'{NAME}/Cargo.lock', LOCK),
                           (f'{NAME}/python/virgostars_events/_licenses/THIRD_PARTY_RUST.txt', b'notice')]
                if included is not None:
                    members.append((f'{NAME}/NOTICE', included))
                with tarfile.open(source, 'w:gz') as archive:
                    for name, data in members:
                        info = tarfile.TarInfo(name)
                        info.size = len(data)
                        archive.addfile(info, io.BytesIO(data))
                with patch.object(subject, 'ROOT', root), patch.object(subject.subprocess, 'run') as runner:
                    with self.assertRaisesRegex(ValueError, 'notice|NOTICE'):
                        subject.prepare(source, root / 'output' / source.name)
                    runner.assert_not_called()


if __name__ == '__main__':
    unittest.main()
