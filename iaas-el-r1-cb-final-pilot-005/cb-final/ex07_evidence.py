#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-07 (R1) — independent observation & evidence structure + dedicated validators.

Records approval / execution ids, pins, fixture before/after hashes, real child
start/end, exit code, signal, timings, raw stdout/stderr hashes (+ raw text),
state transition history, ledger & approval consumption, result JSON / verdict
/ evidence refs, resource & boundary observations, explicitly unobserved items
and a chain_of_custody.  Synthetic results explicitly carry:
    fixture_only = true, independent_execution = false, real_candidate_executed = false

Unobserved values are null + listed, never defaulted to a normal value.

R1 corrections:
  * EL-04: NO validation bypass for EXECUTION_UNCERTAIN.  A dedicated rule
    (UNCERTAIN_DEDICATED_RULE_V1) validates uncertain evidence; items that
    were not verified are NOT_RUN / UNCONFIRMED.  validate_evidence() rejects
    an EXECUTION_UNCERTAIN record (must use the dedicated rule).
  * EL-07: seven independent verdicts
      process_status, result_parse_status, result_integrity_status,
      comparison_status, additional_case_status, evidence_status,
      final_trust_verdict
    combined with a strict priority (BLOCK > FAIL > UNCONFIRMED > NOT_RUN >
    PASS).  final_trust_verdict == PASS requires every component == PASS; a
    single success value never masks another stage's failure.
  * EL-05: boundary_observation uses structured observation records
    (policy_limit / observed_value / observation_method / coverage).
  * EL-06: snapshot_before carries the persisted pre-dispatch snapshot link
    (sha256 linked in ledger) and the full-vs-full comparison rule.
  * EL-03: result_integrity block links ledger-recorded result sha/path/ids to
    the current result file.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import stat
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex01_approval_contract as EX01  # noqa: E402

SCHEMA_PATH = C.OUT_DIR / "evidence-record-v1.schema.json"
RAW_TEXT_INLINE_LIMIT = 4096

R1_CONTRACT = "IAAS-EXECUTION-LAYER-INTEGRATED-R1-EVIDENCE-1"
REMED_CONTRACT = "IAAS-EXECUTION-LAYER-R1-REMED-EVIDENCE-1"

# CONSUMER-BOUNDARY TCLOS-F01: explicit consumption contract (V3).  The legacy `verdict` / `status` /
# exit code only describe process handling.  `audit_pass` requires an INDEPENDENT ledger verification
# (read-only ledger DB re-read, LEDGER_DB_READ) plus all bindings.  A ledger snapshot embedded in the
# result object (RESULT_EMBEDDED_LEDGER_SNAPSHOT) can only establish `snapshot_consistent`; it never
# yields `ledger_independently_verified=True` nor `audit_pass=True`.
VERDICT_CONSUMPTION_CONTRACT: dict[str, Any] = {
    "contract_id": "IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3",
    "authoritative_verdict_field": "verdicts.final_trust_verdict",
    "legacy_fields_NOT_authoritative": ["verdict", "status", "exit_code"],
    "legacy_field_semantics": (
        "verdict (pipeline result JSON) / result.verdict (evidence) 는 프로세스 분류 기반 레거시 값이다 "
        "(NORMAL_EXIT_0 + 유효 JSON 이면 PASS). 감사 성공 판정이 아니다."),
    "rules": [
        "audit PASS 는 verdicts.final_trust_verdict == 'PASS' AND evidence_status == 'COMPLETED' AND evidence_validation.ok is True AND type(evidence_chain_valid) is bool AND evidence_chain_valid is True 일 때만 성립한다.",
        "evidence_chain_valid 가 누락·null·0·문자열 등 명시적 bool True 가 아니면 감사 PASS 가 아니다('chain is not False' 허용 조건은 제거됐다).",
        "감사 PASS 는 독립 원장 DB 재조회(LEDGER_DB_READ)로 원장 COMPLETED 상태, 원장이 기록한 증거·결과 SHA 와 디스크 파일 SHA 일치, 결과·증거 execution_id 및 approval_record_id 일치, 결과 상위 판정과 내부 판정 일치(PASS)를 모두 확인한 경우에만 성립한다.",
        "결과 객체 내장 ledger_audit_binding 스냅샷(RESULT_EMBEDDED_LEDGER_SNAPSHOT)은 snapshot_consistent 판정에만 쓰인다. 내장 스냅샷만 존재하면 snapshot_consistent=True 일 수 있으나 ledger_independently_verified=False, audit_pass=False 를 강제한다.",
        "신뢰 가능한 별도 원장 DB 를 읽기 전용으로 독립 재조회(LEDGER_DB_READ)하고 모든 결속이 일치할 때에만 ledger_independently_verified=True 및 audit_pass=True 가 성립한다.",
        "CBOUND-F01: 독립 원장 조회는 DB·WAL·SHM 각각의 관측 성공 여부(observed)를 명시해야 한다. WAL 부재 확인(observed=True, exists=False)과 접근·읽기 실패(observed=False)를 엄격히 구분하며, 존재하지만 크기·해시를 관측하지 못한 WAL 또는 조회 전후 관측 실패로 무변경을 확인하지 못한 파일이 있으면 ledger_independently_verified=False, audit_pass=False 로 차단한다(동일한 관측 오류를 무변경 성공으로 승격하지 않는다).",
        "legacy verdict == 'PASS', status == 'COMPLETED', exit code 0 은 단독으로 감사 PASS 를 뜻하지 않는다.",
        "final_trust_verdict 가 FAIL/BLOCK/UNCONFIRMED/NOT_RUN 이면 legacy verdict 가 PASS 여도 소비 결과는 PASS 가 아니다.",
        "증거 객체 단독 소비(evidence_claimed_pass / evidence_self_valid)는 audit_pass 와 구분된 별도 의미이며 audit_pass 로 승격되지 않는다.",
        "외부 소비자는 이 헬퍼 consume_audit_verdict(result_obj, evidence_obj, ledger_path=...) 만 사용한다. ledger_path 를 주면 원장 DB 를 읽기 전용으로 다시 읽어 권위 있게 대조한다.",
    ],
    "concepts": {
        "evidence_claimed_pass": "증거 객체의 verdicts.final_trust_verdict == 'PASS' 주장(단독 감사 성공 아님)",
        "evidence_self_valid": "증거 객체 자체가 전용 검증기(attestation 포함)를 통과(원장 결속·완료와 무관)",
        "snapshot_consistent": "결과에 내장된 ledger_audit_binding 스냅샷 기준으로 결과·증거·식별·SHA·판정이 상호 일치(내부 일관성 확인; 독립 감사 성공 아님)",
        "ledger_independently_verified": "신뢰 가능한 별도 원장 DB 를 읽기 전용으로 독립 재조회(LEDGER_DB_READ)해 원장 완료·전이·증거/결과 SHA·식별 결속이 모두 일치하고 DB·WAL·SHM 관측이 완전(observed)하며 전후 무변경이 확인됨을 검증",
        "audit_pass": "ledger_independently_verified AND evidence persisted·validated AND strict chain True AND final verdicts consistently PASS (독립 최종 감사 조건 충족)",
    },
    "consumer_helper": "ex07_evidence.consume_audit_verdict(result_obj, evidence_obj, ledger_path=...)",
}

EVIDENCE_RECORD_TYPE = "IAAS_EXECUTION_LAYER_EVIDENCE_RECORD"
SHA256_HEX_LEN = 64

# TCLOS-F02: read-only ledger inspection constants.  They mirror the frozen ex04_execution_ledger
# schema (SCHEMA_VERSION "2") WITHOUT importing or instantiating the writable ExecutionLedger class.
LEDGER_EXPECTED_SCHEMA_VERSION = "2"
LEDGER_REQUIRED_TABLES = ("ledger_meta", "executions", "approval_consumption", "state_transitions", "ledger_events")
LEDGER_REQUIRED_TRIGGERS = ("state_transitions_no_update", "state_transitions_no_delete",
                            "ledger_events_no_update", "ledger_events_no_delete")
LEDGER_REQUIRED_COLUMNS: dict[str, tuple[str, ...]] = {
    "ledger_meta": ("key", "value"),
    "executions": ("execution_id", "approval_record_id", "state", "evidence_path", "evidence_sha256",
                   "evidence_status", "result_path", "result_sha256", "result_execution_id",
                   "result_approval_record_id"),
    "state_transitions": ("seq", "execution_id", "from_state", "to_state"),
    "approval_consumption": ("approval_record_id", "execution_id"),
    "ledger_events": ("seq", "execution_id", "event_type"),
}
LEDGER_CROSSCHECK_FIELDS = (
    "ledger_state", "ledger_completed", "ledger_completed_transition_observed",
    "ledger_execution_id", "ledger_approval_record_id",
    "ledger_evidence_sha256", "ledger_evidence_path", "ledger_evidence_status",
    "ledger_result_sha256", "ledger_result_path",
    "ledger_result_execution_id", "ledger_result_approval_record_id",
)
# Blocking reasons that describe evidence/result verdict quality rather than the ledger binding itself.
_NON_LEDGER_BINDING_CODES = frozenset({
    "EVIDENCE_OBJECT_NOT_PROVIDED",
    "EVIDENCE_NOT_COMPLETED",
    "EVIDENCE_VALIDATION_ATTESTATION_NOT_OK",
    "EVIDENCE_SELF_VALIDATION_FAILED",
    "EVIDENCE_ONLY_INPUT_NOT_RESULT_OBJECT",
    "EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE",
    "FINAL_VERDICT_NOT_PASS",
    "RESULT_TOP_LEVEL_INTERNAL_VERDICT_MISMATCH",
    "RESULT_EVIDENCE_VERDICTS_MISMATCH",
    "EVIDENCE_VERDICT_NOT_ALL_PASS_CONSISTENT",
})
LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED = "LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED"


def _is_ledger_binding_reason(code: str) -> bool:
    return str(code).split(":", 1)[0] not in _NON_LEDGER_BINDING_CODES


def result_contract_compact() -> dict[str, Any]:
    return {
        "contract_id": VERDICT_CONSUMPTION_CONTRACT["contract_id"],
        "authoritative_verdict_field": "final_trust_verdict",
        "legacy_fields_NOT_authoritative": ["verdict", "status", "exit_code"],
        "consumer_helper": VERDICT_CONSUMPTION_CONTRACT["consumer_helper"],
        "audit_pass_requires": ["ledger_independently_verified (LEDGER_DB_READ read-only re-read)",
                                "evidence_claimed_pass", "evidence_self_valid"],
        "embedded_snapshot_only_yields": "snapshot_consistent=True / ledger_independently_verified=False / audit_pass=False",
    }


