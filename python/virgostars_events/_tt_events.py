# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline reader for the TT event catalog and its associated aspect data."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from ._tt_aspects import TtAspectDataset, _decode_tt, _expected_tt_sha256


class TtEventDataset:
    """Query explicitly unreviewed VSE-TE01 and VSE-TE02 events by bracket start."""

    def __init__(self, native: Any, digest: str, directory: Path) -> None:
        self._native = native
        self._digest = digest
        self._directory = directory

    @classmethod
    def open(
        cls, directory: str | os.PathLike[str], *, expected_sha256: str, allow_unreviewed: bool
    ) -> TtEventDataset:
        digest = _expected_tt_sha256(expected_sha256, allow_unreviewed)
        from ._native import NativeTtEventDataset

        path = Path(directory).resolve()
        return cls(NativeTtEventDataset(os.fspath(path), digest, True), digest, path)

    @classmethod
    def open_bundled(cls, *, expected_sha256: str, allow_unreviewed: bool) -> TtEventDataset:
        return cls.open(
            Path(__file__).with_name("data") / "event-mvp",
            expected_sha256=expected_sha256,
            allow_unreviewed=allow_unreviewed,
        )

    def _reader(self) -> Any:
        if self._native is None:
            raise RuntimeError("TtEventDataset is closed")
        return self._native

    def verify_all(self) -> dict[str, Any]:
        return _decode_tt(self._reader().verify_all(), self._digest)

    def between_tt_jd(
        self, start: float, end: float, *, body: str | None = None, family: str | None = None,
    ) -> dict[str, Any]:
        """Find bracket starts in [start, end), optionally filtering body and family."""
        if type(start) not in (int, float) or type(end) not in (int, float):
            raise ValueError("expected numerical JD TT bounds")
        return _decode_tt(self._reader().between_tt_jd(start, end, body, family), self._digest)

    def next_tt_jd(
        self, at: float, *, body: str | None = None, family: str | None = None,
    ) -> dict[str, Any]:
        """Return the first bracket starting strictly after at, or an empty events list."""
        if type(at) not in (int, float):
            raise ValueError("expected a numerical JD TT instant")
        return _decode_tt(self._reader().next_tt_jd(at, body, family), self._digest)

    def previous_tt_jd(
        self, at: float, *, body: str | None = None, family: str | None = None,
    ) -> dict[str, Any]:
        """Return the last bracket starting strictly before at, or an empty events list."""
        if type(at) not in (int, float):
            raise ValueError("expected a numerical JD TT instant")
        return _decode_tt(self._reader().previous_tt_jd(at, body, family), self._digest)

    def open_aspects(self, directory: str | os.PathLike[str] | None = None) -> TtAspectDataset:
        """Open the aspect manifest pinned by this event catalog."""
        return TtAspectDataset.open(
            self._directory.parent / "aspect-mvp" if directory is None else directory,
            expected_sha256=self._reader().aspects_sha256(), allow_unreviewed=True,
        )

    def close(self) -> None:
        self._native = None

    def __enter__(self) -> TtEventDataset:
        self._reader()
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
