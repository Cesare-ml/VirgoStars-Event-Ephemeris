# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline Rust-backed reader for caller-supplied TT aspect datasets."""

from __future__ import annotations

import os
from pathlib import Path
import re
from typing import Any

from ._wire import decode_native_json


def _expected_tt_sha256(expected_sha256: str, allow_unreviewed: bool) -> str:
    if allow_unreviewed is not True:
        raise ValueError("explicit allow_unreviewed=True is required")
    if not isinstance(expected_sha256, str) or re.fullmatch(r"[a-fA-F0-9]{64}", expected_sha256) is None:
        raise ValueError("expected_sha256 must contain 64 hexadecimal characters")
    return expected_sha256.lower()


def _decode_tt(value: str, digest: str) -> dict[str, Any]:
    data = decode_native_json(value)
    if (not isinstance(data, dict) or data.get("manifest_sha256") != digest
            or data.get("time_scale") != "TT"
            or any(data.get(flag) is not False for flag in (
                "accuracy_verified", "coverage_certified", "safe_to_import",
            ))):
        raise ValueError("invalid native TT dataset response")
    return data


class TtAspectDataset:
    """Query explicitly unreviewed VSE-TT01 candidates by bracket start."""

    def __init__(self, native: Any, digest: str) -> None:
        self._native = native
        self._digest = digest

    @classmethod
    def open(
        cls, directory: str | os.PathLike[str], *, expected_sha256: str, allow_unreviewed: bool
    ) -> TtAspectDataset:
        digest = _expected_tt_sha256(expected_sha256, allow_unreviewed)
        from ._native import NativeTtAspectDataset
        return cls(NativeTtAspectDataset(os.fspath(directory), digest, True), digest)

    @classmethod
    def open_bundled(cls, *, expected_sha256: str, allow_unreviewed: bool) -> TtAspectDataset:
        return cls.open(
            Path(__file__).with_name("data") / "aspect-mvp",
            expected_sha256=expected_sha256,
            allow_unreviewed=allow_unreviewed,
        )

    def _reader(self) -> Any:
        if self._native is None:
            raise RuntimeError("TtAspectDataset is closed")
        return self._native

    def _decode(self, value: str) -> dict[str, Any]:
        return _decode_tt(value, self._digest)

    def verify_all(self) -> dict[str, Any]:
        """Check each shard hash and record; return the scanned counts."""
        return self._decode(self._reader().verify_all())

    def between_tt_jd(
        self, start: float, end: float, *, body_a: str | None = None,
        body_b: str | None = None, target_degrees: int | None = None,
    ) -> dict[str, Any]:
        """Find bracket starts in [start, end) using canonical body order."""
        if type(start) not in (int, float) or type(end) not in (int, float):
            raise ValueError("expected numerical JD TT bounds")
        if target_degrees is not None and type(target_degrees) is not int:
            raise ValueError("expected an integer directed target")
        return self._decode(self._reader().between_tt_jd(start, end, body_a, body_b, target_degrees))

    def next_tt_jd(
        self, at: float, *, body_a: str | None = None, body_b: str | None = None,
        target_degrees: int | None = None,
    ) -> dict[str, Any]:
        """Return the first bracket starting strictly after at, or an empty events list."""
        if type(at) not in (int, float):
            raise ValueError("expected a numerical JD TT instant")
        if target_degrees is not None and type(target_degrees) is not int:
            raise ValueError("expected an integer directed target")
        return self._decode(self._reader().next_tt_jd(at, body_a, body_b, target_degrees))

    def previous_tt_jd(
        self, at: float, *, body_a: str | None = None, body_b: str | None = None,
        target_degrees: int | None = None,
    ) -> dict[str, Any]:
        """Return the last bracket starting strictly before at, or an empty events list."""
        if type(at) not in (int, float):
            raise ValueError("expected a numerical JD TT instant")
        if target_degrees is not None and type(target_degrees) is not int:
            raise ValueError("expected an integer directed target")
        return self._decode(self._reader().previous_tt_jd(at, body_a, body_b, target_degrees))

    def close(self) -> None:
        self._native = None

    def __enter__(self) -> TtAspectDataset:
        self._reader()
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
