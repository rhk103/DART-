"""IAAS EXEC-READY-01 공통 판정 유틸리티 (오프라인·합성 전용).

외부 호출·네트워크 I/O·VM 접근을 전혀 수행하지 않는다.
모든 판정 결과는 PASS 또는 FAIL_CLOSED 두 값만 사용한다(개방형 실패 금지).
"""
from __future__ import annotations

import hashlib
import json

PASS = "PASS"
FAIL_CLOSED = "FAIL_CLOSED"


def canonical_bytes(obj) -> bytes:
    """정규 JSON 직렬화(키 정렬, 공백 최소, UTF-8)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canonical_sha256(obj) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decision(ok: bool, reason_codes=None, details=None) -> dict:
    codes = list(reason_codes or [])
    return {
        "decision": PASS if ok else FAIL_CLOSED,
        "ok": bool(ok),
        "reason_codes": codes,
        "details": details or {},
    }


def merge_reasons(*groups) -> list:
    out = []
    for g in groups:
        for r in g or []:
            if r not in out:
                out.append(r)
    return out