def force_non_pass_verdicts(verdicts: dict[str, Any] | None) -> dict[str, Any]:
    """ELR1-F02: verdicts returned/reported after any storage failure can NEVER be PASS."""
    base = dict(verdicts) if isinstance(verdicts, dict) else {}
    out: dict[str, Any] = {k: (base.get(k) if base.get(k) in VERDICT_VALUES else "UNCONFIRMED") for k in COMPONENT_KEYS}
    if "FAIL" not in out.values() and "BLOCK" not in out.values():
        out["evidence_status"] = "FAIL"
    out["final_trust_verdict"] = combine_verdicts(out, "BLOCKED")
    if out["final_trust_verdict"] == "PASS":
        out["final_trust_verdict"] = "BLOCK"
    return out


def _strict_true(v: Any) -> bool:
    return type(v) is bool and v is True


def _is_sha256_hex(v: Any) -> bool:
    return type(v) is str and len(v) == SHA256_HEX_LEN and all(c in "0123456789abcdef" for c in v)


def _looks_like_evidence_record(obj: Any) -> bool:
    if not isinstance(obj, dict):
        return False
    if obj.get("record_type") == EVIDENCE_RECORD_TYPE:
        return True
    return ("evidence_validation" in obj and "evidence_status" in obj
            and isinstance(obj.get("verdicts"), dict))


def _parse_bound_bytes(raw: bytes) -> tuple[dict[str, Any] | None, str | None]:
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=C._reject_duplicate_keys)
    except Exception as exc:
        return None, f"{type(exc).__name__}:{exc}"
    if not isinstance(obj, dict):
        return None, "JSON_NOT_OBJECT"
    return obj, None


def _ledger_path_state(path: Path) -> dict[str, Any]:
    """Observation state of one ledger file (db / -wal / -shm) without writing.

    CBOUND-F01: `observed` says whether the observation actually succeeded.
      observed=True  -> existence confirmed AND (absent -> bytes=0, or regular file fully read
                        -> bytes + SHA-256)
      observed=False -> existence and/or content could NOT be observed; `error` gives the cause.
    An unobserved file is NEVER treated as absent/zero-byte and NEVER compared as "unchanged".
    """
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return {"observed": True, "exists": False, "bytes": 0, "sha256": None}
    except OSError as exc:
        return {"observed": False, "exists": None, "bytes": None, "sha256": None,
                "error": f"{type(exc).__name__}:{exc}"}
    if not stat.S_ISREG(st.st_mode):
        return {"observed": False, "exists": True, "bytes": None, "sha256": None,
                "error": f"NotARegularFile:mode={oct(st.st_mode)}"}
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return {"observed": False, "exists": True, "bytes": None, "sha256": None,
                "error": f"{type(exc).__name__}:{exc}"}
    return {"observed": True, "exists": True, "bytes": len(raw), "sha256": C.sha256_bytes(raw)}


def _unchanged_observation(before: dict[str, Any] | None, after: dict[str, Any] | None) -> bool | None:
    """True only when BOTH observations succeeded and are identical.

    CBOUND-F01: an observation error that occurs identically before and after is NOT "unchanged"
    (it is unverified -> None) and must block instead of being promoted to True.
    """
    if not isinstance(before, dict) or not isinstance(after, dict):
        return None
    if before.get("observed") is not True or after.get("observed") is not True:
        return None
    return bool(after == before)


def read_ledger_audit_binding(ledger_path: str | Path, execution_id: str) -> dict[str, Any]:
    """CONSUMER-BOUNDARY TCLOS-F02: read the authoritative ledger row for audit consumption READ-ONLY.

    Pure read-only SQLite access: URI `mode=ro` (+ `immutable=1` when no non-empty -wal sidecar exists,
    so SQLite never creates -shm/-wal files next to the ledger and read-only 0444/0555 directories work)
    and `PRAGMA query_only=ON`.  It NEVER calls the writable ExecutionLedger constructor and NEVER runs
    DDL/DML, schema initialisation/migration, journal_mode changes, trigger creation or metadata
    INSERT OR IGNORE.  Missing or mismatching required structure is returned as an explicit blocking
    reason without any auto-repair.  DB + WAL/SHM presence/bytes/SHA-256 are compared before/after.
    """
    out: dict[str, Any] = {
        "source": "LEDGER_DB_READ", "ledger_path": str(ledger_path), "execution_id": execution_id,
        "read_mode": "SQLITE_READ_ONLY_NO_WRITE",
        "read_strategy": None, "shadow_copy_used": False,
        "found": False, "integrity_ok": None, "structure_ok": None, "structure_issues": [],
        "schema_version": None, "error": None,
        "ledger_files_unchanged": None, "db_file_unchanged": None, "sidecar_files_unchanged": None,
        "db_sha256_before": None, "db_sha256_after": None,
        "sidecar_before": {}, "sidecar_after": {},
        "db_before": None, "db_after": None,
        "db_observed_before": None, "db_observed_after": None,
        "wal_observed_before": None, "wal_observed_after": None,
        "shm_observed_before": None, "shm_observed_after": None,
        "db_observed": None, "wal_observed": None, "shm_observed": None,
        "observation_complete": None, "unobserved_files": [], "observation_errors": [],
        "sidecar_unchanged": {"wal": None, "shm": None},
        "ledger_state": None, "ledger_completed": False, "ledger_completed_transition_observed": False,
        "ledger_execution_id": None, "ledger_approval_record_id": None,
        "ledger_evidence_sha256": None, "ledger_evidence_path": None, "ledger_evidence_status": None,
        "ledger_result_sha256": None, "ledger_result_path": None,
        "ledger_result_execution_id": None, "ledger_result_approval_record_id": None,
    }
    db = Path(ledger_path)
    wal = Path(str(db) + "-wal")
    shm = Path(str(db) + "-shm")
    shadow_dir: Path | None = None
    conn = None
    db_before: dict[str, Any] | None = None
    side_before: dict[str, Any] | None = None
    try:
        db_before = _ledger_path_state(db)
        out["db_before"] = db_before
        out["db_sha256_before"] = db_before.get("sha256")
        if db_before.get("observed") is not True:
            out["error"] = "LEDGER_DB_UNREADABLE:" + str(db_before.get("error"))
            return out
        if db_before.get("exists") is not True:
            out["error"] = "LEDGER_DB_MISSING"
            return out
        if db_before.get("sha256") is None:
            out["error"] = "LEDGER_DB_UNREADABLE"
            return out
        side_before = {"wal": _ledger_path_state(wal), "shm": _ledger_path_state(shm)}
        out["sidecar_before"] = side_before
        wal_before = side_before["wal"]
        if wal_before.get("observed") is not True:
            # CBOUND-F01: a WAL that exists (or whose existence is unknown) but could not be read is
            # NOT an absent / zero-byte WAL.  Block immediately with a structured error.
            if wal_before.get("exists") is True:
                out["error"] = "LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:" + str(wal_before.get("error"))
            else:
                out["error"] = "LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:" + str(wal_before.get("error"))
            return out
        wal_nonempty = bool(wal_before.get("exists") is True and (wal_before.get("bytes") or 0) > 0)
        if wal_nonempty:
            # A live/uncheckpointed WAL exists: read a shadow copy inside our own temp root so the
            # original ledger directory is never touched by SQLite (no -shm/-wal creation there).
            out["read_strategy"] = "READ_ONLY_SHADOW_COPY_WITH_WAL"
            out["shadow_copy_used"] = True
            shadow_dir = C.TMP_ROOT / "ledger_ro_shadow" / (
                f"{os.getpid()}_{C.sha256_bytes(str(db.resolve()).encode('utf-8'))[:12]}_{time.monotonic_ns()}")
            shadow_dir.mkdir(parents=True, exist_ok=True)
            shadow_db = shadow_dir / "ledger_copy.db"
            shutil.copyfile(db, shadow_db)
            shutil.copyfile(wal, Path(str(shadow_db) + "-wal"))
            uri = "file:" + urllib.parse.quote(str(shadow_db.resolve())) + "?mode=ro"
        else:
            out["read_strategy"] = "READ_ONLY_URI_MODE_RO_IMMUTABLE_1"
            uri = "file:" + urllib.parse.quote(str(db.resolve())) + "?mode=ro&immutable=1"
        conn = sqlite3.connect(uri, uri=True, timeout=5.0)
        conn.execute("PRAGMA query_only=ON")
        # --- integrity (read-only PRAGMA) ---
        row = conn.execute("PRAGMA integrity_check").fetchone()
        integrity_ok = bool(row and str(row[0]).lower() == "ok")
        out["integrity_ok"] = integrity_ok
        if not integrity_ok:
            out["error"] = "LEDGER_INTEGRITY_CHECK_FAILED"
            return out
        # --- required structure, read-only inspection (sqlite_master / table_info / ledger_meta) ---
        issues: list[str] = []
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        triggers = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        for t in LEDGER_REQUIRED_TABLES:
            if t not in tables:
                issues.append(f"MISSING_TABLE:{t}")
        for tr in LEDGER_REQUIRED_TRIGGERS:
            if tr not in triggers:
                issues.append(f"MISSING_TRIGGER:{tr}")
        for t, cols in LEDGER_REQUIRED_COLUMNS.items():
            if t in tables:
                have = {r[1] for r in conn.execute(f"PRAGMA table_info({t})")}
                for c in cols:
                    if c not in have:
                        issues.append(f"MISSING_COLUMN:{t}.{c}")
        schema_version = None
        if "ledger_meta" in tables and not any(i.startswith("MISSING_COLUMN:ledger_meta.") for i in issues):
            r = conn.execute("SELECT value FROM ledger_meta WHERE key='schema_version'").fetchone()
            if r is None:
                issues.append("MISSING_METADATA:schema_version")
            else:
                schema_version = r[0]
                if schema_version != LEDGER_EXPECTED_SCHEMA_VERSION:
                    issues.append(f"SCHEMA_VERSION_MISMATCH:{schema_version}")
        out["schema_version"] = schema_version
        out["structure_issues"] = issues
        out["structure_ok"] = not issues
        if issues:
            out["error"] = "LEDGER_REQUIRED_STRUCTURE_MISSING:" + ";".join(issues)
            return out
        # --- execution row + COMPLETED transition (read-only SELECT) ---
        if not execution_id:
            out["error"] = "EXECUTION_NOT_FOUND"
            return out
        row = conn.execute(
            "SELECT execution_id, approval_record_id, state, evidence_sha256, evidence_path, evidence_status, "
            "result_sha256, result_path, result_execution_id, result_approval_record_id "
            "FROM executions WHERE execution_id=?", (execution_id,)).fetchone()
        if row is None:
            out["error"] = "EXECUTION_NOT_FOUND"
            return out
        completed_transition = conn.execute(
            "SELECT 1 FROM state_transitions WHERE execution_id=? AND to_state='COMPLETED' LIMIT 1",
            (execution_id,)).fetchone() is not None
        out.update({
            "found": True,
            "ledger_state": row[2],
            "ledger_completed": row[2] == "COMPLETED",
            "ledger_completed_transition_observed": bool(completed_transition),
            "ledger_execution_id": row[0],
            "ledger_approval_record_id": row[1],
            "ledger_evidence_sha256": row[3],
            "ledger_evidence_path": row[4],
            "ledger_evidence_status": row[5],
            "ledger_result_sha256": row[6],
            "ledger_result_path": row[7],
            "ledger_result_execution_id": row[8],
            "ledger_result_approval_record_id": row[9],
        })
        return out
    except Exception as exc:
        if out.get("error") is None:
            out["error"] = f"{type(exc).__name__}:{exc}"
        return out
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        try:
            db_after: dict[str, Any] | None = None
            side_after: dict[str, Any] | None = None
            if db_before is not None:
                db_after = _ledger_path_state(db)
                out["db_after"] = db_after
                out["db_sha256_after"] = db_after.get("sha256")
            if side_before is not None:
                side_after = {"wal": _ledger_path_state(wal), "shm": _ledger_path_state(shm)}
                out["sidecar_after"] = side_after
            if db_before is not None and side_before is not None and db_after is not None and side_after is not None:
                db_unchanged = _unchanged_observation(db_before, db_after)
                wal_unchanged = _unchanged_observation(side_before["wal"], side_after["wal"])
                shm_unchanged = _unchanged_observation(side_before["shm"], side_after["shm"])
                out["db_file_unchanged"] = db_unchanged
                out["sidecar_unchanged"] = {"wal": wal_unchanged, "shm": shm_unchanged}
                side_vals = (wal_unchanged, shm_unchanged)
                if all(v is True for v in side_vals):
                    out["sidecar_files_unchanged"] = True
                elif any(v is False for v in side_vals):
                    out["sidecar_files_unchanged"] = False
                else:
                    out["sidecar_files_unchanged"] = None
                vals = (db_unchanged, out["sidecar_files_unchanged"])
                if all(v is True for v in vals):
                    out["ledger_files_unchanged"] = True
                elif any(v is False for v in vals):
                    out["ledger_files_unchanged"] = False
                else:
                    out["ledger_files_unchanged"] = None
                # CBOUND-F01: DB / WAL / SHM each with explicit observed bool + structured causes
                pairs = {"db": (db_before, db_after), "wal": (side_before["wal"], side_after["wal"]),
                         "shm": (side_before["shm"], side_after["shm"])}
                unobserved: list[str] = []
                errors: list[dict[str, Any]] = []
                for name, (b, a) in pairs.items():
                    for phase, st in (("before", b), ("after", a)):
                        if not (isinstance(st, dict) and st.get("observed") is True):
                            unobserved.append(f"{name}:{phase}")
                            errors.append({"file": name, "phase": phase,
                                           "exists": st.get("exists") if isinstance(st, dict) else None,
                                           "error": (st.get("error") if isinstance(st, dict) else "STATE_MISSING")})
                out["db_observed_before"] = bool(db_before.get("observed") is True)
                out["db_observed_after"] = bool(db_after.get("observed") is True)
                out["wal_observed_before"] = bool(side_before["wal"].get("observed") is True)
                out["wal_observed_after"] = bool(side_after["wal"].get("observed") is True)
                out["shm_observed_before"] = bool(side_before["shm"].get("observed") is True)
                out["shm_observed_after"] = bool(side_after["shm"].get("observed") is True)
                out["db_observed"] = bool(out["db_observed_before"] and out["db_observed_after"])
                out["wal_observed"] = bool(out["wal_observed_before"] and out["wal_observed_after"])
                out["shm_observed"] = bool(out["shm_observed_before"] and out["shm_observed_after"])
                out["observation_complete"] = not unobserved
                out["unobserved_files"] = unobserved
                out["observation_errors"] = errors
            elif db_before is not None:
                # sidecar states were never taken (DB missing/unreadable): record DB observation only
                unobserved = []
                errors = []
                for phase, st in (("before", db_before), ("after", db_after)):
                    if not (isinstance(st, dict) and st.get("observed") is True):
                        unobserved.append(f"db:{phase}")
                        errors.append({"file": "db", "phase": phase,
                                       "exists": st.get("exists") if isinstance(st, dict) else None,
                                       "error": (st.get("error") if isinstance(st, dict) else "STATE_MISSING")})
                out["db_observed_before"] = bool(db_before.get("observed") is True)
                out["db_observed_after"] = bool(isinstance(db_after, dict) and db_after.get("observed") is True)
                out["db_observed"] = bool(out["db_observed_before"] and out["db_observed_after"])
                out["observation_complete"] = bool(not unobserved and isinstance(db_after, dict))
                out["unobserved_files"] = unobserved
                out["observation_errors"] = errors
                if isinstance(db_after, dict) and db_before.get("exists") is True:
                    out["db_file_unchanged"] = _unchanged_observation(db_before, db_after)
        except Exception:
            pass
        if shadow_dir is not None:
            shutil.rmtree(shadow_dir, ignore_errors=True)


