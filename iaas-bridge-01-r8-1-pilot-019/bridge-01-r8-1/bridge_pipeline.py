#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R2-G — synthetic-only EX-08-grade single-flow integrated pipeline (R2).

R2 corrections (Astra Handover v14.1, PILOT-011):

  * R2-D (REB2-N04) — single command pin trust anchor:
      approval.authorized_command_pins[candidate_id] == request.command_pin_sha256
      == canonical_pin_digest(command_pin) == ledger.executions.command_pin_sha256
      == gate_contract.approval_command_pin_sha256.
    A mismatch aborts BEFORE any ledger row is created.

  * R2-E (REB2-N05) — sealed evidence content identity:
      - an existing evidence path is an explicit COLLISION: the run is refused and the
        existing entry is left untouched (no silent write skip);
      - new files are created with O_EXCL + fsync + positive read-back;
      - the generated evidence bytes must equal the bytes re-read from disk;
      - semantic validation is performed on the object parsed BACK FROM DISK
        (validate_bridge_evidence + execution_id / approval_sha256 / candidate_id /
        command pin re-checks);
      - the ledger records the size and sha256 of that same disk content;
      - the final seal receipt is also exclusive-created and read back.

  * R2-F (REB2-N06) — explicit termination and restart recovery:
      - dispatch-acquire failure after consumption -> ledger.abort() -> ABORTED (not AUTHORIZED)
      - pre-GO abort -> ledger.abort() -> ABORTED (not DISPATCH_MARKED)
      - result missing/unreadable/capture failure in RUNNING -> EXECUTION_UNCERTAIN with raw
        evidence preserved (stdout/stderr sha + evidence-incomplete.json)
      - evidence validation / write / record / comparison / seal / verify / complete failure
        -> ledger.block() -> BLOCKED (never left non-terminal)
      - final ledger read failure -> completion NOT confirmed (completed=False)
      - recover() judgement is reported for every terminated path; auto rerun is refused.

  * R2-B (REB2-N02) — the phase_state is built in the real order elsewhere
    (bridge_phase_evidence: PRE-A record first without approval fields, then linked to the
    issued approval bytes hash).  This pipeline verifies the supplied phase_state as-is.

The REAL entry (`run_real_execution_request`) remains permanently BLOCKED:
REAL_EXECUTION_LAYER_READY = False.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

import bridge_approval as APPR          # noqa: E402
import bridge_boundary as BND           # noqa: E402
import bridge_command_pins as CPINS     # noqa: E402
import bridge_evidence as EVD           # noqa: E402
import bridge_ledger as LEDGER          # noqa: E402
import bridge_precheck_guard as GUARD   # noqa: E402
import bridge_supervisor as SUP         # noqa: E402

R6_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8-1")
PIPELINE_TMP_ROOT = "/workspace/.tmp/iaas_bridge_01_r8_1"
PIPELINE_CONTRACT = "IAAS-BRIDGE-R6-SYNTHETIC-PIPELINE-V1"

# REB6-N03 — post-commit re-read states.  Successful read != successful content verification.
POST_COMMIT_REREAD_VERIFIED = "POST_COMMIT_REREAD_VERIFIED"
POST_COMMIT_REREAD_UNCONFIRMED = "POST_COMMIT_REREAD_UNCONFIRMED"
POST_COMMIT_REREAD_MISMATCH = "POST_COMMIT_REREAD_MISMATCH"
POST_COMMIT_REREAD_RECORD_ABSENT = "POST_COMMIT_REREAD_RECORD_ABSENT"
FINAL_ACCEPTANCE_POST_REQUIRED_CHECKS: tuple[str, ...] = (
    "execution_row_binding", "completion_event_sealed_receipt_recorded",
    "sealed_receipt_matches_completion_event", "confirmation_event_seq_bound",
)


def evaluate_final_acceptance_post_state(post_fa_state: Any, *, execution_state: Any = None,
                                         separate_record: Any = None,
                                         execution_id: Any = None,
                                         separate_lookup_state: str | None = None) -> dict[str, Any]:
    """REB7-N03 + REB8-N01 — strict semantic evaluation of the post-commit final_acceptance_state result.

    ACCEPTANCE CONSUMER: delegates to bridge_ledger.evaluate_final_acceptance_for_acceptance (the
    single acceptance contract, require_separate_record=True) and exposes the pipeline-facing
    fields.  The separately read confirmation row is MANDATORY — None (row absent / dump
    unavailable) is SEPARATE_RECORD_REQUIRED_MISSING, a non-object is SEPARATE_RECORD_NOT_OBJECT,
    and every record field must be equal.  POST_COMMIT_REREAD_VERIFIED requires ALL of:
      * valid object input;
      * execution state COMPLETED;
      * record_present explicitly True;
      * valid record structure (fields, sha256s, event seq, timestamps);
      * reason == FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT;
      * confirmed exactly True;
      * the four required checks present with every value exactly True;
      * mismatch_reasons is an actual LIST and is empty (a missing / non-list value is an
        immediate failure — it is never normalized to []);
      * the separately read confirmation row is explicitly present as an object, equals the
        evaluated record in every field, and binds execution_id.
    A normal return without exception is NOT verification.
    """
    ev = LEDGER.evaluate_final_acceptance_for_acceptance(
        post_fa_state, execution_state=execution_state, separate_record=separate_record,
        execution_id=execution_id, separate_lookup_state=separate_lookup_state)
    return {
        "verified": ev["verified"],
        "failures": ev["failures"],
        "failure_codes": ev["failure_codes"],
        "confirmed": ev["confirmed"],
        "state": ev.get("execution_state"),
        "execution_state_ok": ev["execution_state_ok"],
        "record_present": ev["record_present"],
        "reason": ev["reason"],
        "record_valid": ev["record_valid"],
        "checks_all_true": ev["checks_all_true"],
        "all_required_checks_true": ev["checks_all_true"],
        "required_checks_present": ev["required_checks_present"],
        "checks_failed": ev["checks_failed"],
        "checks_missing": ev["checks_missing"],
        "mismatch_reasons": ev["mismatch_reasons"],
        "mismatch_reasons_is_list": ev["mismatch_reasons_is_list"],
        "separate_record_required": ev["separate_record_required"],
        "separate_record_present": ev["separate_record_present"],
        "separate_lookup_state": ev["separate_lookup_state"],
        "separate_record_consistent": ev["separate_record_consistent"],
        "record_execution_id_consistent": ev["record_execution_id_consistent"],
        "record_field_diffs": ev["record_field_diffs"],
    }

# Hard boundary: the real execution layer is NOT READY in this project.
REAL_EXECUTION_LAYER_READY = False

FAULT_PRE_DISPATCH_TRANSITION = "PRE_DISPATCH_TRANSITION_FAIL"
FAULT_PRE_GO_GATE_REJECT = "PRE_GO_GATE_REJECT"
FAULT_PRE_GO_EVENT_FAIL = "PRE_GO_EVENT_FAIL"
FAULT_GO_SENT_RECORD_FAIL = "GO_SENT_RECORD_FAIL"
FAULT_RESULT_CAPTURE_FAIL = "RESULT_CAPTURE_FAIL"
FAULT_EVIDENCE_WRITE_FAIL = "EVIDENCE_WRITE_FAIL"
FAULT_EVIDENCE_RECORD_FAIL = "EVIDENCE_RECORD_FAIL"
FAULT_SEAL_WRITE_FAIL = "SEAL_WRITE_FAIL"
FAULT_SEAL_EVENT_FAIL = "SEAL_EVENT_FAIL"
FAULT_VERIFY_FAIL = "VERIFY_TRANSITION_FAIL"
FAULT_COMPLETE_FAIL = "COMPLETE_FAIL"
FAULT_FINAL_LEDGER_READ_FAIL = "FINAL_LEDGER_READ_FAIL"
# REB3-N04 new fault injections (tamper right before final completion verification)
FAULT_FINAL_RESULT_TAMPER = "FINAL_RESULT_TAMPER"
FAULT_FINAL_SEALED_TAMPER = "FINAL_SEALED_TAMPER"
FAULT_FINAL_EVIDENCE_TAMPER = "FINAL_EVIDENCE_TAMPER"
FAULT_MARK_UNCERTAIN_FAIL = "MARK_UNCERTAIN_FAIL"
FAULT_GO_SENT_AND_UNCERTAIN_RECORD_FAIL = "GO_SENT_AND_UNCERTAIN_RECORD_FAIL"
# REB4-N06 fault injection (general child failure branch)
FAULT_CHILD_FAIL_AND_UNCERTAIN_RECORD_FAIL = "CHILD_FAIL_AND_UNCERTAIN_RECORD_FAIL"
FAULT_CHILD_FAIL_AND_STATE_READ_FAIL = "CHILD_FAIL_AND_STATE_READ_FAIL"
FAULT_CHILD_FAIL_AND_EVENT_RECORD_FAIL = "CHILD_FAIL_AND_EVENT_RECORD_FAIL"
# REB4-N03 fault injection (durable final acceptance)
FAULT_CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY = "CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY"
FAULT_FINAL_LEDGER_READ_AND_REOPEN_FAIL = "FINAL_LEDGER_READ_AND_REOPEN_FAIL"
FAULT_FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL = "FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL"
FAULT_FINAL_ACCEPTANCE_CONFIRM_FAIL = "FINAL_ACCEPTANCE_CONFIRM_RECORD_FAIL"
FAULT_FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL = "FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL"
# REB5-OBS-01 (R5-C) — confirmation transaction committed, post-commit re-read fails
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL = "FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL"
# REB6-N03 test-only faults: read RETURNS normally but content verification fails
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH = "FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE = "FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE"
# REB7-N03 test-only faults: semantically contradictory post-read results (flags look OK)
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE = "FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_MISMATCH_REASONS_MALFORMED = "FINAL_ACCEPTANCE_POST_CONFIRM_MISMATCH_REASONS_MALFORMED"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_REASON_ABNORMAL = "FINAL_ACCEPTANCE_POST_CONFIRM_REASON_ABNORMAL"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_NOT_COMPLETED = "FINAL_ACCEPTANCE_POST_CONFIRM_STATE_NOT_COMPLETED"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_STRUCTURE_BAD = "FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_STRUCTURE_BAD"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_MISMATCH = "FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_MISMATCH"
# REB8-N01 test-only faults: the separately read confirmation row is absent / malformed / the whole
# post-commit dump is unavailable while the evaluated state looks like normal success.
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT = "FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_FORMAT = "FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_FORMAT"
FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_DUMP_UNAVAILABLE = "FINAL_ACCEPTANCE_POST_CONFIRM_DUMP_UNAVAILABLE"
R8_POST_CONFIRM_FAULTS = (FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_MISMATCH_REASONS_MALFORMED,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_REASON_ABNORMAL,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_NOT_COMPLETED,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_STRUCTURE_BAD,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_MISMATCH,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_FORMAT,
                          FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_DUMP_UNAVAILABLE)
