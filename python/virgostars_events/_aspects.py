# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): expose the Rust legacy aspect reader.
"""Experimental recorded-aspect transport; no astronomical calculations."""
from __future__ import annotations

import os
import re
from typing import Any

from ._wire import decode_native_json

_KIND_ORDER = {name: index for index, name in enumerate(
    ('conjunction', 'sextile', 'square', 'trine', 'opposition'))}
_KINDS = frozenset(_KIND_ORDER)


class LegacyAspectArchive:
    """One caller-supplied unreviewed annual file with an explicit time assumption."""

    def __init__(self, native: Any, expected_sha256: str) -> None:
        self._native = native
        self._sha256 = expected_sha256

    @classmethod
    def open(cls, path: str | os.PathLike[str], *, expected_sha256: str,
             assume_utc_posix: bool) -> LegacyAspectArchive:
        if assume_utc_posix is not True:
            raise ValueError('explicit assume_utc_posix=True is required')
        if not isinstance(expected_sha256, str) or re.fullmatch(r'[0-9a-fA-F]{64}', expected_sha256) is None:
            raise ValueError('expected_sha256 must be a 64-digit hexadecimal SHA-256')
        from ._native import NativeAspectReader
        digest = expected_sha256.lower()
        return cls(NativeAspectReader(os.fspath(path), digest, True), digest)

    @property
    def closed(self) -> bool:
        return self._native is None

    def close(self) -> None:
        self._native = None

    def __enter__(self) -> LegacyAspectArchive:
        if self.closed:
            raise RuntimeError('LegacyAspectArchive is closed')
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def between(self, start_us: int, end_us: int, *, body_a: str | None = None,
                body_b: str | None = None, aspect: str | None = None) -> dict[str, Any]:
        """Return recorded events in [start_us,end_us); UTC is assumed, not verified.

        Signed integer POSIX microseconds support astronomical year 0000 without
        requiring Python's datetime, which cannot represent that year.
        """
        if self.closed:
            raise RuntimeError('LegacyAspectArchive is closed')
        if any(type(value) is not int for value in (start_us, end_us)):
            raise TypeError('start_us and end_us must be integer microseconds')
        if not -(1 << 63) <= start_us < end_us <= (1 << 63) - 1:
            raise ValueError('invalid signed i64 half-open interval')
        if (body_a is None) != (body_b is None):
            raise ValueError('supply both body identifiers or neither')
        if body_a is not None:
            if (not isinstance(body_a, str) or not isinstance(body_b, str) or
                    not body_a or not body_b or body_a.strip() != body_a or
                    body_b.strip() != body_b or body_a == body_b or
                    any(ord(c) < 32 or ord(c) == 127 for c in body_a + body_b)):
                raise ValueError('body identifiers must be distinct nonempty names')
        if aspect is not None and (not isinstance(aspect, str) or aspect not in _KINDS):
            raise ValueError('unknown aspect type')
        result = decode_native_json(self._native.between_us(start_us, end_us, body_a, body_b, aspect))
        if (not isinstance(result, dict) or result.get('sha256') != self._sha256 or
                result.get('coverage_reviewed') is not False or
                result.get('time_interpretation') != 'assumed_utc_posix' or
                not isinstance(result.get('events'), list) or len(result['events']) > 10_000):
            raise ValueError('invalid native aspect response or coverage metadata')
        previous = None
        pair = sorted((body_a, body_b)) if body_a is not None else None
        for event in result['events']:
            if (not isinstance(event, dict) or type(event.get('timestamp_us')) is not int or
                    not start_us <= event['timestamp_us'] < end_us or
                    not isinstance(event.get('body_a'), str) or not isinstance(event.get('body_b'), str) or
                    not event['body_a'] < event['body_b'] or not isinstance(event.get('aspect'), str) or
                    event['aspect'] not in _KINDS or
                    type(event.get('source_row')) is not int or event['source_row'] < 0 or
                    type(event.get('source_occurrence')) is not int or event['source_occurrence'] < 0):
                raise ValueError('invalid native aspect event')
            if pair is not None and [event['body_a'], event['body_b']] != pair:
                raise ValueError('native aspect response has wrong body pair')
            if aspect is not None and event['aspect'] != aspect:
                raise ValueError('native aspect response has wrong aspect')
            key = (event['timestamp_us'], event['body_a'], event['body_b'], _KIND_ORDER[event['aspect']])
            if previous is not None and key <= previous:
                raise ValueError('native aspect events are duplicated or out of time order')
            previous = key
        return result
