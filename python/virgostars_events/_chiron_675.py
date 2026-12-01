# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Experimental reader for caller-supplied, explicitly unreviewed TT intervals."""
from __future__ import annotations
import math
import os
import re
from typing import Any
from ._wire import decode_native_json

_REPORTS = {
    'e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b':
        ('CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION', {'ASTORB','MPCORB'}),
    'f5223f31839ae0bb1c8e72dd03dec4ad2d817af1ca5a96e4ba586d8524bb4aac':
        ('CHIRON_675_MPC_FIT_AND_PROPAGATOR_DIAGNOSTIC_NOT_VALIDATION', {'MPC_CUSTOM'}),
}
_MODELS={'ASTORB','MPCORB','MPC_CUSTOM'}
_BODIES={'Moon','true Node','true Node Sud'}
_ANGLES=(0,60,90,120,180,240,270,300)
_START,_END=1967598.5,1967601.5


class Chiron675Report:
    """Authenticated research intervals; neither event accuracy nor coverage is certified."""
    def __init__(self,native: Any,digest: str) -> None:
        self._native=native;self._digest=digest

    @classmethod
    def open(cls,path: str | os.PathLike[str],*,expected_sha256: str,allow_unreviewed: bool) -> Chiron675Report:
        if allow_unreviewed is not True:raise ValueError('explicit allow_unreviewed=True is required')
        if not isinstance(expected_sha256,str) or re.fullmatch(r'[0-9a-fA-F]{64}',expected_sha256) is None:
            raise ValueError('expected_sha256 must contain 64 hexadecimal characters')
        digest=expected_sha256.lower()
        if digest not in _REPORTS:raise ValueError('unsupported research report digest')
        from ._native import NativeChiron675Report
        return cls(NativeChiron675Report(os.fspath(path),digest,True),digest)

    def between_tt_jd(self,start: float,end: float,*,model: str | None=None,body: str | None=None,
                      target_degrees: int | None=None) -> dict[str,Any]:
        """Return closed brackets intersecting the half-open TT JD interval [start, end)."""
        if self._native is None:raise RuntimeError('Chiron675Report is closed')
        if (type(start) not in (int,float) or type(end) not in (int,float) or not math.isfinite(start)
                or not math.isfinite(end) or not _START<=start<end<=_END):raise ValueError('invalid Julian Date TT interval')
        if model is not None and (type(model) is not str or model not in _MODELS):raise ValueError('invalid model filter')
        if body is not None and (type(body) is not str or body not in _BODIES):raise ValueError('invalid body filter')
        if target_degrees is not None and (type(target_degrees) is not int or target_degrees not in _ANGLES):raise ValueError('invalid directed angle')
        result=decode_native_json(self._native.between_tt_jd(start,end,model,body,target_degrees))
        kind,models=_REPORTS[self._digest]
        if (not isinstance(result,dict) or result.get('sha256')!=self._digest or result.get('report_kind')!=kind
                or result.get('time_scale')!='TT' or result.get('observer')!='Earth geocenter'
                or result.get('frame')!='mixed-provider apparent ecliptic of date; conventions not fully reconciled'
                or result.get('directed_quantity')!='Chiron longitude minus partner longitude'
                or result.get('candidate_semantics')!='sampled sign-change bracket, not a validated event'
                or result.get('accuracy_verified') is not False or result.get('coverage_certified') is not False
                or result.get('safe_to_import') is not False or result.get('file_use_not_independently_verified') is not True
                or not isinstance(result.get('candidates'),list) or len(result['candidates'])>4):
            raise ValueError('invalid native Chiron report')
        previous=None
        for row in result['candidates']:
            if not isinstance(row,dict):raise ValueError('invalid candidate')
            m,b,t=row.get('model'),row.get('body'),row.get('directed_target_deg')
            a,z,x,y=(row.get(k) for k in ('start_jd_tt','end_jd_tt','start_residual_deg','end_residual_deg'))
            i,j=row.get('source_candidate_index'),row.get('source_bracket_index')
            if (type(m) is not str or m not in models or type(b) is not str or b not in _BODIES or type(t) is not int or t not in _ANGLES
                    or (model is not None and m!=model) or (body is not None and b!=body)
                    or (target_degrees is not None and t!=target_degrees)
                    or any(type(v) not in (int,float) or not math.isfinite(v) for v in (a,z,x,y))
                    or not (_START<=a<z<=_END and z-a==0.125 and a<end and z>=start)
                    or not ((x<0<y) or (y<0<x)) or abs(x-y)>=180
                    or type(i) is not int or not 0<=i<16 or type(j) is not int or not 0<=j<8):
                raise ValueError('invalid native candidate')
            key=(a,m,b,t)
            if previous is not None and key<=previous:raise ValueError('duplicate or unordered candidate')
            previous=key
        return result

    def close(self) -> None:self._native=None
    def __enter__(self) -> Chiron675Report:
        if self._native is None:raise RuntimeError('Chiron675Report is closed')
        return self
    def __exit__(self,exc_type: Any,exc_value: Any,traceback: Any) -> None:self.close()
