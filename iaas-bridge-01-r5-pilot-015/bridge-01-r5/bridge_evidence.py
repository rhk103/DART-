#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-G (R1 evidence part) — bridge evidence assembly and strict validation.

R1 (RI-06 / REB1-N05): the real collector contract is separated from synthetic
evidence sources.  A record with collector_source=REAL_EXECUTION_COLLECTOR is valid
only when the real-execution context flags are all true (real_execution_claimed,
independent_execution, real_candidate_executed); a synthetic-only record can never
carry the real collector source (REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT).
Synthetic collector evidence still cannot be marked as real execution evidence.

Rules enforced:
  * exit code and receipt must agree (mismatch -> FAIL; a signed/terminated
    process claiming exit 0 in the receipt is FAIL)
  * missing raw evidence (stdout/stderr SHA, child block, wait status) -> reject
  * unmeasured values (actual billing, OS-wide external writes, L3 actual
    enforcement) stay null (None) and are listed in unobserved_items; any
    non-null substitute (e.g. a hard-coded 0) is rejected
  * synthetic collector evidence can never be marked as real execution evidence
  * verdict combination uses strict priority BLOCK > FAIL > UNCONFIRMED > NOT_RUN > PASS
"""

from __future__ import annotations

import json
from typing import Any

VERDICT_VALUES = ("PASS", "FAIL", "BLOCK", "UNCONFIRMED", "NOT_RUN")
COMPONENT_KEYS = (
    "process_status", "result_parse_status", "result_integrity_status",
    "receipt_consistency_status", "evidence_status",
)
EVIDENCE_RECORD_TYPE = "IAAS_REAL_EXECUTION_BRIDGE_EVIDENCE"
UNOBSERVED_FIELDS = ("actual_billing_microusd", "os_wide_external_writes", "l3_actual_enforcement")


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def reconcile_exit_and_receipt(child: dict[str, Any], receipt: Any) -> dict[str, Any]:
    issues: list[str] = []
    if not isinstance(child, dict):
        return {"ok": False, "issues": ["CHILD_BLOCK_MISSING"]}
    if child.get("wait_status_observed") is not True:
        return {"ok": False, "issues": ["WAIT_STATUS_UNOBSERVED"]}
    if not isinstance(receipt, dict):
        return {"ok": False, "issues": ["RECEIPT_MISSING"]}
    claimed = receipt.get("claimed_exit_code")
    if not isinstance(claimed, int) or isinstance(claimed, bool):
        issues.append("RECEIPT_MISSING_EXIT_CLAIM")
    exited = child.get("exited") is True
    signaled = child.get("signaled") is True
    exit_code = child.get("exit_code")
    if child.get("timed_out") is True:
        if claimed == 0:
            issues.append("RECEIPT_CLAIMS_SUCCESS_WHILE_TIMED_OUT")
    elif signaled:
        if claimed == 0:
            issues.append("RECEIPT_CLAIMS_SUCCESS_WHILE_SIGNALED")
    elif exited:
        if isinstance(claimed, int) and claimed != exit_code:
            issues.append(f"EXIT_CODE_RECEIPT_MISMATCH:exit={exit_code}:receipt={claimed}")
        if exit_code == 0 and claimed != 0:
            issues.append("CHILD_EXIT0_RECEIPT_NONZERO")
        if isinstance(exit_code, int) and exit_code != 0 and claimed == 0:
            issues.append("CHILD_NONZERO_RECEIPT_ZERO")
    else:
        issues.append("TERMINATION_STATE_UNKNOWN")
    if "pid" in receipt and isinstance(receipt.get("pid"), int) and child.get("child_pid") is not None:
        if receipt.get("pid") != child.get("child_pid"):
            issues.append("RECEIPT_PID_MISMATCH")
    return {
        "ok": not issues,
        "issues": issues,
        "claimed_exit_code": claimed,
        "child_exit_code": exit_code,
        "child_signaled": signaled,
        "child_timed_out": bool(child.get("timed_out")),
    }


def combine_verdicts(v: dict[str, Any]) -> str:
    for k in COMPONENT_KEYS:
        if v.get(k) not in VERDICT_VALUES:
            return "UNCONFIRMED"
    comps = [v.get(k) for k in COMPONENT_KEYS]
    if "BLOCK" in comps:
        return "BLOCK"
    if "FAIL" in comps:
        return "FAIL"
    if "UNCONFIRMED" in comps:
        return "UNCONFIRMED"
    if "NOT_RUN" in comps:
        return "NOT_RUN"
    return "PASS"


def build_bridge_evidence(*, execution_id: str, approval_record_id: str, approval_sha256: str,
                          candidate_id: str, child_run: dict[str, Any], receipt: Any,
                          result_obj: Any, collector_source: str,
                          boundary_report: dict[str, Any] | None = None,
                          unobserved_items: list[str] | None = None,
                          actual_billing_microusd: Any = None,
                          os_wide_external_writes: Any = None,
                          l3_actual_enforcement: Any = None,
                          observed_at_kst: str | None = None,
                          command_pin_sha256: str | None = None) -> dict[str, Any]:
    child = {k: v for k, v in (child_run or {}).items() if not k.startswith("_")}
    stdout_sha = child_run.get("stdout_sha256")
    stderr_sha = child_run.get("stderr_sha256")
    recon = reconcile_exit_and_receipt(child, receipt)
    unobs = list(unobserved_items or [])
    for f in UNOBSERVED_FIELDS:
        if f not in unobs:
            unobs.append(f)
    ev: dict[str, Any] = {
        "record_type": EVIDENCE_RECORD_TYPE,
        "schema": "reb.evidence.1",
        "collector_source": collector_source,
        "synthetic_test_only": collector_source == "SYNTHETIC_TEST_COLLECTOR",
        "independent_execution": False,
        "real_candidate_executed": False,
        "real_execution_claimed": False,
        "execution_id": execution_id,
        "approval_record_id": approval_record_id,
        "approval_sha256": approval_sha256,
        "candidate_id": candidate_id,
        "command_pin_sha256": command_pin_sha256,
        "observed_at_kst": observed_at_kst,
        "child": child,
        "stdio": {
            "stdout_sha256": stdout_sha,
            "stderr_sha256": stderr_sha,
            "stdout_bytes": child_run.get("stdout_bytes"),
            "stderr_bytes": child_run.get("stderr_bytes"),
            "raw_stdout_text": (child_run.get("_stdout_raw") or b"").decode("utf-8", errors="replace")[:4096],
            "raw_stderr_text": (child_run.get("_stderr_raw") or b"").decode("utf-8", errors="replace")[:4096],
        },
        "receipt": receipt,
        "receipt_reconciliation": recon,
        "result": result_obj,
        "boundary_report": boundary_report or {},
        "measurements": {
            "actual_billing_microusd": actual_billing_microusd,
            "os_wide_external_writes": os_wide_external_writes,
            "l3_actual_enforcement": l3_actual_enforcement,
        },
        "unobserved_items": unobs,
        "verdicts": {},
        "final_trust_verdict": "UNCONFIRMED",
        "claim_boundary": ("합성 bridge 증거다. synthetic_test_only 여부를 기록하며 실제 제품 663건 실행 증거가 아니다. "
                           "미측정 항목은 null 유지."),
    }
    val = validate_bridge_evidence(ev)
    ev["verdicts"] = val["verdicts"]
    ev["final_trust_verdict"] = val["final_trust_verdict"]
    return ev


def validate_bridge_evidence(ev: Any) -> dict[str, Any]:
    issues: list[str] = []
    if not isinstance(ev, dict):
        return {"valid": False, "issues": ["EVIDENCE_NOT_OBJECT"],
                "verdicts": {k: "BLOCK" for k in COMPONENT_KEYS},
                "final_trust_verdict": "BLOCK"}
    if ev.get("record_type") != EVIDENCE_RECORD_TYPE:
        issues.append("EVIDENCE_RECORD_TYPE_INVALID")
    if not isinstance(ev.get("execution_id"), str) or not ev.get("execution_id"):
        issues.append("EXECUTION_ID_MISSING")
    if not isinstance(ev.get("approval_record_id"), str) or not ev.get("approval_record_id"):
        issues.append("APPROVAL_RECORD_ID_MISSING")
    if not _is_sha256(ev.get("approval_sha256")):
        issues.append("APPROVAL_SHA256_INVALID")
    if ev.get("collector_source") not in ("SYNTHETIC_TEST_COLLECTOR", "REAL_EXECUTION_COLLECTOR"):
        issues.append("COLLECTOR_SOURCE_INVALID")
    if ev.get("collector_source") == "SYNTHETIC_TEST_COLLECTOR" and ev.get("real_execution_claimed") is True:
        issues.append("SYNTHETIC_COLLECTOR_CLAIMED_AS_REAL")
    if ev.get("collector_source") == "REAL_EXECUTION_COLLECTOR":
        if not (ev.get("real_execution_claimed") is True and ev.get("independent_execution") is True
                and ev.get("real_candidate_executed") is True):
            issues.append("REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT")
    if ev.get("synthetic_test_only") is True and ev.get("collector_source") != "SYNTHETIC_TEST_COLLECTOR":
        issues.append("SYNTHETIC_EVIDENCE_SOURCE_MISMATCH")
    # R2-D: command pin identity bound in the evidence (when present, must equal the child runtime pin)
    cp = ev.get("command_pin_sha256")
    if cp is not None:
        if not _is_sha256(cp):
            issues.append("EVIDENCE_COMMAND_PIN_SHA256_INVALID")
        elif isinstance(ev.get("child"), dict) and ev["child"].get("approved_command_pin_digest") is not None \
                and ev["child"].get("approved_command_pin_digest") != cp:
            issues.append("EVIDENCE_COMMAND_PIN_MISMATCH_VS_CHILD_RUNTIME")
    if not isinstance(ev.get("candidate_id"), str) or not ev.get("candidate_id"):
        issues.append("CANDIDATE_ID_MISSING")

    child = ev.get("child") if isinstance(ev.get("child"), dict) else {}
    stdio = ev.get("stdio") if isinstance(ev.get("stdio"), dict) else {}
    if not _is_sha256(stdio.get("stdout_sha256")):
        issues.append("RAW_EVIDENCE_MISSING:stdout_sha256")
    if not _is_sha256(stdio.get("stderr_sha256")):
        issues.append("RAW_EVIDENCE_MISSING:stderr_sha256")
    if not isinstance(stdio.get("stdout_bytes"), int):
        issues.append("RAW_EVIDENCE_MISSING:stdout_bytes")
    if child.get("spawned") is True:
        if child.get("wait_status_observed") is not True:
            issues.append("RAW_EVIDENCE_MISSING:wait_status_observed")
        if child.get("wait_status_observed") is True and child.get("exited") is True \
                and not isinstance(child.get("exit_code"), int):
            issues.append("RAW_EVIDENCE_MISSING:exit_code")
        if not isinstance(child.get("child_limits"), dict):
            issues.append("RAW_EVIDENCE_MISSING:child_limits")
        if child.get("parent_rlimit_fsize_unchanged_by_supervisor") is not True:
            issues.append("PARENT_RLIMIT_FSIZE_NOT_VERIFIED_UNCHANGED")

    recon = reconcile_exit_and_receipt(child, ev.get("receipt"))
    for i in recon.get("issues", []):
        issues.append(f"RECEIPT_RECONCILIATION:{i}")

    meas = ev.get("measurements") if isinstance(ev.get("measurements"), dict) else {}
    unobs = ev.get("unobserved_items") if isinstance(ev.get("unobserved_items"), list) else []
    for f in UNOBSERVED_FIELDS:
        if f in unobs and meas.get(f) is not None:
            issues.append(f"UNOBSERVED_FIELD_SYNTHESIZED:{f}")

    # verdicts
    classification = child.get("classification")
    if classification == "NORMAL_EXIT_0":
        process_status = "PASS"
    elif classification in ("NONZERO_EXIT", "TIMEOUT_KILLED", "OUTPUT_LIMIT_EXCEEDED_KILLED", "SIGNAL_TERMINATED"):
        process_status = "FAIL"
    elif classification and str(classification).startswith("BLOCKED"):
        process_status = "BLOCK"
    else:
        process_status = "UNCONFIRMED"

    result_obj = ev.get("result")
    result_parse_status = "PASS" if isinstance(result_obj, dict) or isinstance(result_obj, list) else "FAIL"
    result_integrity_status = "PASS" if isinstance(result_obj, dict) and result_obj.get("integrity_ok") is True else (
        "FAIL" if result_obj is not None and not isinstance(result_obj, dict) else "UNCONFIRMED")
    if result_obj is None:
        result_integrity_status = "UNCONFIRMED"
    receipt_consistency_status = "PASS" if recon.get("ok") is True else "FAIL"
    evidence_status = "PASS" if not issues else "FAIL"
    verdicts = {
        "process_status": process_status,
        "result_parse_status": result_parse_status,
        "result_integrity_status": result_integrity_status,
        "receipt_consistency_status": receipt_consistency_status,
        "evidence_status": evidence_status,
    }
    verdicts["final_trust_verdict"] = combine_verdicts(verdicts)
    return {"valid": not issues, "issues": issues, "verdicts": verdicts,
            "final_trust_verdict": verdicts["final_trust_verdict"]}
