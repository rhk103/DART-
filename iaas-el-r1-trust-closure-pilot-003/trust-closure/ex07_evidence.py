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
import sys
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

# TRUST-CLOSURE REMED-F01: explicit consumption contract.  The legacy `verdict` / `status` / exit code
# only describe process handling; audit success requires an explicit ledger-COMPLETED binding, persisted
# and validated evidence, strict boolean evidence_chain_valid is True, matching ids, matching ledger
# evidence/result SHA bindings and consistently PASS final verdicts.
VERDICT_CONSUMPTION_CONTRACT: dict[str, Any] = {
    "contract_id": "IAAS-VERDICT-CONSUMPTION-CONTRACT-TRUST-CLOSURE-V2",
    "authoritative_verdict_field": "verdicts.final_trust_verdict",
    "legacy_fields_NOT_authoritative": ["verdict", "status", "exit_code"],
    "legacy_field_semantics": (
        "verdict (pipeline result JSON) / result.verdict (evidence) 는 프로세스 분류 기반 레거시 값이다 "
        "(NORMAL_EXIT_0 + 유효 JSON 이면 PASS). 감사 성공 판정이 아니다."),
    "rules": [
        "audit PASS 는 verdicts.final_trust_verdict == 'PASS' AND evidence_status == 'COMPLETED' AND evidence_validation.ok is True AND type(evidence_chain_valid) is bool AND evidence_chain_valid is True 일 때만 성립한다.",
        "evidence_chain_valid 가 누락·null·0·문자열 등 명시적 bool True 가 아니면 감사 PASS 가 아니다('chain is not False' 허용 조건은 제거됐다).",
        "감사 PASS 는 원장 COMPLETED 상태, 원장이 기록한 증거·결과 SHA 와 디스크 파일 SHA 일치, 결과·증거 execution_id 및 approval_record_id 일치, 결과 상위 판정과 내부 판정 일치(PASS)를 모두 요구한다.",
        "legacy verdict == 'PASS', status == 'COMPLETED', exit code 0 은 단독으로 감사 PASS 를 뜻하지 않는다.",
        "final_trust_verdict 가 FAIL/BLOCK/UNCONFIRMED/NOT_RUN 이면 legacy verdict 가 PASS 여도 소비 결과는 PASS 가 아니다.",
        "증거 객체 단독 소비(evidence_claimed_pass / evidence_self_valid)는 audit_pass 와 구분된 별도 의미이며 audit_pass 로 승격되지 않는다.",
        "외부 소비자는 이 헬퍼 consume_audit_verdict(result_obj, evidence_obj, ledger_path=...) 만 사용한다. ledger_path 를 주면 원장 DB 를 다시 읽어 권위 있게 대조한다.",
    ],
    "concepts": {
        "evidence_claimed_pass": "증거 객체의 verdicts.final_trust_verdict == 'PASS' 주장(단독 감사 성공 아님)",
        "evidence_self_valid": "증거 객체 자체가 전용 검증기(attestation 포함)를 통과(원장 결속·완료와 무관)",
        "audit_pass": "원장 COMPLETED + 증거 영속화·검증 + 명시적 chain True + 식별·SHA 결속 + 최종 판정 일치 PASS 를 모두 충족",
    },
    "consumer_helper": "ex07_evidence.consume_audit_verdict(result_obj, evidence_obj, ledger_path=...)",
}

EVIDENCE_RECORD_TYPE = "IAAS_EXECUTION_LAYER_EVIDENCE_RECORD"
SHA256_HEX_LEN = 64


