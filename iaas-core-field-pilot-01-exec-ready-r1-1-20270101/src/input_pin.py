"""B-03 — 입력 매니페스트·지시문 SHA-256 핀 결속 (오프라인·합성 전용).

승인된 입력 파일 집합과 지시문을 SHA-256으로 고정(pin)하고, 요청·기록 단계에서
핀 불일치·파일 변조·누락·무단 추가·지시문 변조를 전부 FAIL_CLOSED로 차단한다.
실제 외부 호출·네트워크 접근은 없다.
"""
from __future__ import annotations

import copy
import hashlib
import re

import common as c

_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")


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


# ---------------------------------------------------------------------------
# R1-F01 — 승인 계약과 입력·지시문·정책 핀의 결속
# ---------------------------------------------------------------------------

CONTRACT_PIN_FIELDS = (
    "case_id",
    "approval_id",
    "input_pin_sha256",
    "input_manifest_sha256",
    "instruction_sha256",
    "policy_sha256",
)


def _is_sha256_hex(v) -> bool:
    return isinstance(v, str) and bool(_SHA256_HEX.match(v))


def bind_contract_pins(
    contract: dict,
    manifest: dict,
    *,
    policy_sha256: str,
    case_id: str | None = None,
    approval_id: str | None = None,
) -> dict:
    """승인 계약에 사건·승인 ID와 입력·지시문·정책 핀 해시를 결속한다."""
    if not isinstance(contract, dict):
        raise ValueError("CONTRACT_INVALID")
    integ = verify_manifest_integrity(manifest)
    if not integ["ok"]:
        raise ValueError("MANIFEST_INVALID")
    if not _is_sha256_hex(policy_sha256):
        raise ValueError("POLICY_SHA256_INVALID")
    out = copy.deepcopy(contract)
    out["case_id"] = case_id if case_id is not None else manifest["case_id"]
    if approval_id is not None:
        out["approval_id"] = approval_id
    out["input_pin_sha256"] = manifest["pin_sha256"]
    out["input_manifest_sha256"] = manifest["manifest_sha256"]
    out["instruction_sha256"] = manifest["instruction_sha256"]
    out["policy_sha256"] = policy_sha256
    return out


def verify_contract_pin_format(contract) -> dict:
    """승인 계약 자체에 6개 핀 필드가 완전한 형식으로 고정돼 있는지 확인한다."""
    reasons = []
    if not isinstance(contract, dict):
        return c.decision(False, ["CONTRACT_MISSING"])
    for f in CONTRACT_PIN_FIELDS:
        v = contract.get(f)
        if not isinstance(v, str) or not v:
            reasons.append(f"CONTRACT_PIN_MISSING:{f}")
        elif f.endswith("_sha256") and not _is_sha256_hex(v):
            reasons.append(f"CONTRACT_PIN_FORMAT_INVALID:{f}")
    return c.decision(
        not reasons,
        reasons,
        {f: contract.get(f) for f in CONTRACT_PIN_FIELDS if f in contract},
    )


def verify_contract_pin_binding(
    contract: dict,
    manifest: dict,
    *,
    expected_policy_sha256: str,
    expected_case_id: str | None = None,
    expected_approval_id: str | None = None,
) -> dict:
    """승인 계약의 핀이 승인 대상 매니페스트·정책과 동일한지 대조한다(R1-F01)."""
    fmt = verify_contract_pin_format(contract)
    reasons = [] if fmt["ok"] else list(fmt["reason_codes"])
    integ = verify_manifest_integrity(manifest)
    if not integ["ok"]:
        reasons.extend(integ["reason_codes"])
    if isinstance(contract, dict) and isinstance(manifest, dict):
        if contract.get("case_id") != manifest.get("case_id"):
            reasons.append("CONTRACT_CASE_MISMATCH:case_id")
        if contract.get("input_pin_sha256") != manifest.get("pin_sha256"):
            reasons.append("CONTRACT_PIN_MISMATCH:input_pin_sha256")
        if contract.get("input_manifest_sha256") != manifest.get("manifest_sha256"):
            reasons.append("CONTRACT_PIN_MISMATCH:input_manifest_sha256")
        if contract.get("instruction_sha256") != manifest.get("instruction_sha256"):
            reasons.append("CONTRACT_PIN_MISMATCH:instruction_sha256")
    if isinstance(contract, dict) and contract.get("policy_sha256") != expected_policy_sha256:
        reasons.append("CONTRACT_POLICY_MISMATCH:policy_sha256")
    if expected_case_id is not None and isinstance(contract, dict) and contract.get("case_id") != expected_case_id:
        reasons.append("CONTRACT_CASE_MISMATCH:expected_case_id")
    if expected_approval_id is not None and isinstance(contract, dict) and contract.get("approval_id") != expected_approval_id:
        reasons.append("CONTRACT_APPROVAL_MISMATCH:approval_id")
    reasons = list(dict.fromkeys(reasons))
    return c.decision(
        not reasons,
        reasons,
        {
            "pin_sha256": contract.get("input_pin_sha256") if isinstance(contract, dict) else None,
            "manifest_sha256": contract.get("input_manifest_sha256") if isinstance(contract, dict) else None,
            "policy_sha256": contract.get("policy_sha256") if isinstance(contract, dict) else None,
        },
    )


def payload_pins_match_contract(payload: dict, contract: dict) -> dict:
    """메시지 페이로드에 실린 핀·사건 참조가 승인 계약과 동일한지 확인한다."""
    reasons = []
    if not isinstance(payload, dict):
        return c.decision(False, ["PAYLOAD_MISSING"])
    if not isinstance(contract, dict):
        return c.decision(False, ["CONTRACT_MISSING"])
    pairs = (
        ("case_id", "case_id", "PAYLOAD_CASE_MISMATCH:case_id"),
        ("input_pin_sha256", "input_pin_sha256", "PAYLOAD_PIN_MISMATCH:input_pin_sha256"),
        ("input_manifest_sha256", "input_manifest_sha256", "PAYLOAD_PIN_MISMATCH:input_manifest_sha256"),
        ("instruction_sha256", "instruction_sha256", "PAYLOAD_PIN_MISMATCH:instruction_sha256"),
        ("policy_sha256", "policy_sha256", "PAYLOAD_POLICY_MISMATCH:policy_sha256"),
    )
    for payload_key, contract_key, code in pairs:
        if payload_key in payload and payload.get(payload_key) != contract.get(contract_key):
            reasons.append(code)
    return c.decision(not reasons, reasons, {"checked_fields": [p[0] for p in pairs if p[0] in payload]})
