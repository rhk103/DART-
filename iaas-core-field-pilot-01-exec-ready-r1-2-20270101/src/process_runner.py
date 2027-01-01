#!/usr/bin/env python3
"""R1.2 — 별도 OS 프로세스에서 합성 왕복(A)·실패 왕복(A)·사건 복구(B)·거부 계량 복구를 수행하는 CLI.

프로세스 A(`roundtrip` 또는 `roundtrip_fail`)가 합성 왕복을 수행하고 종료하면, 프로세스 B(`recover`
또는 `recover_state`)가 사건 ID와 저장소 경로만으로 디스크 파일에서 상태를 복원한다. 메모리 상태는
공유하지 않는다.

사용:
  python3 src/process_runner.py roundtrip <root> <case_id>
  python3 src/process_runner.py roundtrip_fail <root> <case_id> <first_record|rereview_evidence>
  python3 src/process_runner.py recover <root> <case_id> [approval_id]
  python3 src/process_runner.py recover_state <root> <case_id> [approval_id]

R1.2(R11-S03): `roundtrip_fail`은 실제 영속 저장 실패를 일으켜 미확정 결과가 공개되지 않음을
확인한 뒤 프로세스 A를 실패 종료(exit 1)시키고, 별도 프로세스 B(`recover`)가 불완전 상태를
정확히 판정하는지 실증한다.

외부 호출·네트워크 없음(오프라인 합성 전용).
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import budget_guard as bg  # noqa: E402
import common as c  # noqa: E402
import isolation  # noqa: E402
import synthetic_roundtrip as rt  # noqa: E402
from store import DurableStore  # noqa: E402

NOW = "2027-01-01T18:30:00+09:00"
FAILURE_MODES = ("first_record", "rereview_evidence")


class _FailFirstRecordStore(DurableStore):
    """프로세스 A 최초 확정 기록 영속 실패(합성 모의) — 파일을 쓰지 않고 실패를 돌려준다."""

    def first_record(self, case_id, record, *, recorded_at=None):
        return c.decision(
            False,
            ["SIMULATED_FIRST_RECORD_PERSISTENCE_FAILURE"],
            {"final_written": False, "evidence_written": False, "persistence_failed": True},
        )


class _FailRereviewEvidenceStore(DurableStore):
    """프로세스 A 재검토 증거 영속 실패(합성 모의) — REREVIEW_RECORD append만 실패한다."""

    def append_evidence(self, case_id, event):
        if isinstance(event, dict) and event.get("event") == "REREVIEW_RECORD":
            return c.decision(
                False,
                ["SIMULATED_REREVIEW_EVIDENCE_PERSISTENCE_FAILURE"],
                {"durability_unconfirmed": True},
            )
        return super().append_evidence(case_id, event)


def _cmd_roundtrip(root: str, case_id: str) -> int:
    trace = rt.run_roundtrip(root, case_id)
    out = {
        "command": "roundtrip",
        "pid": os.getpid(),
        "fresh_process": True,
        "case_id": case_id,
        "ok": "failed_at" not in trace,
        "failed_at": trace.get("failed_at"),
        "messages_count": trace.get("recovered", {}).get("messages_count"),
        "final_record_sha256": trace.get("final_record_sha256"),
        "evidence_seq_last": trace.get("evidence_seq_last"),
        "guard_state": trace.get("guard_state"),
        "guard_outcome_status": trace.get("guard_outcome_status"),
        "outcome_locked": trace.get("outcome_locked"),
        "additional_execution_allowed": trace.get("additional_execution_allowed"),
        "ledger_final": trace.get("ledger_final"),
        "inflight_output_observations": trace.get("inflight_output_observations"),
        "uncertain_transmissions": trace.get("uncertain_transmissions"),
    }
    print(json.dumps(out, ensure_ascii=False, sort_keys=True))
    return 0 if out["ok"] else 1


def _cmd_roundtrip_fail(root: str, case_id: str, failure_mode: str) -> int:
    """프로세스 A에서 실제 영속 저장 실패를 일으키는 합성 왕복 — 실패 종료가 정상 결과다."""
    if failure_mode == "first_record":
        store = _FailFirstRecordStore(root)
    elif failure_mode == "rereview_evidence":
        store = _FailRereviewEvidenceStore(root)
    else:
        print(json.dumps({"command": "roundtrip_fail", "ok": False, "reason_codes": ["UNKNOWN_FAILURE_MODE"]}))
        return 2
    trace = rt.run_roundtrip(root, case_id, store=store)
    store2 = DurableStore(root)
    mailbox = rt.LocalMailbox(root)
    msgs = mailbox.messages(case_id)
    kinds = [(m.get("payload") or {}).get("kind") for m in msgs if isinstance(m, dict)]
    out = {
        "command": "roundtrip_fail",
        "failure_mode": failure_mode,
        "pid": os.getpid(),
        "fresh_process": True,
        "case_id": case_id,
        "ok": "failed_at" not in trace,
        "failed_at": trace.get("failed_at"),
        "failure_reason_codes": _collect_failure_codes(trace.get("failure")),
        "failure_detail": trace.get("failure"),
        "messages_count": len(msgs),
        "message_kinds": kinds,
        "result_delivery_published": any(k == "result_delivery" for k in kinds),
        "rereview_delivery_published": any(k == "rereview_delivery" for k in kinds),
        "final_record_present": store2.has_final(case_id),
        "evidence_events": [e.get("event") for e in store2.read_evidence(case_id) if isinstance(e, dict)],
        "approval_consumed": store2.approval_consumed("APR-SYN-RT-01"),
        "guard_state": (store2.read_state(case_id) or {}).get("state"),
        "state_outcome_locked": (store2.read_state(case_id) or {}).get("outcome_locked"),
    }
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, default=str))
    # 실패 시나리오가 실제로 그 단계에서 멈췄을 때만 성공(exit 0)으로 보고한다.
    expected_stage = "COLLECTOR_FIRST_RECORD" if failure_mode == "first_record" else "COLLECTOR_EVIDENCE"
    return 0 if (not out["ok"] and out["failed_at"] == expected_stage) else 1


def _collect_failure_codes(failure) -> list:
    codes = []
    if isinstance(failure, dict):
        for r in failure.get("reason_codes") or []:
            if r not in codes:
                codes.append(r)
        for key in ("evidence",):
            sub = failure.get(key)
            if isinstance(sub, dict):
                for r in sub.get("reason_codes") or []:
                    if r not in codes:
                        codes.append(r)
    return codes


def _cmd_recover(root: str, case_id: str, approval_id: str = "APR-SYN-RT-01") -> int:
    rec = rt.recover_case(root, case_id)
    store = DurableStore(root)

    # 새 프로세스에서 금지 행위가 실제로 거부되는지 확인한다.
    mailbox = rt.LocalMailbox(root)
    messages = mailbox.messages(case_id)
    rewrite_attempt = {"decision": c.FAIL_CLOSED, "reason_codes": ["NO_MESSAGES"]}
    if messages:
        chain = isolation.validate_message_chain(messages, case_id)
        if chain["ok"]:
            rewrite_attempt = isolation.record_finalized_result(
                store, case_id, messages[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=messages
            )
    g = bg.BudgetGuard(rt.synthetic_contract(case_id, approval_id=approval_id), store=store, now=NOW)
    pf = g.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)
    reapproval_attempt = g.consume_approval(approval_id) if pf["ok"] else pf
    invocation_attempt = g.begin_invocation("INV-RECOVER-1")

    recovered_guard = bg.BudgetGuard.recover(rt.synthetic_contract(case_id, approval_id=approval_id), store, case_id, now=NOW)
    recovered_guard_state_before = recovered_guard.state
    recovered_guard_outcome_locked_before = recovered_guard.outcome_locked
    recovered_begin = recovered_guard.begin_invocation("INV-RECOVER-2")
    # R11-S02·S06: 종료·잠금 상태 객체의 재사전검사는 상태를 되돌릴 수 없어야 한다.
    recovered_preflight = recovered_guard.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)
    recovered_reapproval = recovered_guard.consume_approval(approval_id)
    recovered_resume = recovered_guard.begin_invocation("INV-RECOVER-3")

    out = {
        "command": "recover",
        "pid": os.getpid(),
        "fresh_process": True,
        "case_id": rec["case_id"],
        "messages_count": rec["messages_count"],
        "message_kinds": rec["message_kinds"],
        "result_delivery": rec["result_delivery"],
        "rereview_delivery": rec["rereview_delivery"],
        "chain_valid": rec["chain_valid"],
        "final_record_valid": rec["final_record_valid"],
        "final_record_sha256": rec["final_record_sha256"],
        "evidence_chain_valid": rec["evidence_chain_valid"],
        "evidence_events": rec["evidence_events"],
        "evidence_head_sha256": rec["evidence_head_sha256"],
        "expected_evidence_events": rec["expected_evidence_events"],
        "mailbox_expected_events": rec["mailbox_expected_events"],
        "state_expected_events": rec["state_expected_events"],
        "recovery_complete": rec["recovery_complete"],
        "recovery_reasons": rec["recovery_reasons"],
        "recovery_refused": rec["recovery_refused"],
        "recovery_refused_reasons": rec["recovery_refused_reasons"],
        "state_phase": rec["state_phase"],
        "approval_id": rec["approval_id"],
        "approval_consumed": rec["approval_consumed"],
        "unresolved": rec["unresolved"],
        "conclusion_preserved": rec["conclusion_preserved"],
        "status": rec["status"],
        "state_status": rec["state_status"],
        "guard_state": rec["guard_state"],
        "case_outcome_status": rec["case_outcome_status"],
        "outcome_locked": rec["outcome_locked"],
        "additional_execution_allowed": rec["additional_execution_allowed"],
        "task_counts": rec["task_counts"],
        "ledger": rec["ledger"],
        "tasks_started": rec["tasks_started"],
        "rejected_metering": rec["rejected_metering"],
        "uncertain_transmissions": rec["uncertain_transmissions"],
        "reconciliation": rec["reconciliation"],
        "approval_reconsumption_attempt": {
            "decision": reapproval_attempt.get("decision"),
            "reason_codes": reapproval_attempt.get("reason_codes"),
        },
        "post_recovery_invocation_attempt": {
            "decision": invocation_attempt.get("decision"),
            "reason_codes": invocation_attempt.get("reason_codes"),
        },
        "recovered_guard_state": recovered_guard_state_before,
        "recovered_guard_outcome_locked": recovered_guard_outcome_locked_before,
        "recovered_guard_state_after_preflight_attempt": recovered_guard.state,
        "recovered_guard_invocation_attempt": {
            "decision": recovered_begin.get("decision"),
            "reason_codes": recovered_begin.get("reason_codes"),
        },
        "recovered_guard_preflight_attempt": {
            "decision": recovered_preflight.get("decision"),
            "reason_codes": recovered_preflight.get("reason_codes"),
        },
        "recovered_guard_reapproval_attempt": {
            "decision": recovered_reapproval.get("decision"),
            "reason_codes": recovered_reapproval.get("reason_codes"),
        },
        "recovered_guard_resume_attempt": {
            "decision": recovered_resume.get("decision"),
            "reason_codes": recovered_resume.get("reason_codes"),
        },
        "recovered_from_state_flag": recovered_guard.recovered_from_state,
        "final_record_rewrite_attempt": {
            "decision": rewrite_attempt.get("decision"),
            "reason_codes": rewrite_attempt.get("reason_codes"),
        },
    }
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, default=str))
    return 0


def _cmd_recover_state(root: str, case_id: str, approval_id: str = "APR-SYN-01") -> int:
    store = DurableStore(root)
    ex = store.read_state_ex(case_id)
    g = bg.BudgetGuard.recover({"case_id": case_id, "approval_id": approval_id}, store, case_id, now=NOW)
    begin_attempt = g.begin_invocation("INV-RECOVER-STATE-1")
    out = {
        "command": "recover_state",
        "pid": os.getpid(),
        "fresh_process": True,
        "case_id": case_id,
        "state_status": ex["status"],
        "recovered_state_status": g.recovery_state_status,
        "recovered_from_state": g.recovered_from_state,
        "guard_state": g.state,
        "outcome_locked": g.outcome_locked,
        "case_outcome_status": g.case_outcome_status,
        "ledger": g.ledger,
        "rejected_metering": g.rejected_metering,
        "rejected_metering_count": len(g.rejected_metering),
        "uncertain_transmissions": g.uncertain_transmissions,
        "reconciliation": g.reconciliation,
        "approval_consumed": g.approval_consumed,
        "invocation_attempt_without_prerequisites": {
            "decision": begin_attempt.get("decision"),
            "reason_codes": begin_attempt.get("reason_codes"),
        },
        "state_raw_status": (ex.get("state") or {}).get("state") if isinstance(ex.get("state"), dict) else None,
    }
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, default=str))
    return 0


def main(argv) -> int:
    if len(argv) < 4:
        print(
            __doc__
            or "usage: process_runner.py <roundtrip|roundtrip_fail|recover|recover_state> <root> <case_id> [arg]",
            file=sys.stderr,
        )
        return 2
    cmd, root, case_id = argv[1], argv[2], argv[3]
    arg = argv[4] if len(argv) > 4 else None
    if cmd == "roundtrip":
        return _cmd_roundtrip(root, case_id)
    if cmd == "roundtrip_fail":
        if not arg:
            print("usage: process_runner.py roundtrip_fail <root> <case_id> <first_record|rereview_evidence>", file=sys.stderr)
            return 2
        return _cmd_roundtrip_fail(root, case_id, arg)
    if cmd == "recover":
        return _cmd_recover(root, case_id, arg or "APR-SYN-RT-01")
    if cmd == "recover_state":
        return _cmd_recover_state(root, case_id, arg or "APR-SYN-01")
    print("unknown command", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