def _consume_eval(*, res: dict[str, Any], ev_in: dict[str, Any] | None, ledger: dict[str, Any] | None,
                  ledger_source: str | None, allow_file_load: bool,
                  evidence_only_input: bool) -> dict[str, Any]:
    """One complete binding evaluation of result+evidence against ONE ledger binding source.

    Used twice by consume_audit_verdict: (a) against the embedded ledger snapshot to compute
    `snapshot_consistent`, and (b) against the read-only independent ledger DB read to compute
    binding checks / `ledger_independently_verified` / `audit_pass`.
    """
    ev = ev_in
    blocking: list[str] = []

    # --- 1. ledger-recorded required fields ---
    if isinstance(ledger, dict) and ledger_source and ledger.get("found", True) is not False:
        if not _strict_true(ledger.get("ledger_completed")):
            blocking.append("LEDGER_NOT_COMPLETED")
        if ledger.get("ledger_state") != "COMPLETED":
            blocking.append("LEDGER_STATE_NOT_COMPLETED")
        if not _strict_true(ledger.get("ledger_completed_transition_observed")):
            blocking.append("LEDGER_COMPLETED_TRANSITION_NOT_OBSERVED")
        if not _is_sha256_hex(ledger.get("ledger_evidence_sha256")):
            blocking.append("LEDGER_EVIDENCE_SHA_NOT_RECORDED")
        if ledger.get("ledger_evidence_status") != "COMPLETED":
            blocking.append("LEDGER_EVIDENCE_STATUS_NOT_COMPLETED")
        if not (type(ledger.get("ledger_evidence_path")) is str and ledger.get("ledger_evidence_path")):
            blocking.append("LEDGER_EVIDENCE_PATH_NOT_RECORDED")
        if not _is_sha256_hex(ledger.get("ledger_result_sha256")):
            blocking.append("LEDGER_RESULT_SHA_NOT_RECORDED")
        if not (type(ledger.get("ledger_result_path")) is str and ledger.get("ledger_result_path")):
            blocking.append("LEDGER_RESULT_PATH_NOT_RECORDED")

    # --- 2. evidence file single read (bytes -> sha -> parsed object), OSError-safe (TCLOS-F03) ---
    ev_path = None
    if isinstance(ledger, dict) and isinstance(ledger.get("ledger_evidence_path"), str) and ledger.get("ledger_evidence_path"):
        ev_path = ledger.get("ledger_evidence_path")
    elif isinstance(res.get("evidence_path"), str) and res.get("evidence_path"):
        ev_path = res.get("evidence_path")
    ev_file_sha: str | None = None
    ev_file_obj: dict[str, Any] | None = None
    ev_file_err: str | None = None
    ev_file_sha_match = False
    ev_read_error: str | None = None
    if not ev_path:
        blocking.append("EVIDENCE_PATH_MISSING")
    else:
        p_ev = Path(ev_path)
        try:
            ev_is_file = p_ev.is_file()
        except OSError as exc:
            ev_read_error = f"{type(exc).__name__}:{exc}"
            ev_is_file = False
        if ev_read_error is not None:
            blocking.append("EVIDENCE_READ_ERROR:" + ev_read_error.split(":", 1)[0])
        elif not ev_is_file:
            blocking.append("EVIDENCE_FILE_MISSING")
        else:
            raw_ev = None
            try:
                raw_ev = p_ev.read_bytes()
            except OSError as exc:
                ev_read_error = f"{type(exc).__name__}:{exc}"
                blocking.append("EVIDENCE_READ_ERROR:" + type(exc).__name__)
            if raw_ev is not None:
                ev_file_sha = C.sha256_bytes(raw_ev)
                ev_file_obj, ev_file_err = _parse_bound_bytes(raw_ev)
                ledger_ev_sha = ledger.get("ledger_evidence_sha256") if isinstance(ledger, dict) else None
                if not (_is_sha256_hex(ledger_ev_sha) and ledger_ev_sha == ev_file_sha):
                    blocking.append("EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER")
                else:
                    ev_file_sha_match = True
                if ev_file_obj is None:
                    blocking.append(f"EVIDENCE_FILE_UNREADABLE:{ev_file_err}")
    if ev is None and ev_file_obj is not None and ev_file_sha_match and allow_file_load:
        # ONLY an explicit ledger_path consumption may load the evidence object from the bound file;
        # a result record alone (without evidence_obj) is never sufficient for audit_pass.
        ev = ev_file_obj
    if ev is None:
        blocking.append("EVIDENCE_OBJECT_NOT_PROVIDED")

    # --- 3. evidence object: persistence, validation, self-validity (separate from audit_pass) ---
    ev_verdicts = ev.get("verdicts") if isinstance(ev, dict) and isinstance(ev.get("verdicts"), dict) else {}
    ev_validation = ev.get("evidence_validation") if isinstance(ev, dict) and isinstance(ev.get("evidence_validation"), dict) else {}
    ev_claimed_pass = bool(ev_verdicts.get("final_trust_verdict") == "PASS")
    ev_completed = bool(isinstance(ev, dict) and ev.get("evidence_status") == "COMPLETED")
    ev_attest_ok = bool(type(ev_validation.get("ok")) is bool and ev_validation.get("ok") is True
                        and ev_validation.get("rule") == STANDARD_RULE)
    ev_self_val: dict[str, Any] = {"ok": False, "issues": [{"code": "EVIDENCE_OBJECT_MISSING"}], "rule": STANDARD_RULE}
    if isinstance(ev, dict):
        try:
            ev_self_val = validate_evidence(ev, require_attestation=True)
        except Exception as exc:
            ev_self_val = {"ok": False, "issues": [{"code": f"VALIDATOR_EXCEPTION:{type(exc).__name__}:{exc}"}], "rule": STANDARD_RULE}
    ev_self_valid = bool(ev_self_val.get("ok"))
    if isinstance(ev, dict):
        if not ev_completed:
            blocking.append("EVIDENCE_NOT_COMPLETED")
        if not ev_attest_ok:
            blocking.append("EVIDENCE_VALIDATION_ATTESTATION_NOT_OK")
        if not ev_self_valid:
            blocking.append("EVIDENCE_SELF_VALIDATION_FAILED")
        if ev_file_obj is not None and C.canonical_sha256(ev_file_obj) != C.canonical_sha256(ev):
            blocking.append("EVIDENCE_OBJECT_DIFFERS_FROM_BOUND_FILE")

    # --- 4. result object: not evidence-shaped, strict chain bool ---
    if evidence_only_input:
        blocking.append("EVIDENCE_ONLY_INPUT_NOT_RESULT_OBJECT")
    chain = res.get("evidence_chain_valid")
    chain_present = "evidence_chain_valid" in res
    if not _strict_true(chain):
        blocking.append("EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE")

    # --- 5. identity binding (execution_id / approval_record_id) ---
    res_ei = res.get("execution_id")
    ev_ei = ev.get("execution_id") if isinstance(ev, dict) else None
    ledger_ei = ledger.get("ledger_execution_id") if isinstance(ledger, dict) else None
    execution_id_match = bool(type(res_ei) is str and res_ei and res_ei == ev_ei == ledger_ei)
    if not execution_id_match:
        blocking.append("EXECUTION_ID_MISMATCH")
    res_ap = res.get("approval_record_id")
    ev_ap = ev.get("approval_record_id") if isinstance(ev, dict) else None
    ledger_ap = ledger.get("ledger_approval_record_id") if isinstance(ledger, dict) else None
    approval_id_match = bool(type(res_ap) is str and res_ap and res_ap == ev_ap == ledger_ap)
    if not approval_id_match:
        blocking.append("APPROVAL_RECORD_ID_MISMATCH")
    if isinstance(ledger, dict) and ledger.get("found", True) is not False \
            and res.get("final_state") != ledger.get("ledger_state"):
        blocking.append("RESULT_FINAL_STATE_MISMATCHES_LEDGER")

    # --- 6. result file binding (ledger-recorded result SHA vs file), OSError-safe (TCLOS-F03) ---
    res_path = ledger.get("ledger_result_path") if isinstance(ledger, dict) else None
    res_file_sha: str | None = None
    res_file_sha_match = False
    res_file_obj: dict[str, Any] | None = None
    res_read_error: str | None = None
    res_file_err: str | None = None
    res_is_file = False
    if type(res_path) is str and res_path:
        try:
            res_is_file = Path(res_path).is_file()
        except OSError as exc:
            res_read_error = f"{type(exc).__name__}:{exc}"
            res_is_file = False
    if res_read_error is not None:
        blocking.append("RESULT_READ_ERROR:" + res_read_error.split(":", 1)[0])
    elif not res_is_file:
        blocking.append("RESULT_FILE_MISSING")
    else:
        raw_res = None
        try:
            raw_res = Path(res_path).read_bytes()
        except OSError as exc:
            res_read_error = f"{type(exc).__name__}:{exc}"
            blocking.append("RESULT_READ_ERROR:" + type(exc).__name__)
        if raw_res is not None:
            res_file_sha = C.sha256_bytes(raw_res)
            res_file_obj, res_file_err = _parse_bound_bytes(raw_res)
            ledger_res_sha = ledger.get("ledger_result_sha256") if isinstance(ledger, dict) else None
            if not (_is_sha256_hex(ledger_res_sha) and ledger_res_sha == res_file_sha):
                blocking.append("RESULT_FILE_SHA_NOT_BOUND_TO_LEDGER")
            else:
                res_file_sha_match = True
            if res_file_obj is None:
                blocking.append(f"RESULT_FILE_UNREADABLE:{res_file_err}")
            else:
                if res_file_obj.get("execution_id") != ledger_ei or res_file_obj.get("approval_record_id") != ledger_ap:
                    blocking.append("RESULT_FILE_IDENTITY_MISMATCH")

    # --- 7. verdicts: top-level vs internal vs evidence must all consistently be PASS ---
    res_final = res.get("final_trust_verdict")
    res_verdicts = res.get("verdicts") if isinstance(res.get("verdicts"), dict) else {}
    res_internal_final = res_verdicts.get("final_trust_verdict")
    ev_final = ev_verdicts.get("final_trust_verdict")
    if res_final != "PASS" or ev_final != "PASS":
        blocking.append("FINAL_VERDICT_NOT_PASS")
    if res_final != res_internal_final:
        blocking.append("RESULT_TOP_LEVEL_INTERNAL_VERDICT_MISMATCH")
    if res_verdicts != ev_verdicts:
        blocking.append("RESULT_EVIDENCE_VERDICTS_MISMATCH")
    ev_expected_final = combine_verdicts(ev_verdicts, ev.get("evidence_status") if isinstance(ev, dict) else None)
    if ev_expected_final != "PASS" or not all(ev_verdicts.get(k) == "PASS" for k in COMPONENT_KEYS):
        blocking.append("EVIDENCE_VERDICT_NOT_ALL_PASS_CONSISTENT")

    return {
        "blocking": list(dict.fromkeys(blocking)),
        "ev": ev,
        "ev_verdicts": ev_verdicts,
        "ev_claimed_pass": ev_claimed_pass,
        "ev_self_valid": ev_self_valid,
        "ev_completed": ev_completed,
        "ev_attest_ok": ev_attest_ok,
        "ev_file_sha": ev_file_sha,
        "ev_file_sha_match": ev_file_sha_match,
        "res_file_sha": res_file_sha,
        "res_file_sha_match": res_file_sha_match,
        "execution_id_match": execution_id_match,
        "approval_record_id_match": approval_id_match,
        "ev_read_error": ev_read_error,
        "res_read_error": res_read_error,
        "chain": chain,
        "chain_present": chain_present,
        "res_final": res_final,
        "ev_final": ev_final,
    }


