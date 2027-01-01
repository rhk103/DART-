"""B-10 / B-11 — 오프라인 합성 무중계 왕복 및 사건 복구 (외부 호출 0회).

HK 수동 중계 없이 PICKLE → 독립 합성 감사자 → 제한 수집기 → PICKLE → 반론 →
감사자 재검토 → 수집기 추가 기록 → 프로세스 종료 → 사건 ID만으로 복구 흐름을
로컬 파일 저장소만으로 수행한다. 실제 외부 AI·네트워크·운영 VM은 호출하지 않는다.

HK 중계 금지: 메일박스는 저장소가 HK 역할의 송·수신을 거부한다(`HK_RELAY_FORBIDDEN`).
"""
from __future__ import annotations

import copy
import fcntl
import json
import os

import common as c
import input_pin
import isolation
from budget_guard import BudgetGuard, OutcomeTracker, transition_case_state
from store import DurableStore, _case_key, _fsync_dir

SYNTHETIC_CONTRACT_BASE = {
    "additional_charge_ceiling_microusd": 0,
    "max_cases": 1,
    "max_initial_audit_tasks": 1,
    "max_auditor_review_tasks": 1,
    "max_developer_responses": 1,
    "max_recovery_checks": 1,
    "max_second_line_reviews": 1,
    "automatic_retries": 0,
    "max_model_service_requests": 5,
    "max_total_usage": 200_000,
    "max_total_usage_unit": "business_total_usage",
    "auxiliary_uncached_input_limit": 200_000,
    "auxiliary_uncached_input_unit": "uncached_input_tokens",
    "max_elapsed_seconds": 1_300,
    "max_output_volume": 200_000,
    "approval_valid_from": "2027-01-01T18:00:00+09:00",
    "approval_valid_until": "2027-01-01T19:00:00+09:00",
    "enforcement": {
        "pre_run_charge_block_enforced": True,
        "hard_elapsed_termination_enforced": True,
        "output_cap_enforced": True,
        "usage_metering_verified": True,
        "single_use_approval_enforced": True,
    },
}

SYNTHETIC_ACCOUNT_STATE = {
    "business_remaining_usage": 250_000,
    "business_remaining_usage_unit": "business_total_usage",
    "business_additional_cost_control": "ENFORCED_ZERO_CHARGE_STOP",
    "actual_billing_microusd": None,
    "concurrent_account_usage": "NONE",
    "usage_attribution_verified": True,
}

SYNTHETIC_FILES = {
    "input/alpha.txt": b"synthetic input alpha - offline only\n",
    "input/beta.txt": b"synthetic input beta - offline only\n",
}
SYNTHETIC_INSTRUCTION = "SYNTHETIC AUDIT INSTRUCTION v1 - offline only; no real data."


def synthetic_contract(case_id: str, approval_id: str = "APR-SYN-RT-01") -> dict:
    ct = copy.deepcopy(SYNTHETIC_CONTRACT_BASE)
    ct["approval_id"] = approval_id
    ct["case_id"] = case_id
    return ct


def synthetic_usage(**over) -> dict:
    u = {
        "metered_requests": 1,
        "total_input_tokens": 50_000,
        "cached_input_tokens": 40_000,
        "output_tokens": 500,
        "elapsed_seconds": 60,
        "output_bytes": 2_000,
        "business_total_usage": 10_000,
    }
    u.update(over)
    return u