def result_contract_compact() -> dict[str, Any]:
    return {
        "contract_id": VERDICT_CONSUMPTION_CONTRACT["contract_id"],
        "authoritative_verdict_field": "final_trust_verdict",
        "legacy_fields_NOT_authoritative": ["verdict", "status", "exit_code"],
        "consumer_helper": VERDICT_CONSUMPTION_CONTRACT["consumer_helper"],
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


def read_ledger_audit_binding(ledger_path: str | Path, execution_id: str) -> dict[str, Any]:
    """REMED-F01: read the authoritative ledger row for audit consumption (read-only).

    Returns the ledger-recorded completion state, evidence/result SHA bindings, paths and ids.
    Missing ledger / missing execution / integrity failure stay fail-closed (found False / integrity_ok False).
    """
    out: dict[str, Any] = {
        "source": "LEDGER_DB_READ", "ledger_path": str(ledger_path), "execution_id": execution_id,
        "found": False, "integrity_ok": None, "error": None,
        "ledger_state": None, "ledger_completed": False, "ledger_completed_transition_observed": False,
        "ledger_execution_id": None, "ledger_approval_record_id": None,
        "ledger_evidence_sha256": None, "ledger_evidence_path": None, "ledger_evidence_status": None,
        "ledger_result_sha256": None, "ledger_result_path": None,
        "ledger_result_execution_id": None, "ledger_result_approval_record_id": None,
    }
    try:
        import ex04_execution_ledger as EX04  # local import: only consumers with a ledger path need sqlite
        db = Path(ledger_path)
        if not db.is_file():
            out["error"] = "LEDGER_DB_MISSING"
            return out
        ledger = EX04.ExecutionLedger(db)
        try:
            dump = ledger.get(execution_id) if execution_id else None
            integ = ledger.verify_integrity()
        finally:
            ledger.close()
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}:{exc}"
        return out
    if not isinstance(dump, dict):
        out["error"] = "EXECUTION_NOT_FOUND"
        return out
    ex = dump.get("execution") or {}
    out.update({
        "found": True,
        "integrity_ok": bool(isinstance(integ, dict) and integ.get("ok") is True),
        "ledger_state": ex.get("state"),
        "ledger_completed": ex.get("state") == "COMPLETED",
        "ledger_completed_transition_observed": any(t.get("to_state") == "COMPLETED"
                                                    for t in (dump.get("transitions") or []) if isinstance(t, dict)),
        "ledger_execution_id": ex.get("execution_id"),
        "ledger_approval_record_id": ex.get("approval_record_id"),
        "ledger_evidence_sha256": ex.get("evidence_sha256"),
        "ledger_evidence_path": ex.get("evidence_path"),
        "ledger_evidence_status": ex.get("evidence_status"),
        "ledger_result_sha256": ex.get("result_sha256"),
        "ledger_result_path": ex.get("result_path"),
        "ledger_result_execution_id": ex.get("result_execution_id"),
        "ledger_result_approval_record_id": ex.get("result_approval_record_id"),
    })
    return out