KNOWN_FAULTS = (None, FAULT_PRE_DISPATCH_TRANSITION, FAULT_PRE_GO_GATE_REJECT,
                FAULT_PRE_GO_EVENT_FAIL, FAULT_GO_SENT_RECORD_FAIL,
                FAULT_RESULT_CAPTURE_FAIL, FAULT_EVIDENCE_WRITE_FAIL,
                FAULT_EVIDENCE_RECORD_FAIL, FAULT_SEAL_WRITE_FAIL, FAULT_SEAL_EVENT_FAIL,
                FAULT_VERIFY_FAIL, FAULT_COMPLETE_FAIL, FAULT_FINAL_LEDGER_READ_FAIL,
                FAULT_FINAL_RESULT_TAMPER, FAULT_FINAL_SEALED_TAMPER, FAULT_FINAL_EVIDENCE_TAMPER,
                FAULT_MARK_UNCERTAIN_FAIL, FAULT_GO_SENT_AND_UNCERTAIN_RECORD_FAIL,
                FAULT_CHILD_FAIL_AND_UNCERTAIN_RECORD_FAIL, FAULT_CHILD_FAIL_AND_STATE_READ_FAIL,
                FAULT_CHILD_FAIL_AND_EVENT_RECORD_FAIL,
                FAULT_CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY,
                FAULT_FINAL_LEDGER_READ_AND_REOPEN_FAIL,
                FAULT_FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL,
                FAULT_FINAL_ACCEPTANCE_CONFIRM_FAIL,
                FAULT_FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_MISMATCH_REASONS_MALFORMED,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_REASON_ABNORMAL,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_NOT_COMPLETED,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_STRUCTURE_BAD,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_MISMATCH,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_FORMAT,
                FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_DUMP_UNAVAILABLE)


class SimulatedProcessStop(BaseException):
    """REB4-N03 test-only simulated process stop (after commit, before final verification)."""


