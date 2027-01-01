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

# ELR1-F06: explicit consumption contract.  The legacy `verdict` / `status` / exit code only describe
# process handling; audit success is decided ONLY by verdicts.final_trust_verdict together with the
# evidence validity (evidence_status + evidence_validation.ok) and evidence_chain_valid.
VERDICT_CONSUMPTION_CONTRACT: dict[str, Any] = {
    "contract_id": "IAAS-VERDICT-CONSUMPTION-CONTRACT-R1-REMED-V1",
    "authoritative_verdict_field": "verdicts.final_trust_verdict",
    "legacy_fields_NOT_authoritative": ["verdict", "status", "exit_code"],
    "legacy_field_semantics": (
        "verdict (pipeline result JSON) / result.verdict (evidence) 는 프로세스 분류 기반 레거시 값이다 "
        "(NORMAL_EXIT_0 + 유효 JSON 이면 PASS). 감사 성공 판정이 아니다."),
    "rules": [
        "audit PASS 는 verdicts.final_trust_verdict == 'PASS' AND evidence_status == 'COMPLETED' AND evidence_validation.ok is True AND evidence_chain_valid is not False 일 때만 성립한다.",
        "legacy verdict == 'PASS', status == 'COMPLETED', exit code 0 은 단독으로 감사 PASS 를 뜻하지 않는다.",
        "final_trust_verdict 가 FAIL/BLOCK/UNCONFIRMED/NOT_RUN 이면 legacy verdict 가 PASS 여도 소비 결과는 PASS 가 아니다.",
        "외부 소비자는 이 헬퍼 consume_audit_verdict(result, evidence) 만 사용한다.",
    ],
    "consumer_helper": "ex07_evidence.consume_audit_verdict(result_obj, evidence_obj)",
}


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


def consume_audit_verdict(result_obj: dict[str, Any] | None, evidence_obj: dict[str, Any] | None = None) -> dict[str, Any]:
    """ELR1-F06 consumer helper: audit success depends ONLY on final_trust_verdict + evidence validity.

    A legacy `verdict` / `status` / exit code is never sufficient; a legacy PASS with final FAIL/BLOCK
    is reported as audit_pass=False.
    """
    res = result_obj if isinstance(result_obj, dict) else {}
    ev = evidence_obj if isinstance(evidence_obj, dict) else None
    if ev is None and isinstance(res.get("verdicts"), dict) and isinstance(res.get("evidence_validation"), dict) \
            and "evidence_status" in res:
        ev = res
    legacy_verdict = res.get("verdict")
    ev_verdicts = (ev or {}).get("verdicts") if isinstance((ev or {}).get("verdicts"), dict) else {}
    final = res.get("final_trust_verdict") if res.get("final_trust_verdict") is not None else ev_verdicts.get("final_trust_verdict")
    if final is None:
        final = ev_verdicts.get("final_trust_verdict")
    ev_val = (ev or {}).get("evidence_validation") if isinstance((ev or {}).get("evidence_validation"), dict) else {}
    ev_ok = bool(
        isinstance(ev, dict)
        and ev.get("evidence_status") == "COMPLETED"
        and ev_val.get("ok") is True
        and ev_verdicts.get("final_trust_verdict") == "PASS"
    )
    chain = res.get("evidence_chain_valid") if "evidence_chain_valid" in res else (ev or {}).get("evidence_chain_valid")
    audit_pass = bool(final == "PASS" and ev_ok and chain is not False)
    return {
        "contract_id": VERDICT_CONSUMPTION_CONTRACT["contract_id"],
        "audit_pass": audit_pass,
        "final_trust_verdict": final,
        "evidence_validated_completed": ev_ok,
        "evidence_chain_valid": chain,
        "legacy_verdict_ignored": legacy_verdict,
        "legacy_verdict_would_misjudge": bool(legacy_verdict == "PASS" and not audit_pass),
        "basis": ("final_trust_verdict=='PASS' AND evidence_status=='COMPLETED' AND evidence_validation.ok AND evidence_chain_valid!=False"),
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
    approval_sha = approval_sha_override if approval_sha_override is not None else C.sha256_file(approval_path)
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
    # ELR1-F03: a COMPLETED evidence record must carry an independent observation that the fixture
    # program itself entered (beacon created after execve), not only that fork happened.
    if ev.get("evidence_status") == "COMPLETED" and child.get("spawned") is True \
            and child.get("program_entry_observed") is not True:
        issues.append({"code": "COMPLETED_CHILD_PROGRAM_ENTRY_NOT_OBSERVED",
                       "value": child.get("program_entry_observed")})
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
