# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
# Modification (2026-12-01): expose unreviewed TT research brackets.
# Modification (2026-12-01): validate digest-bound solar midpoint annotations.
# Modification (2026-12-01): validate explicit outer Pluto-pair identities.
"""Read caller-supplied outer-planet TT research brackets; no UTC conversion."""
from __future__ import annotations

import math
import os
import re
from typing import Any

from ._wire import decode_native_json

_SCREEN_SCAN = "40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494"
_SCREEN_EVIDENCE = "b81eda7567187fe165beff980eda289956955e5a48610f406f431b8c2c85c4fd"
_SCREENS = {
    _SCREEN_SCAN: ("uranus-neptune", 660, _SCREEN_EVIDENCE, frozenset({261})),
    "0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10":
        ("uranus-pluto", 634, "4f4e6ac9919b9eabbffc4ba421676723b805a68e2c4acfb14c149678b9628970", frozenset()),
    "fc4e58c61aa2702005e1dfcb580256d1250d3c31faf100e7ad8d1d999eade498":
        ("neptune-pluto", 584, "e49149f7be616750f2ea6a19b947540bc97d51267050f010323805c5d9f26333", frozenset()),
}


class TtCandidateReport:
    """Experimental outer-pair scan; neither accuracy nor coverage is certified."""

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
                or result.get("time_scale") != "TT" or result.get("frame") != "Swiss apparent geocentric true ecliptic of date"
                or result.get("accuracy_verified") is not False
                or result.get("coverage_certified") is not False or result.get("safe_to_import") is not False
                or result.get("file_use_not_independently_verified") is not True
                or not isinstance(result.get("candidates"), list) or len(result["candidates"]) > 10000):
            raise ValueError("invalid native TT report response")
        pairs = {"uranus-neptune":"DE441 Uranus and Neptune system barycenters",
                 "uranus-pluto":"DE441 Uranus and Pluto system barycenters",
                 "neptune-pluto":"DE441 Neptune and Pluto system barycenters"}
        pair = result.get("pair")
        if (type(pair) is not str or pair not in pairs or result.get("targets") != pairs[pair]
                or (self._digest in _SCREENS and pair != _SCREENS[self._digest][0])):
            raise ValueError("invalid native TT pair identity")
        previous = -1
        for candidate in result["candidates"]:
            if not isinstance(candidate, dict) or type(candidate.get("candidate_index")) is not int:
                raise ValueError("invalid native TT candidate index")
            angle = candidate.get("target_degrees")
            lo, hi = candidate.get("start_jd_tt"), candidate.get("end_jd_tt")
            if (type(angle) is not int or angle not in (0, 60, 90, 120, 180, 240, 270, 300)
                    or (target_degrees is not None and angle != target_degrees)
                    or type(lo) not in (int, float) or type(hi) not in (int, float)
                    or not math.isfinite(lo) or not math.isfinite(hi)
                    or not 1721059.5 <= lo < hi <= 2524958.5 or lo >= end or hi < start):
                raise ValueError("native TT candidate violates query")
            index = candidate["candidate_index"]
            if not previous < index < 100000:
                raise ValueError("invalid native TT candidate order")
            previous = index
            screen = candidate.get("solar_screen")
            if (not isinstance(screen, dict)
                    or set(screen) != {"status", "scope", "evidence_sha256", "limb_guard_arcsec", "physical_occultation_verified"}
                    or screen.get("physical_occultation_verified") is not False):
                raise ValueError("invalid native solar screening")
            if self._digest in _SCREENS:
                _, count, evidence, flagged = _SCREENS[self._digest]
                expected = "solar_projection_needs_review" if index in flagged else "unreviewed_no_solar_flag"
                if (index >= count or screen.get("status") != expected or screen.get("scope") != "candidate_midpoint"
                        or screen.get("evidence_sha256") != evidence or type(screen.get("limb_guard_arcsec")) is not int
                        or screen.get("limb_guard_arcsec") != 30):
                    raise ValueError("invalid digest-bound solar screening")
            elif (screen.get("status") != "unavailable" or screen.get("scope") is not None
                  or screen.get("evidence_sha256") is not None or screen.get("limb_guard_arcsec") is not None):
                raise ValueError("solar screening is unavailable for this scan")
        return result

    def close(self) -> None:
        self._native = None

    def __enter__(self) -> TtCandidateReport:
        if self._native is None:
            raise RuntimeError("TtCandidateReport is closed")
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()