class LocalMailbox:
    """로컬 파일 기반 합성 메일박스. HK 중계 역할을 거부한다."""

    def __init__(self, root: str):
        self.dir = os.path.join(os.path.abspath(root), "mailbox")
        os.makedirs(self.dir, exist_ok=True)
        self.hk_relay_attempts = 0
        self.hk_relay_rejections = 0

    def path(self, case_id: str) -> str:
        return os.path.join(self.dir, _case_key(case_id) + ".jsonl")

    def messages(self, case_id: str) -> list:
        p = self.path(case_id)
        out = []
        if not os.path.isfile(p):
            return out
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def send(self, message: dict) -> dict:
        if not isinstance(message, dict):
            return c.decision(False, ["MESSAGE_INVALID"])
        if message.get("sender_role") == "HK" or message.get("receiver_role") == "HK":
            self.hk_relay_attempts += 1
            self.hk_relay_rejections += 1
            return c.decision(False, ["HK_RELAY_FORBIDDEN"])
        case_id = message.get("case_id")
        if not isinstance(case_id, str) or not case_id:
            return c.decision(False, ["CASE_ID_MISSING"])
        lock_path = os.path.join(self.dir, ".mailbox.lock")
        with open(lock_path, "a+", encoding="utf-8") as lock_fh:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
            try:
                existing = self.messages(case_id)
                candidate = existing + [copy.deepcopy(message)]
                check = isolation.validate_message_chain(candidate, case_id)
                if not check["ok"]:
                    return c.decision(False, c.merge_reasons(["MESSAGE_CHAIN_REJECTED"], check["reason_codes"]))
                line = json.dumps(message, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                fd = os.open(self.path(case_id), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                try:
                    os.write(fd, line.encode("utf-8"))
                    os.fsync(fd)
                finally:
                    os.close(fd)
                _fsync_dir(self.dir)
                return c.decision(True, [], {"message_id": message.get("message_id"), "sequence": message.get("sequence")})
            finally:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def _mk_message(case_id, seq, mid, parent, payload, *, state="RECEIVED"):
    return isolation.make_message(
        case_id=case_id,
        sequence=seq,
        message_id=mid,
        parent_message_id=parent,
        payload=payload,
        created_at=f"2027-01-01T18:31:{seq:02d}+09:00",
        received_at=f"2027-01-01T18:31:{seq + 1:02d}+09:00",
        processing_state=state,
    )


def run_roundtrip(root: str, case_id: str = "CASE-SYN-RT-01", *, files=None, instruction=None, tamper_files_before_request=None, approval_id: str = "APR-SYN-RT-01") -> dict:
    """합성 무중계 왕복 전체를 실행하고 trace를 반환한다."""
    files = dict(files or SYNTHETIC_FILES)
    instruction = instruction if instruction is not None else SYNTHETIC_INSTRUCTION
    store = DurableStore(root)
    mailbox = LocalMailbox(root)
    contract = synthetic_contract(case_id, approval_id=approval_id)
    now = "2027-01-01T18:30:00+09:00"
    trace = {
        "schema": "iaas.synthetic_roundtrip_trace.1",
        "case_id": case_id,
        "scope": "OFFLINE_SYNTHETIC_NO_NETWORK_NO_HK_RELAY",
        "steps": [],
        "hk_relay_count": 0,
        "external_transmission_count": 0,
        "network_calls": 0,
        "synthetic_only": True,
    }
    steps = trace["steps"]

    # 1) 승인된 합성 입력·지시문 고정 (B-03)
    manifest = input_pin.build_input_manifest(case_id, files, instruction)
    pin_check = input_pin.verify_input_pin(manifest, files, instruction, expected_case_id=case_id)
    if not pin_check["ok"]:
        trace["failed_at"] = "INPUT_PIN"
        trace["failure"] = pin_check
        return trace
    steps.append({"step": "INPUT_PIN", "decision": pin_check["decision"], "pin_sha256": manifest["pin_sha256"], "manifest_sha256": manifest["manifest_sha256"]})

    # 3) PICKLE 요청 생성 (PICKLE→AUDITOR) — 요청 직전 고정 입력 재검증
    if tamper_files_before_request:
        files.update(tamper_files_before_request)
    request_pin_check = input_pin.verify_input_pin(manifest, files, instruction, expected_case_id=case_id)
    if not request_pin_check["ok"]:
        trace["failed_at"] = "INPUT_PIN_AT_REQUEST"
        trace["failure"] = request_pin_check
        return trace

    # 2) PICKLE: 사전검사 → 승인 소비 → 사건 → 업무 단계
    guard = BudgetGuard(contract, store=store, now=now)
    pf = guard.run_preflight(SYNTHETIC_ACCOUNT_STATE)
    if not pf["ok"]:
        trace["failed_at"] = "PREFLIGHT"
        trace["failure"] = pf
        return trace
    ap = guard.consume_approval(contract["approval_id"])
    if not ap["ok"]:
        trace["failed_at"] = "APPROVAL"
        trace["failure"] = ap
        return trace
    sc = guard.start_case(case_id)
    st = guard.start_task(case_id, "initial_audit")
    if not (sc["ok"] and st["ok"]):
        trace["failed_at"] = "CASE_TASK_START"
        trace["failure"] = {"case": sc, "task": st}
        return trace
    steps.append({"step": "PICKLE_PREFLIGHT_APPROVAL_CASE_TASK", "decision": c.PASS, "approval_id": contract["approval_id"], "task": "initial_audit"})

    # 3) PICKLE 요청 생성 (PICKLE→AUDITOR)
    request_payload = {
        "kind": "audit_request",
        "case_id": case_id,
        "request_id": "REQ-SYN-RT-01",
        "input_pin_sha256": manifest["pin_sha256"],
        "input_manifest_sha256": manifest["manifest_sha256"],
        "instruction_sha256": manifest["instruction_sha256"],
    }
    msg1 = _mk_message(case_id, 1, "MSG-RT-0001", None, request_payload)
    s1 = mailbox.send(msg1)
    if not s1["ok"]:
        trace["failed_at"] = "REQUEST_SEND"
        trace["failure"] = s1
        return trace
    inv1 = guard.begin_invocation("INV-RT-1")
    end1 = guard.end_invocation("INV-RT-1", synthetic_usage(metered_requests=1, business_total_usage=10_000))
    guard.end_task("initial_audit")
    steps.append({"step": "PICKLE_REQUEST_CREATED", "message_id": "MSG-RT-0001", "invocation_ok": inv1["ok"] and end1["ok"], "relay": False})

    # 4) 독립 합성 감사자: 요청 수신·핀 대조·감사 결과 생성 (AUDITOR→COLLECTOR)
    msgs = mailbox.messages(case_id)
    chain_r = isolation.validate_message_chain(msgs, case_id)
    req = msgs[0]["payload"]
    bind = input_pin.check_pin_binding(
        manifest,
        expected_pin_sha256=req["input_pin_sha256"],
        expected_manifest_sha256=req["input_manifest_sha256"],
    )
    auditor_pin = input_pin.verify_input_pin(manifest, files, instruction, expected_case_id=case_id)
    if not (chain_r["ok"] and bind["ok"] and auditor_pin["ok"]):
        trace["failed_at"] = "AUDITOR_REQUEST_VALIDATION"
        trace["failure"] = {"chain": chain_r, "binding": bind, "pin": auditor_pin}
        return trace
    result_initial = {
        "case_id": case_id,
        "findings": [
            {
                "finding_id": "SYN-F-01",
                "severity": "MEDIUM",
                "input_alpha_sha256": manifest["files"][0]["sha256"],
                "note": "synthetic finding only",
            }
        ],
        "conclusion": "CONDITIONAL_SYNTHETIC",
        "unresolved": ["SECOND_LINE_REVIEW_PENDING", "REAL_ENVIRONMENT_VERIFICATION_PENDING"],
    }
    result_initial_sha = c.canonical_sha256(result_initial)
    result_payload = {
        "kind": "audit_result",
        "result": result_initial,
        "source_request_message_id": "MSG-RT-0001",
        "input_pin_sha256": manifest["pin_sha256"],
    }
    msg2 = _mk_message(case_id, 2, "MSG-RT-0002", "MSG-RT-0001", result_payload)
    s2 = mailbox.send(msg2)
    if not s2["ok"]:
        trace["failed_at"] = "AUDITOR_RESULT_SEND"
        trace["failure"] = s2
        return trace
    steps.append({"step": "AUDITOR_RESULT_CREATED", "message_id": "MSG-RT-0002", "result_sha256": result_initial_sha})

    # 5) 제한 수집기: 체인 검증·최초 기록 + 독립 증거 추가, PICKLE 전달 (COLLECTOR→PICKLE)
    msgs = mailbox.messages(case_id)
    chain_c = isolation.validate_message_chain(msgs, case_id)
    output_msg = msgs[1]
    delivery_payload = {
        "kind": "result_delivery",
        "result": copy.deepcopy(result_initial),
        "source_output_message_id": output_msg["message_id"],
        "source_output_sha256": output_msg["payload_sha256"],
    }
    msg3 = _mk_message(case_id, 3, "MSG-RT-0003", "MSG-RT-0002", delivery_payload, state="RECORDED")
    s3 = mailbox.send(msg3)
    if not (chain_c["ok"] and s3["ok"]):
        trace["failed_at"] = "COLLECTOR_DELIVERY"
        trace["failure"] = {"chain": chain_c, "send": s3}
        return trace
    msgs = mailbox.messages(case_id)
    rec = isolation.record_finalized_result(store, case_id, msgs[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=msgs)
    if not rec["ok"]:
        trace["failed_at"] = "COLLECTOR_FIRST_RECORD"
        trace["failure"] = rec
        return trace
    steps.append(
        {
            "step": "COLLECTOR_FIRST_RECORD",
            "message_id": "MSG-RT-0003",
            "record_sha256": rec["details"]["record_sha256"],
            "policy_sha256": rec["details"]["policy_sha256"],
            "durable": rec["details"].get("durable"),
        }
    )

    # 6) PICKLE 결과 수신 → 반론 제출 (PICKLE→AUDITOR)
    st2 = guard.start_task(case_id, "developer_response")
    rebuttal_payload = {
        "kind": "developer_response",
        "rebuttal_id": "REB-SYN-RT-01",
        "delivery_message_id": "MSG-RT-0003",
        "result_sha256": c.canonical_sha256(result_initial),
        "response": {"argument": "synthetic counter-argument", "target_finding": "SYN-F-01"},
    }
    msg4 = _mk_message(case_id, 4, "MSG-RT-0004", "MSG-RT-0003", rebuttal_payload)
    s4 = mailbox.send(msg4)
    inv2 = guard.begin_invocation("INV-RT-2")
    end2 = guard.end_invocation("INV-RT-2", synthetic_usage(metered_requests=1, business_total_usage=10_000))
    guard.end_task("developer_response")
    if not (st2["ok"] and s4["ok"] and inv2["ok"] and end2["ok"]):
        trace["failed_at"] = "PICKLE_REBUTTAL"
        trace["failure"] = {"task": st2, "send": s4, "inv": inv2, "end": end2}
        return trace
    steps.append({"step": "PICKLE_REBUTTAL_SUBMITTED", "message_id": "MSG-RT-0004"})

    # 7) 감사자 재검토 (AUDITOR→COLLECTOR), 원 결론 보존
    msgs = mailbox.messages(case_id)
    if not isolation.validate_message_chain(msgs, case_id)["ok"]:
        trace["failed_at"] = "AUDITOR_REREVIEW_CHAIN"
        return trace
    result_rereview = {
        "case_id": case_id,
        "findings": copy.deepcopy(result_initial["findings"]),
        "conclusion": "ORIGINAL_CONCLUSION_MAINTAINED",
        "prior_result_sha256": result_initial_sha,
        "rebuttal_assessment": "REBUTTAL_DOES_NOT_ALTER_SYNTHETIC_CONCLUSION",
        "unresolved": copy.deepcopy(result_initial["unresolved"]),
    }
    rereview_payload = {
        "kind": "auditor_rereview",
        "result": result_rereview,
        "source_response_message_id": "MSG-RT-0004",
        "source_output_message_id": "MSG-RT-0002",
    }
    msg5 = _mk_message(case_id, 5, "MSG-RT-0005", "MSG-RT-0004", rereview_payload)
    st3 = guard.start_task(case_id, "auditor_review")
    s5 = mailbox.send(msg5)
    inv3 = guard.begin_invocation("INV-RT-3")
    end3 = guard.end_invocation("INV-RT-3", synthetic_usage(metered_requests=1, business_total_usage=10_000))
    guard.end_task("auditor_review")
    if not (st3["ok"] and s5["ok"] and inv3["ok"] and end3["ok"]):
        trace["failed_at"] = "AUDITOR_REREVIEW"
        trace["failure"] = {"task": st3, "send": s5, "inv": inv3, "end": end3}
        return trace
    steps.append({"step": "AUDITOR_REREVIEW_CREATED", "message_id": "MSG-RT-0005"})

    # 8) 수집기 추가 기록·결론 보존: 최초 확정 기록은 재작성 금지, 재검토 결론은 증거로만 추가
    msgs = mailbox.messages(case_id)
    rereview_msg = msgs[-1]
    rereview_delivery_payload = {
        "kind": "rereview_delivery",
        "result": copy.deepcopy(result_rereview),
        "source_output_message_id": rereview_msg["message_id"],
        "source_output_sha256": rereview_msg["payload_sha256"],
        "preserved_final_message_id": "MSG-RT-0003",
    }
    msg6 = _mk_message(case_id, 6, "MSG-RT-0006", rereview_msg["message_id"], rereview_delivery_payload, state="RECORDED")
    s6 = mailbox.send(msg6)
    msgs = mailbox.messages(case_id)
    overwrite_attempt = isolation.record_finalized_result(store, case_id, msgs[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=msgs)
    if not s6["ok"] or overwrite_attempt["ok"]:
        trace["failed_at"] = "COLLECTOR_ADDITIONAL_RECORD"
        trace["failure"] = {"send": s6, "overwrite": overwrite_attempt}
        return trace
    final_verify = store.verify_final(case_id)
    additional = store.append_evidence(
        case_id,
        {
            "event": "REREVIEW_RECORD",
            "message_id": "MSG-RT-0006",
            "message_payload_sha256": msg6["payload_sha256"],
            "source_output_message_id": "MSG-RT-0005",
            "source_output_sha256": rereview_msg["payload_sha256"],
            "final_record_sha256": final_verify["details"]["record_sha256"],
            "conclusion": "ORIGINAL_CONCLUSION_MAINTAINED",
            "conclusion_preserved": True,
        },
    )
    if not (final_verify["ok"] and additional["ok"]):
        trace["failed_at"] = "COLLECTOR_EVIDENCE"
        trace["failure"] = {"final": final_verify, "evidence": additional}
        return trace
    steps.append(
        {
            "step": "COLLECTOR_REREVIEW_RECORD_APPENDED",
            "message_id": "MSG-RT-0006",
            "first_record_overwrite_denied": True,
            "overwrite_reason_codes": overwrite_attempt["reason_codes"],
            "evidence_seq": additional["details"]["seq"],
            "conclusion_preserved": True,
        }
    )

    # 9) 사건 상태: 자동 분류 최고 정상 상태는 COMPLETED_REVIEW_REQUIRED
    tracker = OutcomeTracker(case_id, store=store)
    outcome = tracker.apply({"started": True, "usage_unverified": False, "ledger_record_failed": False})
    auto_accept = transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED")
    steps.append(
        {
            "step": "OUTCOME_CLASSIFIED",
            "status": outcome["status"],
            "automatic_acceptance_attempt_denied": not auto_accept["ok"],
            "automatic_acceptance_reason_codes": auto_accept["reason_codes"],
        }
    )

    # 10) 프로세스 종료 후 새 객체에서 사건 ID만으로 복구
    recovered = recover_case(root, case_id)
    trace["recovered"] = {
        "status": recovered["status"],
        "approval_consumed": recovered["approval_consumed"],
        "messages_count": recovered["messages_count"],
        "chain_valid": recovered["chain_valid"],
        "final_record_valid": recovered["final_record_valid"],
        "evidence_chain_valid": recovered["evidence_chain_valid"],
        "unresolved": recovered["unresolved"],
        "conclusion_preserved": recovered["conclusion_preserved"],
    }
    trace["guard_state"] = guard.state
    trace["final_record_sha256"] = final_verify["details"]["record_sha256"]
    trace["evidence_seq_last"] = additional["details"]["seq"]
    return trace


def recover_case(root: str, case_id: str) -> dict:
    """사건 ID만으로 감사 요청·결과·반론·재검토·미해결·승인 소비·확정 기록을 복원한다."""
    store = DurableStore(root)
    mailbox = LocalMailbox(root)
    messages = mailbox.messages(case_id)
    chain = isolation.validate_message_chain(messages, case_id) if messages else c.decision(False, ["CHAIN_EMPTY"])
    final_verify = store.verify_final(case_id)
    evidence_verify = store.verify_evidence(case_id)
    state = store.read_state(case_id) or {}
    evidence = store.read_evidence(case_id)

    by_kind = {}
    for m in messages:
        payload = m.get("payload") if isinstance(m, dict) else None
        if isinstance(payload, dict) and payload.get("kind"):
            by_kind[payload["kind"]] = m

    final_envelope = final_verify["details"].get("envelope") if final_verify["ok"] else None
    final_record = final_envelope.get("record") if isinstance(final_envelope, dict) else None
    final_result = (final_record or {}).get("payload", {}).get("result") if isinstance(final_record, dict) else None

    rereview = by_kind.get("auditor_rereview")
    rereview_result = rereview.get("payload", {}).get("result") if isinstance(rereview, dict) else None
    delivery = by_kind.get("result_delivery")
    delivery_result = delivery.get("payload", {}).get("result") if isinstance(delivery, dict) else None

    rereview_evidence = [e for e in evidence if isinstance(e.get("data"), dict) and e["data"].get("event") == "REREVIEW_RECORD"]
    conclusion_preserved = bool(
        isinstance(final_result, dict)
        and isinstance(rereview_result, dict)
        and final_result.get("conclusion") == "CONDITIONAL_SYNTHETIC"
        and rereview_result.get("conclusion") == "ORIGINAL_CONCLUSION_MAINTAINED"
        and rereview_evidence
        and rereview_evidence[-1]["data"].get("conclusion_preserved") is True
    )

    unresolved = []
    if isinstance(rereview_result, dict) and isinstance(rereview_result.get("unresolved"), list):
        unresolved = list(rereview_result["unresolved"])
    elif isinstance(final_result, dict) and isinstance(final_result.get("unresolved"), list):
        unresolved = list(final_result["unresolved"])

    # 승인 소비 여부는 승인 ID로 영속 저장소에서 확인한다.
    approval_id = None
    if isinstance(state.get("consumed_approvals"), list) and state["consumed_approvals"]:
        approval_id = state["consumed_approvals"][0]
    approval_consumed = store.approval_consumed(approval_id) if approval_id else False

    return {
        "case_id": case_id,
        "messages_count": len(messages),
        "chain_valid": bool(chain.get("ok")),
        "audit_request": by_kind.get("audit_request", {}).get("payload") if "audit_request" in by_kind else None,
        "audit_result": by_kind.get("audit_result", {}).get("payload", {}).get("result") if "audit_result" in by_kind else None,
        "result_delivery": delivery_result,
        "rebuttal": by_kind.get("developer_response", {}).get("payload") if "developer_response" in by_kind else None,
        "rereview": rereview_result,
        "rereview_delivery": by_kind.get("rereview_delivery", {}).get("payload", {}).get("result") if "rereview_delivery" in by_kind else None,
        "final_record_valid": bool(final_verify.get("ok")),
        "final_record_sha256": final_verify.get("details", {}).get("record_sha256"),
        "evidence_chain_valid": bool(evidence_verify.get("ok")),
        "evidence_events": [e.get("event") for e in evidence if isinstance(e, dict)],
        "approval_id": approval_id,
        "approval_consumed": approval_consumed,
        "approval_record": store.read_approval(approval_id) if approval_id else None,
        "unresolved": unresolved,
        "conclusion_preserved": conclusion_preserved,
        "status": state.get("status") or "UNKNOWN",
        "conditions": state.get("conditions") or [],
        "uncertain_preserved": bool(state.get("uncertain_preserved", False)),
        "task_counts": state.get("counts") or {},
        "ledger": state.get("ledger") or {},
        "tasks_started": state.get("tasks_started") or [],
        "state_raw": state,
    }
