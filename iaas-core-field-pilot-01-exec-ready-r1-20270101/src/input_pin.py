"""B-03 — 입력 매니페스트·지시문 SHA-256 핀 결속 (오프라인·합성 전용).

승인된 입력 파일 집합과 지시문을 SHA-256으로 고정(pin)하고, 요청·기록 단계에서
핀 불일치·파일 변조·누락·무단 추가·지시문 변조를 전부 FAIL_CLOSED로 차단한다.
실제 외부 호출·네트워크 접근은 없다.
"""
from __future__ import annotations

import hashlib

import common as c


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _to_bytes(value) -> bytes:
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    if isinstance(value, str):
        return value.encode("utf-8")
    raise TypeError("INSTRUCTION_TYPE_INVALID")


def _body(manifest: dict) -> dict:
    return {
        "schema": manifest.get("schema"),
        "case_id": manifest.get("case_id"),
        "manifest_id": manifest.get("manifest_id"),
        "instruction_sha256": manifest.get("instruction_sha256"),
        "instruction_bytes": manifest.get("instruction_bytes"),
        "files": manifest.get("files"),
        "files_count": manifest.get("files_count"),
    }


def build_input_manifest(case_id: str, files: dict, instruction, *, manifest_id: str | None = None) -> dict:
    """입력 파일(상대경로→bytes/str)과 지시문으로 고정 매니페스트를 만든다."""
    if not isinstance(files, dict) or not files:
        raise ValueError("INPUT_FILES_REQUIRED")
    if not isinstance(case_id, str) or not case_id:
        raise ValueError("CASE_ID_REQUIRED")
    entries = []
    for path in sorted(files):
        if not isinstance(path, str) or not path or path.startswith("/") or ".." in path.split("/"):
            raise ValueError(f"INPUT_PATH_INVALID:{path}")
        raw = files[path]
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if not isinstance(raw, (bytes, bytearray)):
            raise TypeError(f"INPUT_FILE_TYPE_INVALID:{path}")
        raw = bytes(raw)
        entries.append({"path": path, "bytes": len(raw), "sha256": _sha(raw)})
    instr = _to_bytes(instruction)
    body = {
        "schema": "iaas.input_pin.1",
        "case_id": case_id,
        "manifest_id": manifest_id or f"PIN-{case_id}",
        "instruction_sha256": _sha(instr),
        "instruction_bytes": len(instr),
        "files": entries,
        "files_count": len(entries),
    }
    manifest = dict(body)
    manifest["manifest_sha256"] = c.canonical_sha256(body)
    manifest["pin_sha256"] = c.canonical_sha256(
        {"case_id": case_id, "manifest_sha256": manifest["manifest_sha256"]}
    )
    return manifest


def verify_manifest_integrity(manifest) -> dict:
    """매니페스트 자체 해시·핀 해시 변조 검사."""
    reasons = []
    if not isinstance(manifest, dict):
        return c.decision(False, ["MANIFEST_MISSING"])
    for key in ("schema", "case_id", "manifest_id", "instruction_sha256", "instruction_bytes", "files", "files_count", "manifest_sha256", "pin_sha256"):
        if key not in manifest:
            reasons.append(f"MANIFEST_FIELD_MISSING:{key}")
    if reasons:
        return c.decision(False, reasons)
    if manifest.get("schema") != "iaas.input_pin.1":
        reasons.append("MANIFEST_SCHEMA_INVALID")
    body = _body(manifest)
    if c.canonical_sha256(body) != manifest.get("manifest_sha256"):
        reasons.append("MANIFEST_HASH_MISMATCH")
    expected_pin = c.canonical_sha256(
        {"case_id": manifest.get("case_id"), "manifest_sha256": manifest.get("manifest_sha256")}
    )
    if expected_pin != manifest.get("pin_sha256"):
        reasons.append("PIN_TAMPERED")
    if not isinstance(manifest.get("files"), list) or manifest.get("files_count") != len(manifest.get("files") or []):
        reasons.append("MANIFEST_FILE_COUNT_MISMATCH")
    return c.decision(
        not reasons,
        reasons,
        {"manifest_sha256": manifest.get("manifest_sha256"), "pin_sha256": manifest.get("pin_sha256")},
    )


def verify_input_pin(manifest: dict, files: dict, instruction, *, expected_case_id: str | None = None) -> dict:
    """현재 입력 파일·지시문이 고정 매니페스트와 정확히 일치하는지 검증한다."""
    integ = verify_manifest_integrity(manifest)
    reasons = list(integ["reason_codes"]) if not integ["ok"] else []
    if not isinstance(manifest, dict):
        return c.decision(False, reasons or ["MANIFEST_MISSING"])
    if expected_case_id is not None and manifest.get("case_id") != expected_case_id:
        reasons.append("MANIFEST_CASE_MISMATCH")
    try:
        instr = _to_bytes(instruction)
    except TypeError:
        return c.decision(False, c.merge_reasons(reasons, ["INSTRUCTION_TYPE_INVALID"]))
    if _sha(instr) != manifest.get("instruction_sha256"):
        reasons.append("INSTRUCTION_HASH_MISMATCH")
    if len(instr) != manifest.get("instruction_bytes"):
        reasons.append("INSTRUCTION_LENGTH_MISMATCH")

    entries = {e.get("path"): e for e in (manifest.get("files") or []) if isinstance(e, dict)}
    current = {}
    if not isinstance(files, dict):
        reasons.append("INPUT_FILES_INVALID")
    else:
        for p, raw in files.items():
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if not isinstance(raw, (bytes, bytearray)):
                reasons.append(f"INPUT_FILE_TYPE_INVALID:{p}")
                continue
            current[p] = bytes(raw)
        for p in sorted(entries):
            if p not in current:
                reasons.append(f"FILE_MISSING:{p}")
                continue
            ent = entries[p]
            if _sha(current[p]) != ent.get("sha256"):
                reasons.append(f"FILE_HASH_MISMATCH:{p}")
            if len(current[p]) != ent.get("bytes"):
                reasons.append(f"FILE_SIZE_MISMATCH:{p}")
        for p in sorted(current):
            if p not in entries:
                reasons.append(f"UNLISTED_FILE_PRESENT:{p}")

    return c.decision(
        not reasons,
        reasons,
        {
            "manifest_sha256": manifest.get("manifest_sha256"),
            "pin_sha256": manifest.get("pin_sha256"),
            "instruction_sha256": manifest.get("instruction_sha256"),
            "files_count": len(entries),
        },
    )


def check_pin_binding(manifest: dict, *, expected_pin_sha256: str, expected_manifest_sha256: str) -> dict:
    """요청·기록에 실린 핀이 승인된 매니페스트와 동일한지 확인한다."""
    integ = verify_manifest_integrity(manifest)
    reasons = list(integ["reason_codes"]) if not integ["ok"] else []
    if not isinstance(manifest, dict):
        return c.decision(False, reasons or ["MANIFEST_MISSING"])
    if manifest.get("pin_sha256") != expected_pin_sha256:
        reasons.append("PIN_BINDING_MISMATCH")
    if manifest.get("manifest_sha256") != expected_manifest_sha256:
        reasons.append("MANIFEST_BINDING_MISMATCH")
    return c.decision(not reasons, reasons, {"pin_sha256": manifest.get("pin_sha256"), "manifest_sha256": manifest.get("manifest_sha256")})
