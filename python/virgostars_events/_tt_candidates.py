# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-12-01): expose unreviewed TT research brackets.
"""Read caller-supplied Uranus–Neptune TT research brackets; no UTC conversion."""
from __future__ import annotations

import math
import os
import re
from typing import Any

from ._wire import decode_native_json


class TtCandidateReport:
    """Experimental scan: neither astronomical accuracy nor coverage is certified."""

    def __init__(self, native: Any, digest: str) -> None:
        self._native = native
        self._digest = digest

    @classmethod
    def open(cls, path: str | os.PathLike[str], *, expected_sha256: str,
             allow_unreviewed: bool) -> TtCandidateReport:
        if allow_unreviewed is not True:
            raise ValueError("explicit allow_unreviewed=True is required")
        if not isinstance(expected_sha256, str) or re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256) is None:
            raise ValueError("expected_sha256 must contain 64 hexadecimal characters")
        from ._native import NativeTtCandidateReport
        digest = expected_sha256.lower()
        return cls(NativeTtCandidateReport(os.fspath(path), digest, True), digest)

    def between_tt_jd(self, start: float, end: float, *, target_degrees: int | None = None) -> dict[str, Any]:
        """Return closed brackets intersecting the half-open TT JD interval [start, end)."""
        if self._native is None:
            raise RuntimeError("TtCandidateReport is closed")
        if (type(start) not in (int, float) or type(end) not in (int, float)
                or not math.isfinite(start) or not math.isfinite(end)
                or not 1721059.5 <= start < end <= 2524958.5):
            raise ValueError("invalid Julian Date TT interval")
        if target_degrees is not None and (type(target_degrees) is not int or target_degrees not in (0, 60, 90, 120, 180, 240, 270, 300)):
            raise ValueError("invalid directed target angle")
        result = decode_native_json(self._native.between_tt_jd(start, end, target_degrees))
        if (not isinstance(result, dict) or result.get("sha256") != self._digest
                or result.get("time_scale") != "TT" or result.get("accuracy_verified") is not False
                or result.get("coverage_certified") is not False or result.get("safe_to_import") is not False
                or result.get("file_use_not_independently_verified") is not True
                or not isinstance(result.get("candidates"), list) or len(result["candidates"]) > 10000):
            raise ValueError("invalid native TT report response")
        return result

    def close(self) -> None:
        self._native = None

    def __enter__(self) -> TtCandidateReport:
        if self._native is None:
            raise RuntimeError("TtCandidateReport is closed")
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()