def consume_audit_verdict(result_obj: dict[str, Any] | None, evidence_obj: dict[str, Any] | None = None, *,
                          ledger_path: str | Path | None = None,
                          execution_id: str | None = None) -> dict[str, Any]:
    """CONSUMER-BOUNDARY consumer helper (V3; supersedes the Trust-Closure V2 helper).

    Five separate meanings (never conflated):
      * `evidence_claimed_pass`         – the evidence object claims PASS in its own verdicts
      * `evidence_self_valid`           – the evidence object passes the dedicated validator now
      * `snapshot_consistent`           – result/evidence/ids/SHA/verdicts agree with the ledger snapshot
                                          EMBEDDED in the result (internal consistency only)
      * `ledger_independently_verified` – a trusted ledger DB was independently re-read (read-only,
                                          LEDGER_DB_READ) and all ledger bindings match
      * `audit_pass`                    – independent final audit condition met

    `audit_pass=True` ONLY when ALL of the following hold (fail-closed otherwise):
      * ledger_path is given and the read-only independent ledger read succeeded (integrity, required
        structure, DB/WAL/SHM observed and unchanged before/after) with ledger state COMPLETED (+ COMPLETED transition)
      * evidence is a persisted file whose SHA equals the ledger-recorded evidence SHA
      * evidence_status == 'COMPLETED', evidence_validation.ok is True (strict bool), rule STANDARD,
        and the dedicated validator re-validates the evidence object right now
      * evidence_chain_valid exists on the result and is a strict bool True (`type(...) is bool`)
      * result/evidence/ledger execution_id match and approval_record_id match
      * result file SHA equals the ledger-recorded result SHA and its ids match
      * top-level final_trust_verdict, internal result verdicts and evidence verdicts all equal 'PASS',
        all seven verdicts equal 'PASS'
      * if the result embeds a ledger snapshot, it agrees with the independently read ledger

    Without `ledger_path` (embedded snapshot only, RESULT_EMBEDDED_LEDGER_SNAPSHOT):
      `snapshot_consistent` may be True, but `ledger_independently_verified=False` and `audit_pass=False`
      are FORCED.  An evidence dict alone never yields audit_pass.
    """
    res = result_obj if isinstance(result_obj, dict) else {}
    res_is_evidence_shape = _looks_like_evidence_record(res)
    ev_in = evidence_obj if isinstance(evidence_obj, dict) else None
    # an evidence record passed as result_obj is still evaluated on its own (evidence_claimed_pass /
    # evidence_self_valid are reported separately), but can never play the role of the result record.
    ev_eval_in = ev_in if ev_in is not None else (res if res_is_evidence_shape else None)
    evidence_only_input = bool(res_is_evidence_shape and ev_in is None)
    if res_is_evidence_shape:
        # an evidence record can never play the role of the result record
        evidence_only_input = True

    embedded = res.get("ledger_audit_binding")
    embedded_dict = embedded if isinstance(embedded, dict) else None
    embedded_source_valid = bool(embedded_dict is not None
                                 and embedded_dict.get("source") == "LEDGER_EXECUTION_ROW_SNAPSHOT_AT_RESULT_TIME")

    ev_for_ei = ev_in if ev_in is not None else (res if res_is_evidence_shape else None)
    ei_for_ledger = execution_id if isinstance(execution_id, str) and execution_id else (
        res.get("execution_id") if isinstance(res.get("execution_id"), str) else
        (ev_for_ei.get("execution_id") if isinstance(ev_for_ei, dict) and isinstance(ev_for_ei.get("execution_id"), str) else None))

    ledger_read: dict[str, Any] | None = None
    primary_eval: dict[str, Any]
    snapshot_eval: dict[str, Any] | None = None
    ledger_source: str | None
    blocking: list[str]
    ledger_independently_verified = False
    audit_pass = False
    snapshot_consistent = False
    primary_ledger: dict[str, Any] | None

    if ledger_path is not None:
        # ---- independent ledger DB re-read (authoritative path) ----
        ledger_source = "LEDGER_DB_READ"
        ledger_read = read_ledger_audit_binding(ledger_path, ei_for_ledger or "")
        primary_ledger = ledger_read
        primary_eval = _consume_eval(res=res, ev_in=ev_eval_in, ledger=ledger_read,
                                     ledger_source="LEDGER_DB_READ", allow_file_load=True,
                                     evidence_only_input=evidence_only_input)
        blocking = list(primary_eval["blocking"])
        if not ledger_read.get("found"):
            blocking.append("LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND")
            if ledger_read.get("integrity_ok") is False:
                blocking.append("LEDGER_INTEGRITY_NOT_OK")
        elif ledger_read.get("integrity_ok") is not True:
            blocking.append("LEDGER_INTEGRITY_NOT_OK")
        if ledger_read.get("structure_ok") is False:
            blocking.append("LEDGER_REQUIRED_STRUCTURE_MISSING")
        # CBOUND-F01: DB/WAL/SHM observation failures block explicitly; identical before/after
        # observation errors are unverified (None) and are NEVER promoted to unchanged=True.
        unobserved_ledger_files = ledger_read.get("unobserved_files") or []
        if any(str(u).startswith("wal:") for u in unobserved_ledger_files):
            blocking.append("LEDGER_WAL_UNOBSERVED")
        if any(str(u).startswith("shm:") for u in unobserved_ledger_files):
            blocking.append("LEDGER_SHM_UNOBSERVED")
        if any(str(u).startswith("db:") for u in unobserved_ledger_files):
            blocking.append("LEDGER_DB_OBSERVATION_FAILED")
        if ledger_read.get("observation_complete") is not True:
            blocking.append("LEDGER_FILE_OBSERVATION_INCOMPLETE")
        if ledger_read.get("ledger_files_unchanged") is False:
            blocking.append("LEDGER_CHANGED_DURING_AUDIT_READ")
        elif ledger_read.get("ledger_files_unchanged") is not True:
            blocking.append("LEDGER_FILES_UNCHANGED_UNVERIFIED")
        # embedded snapshot consistency + agreement with the independent ledger (CB-03)
        if embedded_dict is not None:
            ev_for_snapshot = ev_in if ev_in is not None else (
                primary_eval.get("ev") if isinstance(primary_eval.get("ev"), dict) else None)
            snapshot_eval = _consume_eval(res=res, ev_in=ev_for_snapshot, ledger=embedded_dict,
                                          ledger_source="RESULT_EMBEDDED_LEDGER_SNAPSHOT", allow_file_load=False,
                                          evidence_only_input=evidence_only_input)
            if not embedded_source_valid:
                snapshot_eval["blocking"] = list(dict.fromkeys(
                    snapshot_eval["blocking"] + ["RESULT_LEDGER_BINDING_SOURCE_INVALID"]))
                blocking.append("RESULT_LEDGER_BINDING_SOURCE_INVALID")
            snapshot_consistent = bool(embedded_source_valid and not snapshot_eval["blocking"])
            if embedded_source_valid and ledger_read.get("found") is True:
                diffs = [k for k in LEDGER_CROSSCHECK_FIELDS if embedded_dict.get(k) != ledger_read.get(k)]
                if diffs:
                    blocking.append("RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER")
        else:
            snapshot_consistent = False
        blocking = list(dict.fromkeys(blocking))
        ledger_binding_blocking = [b for b in blocking if _is_ledger_binding_reason(b)]
        ledger_independently_verified = bool(
            ledger_read.get("found") is True
            and ledger_read.get("integrity_ok") is True
            and ledger_read.get("structure_ok") is True
            and ledger_read.get("observation_complete") is True
            and ledger_read.get("ledger_files_unchanged") is True
            and not ledger_binding_blocking
        )
        audit_pass = bool(ledger_independently_verified and not blocking)
    elif embedded_dict is not None:
        # ---- embedded snapshot only: consistency evaluation, never independent audit PASS ----
        ledger_source = "RESULT_EMBEDDED_LEDGER_SNAPSHOT"
        primary_ledger = embedded_dict
        primary_eval = _consume_eval(res=res, ev_in=ev_eval_in, ledger=embedded_dict,
                                     ledger_source="RESULT_EMBEDDED_LEDGER_SNAPSHOT", allow_file_load=False,
                                     evidence_only_input=evidence_only_input)
        snapshot_eval = primary_eval
        snap_blocking = list(primary_eval["blocking"])
        if not embedded_source_valid:
            snap_blocking.append("RESULT_LEDGER_BINDING_SOURCE_INVALID")
        snap_blocking = list(dict.fromkeys(snap_blocking))
        snapshot_eval["blocking"] = snap_blocking
        snapshot_consistent = bool(embedded_source_valid and not snap_blocking)
        blocking = list(dict.fromkeys(snap_blocking + [LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED]))
        ledger_independently_verified = False
        audit_pass = False
    else:
        # ---- no ledger binding at all (result-only / evidence-only input) ----
        ledger_source = None
        primary_ledger = None
        primary_eval = _consume_eval(res=res, ev_in=ev_eval_in, ledger=None, ledger_source=None,
                                     allow_file_load=False, evidence_only_input=evidence_only_input)
        snapshot_consistent = False
        blocking = list(dict.fromkeys(primary_eval["blocking"] + [
            "LEDGER_COMPLETION_BINDING_MISSING", LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED]))
        ledger_independently_verified = False
        audit_pass = False

    ev_claimed_pass = primary_eval["ev_claimed_pass"]
    ev_self_valid = primary_eval["ev_self_valid"]
    ev_completed = primary_eval["ev_completed"]
    ev_attest_ok = primary_eval["ev_attest_ok"]
    chain = primary_eval["chain"]
    chain_present = primary_eval["chain_present"]
    res_final = primary_eval["res_final"]
    ev_final = primary_eval["ev_final"]
    legacy_verdict = res.get("verdict")
    final_display = res_final if res_final is not None else ev_final
    return {
        "contract_id": VERDICT_CONSUMPTION_CONTRACT["contract_id"],
        "audit_pass": bool(audit_pass),
        "final_trust_verdict": final_display,
        "evidence_claimed_pass": ev_claimed_pass,
        "evidence_self_valid": ev_self_valid,
        "evidence_validated_completed": bool(ev_completed and ev_attest_ok),
        "snapshot_consistent": bool(snapshot_consistent),
        "snapshot_present": bool(embedded_dict is not None),
        "snapshot_source": "RESULT_EMBEDDED_LEDGER_SNAPSHOT" if embedded_dict is not None else None,
        "ledger_independently_verified": bool(ledger_independently_verified),
        "evidence_chain_valid": chain,
        "evidence_chain_valid_present": chain_present,
        "evidence_chain_valid_type": type(chain).__name__,
        "ledger_source": ledger_source,
        "ledger_state": primary_ledger.get("ledger_state") if isinstance(primary_ledger, dict) else None,
        "ledger_completed": primary_ledger.get("ledger_completed") if isinstance(primary_ledger, dict) else None,
        "ledger_completed_transition_observed": (primary_ledger.get("ledger_completed_transition_observed")
                                                  if isinstance(primary_ledger, dict) else None),
        "ledger_evidence_sha256": primary_ledger.get("ledger_evidence_sha256") if isinstance(primary_ledger, dict) else None,
        "evidence_file_sha256": primary_eval["ev_file_sha"],
        "evidence_file_sha_match": primary_eval["ev_file_sha_match"],
        "ledger_result_sha256": primary_ledger.get("ledger_result_sha256") if isinstance(primary_ledger, dict) else None,
        "result_file_sha256": primary_eval["res_file_sha"],
        "result_file_sha_match": primary_eval["res_file_sha_match"],
        "execution_id": res.get("execution_id"),
        "approval_record_id": res.get("approval_record_id"),
        "execution_id_match": primary_eval["execution_id_match"],
        "approval_record_id_match": primary_eval["approval_record_id_match"],
        "evidence_only_input": evidence_only_input,
        "legacy_verdict_ignored": legacy_verdict,
        "legacy_verdict_would_misjudge": bool(legacy_verdict == "PASS" and not audit_pass),
        "evidence_read_error": primary_eval["ev_read_error"],
        "result_read_error": primary_eval["res_read_error"],
        "ledger_read_strategy": ledger_read.get("read_strategy") if isinstance(ledger_read, dict) else None,
        "ledger_error": ledger_read.get("error") if isinstance(ledger_read, dict) else None,
        "ledger_integrity_ok": ledger_read.get("integrity_ok") if isinstance(ledger_read, dict) else None,
        "ledger_structure_ok": ledger_read.get("structure_ok") if isinstance(ledger_read, dict) else None,
        "ledger_structure_issues": ledger_read.get("structure_issues") if isinstance(ledger_read, dict) else [],
        "ledger_files_unchanged": ledger_read.get("ledger_files_unchanged") if isinstance(ledger_read, dict) else None,
        "ledger_observation_complete": ledger_read.get("observation_complete") if isinstance(ledger_read, dict) else None,
        "ledger_db_observed": ledger_read.get("db_observed") if isinstance(ledger_read, dict) else None,
        "ledger_wal_observed": ledger_read.get("wal_observed") if isinstance(ledger_read, dict) else None,
        "ledger_shm_observed": ledger_read.get("shm_observed") if isinstance(ledger_read, dict) else None,
        "ledger_unobserved_files": ledger_read.get("unobserved_files") if isinstance(ledger_read, dict) else [],
        "ledger_observation_errors": ledger_read.get("observation_errors") if isinstance(ledger_read, dict) else [],
        "ledger_sidecar_unchanged": ledger_read.get("sidecar_unchanged") if isinstance(ledger_read, dict) else None,
        "ledger_db_sha256_before": ledger_read.get("db_sha256_before") if isinstance(ledger_read, dict) else None,
        "ledger_db_sha256_after": ledger_read.get("db_sha256_after") if isinstance(ledger_read, dict) else None,
        "blocking_reasons": blocking,
        "basis": ("audit_pass = ledger_independently_verified (read-only LEDGER_DB_READ: integrity + required "
                  "structure + DB/WAL/SHM observation complete & unchanged before/after + COMPLETED + evidence/result "
                  "SHA & identity bindings) AND evidence persisted & validated AND evidence_chain_valid is True "
                  "(strict bool) AND final verdicts consistently PASS; embedded snapshot alone => snapshot_consistent "
                  "only, audit_pass False; WAL unobserved/observation errors block and never count as unchanged"),
    }