class _FaultLedger:
    """Test-only ledger proxy injecting one failure at a chosen call."""

    def __init__(self, ledger: Any, fault: str | None):
        self._ledger = ledger
        self._fault = fault
        self.fired = False
        self._uncertain_attempted = False
        self._confirm_done = False

    def __getattr__(self, name: str) -> Any:
        return getattr(self._ledger, name)

    def acquire_dispatch(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_PRE_DISPATCH_TRANSITION and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_DISPATCH_TRANSITION_FAILURE")
        return self._ledger.acquire_dispatch(*a, **k)

    def record_event(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_PRE_GO_EVENT_FAIL and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_PRE_GO_EVENT_FAILURE")
        if self._fault == FAULT_SEAL_EVENT_FAIL and len(a) >= 2 and a[1] == "EVIDENCE_SEALED" and not self.fired:
            self.fired = True
            return {"recorded": False, "reason": "INJECTED_SEAL_EVENT_RECORD_FAILURE"}
        if self._fault == FAULT_CHILD_FAIL_AND_EVENT_RECORD_FAIL and len(a) >= 2 \
                and a[1] == "CHILD_EXECUTION_FAILED" and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_CHILD_FAILURE_EVENT_RECORD_FAILURE")
        return self._ledger.record_event(*a, **k)

    def mark_running(self, *a: Any, **k: Any) -> Any:
        if self._fault in (FAULT_GO_SENT_RECORD_FAIL, FAULT_GO_SENT_AND_UNCERTAIN_RECORD_FAIL) and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_GO_SENT_RECORD_FAILURE")
        return self._ledger.mark_running(*a, **k)

    def mark_uncertain(self, *a: Any, **k: Any) -> Any:
        self._uncertain_attempted = True
        if self._fault in (FAULT_MARK_UNCERTAIN_FAIL, FAULT_GO_SENT_AND_UNCERTAIN_RECORD_FAIL,
                           FAULT_CHILD_FAIL_AND_UNCERTAIN_RECORD_FAIL):
            raise RuntimeError("INJECTED_MARK_UNCERTAIN_FAILURE")
        return self._ledger.mark_uncertain(*a, **k)

    def reopen_final_acceptance(self, *a: Any, **k: Any) -> Any:
        if self._fault in (FAULT_FINAL_LEDGER_READ_AND_REOPEN_FAIL,
                           FAULT_FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL,
                           FAULT_FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL):
            raise RuntimeError("INJECTED_REOPEN_FINAL_ACCEPTANCE_FAILURE")
        return self._ledger.reopen_final_acceptance(*a, **k)

    def confirm_final_acceptance(self, *a: Any, **k: Any) -> Any:
        # REB4-N03: after EXECUTION_COMPLETED the fault-injectable final confirmation record
        # may fail (record write itself).
        if self._fault in (FAULT_FINAL_ACCEPTANCE_CONFIRM_FAIL,
                           FAULT_FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL) and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_FINAL_ACCEPTANCE_CONFIRM_RECORD_FAILURE")
        res = self._ledger.confirm_final_acceptance(*a, **k)
        if isinstance(res, dict) and res.get("confirmed") is True:
            self._confirm_done = True
        return res

    def final_acceptance_state(self, *a: Any, **k: Any) -> Any:
        st = self._ledger.final_acceptance_state(*a, **k)
        if self._confirm_done and isinstance(st, dict):
            if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH:
                # normal return, but the ledger content check failed (confirmed=False + reasons)
                forged = dict(st)
                forged["confirmed"] = False
                forged["record_present"] = True
                forged["reason"] = "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
                forged["mismatch_reasons"] = ["INJECTED_POST_COMMIT_CONTENT_MISMATCH_SANDBOX"]
                chk = dict(st.get("checks") or {})
                chk["sealed_receipt_matches_completion_event"] = False
                forged["checks"] = chk
                return forged
            if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE:
                # confirmed=True but not all checks passed -> must NOT promote to VERIFIED
                forged = dict(st)
                forged["confirmed"] = True
                forged["record_present"] = True
                chk = dict(st.get("checks") or {})
                chk["confirmation_event_seq_bound"] = False
                forged["checks"] = chk
                forged["mismatch_reasons"] = []
                return forged
            # ---- REB7-N03 test-only faults: every flag looks like success, semantic consistency fails
            if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE:
                forged = dict(st)
                forged["confirmed"] = True
                forged["record_present"] = False          # contradiction: absent record + confirmed
                forged["reason"] = LEDGER.FINAL_ACCEPTANCE_CONFIRMED_REASON
                forged["mismatch_reasons"] = []
                return forged
            if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_MISMATCH_REASONS_MALFORMED:
                forged = dict(st)
                forged["mismatch_reasons"] = "none"       # non-list format error (never normalized)
                return forged
            if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_REASON_ABNORMAL:
                forged = dict(st)
                forged["reason"] = "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
                return forged
            if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_NOT_COMPLETED:
                forged = dict(st)
                forged["state"] = "FINAL_ACCEPTANCE_UNCONFIRMED"
                return forged
            if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_STRUCTURE_BAD:
                forged = dict(st)
                rec = dict(st.get("record") or {})
                rec.pop("sealed_receipt_sha256", None)    # broken record structure
                forged["record"] = rec
                return forged
        return st

    def capture_result(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_RESULT_CAPTURE_FAIL and not self.fired:
            self.fired = True
            return {"ok": False, "reason": "INJECTED_RESULT_CAPTURE_FAILURE"}
        return self._ledger.capture_result(*a, **k)

    def record_evidence(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_EVIDENCE_RECORD_FAIL and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_EVIDENCE_RECORD_FAILURE")
        return self._ledger.record_evidence(*a, **k)

    def mark_verified(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_VERIFY_FAIL and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_MARK_VERIFIED_FAILURE")
        return self._ledger.mark_verified(*a, **k)

    def complete(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_COMPLETE_FAIL and not self.fired:
            self.fired = True
            raise RuntimeError("INJECTED_COMPLETE_FAILURE")
        return self._ledger.complete(*a, **k)

    def get(self, *a: Any, **k: Any) -> Any:
        if self._fault == FAULT_FINAL_LEDGER_READ_FAIL:
            d = self._ledger.get(*a, **k)
            if isinstance(d, dict) and d.get("execution", {}).get("state") == "COMPLETED":
                raise RuntimeError("INJECTED_FINAL_LEDGER_READ_FAILURE")
            return d
        if self._fault == FAULT_FINAL_LEDGER_READ_AND_REOPEN_FAIL:
            d = self._ledger.get(*a, **k)
            if isinstance(d, dict) and d.get("execution", {}).get("state") == "COMPLETED":
                raise RuntimeError("INJECTED_FINAL_LEDGER_READ_FAILURE")
            return d
        if self._fault == FAULT_FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL and self.fired:
            raise RuntimeError("INJECTED_POST_CONFIRM_READ_FAILURE")
        if self._fault == FAULT_CHILD_FAIL_AND_STATE_READ_FAIL and self._uncertain_attempted:
            raise RuntimeError("INJECTED_UNCERTAIN_STATE_READ_FAILURE")
        if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_MISMATCH and self._confirm_done:
            d = self._ledger.get(*a, **k)
            if isinstance(d, dict) and isinstance(d.get("final_acceptance"), dict):
                dd = dict(d)
                fa = dict(dd["final_acceptance"])
                fa["sealed_receipt_sha256"] = "0" * 64   # separate row disagrees with evaluated record
                dd["final_acceptance"] = fa
                return dd
            return d
        if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT and self._confirm_done:
            d = self._ledger.get(*a, **k)
            if isinstance(d, dict):
                dd = dict(d)
                dd["final_acceptance"] = None             # separately read row absent (dump present)
                return dd
            return d
        if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_FORMAT and self._confirm_done:
            d = self._ledger.get(*a, **k)
            if isinstance(d, dict):
                dd = dict(d)
                dd["final_acceptance"] = "NOT_AN_OBJECT"    # separate row format error
                return dd
            return d
        if self._fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_DUMP_UNAVAILABLE and self._confirm_done:
            return None                                   # entire separate lookup unavailable
        return self._ledger.get(*a, **k)


class _FaultBoundary:
    """Test-only boundary proxy injecting one write failure."""

    def __init__(self, boundary: Any, fault: str | None):
        self._boundary = boundary
        self._fault = fault

    def __getattr__(self, name: str) -> Any:
        return getattr(self._boundary, name)

    def safe_create_bytes_exclusive(self, path: str, data: bytes) -> dict[str, Any]:
        p = str(path)
        if self._fault == FAULT_EVIDENCE_WRITE_FAIL and "bridge-evidence.json" in p:
            raise BND.WriteBoundaryError("INJECTED_EVIDENCE_WRITE_FAILURE")
        if self._fault == FAULT_SEAL_WRITE_FAIL and "sealed-receipt.json" in p:
            raise BND.WriteBoundaryError("INJECTED_SEAL_WRITE_FAILURE")
        return self._boundary.safe_create_bytes_exclusive(path, data)


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _build_precheck(boundary: Any, result_slot: str, environment_id: str, execution_id: str) -> dict[str, Any]:
    c01_items = [
        GUARD.c01_01_output_slot_absent(boundary, result_slot),
        GUARD.c01_02_probe_dir_new(boundary, boundary.temp_root + "/pre-a/probe"),
        GUARD.c01_03_parent_paths(inside_approved_root=True, symlink_components=[]),
        GUARD.c01_04_concurrent_access(concurrent_access_observed=False,
                                       exclusive_permission_verified=True,
                                       observation_method="SYNTHETIC_SANDBOX_EXCLUSIVE_DIRECTORY"),
        GUARD.c01_05_existing_content(existing_content_found=False),
        GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[]),
        GUARD.c01_07_chmod_scope(chmod_targets=[], probe_dummy_paths=[], c03_chmod_crosscheck_ok=True),
    ]
    c02 = GUARD.c02_l3_state(
        support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
        risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
        measurement_environment_id=environment_id, expected_environment_id=environment_id)
    c02["execution_id"] = execution_id
    c03 = GUARD.c03_pre_a_and_l1(l1_adopted=False, chmod_targets=[], probe_dummy_paths=[],
                                 probe_dummy_restored=True)
    return GUARD.evaluate_precheck(c01_items, c02, c03, expected_execution_id=execution_id,
                                   expected_environment_id=environment_id)


def _refresh_final(ledger: Any, execution_id: str, summary: dict[str, Any]) -> None:
    try:
        d = ledger.get(execution_id)
        if isinstance(d, dict):
            summary["ledger_states"] = [t["to_state"] for t in d.get("transitions", [])]
            summary["final_state"] = d.get("execution", {}).get("state")
            summary["ledger_events"] = [e["event_type"] for e in d.get("events", [])]
            summary["ledger_transitions"] = [{"from": t["from_state"], "to": t["to_state"], "reason": t["reason"]}
                                             for t in d.get("transitions", [])]
    except Exception as exc:
        summary["final_state_read_error"] = f"{type(exc).__name__}:{exc}"


def _terminal_block(ledger: Any, execution_id: str, reason: str, stage: str, summary: dict[str, Any],
                    blocking: list[str]) -> dict[str, Any]:
    """Close a RESULT_CAPTURED / VERIFIED failure explicitly as BLOCKED."""
    try:
        r = ledger.block(execution_id, reason)
        summary["terminal_block_result"] = r
        summary["explicitly_terminated"] = True
    except Exception as exc:
        summary["terminal_block_result"] = {"error": f"{type(exc).__name__}:{exc}"}
        summary["explicitly_terminated"] = False
    try:
        ledger.record_event(execution_id, "EXECUTION_FAILED_BLOCKED", {"stage": stage, "reason": reason})
    except Exception:
        pass
    summary["stage_failed"] = stage
    summary["blocking_reasons"] = list(blocking) or [reason]
    summary["completed"] = False
    _refresh_final(ledger, execution_id, summary)
    try:
        summary["recover_result"] = ledger.recover(execution_id)
    except Exception as exc:
        summary["recover_result"] = {"action": "RECOVER_FAILED", "error": f"{type(exc).__name__}:{exc}"}
    return summary


def _terminal_abort(ledger: Any, execution_id: str, reason: str, stage: str, summary: dict[str, Any],
                    blocking: list[str]) -> dict[str, Any]:
    """Close a pre-execution failure explicitly as ABORTED."""
    try:
        r = ledger.abort(execution_id, reason)
        summary["terminal_abort_result"] = r
        summary["explicitly_terminated"] = bool(r.get("aborted"))
    except Exception as exc:
        summary["terminal_abort_result"] = {"error": f"{type(exc).__name__}:{exc}"}
        summary["explicitly_terminated"] = False
    summary["stage_failed"] = stage
    summary["blocking_reasons"] = list(blocking) or [reason]
    summary["completed"] = False
    _refresh_final(ledger, execution_id, summary)
    try:
        summary["recover_result"] = ledger.recover(execution_id)
    except Exception as exc:
        summary["recover_result"] = {"action": "RECOVER_FAILED", "error": f"{type(exc).__name__}:{exc}"}
    return summary


def _persistent_uncertain_termination(ledger: Any, execution_id: str, *, stage: str, reason: str,
                                      fail_event_type: str, fail_event_detail: dict[str, Any],
                                      summary: dict[str, Any], blocking: list[str],
                                      incomplete_evidence: dict[str, Any] | None = None) -> dict[str, Any]:
    """REB4-N06 — common persistent-termination handler for post-GO failure branches.

    The R3 GO-failure principle is applied to EVERY child/result failure branch here:
      1. attempt the failure event record (separate from the state transition);
      2. attempt EXECUTION_UNCERTAIN transition;
      3. re-read the ledger independently and confirm state == EXECUTION_UNCERTAIN;
      4. `explicitly_terminated=True` is reported ONLY when that re-read confirms the durable
         EXECUTION_UNCERTAIN state.  If the transition or the confirmation read fails, the summary
         reports explicitly_terminated=False + explicitly_terminated_unconfirmed=True and never
         claims durable termination.
    Auto rerun and approval reuse stay forbidden in all cases.
    """
    event_recorded = False
    event_error = None
    try:
        r = ledger.record_event(execution_id, fail_event_type, fail_event_detail)
        event_recorded = bool(isinstance(r, dict) and r.get("recorded") is True)
    except Exception as exc:
        event_error = f"{type(exc).__name__}:{exc}"
    transition_error = None
    try:
        ledger.mark_uncertain(execution_id, reason)
    except Exception as exc:
        transition_error = f"{type(exc).__name__}:{exc}"
    state_read_ok = False
    state_after = None
    read_error = None
    try:
        d = ledger.get(execution_id)
        state_read_ok = isinstance(d, dict) and isinstance(d.get("execution"), dict)
        state_after = d["execution"].get("state") if state_read_ok else None
    except Exception as exc:
        read_error = f"{type(exc).__name__}:{exc}"
    confirmed = bool(state_read_ok and state_after == "EXECUTION_UNCERTAIN")
    summary.update({
        "stage_failed": stage,
        "blocking_reasons": list(blocking) or [reason],
        "completed": False,
        "execution_uncertain": True,
        "auto_rerun_allowed": False,
        "approval_reuse_allowed": False,
        "explicitly_terminated": confirmed,
        "explicitly_terminated_unconfirmed": not confirmed,
        "failure_event_type": fail_event_type,
        "failure_event_recorded": event_recorded,
        "failure_event_record_error": event_error,
        "uncertainty_transition_attempted": True,
        "uncertainty_transition_error": transition_error,
        "uncertainty_confirmed_in_ledger": confirmed,
        "ledger_state_after_failure_read_ok": state_read_ok,
        "ledger_state_after_failure_read_error": read_error,
        "ledger_state_after_failure": state_after,
        "ledger_uncertainty_record_state": (
            "RECORDED_AND_CONFIRMED_IN_LEDGER" if confirmed
            else "UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER"),
    })
    if incomplete_evidence is not None:
        summary["incomplete_evidence"] = incomplete_evidence
    _refresh_final(ledger, execution_id, summary)
    try:
        summary["recover_result"] = ledger.recover(execution_id)
    except Exception as exc:
        summary["recover_result"] = {"action": "RECOVER_FAILED", "error": f"{type(exc).__name__}:{exc}"}
    return summary


def _write_incomplete_evidence(boundary: Any, execution_id: str, approval_sha256: str,
                               stage: str, reason: str, run: dict[str, Any] | None,
                               result_raw_sha: str | None, result_bytes_len: int | None) -> dict[str, Any]:
    """Preserve raw evidence when the result could not be captured (R2-EV07)."""
    path = boundary.output_root + "/evidence/evidence-incomplete.json"
    raw = run or {}
    obj = {
        "record_type": "IAAS_BRIDGE_R2_INCOMPLETE_EXECUTION_EVIDENCE",
        "schema": "reb.r2.incomplete-evidence.1",
        "execution_id": execution_id,
        "approval_sha256": approval_sha256,
        "stage": stage,
        "reason": reason,
        "complete": False,
        "child_stdout_sha256": raw.get("stdout_sha256"),
        "child_stderr_sha256": raw.get("stderr_sha256"),
        "child_stdout_bytes": raw.get("stdout_bytes"),
        "child_stderr_bytes": raw.get("stderr_bytes"),
        "child_classification": raw.get("classification"),
        "child_exit_code": raw.get("exit_code"),
        "child_pid": raw.get("child_pid"),
        "result_raw_sha256": result_raw_sha,
        "result_raw_bytes": result_bytes_len,
        "observed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "synthetic_only": True, "real_execution": False,
    }
    try:
        if os.path.lexists(path):
            return {"written": False, "reason": "INCOMPLETE_EVIDENCE_PATH_EXISTS", "path": path}
        data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        res = boundary.safe_create_bytes_exclusive(path, data)
        return {"written": bool(res.get("ok")), "path": path, "sha256": res.get("readback_sha256"),
                "bytes": len(data)}
    except Exception as exc:
        return {"written": False, "path": path, "error": f"{type(exc).__name__}:{exc}"}


def run_synthetic_execution_pipeline(
    *, execution_id: str, approval_record: dict[str, Any], request: dict[str, Any],
    env_pins: dict[str, Any], phase_state: dict[str, Any], command_pin: dict[str, Any],
    candidate_id: str, collector_source: str = "SYNTHETIC_TEST_COLLECTOR",
    fault: str | None = None, sandbox_tmp_root: str = PIPELINE_TMP_ROOT,
    environment_id: str | None = None, on_spawn_override: Any = None,
    ledger_override: Any = None,
) -> dict[str, Any]:
    if collector_source != "SYNTHETIC_TEST_COLLECTOR":
        return {"pipeline": PIPELINE_CONTRACT, "mode": "SYNTHETIC_TEST", "completed": False,
                "stage_failed": "collector_source",
                "blocking_reasons": ["SYNTHETIC_PIPELINE_ONLY_SYNTHETIC_COLLECTOR"],
                "synthetic_only": True, "real_execution": False, "approval_issued": False}
    if fault not in KNOWN_FAULTS:
        return {"pipeline": PIPELINE_CONTRACT, "mode": "SYNTHETIC_TEST", "completed": False,
                "stage_failed": "fault_argument", "blocking_reasons": [f"UNKNOWN_FAULT:{fault}"],
                "synthetic_only": True, "real_execution": False, "approval_issued": False}

    env_id = environment_id or f"SYNTH_SANDBOX_ENV:{execution_id}"
    boundary = BND.build_synthetic_boundary(execution_id, bridge_tmp_root=sandbox_tmp_root,
                                            bridge_out_dir=str(R6_DIR))
    fb = _FaultBoundary(boundary, fault)
    result_slot = command_pin["result_slots"]["result"]
    approval_record_id = approval_record.get("approval_record_id")
    raw_approval = (json.dumps(approval_record, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    approval_sha256 = _sha256_bytes(raw_approval)

    summary: dict[str, Any] = {
        "pipeline": PIPELINE_CONTRACT, "mode": "SYNTHETIC_TEST", "execution_id": execution_id,
        "synthetic_only": True, "real_execution": False, "approval_issued": False,
        "decision": None, "completed": False, "stage_failed": None,
        "blocking_reasons": [], "fault": fault,
        "boundary_roles": boundary.validate_report()["roles"],
        "child_spawned": False, "go_sent": False, "ledger_states": [],
        "explicitly_terminated": False,
    }

    def fail_early(stage: str, reasons: list[str]) -> dict[str, Any]:
        summary["stage_failed"] = stage
        summary["blocking_reasons"] = reasons
        summary["completed"] = False
        return summary

    # ---- 0. R2-D single command pin trust anchor ----
    acp = approval_record.get("authorized_command_pins")
    approval_pin = acp.get(candidate_id) if isinstance(acp, dict) else None
    cand_entry = next((c for c in approval_record.get("authorized_candidates", [])
                       if isinstance(c, dict) and c.get("candidate_id") == candidate_id), None)
    cand_version = cand_entry.get("version") if isinstance(cand_entry, dict) else None
    anc = CPINS.single_trust_anchor_check(
        approval_command_pin_sha256=approval_pin,
        request_command_pin_sha256=request.get("command_pin_sha256"),
        pin_obj=command_pin, candidate_id=candidate_id, candidate_version=cand_version)
    summary["command_pin_anchor"] = anc
    if not anc.get("ok"):
        return fail_early("command_pin_anchor",
                          ["COMMAND_PIN_TRUST_ANCHOR_MISMATCH"] + [f"PIN_ANCHOR:{i}" for i in anc.get("issues", [])])
    anchor_pin_sha = anc["anchor_pin_sha256"]

    # ---- 1. approval contract validation (synthetic-only authenticity) ----
    ap = APPR.evaluate_real_approval(approval_bytes=raw_approval, request=request, env_pins=env_pins,
                                     phase_state=phase_state,
                                     authenticity_plugin=APPR.SyntheticOnlyAuthenticityPlugin())
    summary["approval_report"] = {k: ap.get(k) for k in (
        "decision", "exit_code", "blocking_reasons", "synthetic_validation_pass",
        "production_contract_simulation_pass", "real_dispatch_allowed",
        "test_only_authenticity", "production_ready_authenticity", "hk_designated_authenticity",
        "dispatch_requested", "real_dispatch_blocking_reasons",
        "candidate_command_pin_sha256", "pre_a_evidence_sha256")}
    summary["decision"] = ap.get("decision")
    if ap.get("decision") != APPR.DECISION_SYNTHETIC_VALIDATION_PASS \
            or ap.get("exit_code") != APPR.EXIT_SYNTHETIC_VALIDATION_PASS:
        return fail_early("approval_validation",
                          list(ap.get("blocking_reasons") or [f"APPROVAL_DECISION:{ap.get('decision')}"]))
    if ap.get("real_dispatch_allowed") is not False or ap.get("production_contract_simulation_pass") is not False:
        return fail_early("approval_validation", ["SYNTHETIC_PATH_RETURNED_REAL_DISPATCH_ALLOW"])
    if ap.get("candidate_command_pin_sha256") != anchor_pin_sha:
        return fail_early("approval_validation", ["APPROVAL_REPORT_PIN_ANCHOR_MISMATCH"])
    phase_pre_a_sha = ap.get("pre_a_evidence_sha256")
    if not isinstance(phase_pre_a_sha, str) or len(phase_pre_a_sha) != 64:
        return fail_early("approval_validation", ["PHASE_PRE_A_EVIDENCE_DIGEST_MISSING"])

    # ---- 2. precheck guard (17 mandatory IDs, protection recomputed) ----
    pc = _build_precheck(boundary, result_slot, env_id, execution_id)
    summary["precheck"] = {k: pc.get(k) for k in (
        "dispatch_allowed", "protection_ready", "protection_ready_flag_matches_recomputation",
        "mandatory_complete", "expected_mandatory_count", "blocking_reasons", "missing_ids",
        "duplicate_ids", "unknown_ids", "recompute_issues")}
    if pc.get("dispatch_allowed") is not True or pc.get("protection_ready") is not True:
        return fail_early("precheck", list(pc.get("blocking_reasons") or ["PRECHECK_NOT_ALLOWED"]))

    # ---- 3. synthetic persistent ledger ----
    ledger_dir = Path(boundary.ledger_root)
    ledger_dir.mkdir(parents=True, exist_ok=True)
    if ledger_override is not None:
        ledger = ledger_override
    else:
        ledger = LEDGER.init_ledger(str(ledger_dir / "ledger.db"), execution_temp_root=boundary.temp_root)
    proxied = _FaultLedger(ledger, fault)

    def ledger_dump() -> list[str]:
        try:
            d = ledger.get(execution_id)
            return [t["to_state"] for t in d["transitions"]] if d else []
        except Exception:
            return []

    try:
        cr = ledger.create_execution(execution_id, approval_record_id, approval_sha256,
                                     candidate_id=candidate_id, command_pin_sha256=anchor_pin_sha)
        if not cr.get("created"):
            return fail_early("ledger_create", [str(cr)])
        ledger.mark_validated(execution_id)
        ledger.mark_authorized(execution_id)
        cons = ledger.consume_approval(approval_record_id, execution_id, approval_sha256)
        if not cons.get("consumed"):
            try:
                ledger.block(execution_id, f"CONSUME_FAILED:{cons.get('reason')}")
            except Exception:
                pass
            summary["ledger_states"] = ledger_dump()
            _refresh_final(ledger, execution_id, summary)
            return fail_early("ledger_consume", [str(cons.get("reason"))])
        owner_token = f"owner-{execution_id}-{os.getpid()}"
        try:
            acq = proxied.acquire_dispatch(execution_id, owner_token,
                                           approval_record_id=approval_record_id,
                                           approval_sha256=approval_sha256,
                                           command_pin_sha256=anchor_pin_sha)
        except BaseException as exc:
            summary["blocking_reasons"] = [f"DISPATCH_TRANSITION_FAILED:{type(exc).__name__}:{exc}"]
            try:
                ledger.record_event(execution_id, "DISPATCH_ACQUISITION_FAILED",
                                    {"error": f"{type(exc).__name__}:{exc}"})
            except Exception:
                pass
            return _terminal_abort(ledger, execution_id,
                                   "DISPATCH_ACQUISITION_FAILED_AFTER_CONSUMPTION_ABORTED",
                                   "ledger_dispatch_acquire", summary,
                                   list(summary["blocking_reasons"]))
        if not acq.get("acquired"):
            summary["blocking_reasons"] = [str(acq.get("reason"))]
            return _terminal_abort(ledger, execution_id,
                                   f"DISPATCH_ACQUISITION_REFUSED:{acq.get('reason')}",
                                   "ledger_dispatch_acquire", summary,
                                   [str(acq.get("reason"))])
        summary["ledger_states"] = ledger_dump()

        # ---- 4. supervisor gate contract + synthetic child (R2-C / R2-D) ----
        gate_contract = {
            "mode": "SYNTHETIC", "ledger": proxied, "execution_id": execution_id,
            "owner_token": owner_token, "approval_record_id": approval_record_id,
            "approval_sha256": approval_sha256,
            "pre_a_evidence_sha256": phase_pre_a_sha,
            "approval_command_pin_sha256": anchor_pin_sha,
            "candidate_id": candidate_id,
            "candidate_version": command_pin.get("candidate_version"),
            "candidate_aggregate_sha256": (cand_entry.get("aggregate_sha256") if isinstance(cand_entry, dict) else None),
            "approval_report": ap,
            "precheck_report": pc,
            "phase_state": phase_state,
            "approved_command_pin": command_pin,
        }
        spawn_gate = {"calls": 0}

        def on_spawn(pid: int, started_utc: str) -> bool:
            spawn_gate["calls"] += 1
            if fault == FAULT_PRE_GO_GATE_REJECT or on_spawn_override is False:
                return False
            try:
                chk = SUP.validate_gate_contract(gate_contract)
                if not chk.get("ok"):
                    return False
                r = proxied.record_event(execution_id, "SPAWN_GATE_CONFIRMED",
                                         {"child_pid": pid, "pin_digest": command_pin.get("pin_digest")})
                return isinstance(r, dict) and r.get("recorded") is True
            except BaseException:
                return False

        def on_gate_sent(pid: int) -> dict[str, Any]:
            mr = proxied.mark_running(execution_id, pid, owner_token)
            if not (isinstance(mr, dict) and mr.get("ok") is True):
                return {"ok": False, "reason": f"MARK_RUNNING_FAILED:{mr}"}
            # REB3-N03: GO_SENT detail is bound to execution_id / child_pid / dispatch ownership
            # so the Supervisor can re-read the ledger and prove the persistent record.
            er = proxied.record_event(execution_id, "GO_SENT",
                                      {"execution_id": execution_id, "child_pid": pid,
                                       "owner_token": owner_token,
                                       "approval_sha256": approval_sha256,
                                       "command_pin_sha256": anchor_pin_sha})
            if not (isinstance(er, dict) and er.get("recorded") is True):
                return {"ok": False, "reason": "GO_SENT_EVENT_NOT_RECORDED"}
            return {"ok": True}

        rl = command_pin["resource_limits"]
        ok_slot_dir, why_slot_dir = boundary.write_path_allowed(result_slot)
        if not ok_slot_dir:
            return _terminal_abort(ledger, execution_id, f"RESULT_SLOT_NOT_ALLOWED:{why_slot_dir}",
                                   "result_slot_boundary", summary, [f"RESULT_SLOT_NOT_ALLOWED:{why_slot_dir}"])
        os.makedirs(os.path.dirname(result_slot), exist_ok=True)
        argv_pin = {"pin_id": command_pin.get("pin_id"), "argv": list(command_pin["argv"]),
                    "script_path": command_pin["script"]["path"],
                    "max_stdout_bytes": rl["max_stdout_bytes"],
                    "max_stderr_bytes": rl["max_stderr_bytes"],
                    "timeout_seconds": rl["timeout_seconds"]}
        run = SUP.run_child(argv_pin, boundary=boundary, work_dir=command_pin["work_dir"],
                            expected_sha256=command_pin["script"]["sha256"],
                            write_policy=command_pin["write_policy"],
                            cpu_limit_s=rl["cpu_limit_s"], mem_limit_bytes=rl["mem_limit_bytes"],
                            timeout_seconds=rl["timeout_seconds"],
                            max_stdout_bytes=rl["max_stdout_bytes"],
                            max_stderr_bytes=rl["max_stderr_bytes"],
                            on_spawn=on_spawn, on_gate_sent=on_gate_sent,
                            approved_command_pin=command_pin, gate_contract=gate_contract)
        summary["supervisor_result"] = SUP.strip_raw(run)
        summary["spawn_gate_calls"] = spawn_gate["calls"]
        summary["child_spawned"] = bool(run.get("spawned"))
        summary["go_sent"] = bool(run.get("gate_signal_sent"))

        if not run.get("spawned"):
            # pre-GO abort: no child ran. Close the ledger explicitly as ABORTED (not DISPATCH_MARKED).
            summary["pre_go_aborted_event_recorded"] = run.get("pre_go_aborted_event_recorded")
            return _terminal_abort(ledger, execution_id,
                                   f"PRE_GO_ABORTED:{run.get('classification')}",
                                   "supervisor", summary, [str(run.get("classification"))])

        if run.get("execution_uncertain") is True:
            # GO was sent and the event record was not explicitly confirmed -> EXECUTION_UNCERTAIN
            try:
                ledger.record_event(execution_id, "POST_GO_EVENT_RECORD_UNCONFIRMED",
                                    {"error": run.get("gate_event_record_error"),
                                     "gate_event_record_ok": run.get("gate_event_record_ok")})
            except Exception:
                pass
            rec = ledger.recover(execution_id)
            summary["stage_failed"] = "go_sent_record_fail_uncertain"
            summary["execution_uncertain"] = True
            summary["auto_rerun_allowed"] = False
            summary["gate_event_record_ok"] = run.get("gate_event_record_ok")
            summary["gate_event_record_error"] = run.get("gate_event_record_error")
            summary["go_persistent_verification"] = run.get("go_persistent_verification")
            summary["uncertainty_recorded"] = run.get("uncertainty_recorded")
            summary["uncertainty_confirmed_in_ledger"] = run.get("uncertainty_confirmed_in_ledger")
            # REB3-N03 (5.5): an uncertain run whose ledger uncertainty record could NOT be
            # confirmed must NOT be reported as an explicitly terminated durable state.
            uc = run.get("uncertainty_confirmed_in_ledger") is True
            summary["explicitly_terminated"] = bool(uc)
            summary["explicitly_terminated_unconfirmed"] = not bool(uc)
            summary["ledger_uncertainty_record_state"] = (
                "RECORDED_AND_CONFIRMED_IN_LEDGER" if uc else "UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER")
            summary["recover_result"] = rec
            summary["completed"] = False
            _refresh_final(ledger, execution_id, summary)
            return summary

        if run.get("classification") != "NORMAL_EXIT_0":
            # the child ran but failed: uncertain (cannot prove no side effect) -> EXECUTION_UNCERTAIN.
            # REB4-N06: common persistent-termination handler (no unconditional explicitly_terminated).
            raw_info = _write_incomplete_evidence(boundary, execution_id, approval_sha256,
                                                  "child_execution", str(run.get("classification")),
                                                  run, None, None)
            return _persistent_uncertain_termination(
                proxied, execution_id, stage="child_execution",
                reason=f"CHILD_EXECUTION_FAILED_UNCERTAIN:{run.get('classification')}",
                fail_event_type="CHILD_EXECUTION_FAILED",
                fail_event_detail={"classification": run.get("classification"),
                                   "exit_code": run.get("exit_code")},
                summary=summary, blocking=[str(run.get("classification"))],
                incomplete_evidence=raw_info)

        # ---- 5. result capture (RUNNING -> RESULT_CAPTURED or explicit EXECUTION_UNCERTAIN) ----
        result_path = Path(result_slot)
        if not result_path.is_file():
            raw_info = _write_incomplete_evidence(boundary, execution_id, approval_sha256,
                                                  "result_capture", "RESULT_SLOT_FILE_MISSING", run, None, None)
            return _persistent_uncertain_termination(
                proxied, execution_id, stage="result_capture",
                reason="RESULT_SLOT_FILE_MISSING_EXECUTION_UNCERTAIN",
                fail_event_type="RESULT_CAPTURE_FAILED",
                fail_event_detail={"reason": "RESULT_SLOT_FILE_MISSING"},
                summary=summary, blocking=["RESULT_SLOT_FILE_MISSING"], incomplete_evidence=raw_info)
        try:
            result_bytes = result_path.read_bytes()
        except OSError as exc:
            result_bytes = None
            read_err = f"{type(exc).__name__}:{exc}"
        else:
            read_err = None
        if result_bytes is None:
            raw_info = _write_incomplete_evidence(boundary, execution_id, approval_sha256,
                                                  "result_capture", f"RESULT_UNREADABLE:{read_err}", run, None, None)
            return _persistent_uncertain_termination(
                proxied, execution_id, stage="result_capture",
                reason="RESULT_UNREADABLE_EXECUTION_UNCERTAIN",
                fail_event_type="RESULT_CAPTURE_FAILED", fail_event_detail={"reason": read_err},
                summary=summary, blocking=[f"RESULT_UNREADABLE:{read_err}"], incomplete_evidence=raw_info)
        result_sha = _sha256_bytes(result_bytes)
        try:
            result_obj = json.loads(result_bytes.decode("utf-8"))
            parse_err = None
        except Exception as exc:
            result_obj = None
            parse_err = f"{type(exc).__name__}:{exc}"
        if parse_err is not None or not isinstance(result_obj, dict):
            # result unreadable -> incomplete execution evidence recorded, raw preserved, terminal uncertain
            raw_info = _write_incomplete_evidence(boundary, execution_id, approval_sha256,
                                                  "result_parse", f"RESULT_JSON_UNREADABLE:{parse_err}",
                                                  run, result_sha, len(result_bytes))
            summary["result_raw_sha256"] = result_sha
            summary["result_raw_bytes"] = len(result_bytes)
            return _persistent_uncertain_termination(
                proxied, execution_id, stage="result_parse",
                reason="RESULT_JSON_UNREADABLE_EXECUTION_UNCERTAIN",
                fail_event_type="RESULT_CAPTURE_FAILED",
                fail_event_detail={"reason": "RESULT_JSON_UNREADABLE", "result_raw_sha256": result_sha,
                                   "result_raw_bytes": len(result_bytes), "error": parse_err},
                summary=summary, blocking=[f"RESULT_JSON_UNREADABLE:{parse_err}"],
                incomplete_evidence=raw_info)

        receipt = run.get("_parsed_json")
        try:
            cap = proxied.capture_result(execution_id, result_slot, result_sha, owner_token)
        except Exception as exc:
            cap = {"ok": False, "reason": f"CAPTURE_EXCEPTION:{type(exc).__name__}:{exc}"}
        if not cap.get("ok"):
            raw_info = _write_incomplete_evidence(boundary, execution_id, approval_sha256,
                                                  "result_capture", f"RESULT_CAPTURE_FAILED:{cap.get('reason')}",
                                                  run, result_sha, len(result_bytes))
            return _persistent_uncertain_termination(
                proxied, execution_id, stage="result_capture",
                reason="RESULT_CAPTURE_FAILED_EXECUTION_UNCERTAIN",
                fail_event_type="RESULT_CAPTURE_FAILED",
                fail_event_detail={"reason": cap.get("reason"), "result_sha256": result_sha},
                summary=summary, blocking=[str(cap.get("reason"))], incomplete_evidence=raw_info)
        summary["result"] = {"path": result_slot, "sha256": result_sha, "bytes": len(result_bytes)}

        # ---- 6. evidence assembly + in-memory validation ----
        try:
            ev = EVD.build_bridge_evidence(
                execution_id=execution_id, approval_record_id=approval_record_id,
                approval_sha256=approval_sha256, candidate_id=candidate_id,
                child_run=run, receipt=receipt, result_obj=result_obj,
                collector_source="SYNTHETIC_TEST_COLLECTOR",
                boundary_report=boundary.validate_report(),
                observed_at_kst=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                command_pin_sha256=anchor_pin_sha)
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"EVIDENCE_BUILD_FAILED:{type(exc).__name__}:{exc}",
                                   "evidence_build", summary, [f"EVIDENCE_BUILD_FAILED:{type(exc).__name__}:{exc}"])
        val = EVD.validate_bridge_evidence(ev)
        if not (val["valid"] and ev.get("final_trust_verdict") == "PASS"):
            return _terminal_block(ledger, execution_id, "EVIDENCE_IN_MEMORY_VALIDATION_FAILED",
                                   "evidence_validation", summary,
                                   list(val.get("issues") or [f"VERDICT:{ev.get('final_trust_verdict')}"]))
        ev_bytes = (json.dumps(ev, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        ev_generated_sha = _sha256_bytes(ev_bytes)
        ev_path = boundary.output_root + "/evidence/bridge-evidence.json"

        # ---- 6b. EXISTING EVIDENCE PATH = explicit collision (never skip writing) ----
        if os.path.lexists(ev_path):
            try:
                existing_sha = _sha256_bytes(Path(ev_path).read_bytes()) if Path(ev_path).is_file() else None
            except Exception:
                existing_sha = None
            summary["evidence_collision"] = {"path": ev_path, "existing_entry_preserved_sha256": existing_sha,
                                             "existing_entry_preserved": True}
            return _terminal_block(ledger, execution_id, "EVIDENCE_PATH_ALREADY_EXISTS_COLLISION_REFUSED",
                                   "evidence_path_collision", summary,
                                   ["EVIDENCE_PATH_ALREADY_EXISTS", "EVIDENCE_PATH_COLLISION_REFUSED"])

        # ---- 6c. exclusive create + positive read-back ----
        try:
            creation = fb.safe_create_bytes_exclusive(ev_path, ev_bytes)
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"EVIDENCE_WRITE_FAILED:{type(exc).__name__}:{exc}",
                                   "evidence_write", summary, [f"EVIDENCE_WRITE_FAILED:{type(exc).__name__}:{exc}"])
        if not (creation.get("ok") is True and creation.get("readback_bytes_equal") is True
                and creation.get("readback_sha256") == ev_generated_sha
                and creation.get("bytes_written") == len(ev_bytes)):
            return _terminal_block(ledger, execution_id, "EVIDENCE_WRITE_NOT_POSITIVELY_CONFIRMED",
                                   "evidence_write", summary,
                                   ["EVIDENCE_WRITE_READBACK_MISMATCH", str(creation)])

        # ---- 6d. re-read from disk: byte identity + semantic validation on the DISK object ----
        try:
            disk_bytes = Path(ev_path).read_bytes()
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"EVIDENCE_DISK_REREAD_FAILED:{type(exc).__name__}:{exc}",
                                   "evidence_disk_reread", summary, [f"EVIDENCE_DISK_REREAD_FAILED:{type(exc).__name__}"])
        disk_sha = _sha256_bytes(disk_bytes)
        if disk_bytes != ev_bytes or disk_sha != ev_generated_sha:
            return _terminal_block(ledger, execution_id, "EVIDENCE_DISK_CONTENT_DIFFERS_FROM_GENERATED",
                                   "evidence_disk_identity", summary,
                                   ["EVIDENCE_GENERATED_BYTES_NOT_EQUAL_TO_DISK_BYTES"])
        try:
            disk_ev_obj = json.loads(disk_bytes.decode("utf-8"))
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"EVIDENCE_DISK_JSON_UNREADABLE:{type(exc).__name__}",
                                   "evidence_disk_identity", summary, ["EVIDENCE_DISK_JSON_UNREADABLE"])
        disk_val = EVD.validate_bridge_evidence(disk_ev_obj)
        disk_meaning_checks = {
            "disk_object_valid": disk_val.get("valid") is True,
            "disk_final_trust_verdict_pass": disk_ev_obj.get("final_trust_verdict") == "PASS",
            "disk_execution_id_matches": disk_ev_obj.get("execution_id") == execution_id,
            "disk_approval_record_id_matches": disk_ev_obj.get("approval_record_id") == approval_record_id,
            "disk_approval_sha256_matches": disk_ev_obj.get("approval_sha256") == approval_sha256,
            "disk_candidate_id_matches": disk_ev_obj.get("candidate_id") == candidate_id,
            "disk_command_pin_matches": disk_ev_obj.get("command_pin_sha256") == anchor_pin_sha,
            "disk_synthetic_only": disk_ev_obj.get("synthetic_test_only") is True,
            "disk_real_execution_claimed_false": disk_ev_obj.get("real_execution_claimed") is False,
            "disk_result_integrity_ok": isinstance(disk_ev_obj.get("result"), dict)
                                        and disk_ev_obj["result"].get("integrity_ok") is True,
        }
        if not all(disk_meaning_checks.values()):
            bad = [k for k, v in disk_meaning_checks.items() if v is not True]
            return _terminal_block(ledger, execution_id, f"EVIDENCE_DISK_OBJECT_SEMANTIC_VALIDATION_FAILED:{bad}",
                                   "evidence_disk_semantic", summary,
                                   [f"EVIDENCE_DISK_OBJECT_SEMANTIC_VALIDATION_FAILED:{bad}"])
        summary["evidence"] = {
            "path": ev_path, "sha256": disk_sha, "bytes": len(disk_bytes),
            "generated_sha256": ev_generated_sha, "disk_readback_sha256": disk_sha,
            "generated_bytes_equal_disk_bytes": True, "disk_object_revalidated": True,
            "disk_meaning_checks": disk_meaning_checks,
            "final_trust_verdict": disk_ev_obj.get("final_trust_verdict"),
            "collector_source": disk_ev_obj.get("collector_source"),
            "synthetic_test_only": disk_ev_obj.get("synthetic_test_only"),
        }

        # ---- 6e. ledger records the disk evidence hash (same content) ----
        try:
            rec_ev = proxied.record_evidence(execution_id, ev_path, disk_sha, "SEALED_SYNTHETIC_EVIDENCE")
        except Exception as exc:
            rec_ev = {"recorded": False, "reason": f"RECORD_EVIDENCE_EXCEPTION:{type(exc).__name__}:{exc}"}
        if not (isinstance(rec_ev, dict) and rec_ev.get("recorded") is True):
            return _terminal_block(ledger, execution_id, f"EVIDENCE_RECORD_FAILED:{rec_ev.get('reason') if isinstance(rec_ev, dict) else rec_ev}",
                                   "evidence_record", summary,
                                   [f"EVIDENCE_RECORD_FAILED:{rec_ev.get('reason') if isinstance(rec_ev, dict) else rec_ev}"])

        # ---- 7. independent comparison using the DISK evidence object and re-read files ----
        try:
            dump = ledger.get(execution_id)
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"LEDGER_LOOKUP_FAILED_FOR_COMPARISON:{type(exc).__name__}",
                                   "independent_comparison", summary, ["LEDGER_LOOKUP_FAILED_FOR_COMPARISON"])
        if not isinstance(dump, dict) or not isinstance(dump.get("execution"), dict):
            return _terminal_block(ledger, execution_id, "EXECUTION_ROW_MISSING_FOR_COMPARISON",
                                   "independent_comparison", summary, ["EXECUTION_ROW_MISSING_FOR_COMPARISON"])
        ex_row = dump["execution"]
        try:
            re_ev_bytes = Path(ev_path).read_bytes()
            re_res_bytes = Path(result_slot).read_bytes()
            re_read_error = None
        except Exception as exc:
            re_ev_bytes = re_res_bytes = None
            re_read_error = f"{type(exc).__name__}:{exc}"
        if re_read_error is not None:
            return _terminal_block(ledger, execution_id, f"FILE_REREAD_FAILED:{re_read_error}",
                                   "independent_comparison", summary, ["FILE_REREAD_FAILED"])
        re_ev_sha = _sha256_bytes(re_ev_bytes)
        re_res_sha = _sha256_bytes(re_res_bytes)
        comparison = {
            "evidence_generated_bytes_equal_to_disk": (re_ev_bytes == ev_bytes),
            "evidence_disk_sha_matches_ledger": (re_ev_sha == ex_row.get("evidence_sha256")),
            "evidence_disk_sha_matches_ledger_command_pin": (ex_row.get("command_pin_sha256") == anchor_pin_sha),
            "evidence_disk_object_execution_id_matches_ledger": (disk_ev_obj.get("execution_id") == ex_row.get("execution_id") == execution_id),
            "evidence_disk_object_approval_sha_matches_ledger": (disk_ev_obj.get("approval_sha256") == ex_row.get("approval_sha256") == approval_sha256),
            "result_file_sha_matches_ledger": (re_res_sha == ex_row.get("result_sha256")),
            "result_file_sha_matches_disk_evidence": (disk_ev_obj.get("result") == result_obj
                                                      and re_res_bytes == result_bytes),
            "receipt_exit_matches_child_exit": (isinstance(receipt, dict)
                                                and receipt.get("claimed_exit_code") == run.get("exit_code")),
            "evidence_result_sha_consistent": (isinstance(disk_ev_obj.get("result"), dict)
                                               and disk_ev_obj["result"].get("integrity_ok") is True),
            "evidence_approval_record_id_consistent": (disk_ev_obj.get("approval_record_id") == approval_record_id),
            "evidence_candidate_id_consistent": (disk_ev_obj.get("candidate_id") == candidate_id),
        }
        comparison["collector_source"] = disk_ev_obj.get("collector_source")
        comparison["all_match"] = all(v is True for k, v in comparison.items() if k != "collector_source")
        if not comparison["all_match"]:
            return _terminal_block(ledger, execution_id, "INDEPENDENT_COMPARISON_FAILED",
                                   "independent_comparison", summary, ["INDEPENDENT_COMPARISON_FAILED"])

        # ---- 8. seal receipt (exclusive create + read-back), then sealed event (explicit) ----
        sealed_path = boundary.output_root + "/evidence/sealed-receipt.json"
        if os.path.lexists(sealed_path):
            return _terminal_block(ledger, execution_id, "SEALED_RECEIPT_PATH_COLLISION_REFUSED",
                                   "sealed_receipt", summary, ["SEALED_RECEIPT_PATH_ALREADY_EXISTS"])
        sealed_obj = {
            "record_type": "IAAS_BRIDGE_R8_1_SYNTHETIC_SEALED_RECEIPT",
            "schema": "reb.r5.sealed-receipt.1",
            "execution_id": execution_id, "approval_record_id": approval_record_id,
            "approval_sha256": approval_sha256, "candidate_id": candidate_id,
            "command_pin_sha256": anchor_pin_sha,
            "pre_a_evidence_sha256": phase_pre_a_sha,
            "evidence_path": ev_path, "evidence_sha256": disk_sha, "evidence_bytes": len(disk_bytes),
            "result_path": result_slot, "result_sha256": result_sha, "result_bytes": len(result_bytes),
            "disk_evidence_revalidated": True, "generated_equals_disk_bytes": True,
            "independent_comparison": comparison,
            "synthetic_only": True, "real_execution": False, "approval_issued": False,
        }
        sealed_bytes = (json.dumps(sealed_obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        sealed_sha = _sha256_bytes(sealed_bytes)
        try:
            seal_creation = fb.safe_create_bytes_exclusive(sealed_path, sealed_bytes)
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"SEALED_RECEIPT_WRITE_FAILED:{type(exc).__name__}:{exc}",
                                   "sealed_receipt", summary, ["SEALED_RECEIPT_WRITE_FAILED"])
        if not (seal_creation.get("ok") is True and seal_creation.get("readback_bytes_equal") is True
                and seal_creation.get("readback_sha256") == sealed_sha):
            return _terminal_block(ledger, execution_id, "SEALED_RECEIPT_WRITE_NOT_CONFIRMED",
                                   "sealed_receipt", summary, ["SEALED_RECEIPT_WRITE_NOT_CONFIRMED"])
        try:
            seal_event = proxied.record_event(execution_id, "EVIDENCE_SEALED",
                                              {**comparison, "sealed_receipt_sha256": sealed_sha,
                                               "sealed_receipt_path": sealed_path})
        except Exception as exc:
            seal_event = {"recorded": False, "reason": f"SEAL_EVENT_EXCEPTION:{type(exc).__name__}:{exc}"}
        if not (isinstance(seal_event, dict) and seal_event.get("recorded") is True):
            return _terminal_block(ledger, execution_id,
                                   f"EVIDENCE_SEALED_EVENT_RECORD_FAILED:{seal_event.get('reason') if isinstance(seal_event, dict) else seal_event}",
                                   "sealed_event", summary, ["EVIDENCE_SEALED_EVENT_RECORD_FAILED_COMPLETION_REFUSED"])

        # ---- 9. VERIFIED (REB3-N04: COMPLETED is NOT written yet) ----
        try:
            proxied.mark_verified(execution_id, result_sha)
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"VERIFIED_TRANSITION_FAILED:{type(exc).__name__}:{exc}",
                                   "ledger_mark_verified", summary, ["VERIFIED_TRANSITION_FAILED"])
        try:
            st_after_verify = ledger.get(execution_id)["execution"]["state"]
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"LEDGER_STATE_READ_FAILED_AFTER_VERIFY:{type(exc).__name__}",
                                   "ledger_mark_verified", summary, ["VERIFIED_STATE_NOT_CONFIRMED"])
        if st_after_verify != "VERIFIED":
            return _terminal_block(ledger, execution_id, f"VERIFIED_STATE_NOT_OBSERVED:{st_after_verify}",
                                   "ledger_mark_verified", summary, [f"VERIFIED_STATE_NOT_OBSERVED:{st_after_verify}"])

        # ---- 9b. REB3-N04: final verification BEFORE the COMPLETED transition ----
        if fault == FAULT_FINAL_RESULT_TAMPER:
            with open(result_slot, "ab") as _fh:
                _fh.write(b" ")
        elif fault == FAULT_FINAL_SEALED_TAMPER:
            with open(sealed_path, "ab") as _fh:
                _fh.write(b" ")
        elif fault == FAULT_FINAL_EVIDENCE_TAMPER:
            with open(ev_path, "ab") as _fh:
                _fh.write(b" ")

        def _rehash_final_files() -> dict[str, Any]:
            out: dict[str, Any] = {"evidence_sha256": None, "result_sha256": None,
                                   "sealed_receipt_sha256": None, "error": None}
            try:
                out["evidence_sha256"] = _sha256_bytes(Path(ev_path).read_bytes())
                out["result_sha256"] = _sha256_bytes(Path(result_slot).read_bytes())
                out["sealed_receipt_sha256"] = _sha256_bytes(Path(sealed_path).read_bytes())
            except Exception as exc:
                out["error"] = f"{type(exc).__name__}:{exc}"
            return out

        try:
            integ_pre = ledger.verify_integrity()
        except Exception as exc:
            integ_pre = {"ok": False, "issues": [f"INTEGRITY_VERIFY_EXCEPTION:{type(exc).__name__}:{exc}"]}
        try:
            pre_dump = proxied.get(execution_id)
            pre_read_ok = True
            pre_read_error = None
        except Exception as exc:
            pre_dump = None
            pre_read_ok = False
            pre_read_error = f"{type(exc).__name__}:{exc}"
        pre_disk = _rehash_final_files()
        pre_ex = (pre_dump or {}).get("execution", {}) if isinstance(pre_dump, dict) else {}
        pre_checks: dict[str, Any] = {
            "pre_ledger_read_ok": pre_read_ok,
            "pre_ledger_state_verified": pre_ex.get("state") == "VERIFIED",
            "pre_ledger_integrity_ok": integ_pre.get("ok") is True,
            "pre_evidence_file_matches_ledger": pre_disk["evidence_sha256"] == pre_ex.get("evidence_sha256") == disk_sha,
            "pre_result_file_matches_ledger": pre_disk["result_sha256"] == pre_ex.get("result_sha256") == result_sha,
            "pre_sealed_receipt_file_matches": pre_disk["sealed_receipt_sha256"] == sealed_sha,
            "pre_verified_result_sha_matches": pre_ex.get("verified_result_sha256") == result_sha,
            "pre_ledger_command_pin_matches": pre_ex.get("command_pin_sha256") == anchor_pin_sha,
            "pre_ledger_approval_sha_matches": pre_ex.get("approval_sha256") == approval_sha256,
            "pre_ledger_approval_record_id_matches": pre_ex.get("approval_record_id") == approval_record_id,
            "pre_ledger_candidate_id_matches": pre_ex.get("candidate_id") == candidate_id,
        }
        pre_confirmed = all(v is True for v in pre_checks.values())
        summary["comparison"] = comparison
        summary["sealed_receipt"] = {"path": sealed_path, "sha256": sealed_sha, "bytes": len(sealed_bytes),
                                     "readback_confirmed": True}
        summary["pre_completion_verification"] = {"checks": pre_checks, "confirmed": pre_confirmed,
                                                   "ledger_integrity": integ_pre,
                                                   "pre_read_error": pre_read_error,
                                                   "disk_hashes": pre_disk}
        if not pre_confirmed:
            failed_pre = [k for k, v in pre_checks.items() if v is not True]
            try:
                ledger.record_event(execution_id, "FINAL_VERIFICATION_FAILED",
                                    {"phase": "PRE_COMPLETED_TRANSITION", "failed_checks": failed_pre,
                                     "pre_read_error": pre_read_error, "disk_hashes": pre_disk})
            except Exception:
                pass
            summary["stage_failed"] = "final_pre_verification"
            summary["pre_completion_verification_confirmed"] = False
            summary["final_acceptance_created"] = False
            summary["completion_state_unconfirmed"] = True
            summary["completed"] = False
            summary["blocking_reasons"] = ["FINAL_PRE_COMPLETION_VERIFICATION_FAILED:" + ",".join(failed_pre)]
            _refresh_final(ledger, execution_id, summary)
            try:
                summary["recover_result"] = ledger.recover(execution_id)
            except Exception as exc:
                summary["recover_result"] = {"action": "RECOVER_FAILED", "error": f"{type(exc).__name__}:{exc}"}
            return summary

        # ---- 9c. COMPLETED transition (only after final pre-verification passed) ----
        try:
            proxied.complete(execution_id, result_path=result_slot, result_sha256=result_sha,
                             sealed_receipt_path=sealed_path, sealed_receipt_sha256=sealed_sha)
        except Exception as exc:
            return _terminal_block(ledger, execution_id, f"EXECUTION_COMPLETE_FAILED:{type(exc).__name__}:{exc}",
                                   "ledger_complete", summary, ["EXECUTION_COMPLETE_FAILED"])

        # ---- 9c-2. REB4-N03: simulated process stop right after the COMPLETED commit ----
        # (test-only fault: the transaction is committed, then the process stops before the
        #  final re-read / confirmation — nothing else is written.)
        if fault == FAULT_CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY:
            summary["completed_ledger_state_persisted"] = True
            summary["simulated_process_stop"] = "AFTER_COMPLETED_COMMIT_BEFORE_FINAL_VERIFICATION"
            raise SimulatedProcessStop("SIMULATED_STOP_AFTER_COMPLETED_COMMIT")
        if fault == FAULT_FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL:
            with open(result_slot, "ab") as _fh:
                _fh.write(b" ")

        # ---- 9d. post-transition final re-read + re-verification (reopen on failure) ----
        try:
            integ = ledger.verify_integrity()
        except Exception as exc:
            integ = {"ok": False, "issues": [f"INTEGRITY_VERIFY_EXCEPTION:{type(exc).__name__}:{exc}"]}
        try:
            final_dump = proxied.get(execution_id)   # fault-injectable final ledger read
            final_read_confirmed = True
            final_read_error = None
        except Exception as exc:
            final_dump = None
            final_read_confirmed = False
            final_read_error = f"{type(exc).__name__}:{exc}"
        summary["ledger_integrity"] = integ
        if not final_read_confirmed:
            reopen = None
            try:
                reopen = proxied.reopen_final_acceptance(execution_id,
                                                         "FINAL_LEDGER_READ_FAILED_AFTER_COMPLETE")
            except Exception as exc:
                reopen = {"reopened": False, "error": f"{type(exc).__name__}:{exc}"}
            summary["final_acceptance_reopened"] = reopen
            summary["stage_failed"] = "final_ledger_read"
            summary["final_read_confirmed"] = False
            summary["final_read_error"] = final_read_error
            summary["completion_state_unconfirmed"] = True
            summary["final_acceptance_confirmed"] = False
            summary["final_acceptance_confirmation_recorded"] = False
            summary["final_acceptance_transaction_committed"] = False
            summary["completed"] = False
            summary["blocking_reasons"] = ["FINAL_LEDGER_STATE_UNCONFIRMED"]
            _refresh_final(ledger, execution_id, summary)
            try:
                summary["recover_result"] = ledger.recover(execution_id)
            except Exception as exc:
                summary["recover_result"] = {"action": "RECOVER_FAILED", "error": f"{type(exc).__name__}:{exc}"}
            return summary
        summary["ledger_states"] = [t["to_state"] for t in final_dump["transitions"]]
        summary["final_state"] = final_dump["execution"]["state"]
        summary["ledger_events"] = [e["event_type"] for e in final_dump["events"]]
        summary["ledger_transitions"] = [{"from": t["from_state"], "to": t["to_state"], "reason": t["reason"]}
                                         for t in final_dump["transitions"]]
        final_disk = _rehash_final_files()
        final_confirmed = (
            final_dump["execution"]["state"] == "COMPLETED"
            and integ.get("ok") is True
            and final_disk["evidence_sha256"] == final_dump["execution"].get("evidence_sha256") == disk_sha
            and final_disk["result_sha256"] == final_dump["execution"].get("result_sha256") == result_sha
            and final_disk["sealed_receipt_sha256"] == sealed_sha
            and final_dump["execution"].get("command_pin_sha256") == anchor_pin_sha
            and final_dump["execution"].get("approval_sha256") == approval_sha256
        )
        summary["final_read_confirmed"] = True
        if not final_confirmed:
            reopen = None
            try:
                reopen = proxied.reopen_final_acceptance(execution_id,
                                                         "FINAL_COMPLETION_CONSISTENCY_FAILED_AFTER_COMPLETE")
            except Exception as exc:
                reopen = {"reopened": False, "error": f"{type(exc).__name__}:{exc}"}
            summary["final_acceptance_reopened"] = reopen
            summary["completion_state_unconfirmed"] = True
            summary["final_acceptance_confirmed"] = False
            summary["final_acceptance_confirmation_recorded"] = False
            summary["final_acceptance_transaction_committed"] = False
            summary["completed"] = False
            summary["stage_failed"] = "final_consistency"
            summary["blocking_reasons"] = ["FINAL_COMPLETION_CONSISTENCY_FAILED"]
            _refresh_final(ledger, execution_id, summary)
            try:
                summary["recover_result"] = ledger.recover(execution_id)
            except Exception as exc:
                summary["recover_result"] = {"action": "RECOVER_FAILED", "error": f"{type(exc).__name__}:{exc}"}
            return summary

        # ---- 9e. REB4-N03 (Option B): durable FINAL_ACCEPTANCE_CONFIRMED record ----
        # The COMPLETED row alone is NOT acceptance: a separate persistent confirmation record
        # (append-only final_acceptance row + FINAL_ACCEPTANCE_CONFIRMED event, one transaction)
        # must be written.  If this record fails, final acceptance stays unconfirmed (reopen is
        # attempted; whether or not it succeeds, recover() never treats the row as accepted).
        confirm_res: dict[str, Any]
        try:
            confirm_res = proxied.confirm_final_acceptance(
                execution_id, evidence_sha256=disk_sha, result_sha256=result_sha,
                sealed_receipt_sha256=sealed_sha, command_pin_sha256=anchor_pin_sha,
                approval_sha256=approval_sha256)
            if not isinstance(confirm_res, dict):
                confirm_res = {"confirmed": False, "reason": f"CONFIRM_RESULT_NOT_OBJECT:{type(confirm_res).__name__}"}
        except Exception as exc:
            confirm_res = {"confirmed": False, "error": f"{type(exc).__name__}:{exc}"}
        summary["final_acceptance_confirmation_result"] = confirm_res
        if confirm_res.get("confirmed") is not True:
            reopen = None
            try:
                reopen = proxied.reopen_final_acceptance(execution_id,
                                                         "FINAL_ACCEPTANCE_CONFIRMATION_RECORD_FAILED")
            except Exception as exc:
                reopen = {"reopened": False, "error": f"{type(exc).__name__}:{exc}"}
            summary["final_acceptance_reopened"] = reopen
            summary["stage_failed"] = "final_acceptance_confirmation"
            summary["completion_state_unconfirmed"] = True
            summary["final_acceptance_confirmed"] = False
            summary["final_acceptance_confirmation_recorded"] = False
            summary["final_acceptance_transaction_committed"] = False
            summary["completed"] = False
            summary["completed_ledger_state_persisted"] = True
            summary["blocking_reasons"] = ["FINAL_ACCEPTANCE_CONFIRMATION_RECORD_FAILED"]
            _refresh_final(ledger, execution_id, summary)
            try:
                summary["recover_result"] = ledger.recover(execution_id)
            except Exception as exc:
                summary["recover_result"] = {"action": "RECOVER_FAILED", "error": f"{type(exc).__name__}:{exc}"}
            return summary
        summary["final_acceptance_confirmation_recorded"] = True
        summary["final_acceptance_transaction_committed"] = True
        summary["final_acceptance_record"] = confirm_res.get("record")
        # REB6-N03: commit success, read success, content verification success and current audit
        # acceptance are SEPARATE.  A normal return from the ledger read is NOT verification:
        # POST_COMMIT_REREAD_VERIFIED requires final_acceptance_state.confirmed == True AND all
        # checks passed AND no mismatch_reasons.  Otherwise the explicit mismatch/absent/unconfirmed
        # state is reported and final_acceptance_confirmed is NOT promoted.
        evaluated_post: dict[str, Any] = {}
        post_state = POST_COMMIT_REREAD_UNCONFIRMED
        content_verified = False
        try:
            if fault == FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL:
                raise RuntimeError("INJECTED_POST_CONFIRM_LEDGER_READ_FAILURE")
            post_dump = proxied.get(execution_id)   # REB8-N01: independently read dump (fault-injectable row)
            if isinstance(post_dump, dict):
                summary["ledger_events"] = [e["event_type"] for e in (post_dump.get("events") or [])]
                summary["final_state"] = (post_dump.get("execution") or {}).get("state")
                _sep_row = post_dump.get("final_acceptance")
                _sep_state = ("SEPARATE_ROW_PRESENT" if isinstance(_sep_row, dict)
                              else ("SEPARATE_ROW_ABSENT" if _sep_row is None else "SEPARATE_ROW_FORMAT_ERROR"))
                _post_exec_state = (post_dump.get("execution") or {}).get("state")
            else:
                # REB8-N01: the whole separate lookup is unavailable — no dump to compare.
                summary["post_commit_dump_unavailable"] = True
                summary["ledger_events"] = []
                summary["final_state"] = None
                _sep_row = None
                _sep_state = "SEPARATE_LOOKUP_UNAVAILABLE"
                _post_exec_state = None
            # read through the (fault-injectable) proxy; in normal runs it delegates to the ledger
            post_fa_state = proxied.final_acceptance_state(execution_id)
            summary["final_acceptance_post_state"] = post_fa_state
            ev_present = bool(
                "FINAL_ACCEPTANCE_CONFIRMED" in summary["ledger_events"]
                and isinstance(_sep_row, dict))
            # REB8-N01: acceptance contract — the separately read confirmation row is MANDATORY
            # (SEPARATE_RECORD_REQUIRED_MISSING when absent), an object with every field equal to
            # the evaluated record, plus execution state and execution_id binding of the post dump.
            evaluated_post = evaluate_final_acceptance_post_state(
                post_fa_state,
                execution_state=_post_exec_state,
                separate_record=_sep_row,
                execution_id=execution_id,
                separate_lookup_state=_sep_state)
            summary["final_acceptance_post_read_evaluation"] = evaluated_post
            content_verified = bool(ev_present and evaluated_post.get("verified") is True)
            summary["final_acceptance_event_present"] = bool(
                ev_present and isinstance(post_fa_state, dict)
                and post_fa_state.get("confirmed") is True
                and evaluated_post.get("verified") is True)
            if content_verified:
                post_state = POST_COMMIT_REREAD_VERIFIED
            elif (not isinstance(post_fa_state, dict)) or post_fa_state.get("record_present") is False:
                post_state = POST_COMMIT_REREAD_RECORD_ABSENT
            else:
                post_state = POST_COMMIT_REREAD_MISMATCH
            summary["final_acceptance_post_reason"] = evaluated_post.get("reason")
            # REB7-N03: carry mismatch_reasons raw — a malformed non-list value is NOT normalized to [].
            summary["final_acceptance_mismatch_reasons"] = evaluated_post.get("mismatch_reasons")
            summary["final_acceptance_mismatch_reasons_is_list"] = bool(evaluated_post.get("mismatch_reasons_is_list"))
            summary["final_acceptance_evaluation_failures"] = list(evaluated_post.get("failures") or [])
        except Exception as exc:
            summary["post_confirm_ledger_read_error"] = f"{type(exc).__name__}:{exc}"
            summary["final_acceptance_event_present"] = False
            post_state = POST_COMMIT_REREAD_UNCONFIRMED
            content_verified = False
        summary["final_acceptance_post_commit_reread_verified"] = bool(content_verified)
        summary["final_acceptance_content_verified"] = bool(content_verified)
        summary["final_acceptance_post_read_state"] = post_state
        summary["completed"] = True
        if content_verified:
            summary["final_acceptance_confirmed"] = True
        else:
            # The committed transaction is preserved (final_acceptance_transaction_committed=True),
            # but current final audit acceptance is NOT granted from an unverified read.
            summary["final_acceptance_confirmed"] = False
            summary["final_acceptance_requires_independent_reverification"] = True
            summary["auto_rerun_allowed"] = False
            summary["approval_reuse_allowed"] = False
            if post_state == POST_COMMIT_REREAD_UNCONFIRMED:
                summary["blocking_reasons"] = ["FINAL_ACCEPTANCE_POST_COMMIT_REREAD_UNCONFIRMED"]
            elif post_state == POST_COMMIT_REREAD_RECORD_ABSENT:
                summary["blocking_reasons"] = ["FINAL_ACCEPTANCE_POST_COMMIT_REREAD_RECORD_ABSENT"]
            else:
                summary["blocking_reasons"] = ["FINAL_ACCEPTANCE_POST_COMMIT_REREAD_CONTENT_MISMATCH"]
        return summary
    finally:
        try:
            if ledger_override is None:
                ledger.close()
        except Exception:
            pass


def run_real_execution_request(*, request: dict[str, Any], env_pins: dict[str, Any],
                               approval_bytes: bytes | None = None, approval_path: str | None = None,
                               phase_state: dict[str, Any] | None = None,
                               authenticity_plugin: Any = None) -> dict[str, Any]:
    """REAL entry — permanently BLOCKED in this project (REAL_EXECUTION_LAYER_READY=False).

    It evaluates the approval contract (with the default real_execution_layer_ready=False,
    never overridden) to record WHY it is blocked, but it never creates a ledger, never
    forks and never executes anything.
    """
    ap = APPR.evaluate_real_approval(approval_path, approval_bytes=approval_bytes, request=request,
                                     env_pins=env_pins, phase_state=phase_state,
                                     authenticity_plugin=authenticity_plugin)
    reasons: list[str] = []
    if not REAL_EXECUTION_LAYER_READY:
        reasons.append("REAL_EXECUTION_LAYER_NOT_READY")
    if ap.get("decision") != APPR.DECISION_ALLOW_REAL_DISPATCH:
        reasons.append(f"APPROVAL_DECISION:{ap.get('decision')}")
        reasons.extend(list(ap.get("blocking_reasons") or [])[:10])
    return {
        "pipeline": PIPELINE_CONTRACT, "mode": "REAL", "execution_started": False,
        "child_spawned": False, "ledger_created": False, "execution_count": 0,
        "approval_report": {k: ap.get(k) for k in ("decision", "exit_code", "blocking_reasons",
                                                   "real_dispatch_allowed", "synthetic_validation_pass",
                                                   "production_contract_simulation_pass",
                                                   "test_only_authenticity", "production_ready_authenticity",
                                                   "hk_designated_authenticity",
                                                   "real_dispatch_blocking_reasons")},
        "blocking_reasons": list(dict.fromkeys(reasons)),
        "real_execution_performed": False, "synthetic_only": False, "approval_issued": False,
        "real_execution_layer_ready": REAL_EXECUTION_LAYER_READY,
    }
