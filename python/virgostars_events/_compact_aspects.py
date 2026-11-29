# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-11-30): expose experimental compact recorded aspects.
"""Thin validated transport for the Rust compact-aspect reader."""
from __future__ import annotations

import os
import re
from typing import Any

from ._aspects import _event_key, _validate_query
from ._wire import decode_native_json


class CompactAspectArchive:
    """Caller-supplied experimental archive; no coverage or accuracy is certified."""

    def __init__(self, native: Any, expected_sha256: str) -> None:
        self._native = native
        self._sha256 = expected_sha256

    @classmethod
    def open(cls, path: str | os.PathLike[str], *, expected_sha256: str,
             assume_utc_posix: bool) -> CompactAspectArchive:
        if assume_utc_posix is not True:
            raise ValueError('explicit assume_utc_posix=True is required')
        if not isinstance(expected_sha256,str) or re.fullmatch(r'[0-9a-fA-F]{64}',expected_sha256) is None:
            raise ValueError('expected_sha256 must be a 64-digit hexadecimal SHA-256')
        from ._native import NativeCompactAspectReader
        digest=expected_sha256.lower()
        return cls(NativeCompactAspectReader(os.fspath(path),digest,True),digest)

    @property
    def closed(self) -> bool:
        return self._native is None

    def close(self) -> None:
        self._native=None

    def __enter__(self) -> CompactAspectArchive:
        if self.closed:
            raise RuntimeError('CompactAspectArchive is closed')
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def between(self,start_us: int,end_us: int,*,body_a: str | None=None,
                body_b: str | None=None,aspect: str | None=None) -> dict[str,Any]:
        if self.closed:
            raise RuntimeError('CompactAspectArchive is closed')
        pair=_validate_query(start_us,end_us,body_a,body_b,aspect)
        result=decode_native_json(self._native.between_us(start_us,end_us,body_a,body_b,aspect))
        if (not isinstance(result,dict) or result.get('sha256')!=self._sha256
                or result.get('coverage_reviewed') is not False or result.get('accuracy_verified') is not False
                or result.get('orb_windows_included') is not False
                or result.get('source_generation_metadata_included') is not False
                or result.get('time_interpretation')!='assumed_utc_posix'
                or not isinstance(result.get('events'),list) or len(result['events'])>10_000):
            raise ValueError('invalid native compact response or status metadata')
        sources=result.get('source_sha256')
        if (not isinstance(sources,list) or not 1<=len(sources)<=4096
                or any(not isinstance(x,str) or re.fullmatch(r'[0-9a-f]{64}',x) is None for x in sources)
                or sources!=sorted(set(sources))):
            raise ValueError('invalid native compact source catalog')
        known=set(sources);previous=None
        for event in result['events']:
            key=_event_key(event,start_us,end_us,pair,aspect)
            source=event.get('source_sha256');row=event.get('source_row');occurrence=event.get('source_occurrence')
            if (not isinstance(source,str) or source not in known or type(row) is not int
                    or not 0<=row<=(1<<32)-1 or type(occurrence) is not int or not 0<=occurrence<=65535):
                raise ValueError('invalid compact event provenance')
            order=(*key,source,row,occurrence)
            if previous is not None and order<=previous:
                raise ValueError('compact events are duplicated or out of order')
            previous=order
        return result
