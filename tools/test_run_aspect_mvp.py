# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Test restart receipts and the distinction between failures and review findings."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from run_aspect_mvp import (
    REVIEW_DEPENDENCIES, STATUS, active_scan, checkpoint, prepare_python, progress,
    verify_report, write_json,
)


class AspectWorkflowTests(unittest.TestCase):
    def test_completed_attempt_is_reused_and_changed_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as path:
            job = Path(path).resolve()
            runner = Mock()

            def work(attempt):
                result = attempt / "result.json"
                write_json(result, {"records": 42})
                return {"report": result}

            produced = checkpoint(job, "audit", work, runner)
            fail_if_repeated = Mock(side_effect=AssertionError("stage should be reused"))
            self.assertEqual(checkpoint(job, "audit", fail_if_repeated, runner), produced)
            produced["report"].write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Checkpoint changed"):
                checkpoint(job, "audit", fail_if_repeated, runner)
            fail_if_repeated.assert_not_called()

    def test_interrupted_attempt_leaves_bytes_and_retries_in_new_directory(self):
        with tempfile.TemporaryDirectory() as path:
            job = Path(path).resolve()
            runner = Mock()
            attempts = []

            def interrupted(attempt):
                attempts.append(attempt)
                (attempt / "partial").write_bytes(b"partial output")
                raise KeyboardInterrupt

            with self.assertRaises(KeyboardInterrupt):
                checkpoint(job, "reference", interrupted, runner)
            self.assertFalse((job / "reference.json").exists())

            def complete(attempt):
                result = attempt / "result.json"
                write_json(result, {"finished": True})
                return {"report": result}

            finished = checkpoint(job, "reference", complete, runner)["report"]
            self.assertNotEqual(finished.parent, attempts[0])
            self.assertEqual((attempts[0] / "partial").read_bytes(), b"partial output")

    def test_reference_discrepancies_are_expected_only_with_a_complete_report(self):
        with tempfile.TemporaryDirectory() as path:
            report = Path(path) / "reference.json"
            expected = {"kind": "reference"}
            write_json(report, {**expected, **STATUS, "outside_limits": 2})

            def findings(value):
                return (value["outside_limits"],)

            self.assertEqual(verify_report(report, expected, findings, 1)["outside_limits"], 2)
            with self.assertRaisesRegex(RuntimeError, "exit status"):
                verify_report(report, expected, findings, 0)
            with self.assertRaisesRegex(ValueError, "identity"):
                verify_report(report, {"kind": "different"}, findings, 1)
            with self.assertRaises(FileNotFoundError):
                verify_report(report.with_name("missing.json"), expected, findings, 1)

    def test_progress_uses_recent_writes_and_complete_manifest(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            for name, when in [("0000.vst", 100), ("0001.vst", 105), ("0002.vst.tmp", 109), ("0010.vst", 110)]:
                file = root / name
                file.touch()
                os.utime(file, (when, when))
            self.assertEqual(progress(root, 0, 3, 110), (2, 4, False, 10))
            self.assertEqual(progress(root, 0, 3, 300), (2, 4, False, None))
            self.assertEqual(progress(root, 0, 1, 110), (2, 2, False, None))
            (root / "manifest.json").touch()
            self.assertEqual(progress(root, 0, 1, 110), (2, 2, True, None))

    @patch("run_aspect_mvp.subprocess.run")
    def test_incomplete_managed_venv_bootstraps_pip_on_retry(self, command):
        with tempfile.TemporaryDirectory() as path:
            work = Path(path)
            python = work / "review-env" / "Scripts" / "python.exe"
            python.parent.mkdir(parents=True)
            python.touch()
            runner = Mock()
            versions = "|".join(pin.split("==")[1] for pin in REVIEW_DEPENDENCIES) + "|2.0.2"
            command.side_effect = [
                Mock(returncode=1), Mock(returncode=1), Mock(returncode=0, stdout=versions)
            ]

            self.assertEqual(prepare_python(work, None, runner), (python, versions))
            stages = [call.args[0] for call in runner.command.call_args_list]
            self.assertEqual(stages, ["Python pip bootstrap", "Python review dependencies"])
            self.assertEqual(command.call_args_list[1].args[0], [str(python), "-m", "pip", "--version"])

    @patch("run_aspect_mvp.powershell", return_value="powershell.exe")
    @patch("run_aspect_mvp.subprocess.run")
    def test_wait_detection_matches_a_quoted_output_directory(self, command, _powershell):
        with tempfile.TemporaryDirectory() as path:
            target = Path(path).resolve() / "data with space"
            command.return_value = Mock(returncode=0, stdout=f'node generator --output-dir "{target}"')
            self.assertTrue(active_scan(target))
            self.assertFalse(active_scan(target.parent / "other"))
            command.return_value = Mock(returncode=1)
            self.assertIsNone(active_scan(target))


if __name__ == "__main__":
    unittest.main()
