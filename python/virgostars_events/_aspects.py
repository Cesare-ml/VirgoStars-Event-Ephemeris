# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-29): expose the Rust legacy aspect reader.
# Modification (2026-11-29): expose grouped multi-file aspect queries.
# Modification (2026-11-29): expose explicit continuous-pair queries.
"""Experimental recorded-aspect transport; no astronomical calculations."""
from __future__ import annotations

import os
import re
from typing import Any

from ._wire import decode_native_json

_KIND_ORDER = {name: index for index, name in enumerate(
    ('conjunction', 'sextile', 'square', 'trine', 'opposition'))}
_KINDS = frozenset(_KIND_ORDER)


def _validate_query(start_us: int, end_us: int, body_a: str | None,
                    body_b: str | None, aspect: str | None) -> list[str] | None:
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
    return sorted((body_a, body_b)) if body_a is not None else None


def _event_key(event: Any, start_us: int, end_us: int, pair: list[str] | None,
               aspect: str | None) -> tuple:
    if (not isinstance(event, dict) or type(event.get('timestamp_us')) is not int or
            not start_us <= event['timestamp_us'] < end_us or
            not isinstance(event.get('body_a'), str) or not isinstance(event.get('body_b'), str) or
            not event['body_a'] < event['body_b'] or not isinstance(event.get('aspect'), str) or
            event['aspect'] not in _KINDS):
        raise ValueError('invalid native aspect event')
    if pair is not None and [event['body_a'], event['body_b']] != pair:
        raise ValueError('native aspect response has wrong body pair')
    if aspect is not None and event['aspect'] != aspect:
        raise ValueError('native aspect response has wrong aspect')
    return event['timestamp_us'], event['body_a'], event['body_b'], _KIND_ORDER[event['aspect']]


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
        pair = _validate_query(start_us, end_us, body_a, body_b, aspect)
        result = decode_native_json(self._native.between_us(start_us, end_us, body_a, body_b, aspect))
        if (not isinstance(result, dict) or result.get('sha256') != self._sha256 or
                result.get('coverage_reviewed') is not False or
                result.get('time_interpretation') != 'assumed_utc_posix' or
                not isinstance(result.get('events'), list) or len(result['events']) > 10_000):
            raise ValueError('invalid native aspect response or coverage metadata')
        previous = None
        for event in result['events']:
            key = _event_key(event, start_us, end_us, pair, aspect)
            if (type(event.get('source_row')) is not int or event['source_row'] < 0 or
                    type(event.get('source_occurrence')) is not int or event['source_occurrence'] < 0):
                raise ValueError('invalid native aspect event')
            if previous is not None and key <= previous:
                raise ValueError('native aspect events are duplicated or out of time order')
            previous = key
        return result


class LegacyAspectCollection:
    """Explicit local files grouped by exact recorded key, without coverage claims."""

    def __init__(self, native: Any, expected_hashes: tuple[str, ...]) -> None:
        self._native = native
        self._hashes = expected_hashes
        self._hash_set = frozenset(expected_hashes)

    @classmethod
    def open(cls, sources: list[tuple[str | os.PathLike[str], str]], *,
             assume_utc_posix: bool) -> LegacyAspectCollection:
        if assume_utc_posix is not True:
            raise ValueError('explicit assume_utc_posix=True is required')
        if not isinstance(sources, (list, tuple)) or not 1 <= len(sources) <= 4096:
            raise ValueError('collection requires 1 to 4096 sources')
        checked = []
        seen = set()
        for source in sources:
            if not isinstance(source, (list, tuple)) or len(source) != 2:
                raise ValueError('each source must be a (path, sha256) pair')
            path, digest = source
            path = os.fspath(path)
            if not isinstance(path, str) or not path:
                raise ValueError('source path must be a nonempty string')
            if not isinstance(digest, str) or re.fullmatch(r'[0-9a-fA-F]{64}', digest) is None:
                raise ValueError('source sha256 must be a 64-digit hexadecimal SHA-256')
            digest = digest.lower()
            if digest in seen:
                raise ValueError('duplicate collection source digest')
            seen.add(digest)
            checked.append((path, digest))
        from ._native import NativeAspectCollectionReader
        return cls(NativeAspectCollectionReader(checked, True), tuple(sorted(seen)))

    @property
    def closed(self) -> bool:
        return self._native is None

    def close(self) -> None:
        self._native = None

    def __enter__(self) -> LegacyAspectCollection:
        if self.closed:
            raise RuntimeError('LegacyAspectCollection is closed')
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def classify_pair(self, start_us: int, end_us: int, *, body_a: str,
                      body_b: str, aspect: str, convention: str) -> dict[str, Any]:
        """Classify one pair under an explicitly declared legacy point convention.

        A continuous result is the caller's declaration, not a source record or
        proof that either point exists throughout the interval.
        """
        if self.closed:
            raise RuntimeError('LegacyAspectCollection is closed')
        if convention != 'legacy_derived_opposites':
            raise ValueError('explicit legacy_derived_opposites convention is required')
        if body_a is None or body_b is None or aspect is None:
            raise ValueError('two body identifiers and an aspect are required')
        _validate_query(start_us, end_us, body_a, body_b, aspect)
        declared = self._native.declared_opposition(body_a, body_b, start_us, end_us)
        if type(declared) is not bool:
            raise ValueError('invalid native relationship classification')
        if aspect == 'opposition' and declared:
            return {'classification': 'declared_continuous_opposition',
                    'body_a': body_a, 'body_b': body_b, 'start_us': start_us, 'end_us': end_us,
                    'time_interpretation': 'assumed_utc_posix', 'coverage_reviewed': False}
        return {'classification': 'recorded_events',
                'result': self.between(start_us, end_us, body_a=body_a, body_b=body_b, aspect=aspect)}

    def between(self, start_us: int, end_us: int, *, body_a: str | None = None,
                body_b: str | None = None, aspect: str | None = None) -> dict[str, Any]:
        if self.closed:
            raise RuntimeError('LegacyAspectCollection is closed')
        pair = _validate_query(start_us, end_us, body_a, body_b, aspect)
        result = decode_native_json(self._native.between_us(start_us, end_us, body_a, body_b, aspect))
        if (not isinstance(result, dict) or result.get('source_sha256') != list(self._hashes) or
                result.get('coverage_reviewed') is not False or
                result.get('time_interpretation') != 'assumed_utc_posix' or
                not isinstance(result.get('events'), list) or len(result['events']) > 10_000):
            raise ValueError('invalid native collection response or coverage metadata')
        previous = None
        for event in result['events']:
            key = _event_key(event, start_us, end_us, pair, aspect)
            if previous is not None and key <= previous:
                raise ValueError('native aspect events are duplicated or out of time order')
            previous = key
            sources = event.get('sources')
            if not isinstance(sources, list) or not 1 <= len(sources) <= len(self._hashes):
                raise ValueError('invalid native aspect provenance')
            previous_hash = None
            for source in sources:
                if (not isinstance(source, dict) or not isinstance(source.get('sha256'), str) or
                        source['sha256'] not in self._hash_set or
                        type(source.get('source_row')) is not int or source['source_row'] < 0 or
                        type(source.get('source_occurrence')) is not int or source['source_occurrence'] < 0):
                    raise ValueError('invalid native aspect provenance')
                digest = source['sha256']
                if previous_hash is not None and digest <= previous_hash:
                    raise ValueError('native aspect sources are duplicated or out of order')
                previous_hash = digest
        return result