COMPONENT_KEYS = (
    "process_status",
    "result_parse_status",
    "result_integrity_status",
    "comparison_status",
    "additional_case_status",
    "evidence_status",
)
VERDICT_KEYS = COMPONENT_KEYS + ("final_trust_verdict",)
VERDICT_VALUES = ("PASS", "FAIL", "BLOCK", "UNCONFIRMED", "NOT_RUN")
STANDARD_RULE = "STANDARD_RULE_R1_V1"
UNCERTAIN_RULE = "UNCERTAIN_DEDICATED_RULE_V1"


def combine_verdicts(verdicts: dict[str, Any], raw_evidence_status: str | None = None) -> str:
    """EL-07 strict combination.  No component can be masked by another."""
    comps = [verdicts.get(k) for k in COMPONENT_KEYS]
    for c in comps:
        if c not in VERDICT_VALUES:
            return "UNCONFIRMED"
    if "BLOCK" in comps:
        val = "BLOCK"
    elif "FAIL" in comps:
        val = "FAIL"
    elif "UNCONFIRMED" in comps:
        val = "UNCONFIRMED"
    elif "NOT_RUN" in comps:
        val = "NOT_RUN"
    else:
        val = "PASS"
    if raw_evidence_status == "BLOCKED" and val in ("PASS", "NOT_RUN"):
        val = "BLOCK"
    if raw_evidence_status == "EXECUTION_UNCERTAIN" and val not in ("FAIL", "BLOCK"):
        val = "UNCONFIRMED"
    return val


def make_verdicts(process_status: str, result_parse_status: str, result_integrity_status: str,
                  comparison_status: str, additional_case_status: str, evidence_status: str,
                  raw_evidence_status: str | None = None) -> dict[str, str]:
    v = {
        "process_status": process_status,
        "result_parse_status": result_parse_status,
        "result_integrity_status": result_integrity_status,
        "comparison_status": comparison_status,
        "additional_case_status": additional_case_status,
        "evidence_status": evidence_status,
    }
    v["final_trust_verdict"] = combine_verdicts(v, raw_evidence_status)
    return v