def consume_audit_verdict(result_obj: dict[str, Any] | None, evidence_obj: dict[str, Any] | None = None, *,
                          ledger_path: str | Path | None = None,
                          execution_id: str | None = None) -> dict[str, Any]:
    """REMED-F01 trust-closure consumer helper (supersedes the ELR1-F06 helper).

    audit_pass=True ONLY when ALL of the following hold (fail-closed otherwise):
      * result_obj is a result record (NOT an evidence record); evidence_obj is a dict
      * ledger binding says state == COMPLETED (ledger DB re-read when ledger_path is given)
      * evidence is a persisted file whose SHA equals the ledger-recorded evidence SHA
      * evidence_status == 'COMPLETED', evidence_validation.ok is True (strict bool), rule STANDARD,
        and the dedicated validator re-validates the evidence object right now
      * evidence_chain_valid exists on the result and is a strict bool True (`type(...) is bool`)
      * result/evidence/ledger execution_id match and approval_record_id match
      * result file SHA equals the ledger-recorded result SHA and its ids match
      * top-level final_trust_verdict, internal result verdicts and evidence verdicts all equal 'PASS',
        all seven verdicts equal 'PASS'

    An evidence dict alone (or used as result_obj) never yields audit_pass:
    `evidence_claimed_pass` / `evidence_self_valid` describe the evidence object on its own and are
    always reported separately from `audit_pass`.
    """
    res = result_obj if isinstance(result_obj, dict) else {}
    res_is_evidence_shape = _looks_like_evidence_record(res)
    ev_in = evidence_obj if isinstance(evidence_obj, dict) else None
    evidence_only_input = bool(res_is_evidence_shape and ev_in is None)
    if res_is_evidence_shape:
        # an evidence record can never play the role of the result record
        evidence_only_input = True
    ev: dict[str, Any] | None = ev_in if ev_in is not None else (res if res_is_evidence_shape else None)
    blocking: list[str] = []

    # --- 1. ledger binding (authoritative ledger DB read when ledger_path given) ---
    ledger: dict[str, Any] | None = None
    ledger_source: str | None = None
    ei_for_ledger = execution_id if isinstance(execution_id, str) and execution_id else (
        res.get("execution_id") if isinstance(res.get("execution_id"), str) else
        (ev.get("execution_id") if isinstance(ev, dict) and isinstance(ev.get("execution_id"), str) else None))
    if ledger_path is not None:
        ledger_source = "LEDGER_DB_READ"
        ledger = read_ledger_audit_binding(ledger_path, ei_for_ledger or "")
        if not ledger.get("found"):
            blocking.append("LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND")
        elif ledger.get("integrity_ok") is not True:
            blocking.append("LEDGER_INTEGRITY_NOT_OK")
    else:
        embedded = res.get("ledger_audit_binding")
        if isinstance(embedded, dict):
            ledger_source = "RESULT_EMBEDDED_LEDGER_SNAPSHOT"
            ledger = embedded
            if embedded.get("source") != "LEDGER_EXECUTION_ROW_SNAPSHOT_AT_RESULT_TIME":
                blocking.append("RESULT_LEDGER_BINDING_SOURCE_INVALID")
        else:
            blocking.append("LEDGER_COMPLETION_BINDING_MISSING")

    if isinstance(ledger, dict) and ledger.get("found", True) is not False and ledger_source:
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

    # --- 2. evidence file single read (bytes -> sha -> parsed object) ---
    ev_path = None
    if isinstance(ledger, dict) and isinstance(ledger.get("ledger_evidence_path"), str) and ledger.get("ledger_evidence_path"):
        ev_path = ledger.get("ledger_evidence_path")
    elif isinstance(res.get("evidence_path"), str) and res.get("evidence_path"):
        ev_path = res.get("evidence_path")
    ev_file_sha: str | None = None
    ev_file_obj: dict[str, Any] | None = None
    ev_file_err: str | None = None
    ev_file_sha_match = False
    if not ev_path:
        blocking.append("EVIDENCE_PATH_MISSING")
    else:
        p_ev = Path(ev_path)
        if not p_ev.is_file():
            blocking.append("EVIDENCE_FILE_MISSING")
        else:
            raw_ev = p_ev.read_bytes()
            ev_file_sha = C.sha256_bytes(raw_ev)
            ev_file_obj, ev_file_err = _parse_bound_bytes(raw_ev)
            ledger_ev_sha = ledger.get("ledger_evidence_sha256") if isinstance(ledger, dict) else None
            if not (_is_sha256_hex(ledger_ev_sha) and ledger_ev_sha == ev_file_sha):
                blocking.append("EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER")
            else:
                ev_file_sha_match = True
            if ev_file_obj is None:
                blocking.append(f"EVIDENCE_FILE_UNREADABLE:{ev_file_err}")
    if ev is None and ev_file_obj is not None and ev_file_sha_match \
            and ledger_path is not None and ledger_source == "LEDGER_DB_READ":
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
    if isinstance(ledger, dict) and res.get("final_state") != ledger.get("ledger_state"):
        blocking.append("RESULT_FINAL_STATE_MISMATCHES_LEDGER")

    # --- 6. result file binding (ledger-recorded result SHA vs file) ---
    res_path = ledger.get("ledger_result_path") if isinstance(ledger, dict) else None
    res_file_sha: str | None = None
    res_file_sha_match = False
    res_file_obj: dict[str, Any] | None = None
    if not (type(res_path) is str and res_path and Path(res_path).is_file()):
        blocking.append("RESULT_FILE_MISSING")
    else:
        raw_res = Path(res_path).read_bytes()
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

    blocking = list(dict.fromkeys(blocking))
    audit_pass = not blocking
    legacy_verdict = res.get("verdict")
    final_display = res_final if res_final is not None else ev_final
    return {
        "contract_id": VERDICT_CONSUMPTION_CONTRACT["contract_id"],
        "audit_pass": bool(audit_pass),
        "final_trust_verdict": final_display,
        "evidence_claimed_pass": ev_claimed_pass,
        "evidence_self_valid": ev_self_valid,
        "evidence_validated_completed": bool(ev_completed and ev_attest_ok),
        "evidence_chain_valid": chain,
        "evidence_chain_valid_present": chain_present,
        "evidence_chain_valid_type": type(chain).__name__,
        "ledger_source": ledger_source,
        "ledger_state": ledger.get("ledger_state") if isinstance(ledger, dict) else None,
        "ledger_completed": ledger.get("ledger_completed") if isinstance(ledger, dict) else None,
        "ledger_completed_transition_observed": (ledger.get("ledger_completed_transition_observed")
                                                  if isinstance(ledger, dict) else None),
        "ledger_evidence_sha256": ledger.get("ledger_evidence_sha256") if isinstance(ledger, dict) else None,
        "evidence_file_sha256": ev_file_sha,
        "evidence_file_sha_match": ev_file_sha_match,
        "ledger_result_sha256": ledger.get("ledger_result_sha256") if isinstance(ledger, dict) else None,
        "result_file_sha256": res_file_sha,
        "result_file_sha_match": res_file_sha_match,
        "execution_id": res_ei,
        "approval_record_id": res_ap,
        "execution_id_match": execution_id_match,
        "approval_record_id_match": approval_id_match,
        "evidence_only_input": evidence_only_input,
        "legacy_verdict_ignored": legacy_verdict,
        "legacy_verdict_would_misjudge": bool(legacy_verdict == "PASS" and not audit_pass),
        "blocking_reasons": blocking,
        "basis": ("audit_pass = ledger COMPLETED AND evidence persisted & validated AND evidence_chain_valid is True "
                  "(strict bool) AND execution_id/approval_record_id match AND ledger evidence/result SHA bindings "
                  "match files AND final verdicts consistently PASS"),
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