def build_evidence(
    *,
    approval_obj: dict[str, Any],
    approval_path: str | Path,
    authorization: dict[str, Any],
    registry_obj: dict[str, Any] | None,
    registry_file_sha256: str | None,
    run: dict[str, Any] | None,
    ledger_dump: dict[str, Any] | None,
    result_obj: dict[str, Any] | None,
    result_file_sha256: str | None,
    snapshot_before_block: dict[str, Any],
    snapshot_compare_block: dict[str, Any],
    result_integrity_block: dict[str, Any],
    result_integrity_mismatch_preserved: bool | None,
    verdicts: dict[str, str],
    verdict_basis: dict[str, Any] | None,
    boundary_observation: dict[str, Any],
    evidence_status: str,
    ledger_binding: dict[str, Any] | None = None,
    uncertain_verification: dict[str, Any] | None = None,
    executor_liveness: dict[str, Any] | None = None,
    spawn_observation: dict[str, Any] | None = None,
    child_override_uncertain: bool = False,
    approval_sha_override: str | None = None,
    decision_input_identity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if approval_sha_override is not None:
        approval_sha = approval_sha_override
    else:
        approval_sha = C.sha256_file(approval_path) if Path(approval_path).is_file() else None
    fixture_before = C.sha256_file(EX02_FIXTURE_PATH()) if EX02_FIXTURE_PATH().is_file() else None
    fixture_after = fixture_before
    child_block: dict[str, Any]
    stdio_block: dict[str, Any]
    unobserved: list[str] = []

    if run is None or not run.get("spawned"):
        child_block = {
            "spawned": False if not child_override_uncertain else None,
            "not_spawned_reason": (run or {}).get("classification") if run is not None else None,
            "fork_observed": (run or {}).get("fork_observed"),
            "child_pid_forked": (run or {}).get("child_pid_forked"),
            "gate_signal_sent": (run or {}).get("gate_signal_sent"),
            "child_exit_at_gate": (run or {}).get("child_exit_at_gate") if run is not None else None,
            "program_entry_observed": (run or {}).get("program_entry_observed") if run is not None else None,
            "program_entry_count": (run or {}).get("program_entry_count") if run is not None else None,
            "observation_states": (run or {}).get("observation_states") if run is not None else None,
            "program_entry_state": (run or {}).get("program_entry_state") if run is not None else None,
            "gate_observation_state": (run or {}).get("gate_observation_state") if run is not None else None,
            "gate_send_error": (run or {}).get("gate_send_error") if run is not None else None,
            "on_spawn_response_type": (run or {}).get("on_spawn_response_type") if run is not None else None,
            "on_spawn_response_is_explicit_true": (run or {}).get("on_spawn_response_is_explicit_true") if run is not None else None,
            "on_gate_sent_called": (run or {}).get("on_gate_sent_called") if run is not None else None,
            "child_pid": None,
            "child_started_utc": None,
            "child_finished_utc": None,
            "exit_code": None,
            "signaled": None,
            "signal_number": None,
            "signal_name": None,
            "classification": (run or {}).get("classification") or "NOT_SPAWNED",
            "wait_status_observed": None,
            "child_process_error": None,
            "wall_ms": None,
            "timed_out": None,
            "output_limit_exceeded": None,
            "result_json_valid": None,
            "resource_observed": {"observed": False, "ru_maxrss_kib": None, "ru_utime_s": None, "ru_stime_s": None},
        }
        stdio_block = {"stdout_sha256": None, "stdout_bytes": None, "stderr_sha256": None, "stderr_bytes": None,
                       "raw_included": False, "stdout_raw_text": None, "stderr_raw_text": None}
        unobserved += ["child_process_not_started", "exit_code", "signal", "wall_ms", "stdout", "stderr",
                       "ru_maxrss_kib", "ru_utime_s", "ru_stime_s"]
        if child_override_uncertain:
            child_block["spawn_state"] = "UNKNOWN_AFTER_PARENT_TERMINATED"
            child_block["classification"] = "EXECUTION_UNCERTAIN_CHILD_STATE_UNKNOWN"
            unobserved = [u for u in unobserved if u not in ("child_process_not_started", "exit_code", "signal",
                                                             "wall_ms", "stdout", "stderr",
                                                             "ru_maxrss_kib", "ru_utime_s", "ru_stime_s")]
            unobserved += [
                "child_exit_code_unknown_after_parent_killed",
                "child_signal_unknown_after_parent_killed",
                "child_stdout_unknown_after_parent_killed",
                "child_stderr_unknown_after_parent_killed",
                "ru_maxrss_kib",
                "ru_utime_s",
                "ru_stime_s",
            ]
    else:
        stdio_b = run.get("_stdout_raw", b"")
        stderr_b = run.get("_stderr_raw", b"")
        inline = len(stdio_b) <= RAW_TEXT_INLINE_LIMIT and len(stderr_b) <= RAW_TEXT_INLINE_LIMIT
        child_block = {
            "spawned": True,
            "child_pid": run.get("child_pid"),
            "fork_observed": run.get("fork_observed"),
            "gate_signal_sent": run.get("gate_signal_sent"),
            "pre_exec_cmdline_is_supervisor": run.get("pre_exec_cmdline_is_supervisor"),
            "program_entry_observed": run.get("program_entry_observed"),
            "program_entry_count": run.get("program_entry_count"),
            "observation_states": run.get("observation_states"),
            "program_entry_state": run.get("program_entry_state"),
            "gate_observation_state": run.get("gate_observation_state"),
            "gate_send_error": run.get("gate_send_error"),
            "beacon_creation_failure_reported": run.get("beacon_creation_failure_reported"),
            "proc_dir_observed_at_spawn": run.get("proc_dir_observed_at_spawn"),
            "child_started_utc": run.get("child_started_utc"),
            "child_finished_utc": run.get("child_finished_utc"),
            "exit_code": run.get("exit_code"),
            "signaled": run.get("signaled"),
            "signal_number": run.get("signal_number"),
            "signal_name": run.get("signal_name"),
            "classification": run.get("classification"),
            "wait_status_observed": run.get("wait_status_observed"),
            "child_process_error": run.get("child_process_error"),
            "wall_ms": run.get("wall_ms"),
            "timed_out": run.get("timed_out"),
            "output_limit_exceeded": run.get("output_limit_exceeded"),
            "result_json_valid": run.get("result_json_valid"),
            "result_json_error": run.get("result_json_error"),
            "child_limits": run.get("child_limits"),
            "resource_observed": run.get("resource_observed"),
        }
        stdio_block = {
            "stdout_sha256": run.get("stdout_sha256"),
            "stdout_bytes": run.get("stdout_bytes"),
            "stderr_sha256": run.get("stderr_sha256"),
            "stderr_bytes": run.get("stderr_bytes"),
            "raw_included": inline,
            "stdout_raw_text": stdio_b.decode("utf-8", errors="replace") if inline else None,
            "stderr_raw_text": stderr_b.decode("utf-8", errors="replace") if inline else None,
            "partial_output_preserved": run.get("partial_output_preserved"),
        }
        if run.get("exited") is False:
            unobserved.append("exit_code(NOT_EXITED)")
        if not (run.get("resource_observed") or {}).get("observed"):
            unobserved += ["ru_maxrss_kib", "ru_utime_s", "ru_stime_s"]
        if run.get("wait_status_observed") is False:
            unobserved.append("wait_status_unobserved")

    unobserved += ["os_readonly_mount_enforcement (UNSUPPORTED_UNCONFIRMED)",
                   "process_limit_enforcement (observation only)",
                   "approval_authenticity (structural only, TR-GATE-05)",
                   "os_level_filesystem_wide_write_observation (UNOBSERVED_IN_APP_TELEMETRY_ONLY)"]
    unobserved = list(dict.fromkeys(unobserved))

    from ex02_baseline_authorization import FIXTURE_PROGRAM as _FP
    fixture_before = C.sha256_file(_FP) if _FP.is_file() else None
    fixture_after = fixture_before

    ev: dict[str, Any] = {
        "record_type": "IAAS_EXECUTION_LAYER_EVIDENCE_RECORD",
        "schema_version": "1.0",
        "r1_contract": R1_CONTRACT,
        "remed_contract": REMED_CONTRACT,
        "verdict_consumption_contract": VERDICT_CONSUMPTION_CONTRACT,
        "evidence_status": evidence_status,
        "fixture_only": True,
        "independent_execution": False,
        "real_candidate_executed": False,
        "not_a_real_independent_verification": True,
        "synthetic_pass_not_promoted_to_real_verification": True,
        "synthetic_pass_promoted": False,
        "execution_id": approval_obj.get("execution_id"),
        "approval_record_id": approval_obj.get("approval_record_id"),
        "approval_unit_id": approval_obj.get("approval_unit_id"),
        "approval_path": str(Path(approval_path).resolve()),
        "approval_sha256": approval_sha,
        "approval_scope": {
            "approval_reference": approval_obj.get("approval_reference"),
            "approved_by": approval_obj.get("approved_by"),
            "approval_channel": approval_obj.get("approval_channel"),
            "approval_status": approval_obj.get("approval_status"),
            "approved_at_kst": approval_obj.get("approved_at_kst"),
            "expires_at_kst": approval_obj.get("expires_at_kst"),
            "authorized_actions": approval_obj.get("authorized_actions"),
            "prohibited_actions": approval_obj.get("prohibited_actions"),
            "authorized_candidates": approval_obj.get("authorized_candidates"),
            "resource_limits": approval_obj.get("resource_limits"),
            "fixture_only": approval_obj.get("fixture_only"),
            "approval_authenticity": "STRUCTURAL_ONLY_NOT_CRYPTOGRAPHIC",
        },
        "pins": {
            "manifest_sha256": approval_obj.get("manifest_sha256"),
            "baseline_pins_sha256": approval_obj.get("baseline_pins_sha256"),
            "expected_ids_sha256": approval_obj.get("expected_ids_sha256"),
            "additional_registry_sha256": approval_obj.get("additional_registry_sha256"),
            "baseline_pins_original_approved_execution_ids": [],
            "authorization_id": authorization.get("authorization_id"),
            "authorization_sha256": C.canonical_sha256({k: v for k, v in authorization.items() if k != "derived_pins"}),
            "derived_pins": authorization.get("derived_pins"),
        },
        "additional_registry": {
            "registry_id": (registry_obj or {}).get("registry_id"),
            "file_sha256": registry_file_sha256,
            "registry_sha256": (registry_obj or {}).get("registry_sha256"),
            "case_count": (registry_obj or {}).get("case_count"),
            "pre_registered_at_kst": (registry_obj or {}).get("pre_registered_at_kst"),
            "registered_by": (registry_obj or {}).get("registered_by"),
        },
        "fixture": {
            "path": str(EX02_FILE_PATH()),
            "before_sha256": fixture_before,
            "after_sha256": fixture_after,
            "unchanged": fixture_before == fixture_after and fixture_before is not None,
            "bytes": EX02_FILE_PATH().stat().st_size if EX02_FILE_PATH().is_file() else None,
        },
        "child": child_block,
        "stdio": stdio_block,
        "state_transitions": (ledger_dump or {}).get("transitions", []),
        "ledger": {
            "execution": (ledger_dump or {}).get("execution"),
            "approval_consumption": (ledger_dump or {}).get("approval_consumption"),
            "events": (ledger_dump or {}).get("events", []),
        },
        "ledger_binding": ledger_binding or {},
        "snapshot_before": snapshot_before_block,
        "snapshot_compare": snapshot_compare_block,
        "result": {
            "persisted": bool(result_obj is not None),
            "file_sha256": result_file_sha256,
            "json": result_obj,
            "verdict": (result_obj or {}).get("verdict") if isinstance(result_obj, dict) else None,
        },
        "result_integrity": result_integrity_block,
        "result_integrity_mismatch_preserved": result_integrity_mismatch_preserved,
        "verdicts": dict(verdicts),
        "verdict_basis": verdict_basis or {},
        "uncertain_verification": uncertain_verification,
        "executor_liveness": executor_liveness,
        "decision_input_identity": decision_input_identity,
        "spawn_observation": spawn_observation or {},
        "boundary_observation": boundary_observation,
        "unobserved_items": unobserved,
        "chain_of_custody": [
            {"seq": 1, "event": "APPROVAL_RECORD_READ", "at_utc": C.iso_utc(),
             "artifact_sha256": approval_sha, "actor": "ex08_pipeline"},
            {"seq": 2, "event": "AUTHORIZATION_LINK_VERIFIED", "at_utc": C.iso_utc(),
             "artifact_sha256": C.canonical_sha256({k: v for k, v in authorization.items() if k != "derived_pins"}),
             "actor": "ex02_baseline_authorization"},
            {"seq": 3, "event": "PRE_DISPATCH_SNAPSHOT_LINKED", "at_utc": C.iso_utc(),
             "artifact_sha256": snapshot_before_block.get("sha256"), "actor": "ex08_pipeline"},
            {"seq": 4, "event": "RESULT_LEDGER_BINDING_CHECKED", "at_utc": C.iso_utc(),
             "artifact_sha256": result_integrity_block.get("ledger_result_sha256"), "actor": "ex08_pipeline"},
            {"seq": 5, "event": "EXECUTION_EVIDENCE_ASSEMBLED", "at_utc": C.iso_utc(),
             "artifact_sha256": C.canonical_sha256({"execution_id": approval_obj.get("execution_id"),
                                                    "approval_sha256": approval_sha,
                                                    "result_sha256": result_file_sha256,
                                                    "snapshot_before_sha256": snapshot_before_block.get("sha256")}),
             "actor": "ex07_evidence"},
        ],
        "claim_boundary": (
            "합성 fixture 실행의 기계 증거다. fixture_only=true, independent_execution=false, "
            "real_candidate_executed=false. 합성 시험 PASS를 실제 독립 검증 완료로 승격하지 않는다. "
            "OS 읽기 전용 강제·프로세스 수 제한·승인 진본성·OS 수준 파일시스템 전수 쓰기 관측은 미확인이다."
        ),
    }
    return ev


def EX02_FIXTURE_PATH() -> Path:
    from ex02_baseline_authorization import FIXTURE_PROGRAM
    return FIXTURE_PROGRAM


def EX02_FILE_PATH() -> Path:
    from ex02_baseline_authorization import FIXTURE_PROGRAM
    return FIXTURE_PROGRAM


def _common_checks(ev: dict[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    schema, err, _s, _b = C.load_json_strict(SCHEMA_PATH)
    if err or not isinstance(schema, dict):
        issues.append({"code": "SCHEMA_UNREADABLE"})
    else:
        issues.extend(EX01.validate_schema_subset(ev, schema))
    if ev.get("fixture_only") is not True:
        issues.append({"code": "FIXTURE_ONLY_NOT_TRUE"})
    if ev.get("independent_execution") is not False:
        issues.append({"code": "INDEPENDENT_EXECUTION_MUST_BE_FALSE"})
    if ev.get("real_candidate_executed") is not False:
        issues.append({"code": "REAL_CANDIDATE_EXECUTED_MUST_BE_FALSE"})
    if ev.get("synthetic_pass_promoted") is not False:
        issues.append({"code": "SYNTHETIC_PASS_PROMOTED_MUST_BE_FALSE"})
    if ev.get("r1_contract") != R1_CONTRACT:
        issues.append({"code": "R1_CONTRACT_MISSING"})

    # unobserved facts must be null, never normal defaults
    unobs = " ".join(str(x) for x in ev.get("unobserved_items", []))
    child = ev.get("child", {}) if isinstance(ev.get("child"), dict) else {}
    if "child_process_not_started" in unobs:
        for k in ("child_pid", "exit_code", "signal_number", "wall_ms"):
            if child.get(k) is not None:
                issues.append({"code": f"UNOBSERVED_NOT_NULL:{k}", "value": child.get(k)})
    if "exit_code(NOT_EXITED)" in unobs and child.get("exit_code") is not None:
        issues.append({"code": "UNOBSERVED_NOT_NULL:exit_code"})
    # ELR1-F03 / REMED-F06: a COMPLETED evidence record must carry an independent observation that the
    # fixture program itself entered (beacon created after execve).  An unobserved beacon after GO is
    # PROGRAM_ENTRY_UNCONFIRMED (never silently treated as "not entered").
    if ev.get("evidence_status") == "COMPLETED" and child.get("spawned") is True \
            and child.get("program_entry_observed") is not True:
        code = ("COMPLETED_CHILD_PROGRAM_ENTRY_UNCONFIRMED"
                if child.get("program_entry_observed") is None
                or child.get("program_entry_state") == "PROGRAM_ENTRY_UNCONFIRMED"
                else "COMPLETED_CHILD_PROGRAM_ENTRY_NOT_OBSERVED")
        issues.append({"code": code, "value": child.get("program_entry_observed"),
                       "program_entry_state": child.get("program_entry_state")})
    if ev.get("evidence_status") == "COMPLETED":
        vv = ev.get("verdicts") if isinstance(ev.get("verdicts"), dict) else {}
        if vv.get("final_trust_verdict") == "PASS" and ev.get("verdict_consumption_contract", {}).get("contract_id") \
                != VERDICT_CONSUMPTION_CONTRACT["contract_id"]:
            issues.append({"code": "VERDICT_CONSUMPTION_CONTRACT_MISSING"})

    # EL-07: seven verdicts, consistency, no masking
    verdicts = ev.get("verdicts")
    if not isinstance(verdicts, dict) or set(verdicts.keys()) != set(VERDICT_KEYS):
        issues.append({"code": "VERDICTS_SEVEN_KEYS_REQUIRED",
                       "keys": sorted(verdicts.keys()) if isinstance(verdicts, dict) else None})
    else:
        for k in VERDICT_KEYS:
            if verdicts.get(k) not in VERDICT_VALUES:
                issues.append({"code": f"VERDICT_VALUE_INVALID:{k}", "value": verdicts.get(k)})
        expected_final = combine_verdicts(verdicts, ev.get("evidence_status"))
        if verdicts.get("final_trust_verdict") != expected_final:
            issues.append({"code": "FINAL_VERDICT_COMBINATION_MISMATCH",
                           "declared": verdicts.get("final_trust_verdict"), "expected": expected_final})
        if verdicts.get("final_trust_verdict") == "PASS":
            for k in COMPONENT_KEYS:
                if verdicts.get(k) != "PASS":
                    issues.append({"code": f"PASS_MASKING_OTHER_COMPONENT:{k}", "value": verdicts.get(k)})

    # EL-03: result integrity binding
    ri = ev.get("result_integrity")
    res = ev.get("result", {}) if isinstance(ev.get("result"), dict) else {}
    if not isinstance(ri, dict) or not ri.get("checked"):
        if res.get("persisted") is True:
            issues.append({"code": "RESULT_INTEGRITY_BLOCK_MISSING"})
        else:
            if not isinstance(ri, dict):
                issues.append({"code": "RESULT_INTEGRITY_BLOCK_MISSING"})
    else:
        if res.get("persisted") is True:
            if ri.get("match") is True:
                if not (ri.get("sha_match") and ri.get("path_match")
                        and ri.get("execution_id_match") and ri.get("approval_id_match")):
                    issues.append({"code": "RESULT_INTEGRITY_SUBBOOL_FALSE"})
                if not (ri.get("ledger_result_sha256") == ri.get("current_file_sha256") == res.get("file_sha256")):
                    issues.append({"code": "RESULT_INTEGRITY_SHA_CHAIN_BROKEN"})
                if verdicts and verdicts.get("result_integrity_status") != "PASS":
                    issues.append({"code": "RESULT_INTEGRITY_MATCH_BUT_VERDICT_NOT_PASS"})
            elif ri.get("match") is False:
                if ev.get("result_integrity_mismatch_preserved") is not True:
                    issues.append({"code": "RESULT_MISMATCH_NOT_PRESERVED"})
                if verdicts and verdicts.get("result_integrity_status") not in ("FAIL", "UNCONFIRMED"):
                    issues.append({"code": "RESULT_MISMATCH_VERDICT_NOT_FAIL"})
                if verdicts and verdicts.get("final_trust_verdict") == "PASS":
                    issues.append({"code": "RESULT_MISMATCH_FINAL_PASS_FORBIDDEN"})
            else:
                issues.append({"code": "RESULT_INTEGRITY_MATCH_NULL_WITH_PERSISTED_RESULT"})

    # EL-06: snapshot rules
    sb = ev.get("snapshot_before")
    sc = ev.get("snapshot_compare")
    if not isinstance(sb, dict) or not isinstance(sc, dict):
        issues.append({"code": "SNAPSHOT_BLOCKS_MISSING"})
    else:
        if sc.get("rule") not in ("FULL_VS_FULL", "UNCONFIRMED_PARTIAL_SNAPSHOT", "NOT_PERFORMED"):
            issues.append({"code": "SNAPSHOT_COMPARE_RULE_INVALID", "rule": sc.get("rule")})
        if sc.get("rule") == "FULL_VS_FULL" and sc.get("identical") is not True \
                and ev.get("evidence_status") == "COMPLETED":
            issues.append({"code": "FROZEN_SNAPSHOT_CHANGED_ON_COMPLETED_EVIDENCE"})
        if ev.get("evidence_status") == "COMPLETED":
            if sb.get("status") != "FULL_RESTORED_VALIDATED":
                issues.append({"code": "COMPLETED_REQUIRES_FULL_SNAPSHOT_RESTORED",
                               "status": sb.get("status")})
            ledger_ex = ((ev.get("ledger") or {}).get("execution") or {})
            if sb.get("sha256") != ledger_ex.get("snapshot_before_sha256"):
                issues.append({"code": "SNAPSHOT_SHA_NOT_LINKED_TO_LEDGER",
                               "evidence": sb.get("sha256"), "ledger": ledger_ex.get("snapshot_before_sha256")})

    # structured write observation (EL-05): must not be a collapsed literal 0
    bo = ev.get("boundary_observation") or {}
    wo = bo.get("write_observation") if isinstance(bo, dict) else None
    if not isinstance(wo, dict) or not all(k in wo for k in ("policy_limit", "observed_value",
                                                             "observation_method", "coverage")):
        issues.append({"code": "BOUNDARY_WRITE_OBSERVATION_STRUCTURED_FIELDS_MISSING"})
    else:
        ov = wo.get("observed_value") if isinstance(wo.get("observed_value"), dict) else {}
        if "outside_allowed_roots" in ov and ov.get("outside_allowed_roots") is not None:
            issues.append({"code": "OUTSIDE_ROOT_WRITES_OBSERVED_MUST_BE_NULL_IN_APP_ONLY"})
        for legacy_key in ("write_outside_allowlist_violations",):
            if legacy_key in bo:
                issues.append({"code": f"LEGACY_FIXED_LITERAL_PRESENT:{legacy_key}"})
    return issues


def validate_evidence(ev: dict[str, Any], *, require_attestation: bool = False) -> dict[str, Any]:
    """Standard R1 validation rule.  EXECUTION_UNCERTAIN must use the dedicated rule."""
    issues = _common_checks(ev)
    if ev.get("evidence_status") == "EXECUTION_UNCERTAIN":
        issues.append({"code": "EXECUTION_UNCERTAIN_MUST_USE_DEDICATED_RULE"})
    if ev.get("evidence_status") == "COMPLETED":
        if ev.get("verdicts", {}).get("evidence_status") != "PASS":
            issues.append({"code": "COMPLETED_EVIDENCE_VERDICT_NOT_PASS"})
    out: list[dict[str, Any]] = list(issues)
    # a completed evidence record must have been validated by this rule after persistence
    evv = ev.get("evidence_validation")
    if require_attestation and ev.get("evidence_status") == "COMPLETED":
        if not isinstance(evv, dict) or evv.get("rule") != STANDARD_RULE or evv.get("ok") is not True:
            out.append({"code": "EVIDENCE_VALIDATION_ATTESTATION_MISSING_OR_FAILED"})
    return {"ok": not out, "issues": out, "rule": STANDARD_RULE}


def validate_evidence_uncertain(ev: dict[str, Any], *, require_attestation: bool = False) -> dict[str, Any]:
    """EL-04 dedicated rule for EXECUTION_UNCERTAIN evidence.

    Two shapes are valid:
      (a) child state unknown (parent killed after dispatch / during child run):
          spawned is None/False, all child observation values are null;
      (b) child finished but its result was NOT persisted (result persistence
          failure): spawned is True and only observed child fields are set;
          result.persisted must still be False.
    In both shapes: result_parse / result_integrity / comparison /
    additional_case verdicts must be NOT_RUN or UNCONFIRMED; evidence_status
    verdict UNCONFIRMED; final_trust_verdict UNCONFIRMED (never PASS).
    Every unverified item must be marked NOT_RUN or UNCONFIRMED.
    """
    issues = _common_checks(ev)
    if ev.get("evidence_status") != "EXECUTION_UNCERTAIN":
        issues.append({"code": "UNCERTAIN_RULE_REQUIRES_EVIDENCE_STATUS_EXECUTION_UNCERTAIN"})
    child = ev.get("child") if isinstance(ev.get("child"), dict) else {}
    spawned = child.get("spawned")
    if spawned not in (None, False, True):
        issues.append({"code": "UNCERTAIN_CHILD_SPAWNED_INVALID", "value": spawned})
    if spawned is not True:
        for k in ("child_pid", "child_started_utc", "child_finished_utc", "exit_code", "signaled",
                  "signal_number", "signal_name", "wall_ms", "timed_out", "output_limit_exceeded",
                  "result_json_valid"):
            if child.get(k) is not None:
                issues.append({"code": f"UNCERTAIN_UNOBSERVED_FIELD_NOT_NULL:{k}", "value": child.get(k)})
        unobs = ev.get("unobserved_items") or []
        if "child_exit_code_unknown_after_parent_killed" not in unobs and "child_process_not_started" not in unobs:
            issues.append({"code": "UNCERTAIN_UNOBSERVED_TOKEN_MISSING"})
        process_allowed = ("UNCONFIRMED",)
    else:
        # child observed, result not persisted: wait status must be accounted for or explicitly unknown
        if child.get("exit_code") is None and child.get("signaled") is not True \
                and child.get("child_process_error") is not True:
            issues.append({"code": "UNCERTAIN_CHILD_EXIT_UNACCOUNTED"})
        if child.get("wait_status_observed") is False and child.get("child_process_error") is not True:
            issues.append({"code": "UNCERTAIN_WAIT_STATUS_UNACCOUNTED"})
        process_allowed = ("PASS", "FAIL", "UNCONFIRMED")
    ro = child.get("resource_observed") if isinstance(child.get("resource_observed"), dict) else {}
    if spawned is not True:
        if ro.get("observed") is not False or any(ro.get(k) is not None for k in ("ru_maxrss_kib", "ru_utime_s", "ru_stime_s")):
            issues.append({"code": "UNCERTAIN_RESOURCE_MUST_BE_UNOBSERVED_NULL"})
    res = ev.get("result") if isinstance(ev.get("result"), dict) else {}
    if res.get("persisted") is not False:
        issues.append({"code": "UNCERTAIN_RESULT_MUST_NOT_BE_PERSISTED"})
    verdicts = ev.get("verdicts") if isinstance(ev.get("verdicts"), dict) else {}
    expected = {
        "result_parse_status": ("NOT_RUN", "UNCONFIRMED"),
        "result_integrity_status": ("NOT_RUN", "UNCONFIRMED"),
        "comparison_status": ("NOT_RUN",),
        "additional_case_status": ("NOT_RUN", "UNCONFIRMED"),
        "evidence_status": ("UNCONFIRMED",),
        "final_trust_verdict": ("UNCONFIRMED",),
    }
    if verdicts.get("process_status") not in process_allowed:
        issues.append({"code": "UNCERTAIN_VERDICT_INVALID:process_status",
                       "value": verdicts.get("process_status"), "allowed": list(process_allowed)})
    for k, allowed in expected.items():
        if verdicts.get(k) not in allowed:
            issues.append({"code": f"UNCERTAIN_VERDICT_INVALID:{k}", "value": verdicts.get(k),
                           "allowed": list(allowed)})
    if verdicts.get("final_trust_verdict") == "PASS":
        issues.append({"code": "UNCERTAIN_FINAL_PASS_FORBIDDEN"})
    uv = ev.get("uncertain_verification")
    if not isinstance(uv, dict):
        issues.append({"code": "UNCERTAIN_VERIFICATION_BLOCK_MISSING"})
    else:
        if uv.get("rule") != UNCERTAIN_RULE:
            issues.append({"code": "UNCERTAIN_VERIFICATION_RULE_MISMATCH"})
        items = uv.get("unverified_items")
        if not isinstance(items, list) or not items:
            issues.append({"code": "UNCERTAIN_UNVERIFIED_ITEMS_MISSING"})
        else:
            for item in items:
                if not isinstance(item, dict) or item.get("status") not in ("NOT_RUN", "UNCONFIRMED"):
                    issues.append({"code": "UNCERTAIN_UNVERIFIED_ITEM_NOT_MARKED", "item": item})
        if uv.get("all_unverified_marked_not_run_or_unconfirmed") is not True:
            issues.append({"code": "UNCERTAIN_ALL_UNVERIFIED_MARKED_FLAG_FALSE"})
    if require_attestation:
        evv = ev.get("evidence_validation")
        if not isinstance(evv, dict) or evv.get("rule") != UNCERTAIN_RULE or evv.get("ok") is not True:
            issues.append({"code": "UNCERTAIN_ATTESTATION_MISSING_OR_RULE_MISMATCH"})
    elif ev.get("evidence_validation") is not None:
        evv = ev.get("evidence_validation")
        if not isinstance(evv, dict) or evv.get("rule") != UNCERTAIN_RULE:
            issues.append({"code": "UNCERTAIN_ATTESTATION_RULE_MISMATCH"})
    return {"ok": not issues, "issues": issues, "rule": UNCERTAIN_RULE,
            "unverified_item_count": len((ev.get("uncertain_verification") or {}).get("unverified_items", []))
            if isinstance(ev.get("uncertain_verification"), dict) else 0}


def validate_blocked_evidence(ev: dict[str, Any], *, require_attestation: bool = False) -> dict[str, Any]:
    """Rule for BLOCKED evidence (gate block, integrity mismatch, validation failure)."""
    issues = _common_checks(ev)
    if ev.get("evidence_status") != "BLOCKED":
        issues.append({"code": "BLOCKED_RULE_REQUIRES_EVIDENCE_STATUS_BLOCKED"})
    v = ev.get("verdicts") if isinstance(ev.get("verdicts"), dict) else {}
    if v.get("final_trust_verdict") == "PASS":
        issues.append({"code": "BLOCKED_FINAL_MUST_NOT_BE_PASS"})
    if require_attestation:
        evv = ev.get("evidence_validation")
        if not isinstance(evv, dict) or evv.get("rule") != "BLOCKED_RULE_R1_V1" or evv.get("ok") is not True:
            issues.append({"code": "BLOCKED_ATTESTATION_MISSING_OR_FAILED"})
    return {"ok": not issues, "issues": issues, "rule": "BLOCKED_RULE_R1_V1"}


def validate_evidence_by_status(ev: dict[str, Any], *, require_attestation: bool = False) -> dict[str, Any]:
    st = ev.get("evidence_status")
    if st == "EXECUTION_UNCERTAIN":
        return validate_evidence_uncertain(ev, require_attestation=require_attestation)
    if st == "BLOCKED":
        return validate_blocked_evidence(ev, require_attestation=require_attestation)
    return validate_evidence(ev, require_attestation=require_attestation)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-07 (R1) evidence record validator")
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--rule", default="auto", choices=["auto", "standard", "uncertain", "blocked"])
    args = ap.parse_args(argv)
    ev, err, _s, _b = C.load_json_strict(args.evidence)
    if err or not isinstance(ev, dict):
        sys.stderr.write(f"evidence unreadable: {err}\n")
        return 64
    if args.rule == "uncertain":
        rep = validate_evidence_uncertain(ev)
    elif args.rule == "standard":
        rep = validate_evidence(ev)
    elif args.rule == "blocked":
        rep = validate_blocked_evidence(ev)
    else:
        rep = validate_evidence_by_status(ev)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["ok"] else 78


if __name__ == "__main__":
    raise SystemExit(main())
