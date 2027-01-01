"""R1.1 표적 안전 반례 — R1-F01~R1-F04 잔여 조건(핸드오버 v14.37 §12.2·§12.3 T01~T16)."""
import json
import os
import tempfile
import unittest
from unittest import mock

import budget_guard as bg
import common as c
import input_pin
import isolation
import synthetic_roundtrip as rt
import transmission_guard as tg
from _fixtures import (
    APPROVED_HOST,
    CASE_ID,
    build_final_chain,
    valid_contract,
    valid_policy,
    verified_account_state,
)
from store import DurableStore

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(PKG, "logs")
NOW = "2027-01-01T18:30:00+09:00"
DEST = {"scheme": "https", "host": APPROVED_HOST, "port": 443}


def _usage(**over):
    u = {
        "metered_requests": 1,
        "total_input_tokens": 10_000,
        "cached_input_tokens": 8_000,
        "output_tokens": 100,
        "elapsed_seconds": 30,
        "output_bytes": 500,
        "business_total_usage": 5_000,
    }
    u.update(over)
    return u


def _ready_guard(store=None, **over):
    ct = valid_contract()
    ct.update(over)
    g = bg.BudgetGuard(ct, store=store, now=NOW)
    assert g.run_preflight(verified_account_state())["ok"]
    assert g.consume_approval("APR-SYN-01")["ok"]
    assert g.start_case(CASE_ID)["ok"]
    assert g.start_task(CASE_ID, "initial_audit")["ok"]
    return g


def _valid_review(case_id=CASE_ID):
    return {
        "review_record_id": "REV-R11-01",
        "reviewer_role": "AUDITOR",
        "independent": True,
        "findings_reviewed": True,
        "case_id": case_id,
    }


def _valid_hk(case_id=CASE_ID):
    return {
        "decision_id": "HK-DEC-R11-01",
        "authority": "HK",
        "decision": "ACCEPT",
        "origin": "HK_DIRECT",
        "decision_source": "HK_DIRECT_AUTHORITY",
        "authority_proof_ref": "HK-PROOF-R11-01",
        "decision_valid": True,
        "case_id": case_id,
    }


class _FailingFirstRecordStore(DurableStore):
    def first_record(self, case_id, record, *, recorded_at=None):
        return c.decision(False, ["SIMULATED_FIRST_RECORD_WRITE_FAILURE"], {"final_written": False})


class _FailingRereviewEvidenceStore(DurableStore):
    def append_evidence(self, case_id, event):
        if isinstance(event, dict) and event.get("event") == "REREVIEW_RECORD":
            return c.decision(False, ["SIMULATED_EVIDENCE_DISK_FULL"], {"durability_unconfirmed": True})
        return super().append_evidence(case_id, event)


class _FirstInvocationFailsGuard(bg.BudgetGuard):
    """첫 호출 시작 판정을 실패시켜 후속 감사 진행 금지를 확인하는 가드."""

    def begin_invocation(self, invocation_id, *, now=None):
        if invocation_id == "INV-RT-1":
            return c.decision(False, ["SIMULATED_INVOCATION_START_FAILED"], {"invocation_id": invocation_id})
        return super().begin_invocation(invocation_id, now=now)


class _FailingWriteStateStore(DurableStore):
    def __init__(self, root, mode="decision"):
        super().__init__(root)
        self.mode = mode

    def write_state(self, case_id, state):
        if self.mode == "ok":
            return super().write_state(case_id, state)
        if self.mode == "raise":
            raise OSError("No space left on device (simulated)")
        return c.decision(False, ["STATE_WRITE_FAILED", "STATE_WRITE_ERROR:OSError"], {"persisted": False})


# ---------------------------------------------------------------------------
# R1-F01 — T01~T06
# ---------------------------------------------------------------------------


class TestR1F01BindingAndOrder(unittest.TestCase):
    def test_r11f01_p01_integrated_trace_binds_pins_order_and_metering(self):
        """R11F01-P01 정상 왕복 trace — 계약 핀 결속·전송 수신확인·단일 계량·순서 강제 확인"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace, trace.get("failure"))
            binding = trace["approval_binding"]
            for key in input_pin.CONTRACT_PIN_FIELDS:
                self.assertTrue(binding.get(key), key)
            self.assertEqual(binding["policy_sha256"], isolation.BASELINE_MATRIX_SHA256)
            self.assertEqual(binding["case_id"], "CASE-SYN-RT-01")
            self.assertEqual(binding["approval_id"], "APR-SYN-RT-01")
            steps = [s["step"] for s in trace["steps"]]
            self.assertIn("CONTRACT_PIN_BINDING", steps)
            self.assertIn("COLLECTOR_DELIVERY_PUBLISHED", steps)
            self.assertLess(steps.index("COLLECTOR_FIRST_RECORD"), steps.index("COLLECTOR_DELIVERY_PUBLISHED"))
            # 모든 메시지 공개가 단일 전송 경계 + 수신 확인을 통과했다.
            self.assertEqual(len(trace["transmission_checks"]), 6)
            for check in trace["transmission_checks"]:
                self.assertEqual(check["decision"], c.PASS)
                self.assertEqual(check["transmission_state"], "SENT_CONFIRMED")
                self.assertTrue(check["delivery_confirmed"])
                self.assertTrue(check["verified_sha256"])
            self.assertEqual(trace["external_transmission_count"], 0)
            self.assertEqual(trace["network_calls"], 0)
            # 실행 중 관측 + 종료 정산이 요청 수를 한 번만 반영한다.
            self.assertEqual(trace["ledger_final"]["metered_requests"], 3)
            self.assertEqual(len(trace["metering_reconciliations"]), 3)
            for rec in trace["metering_reconciliations"]:
                self.assertTrue(rec["match"], rec)
                self.assertEqual(rec["applied_delta"]["metered_requests"], 0)
            self.assertEqual(trace["ledger_final"]["business_total_usage"], 30_000)
            self.assertTrue(trace["recovered"]["recovery_complete"], trace["recovered"]["recovery_reasons"])

    def test_r11f01_t01_contract_pin_mismatch_blocks_delivery_and_execution(self):
        """R11F01-T01 승인 계약과 입력 핀 불일치 → 전달·실행 거부(메시지 0·승인 미소비)"""
        with tempfile.TemporaryDirectory() as td:
            for override, want in (
                ({"input_pin_sha256": "0" * 64}, "CONTRACT_PIN_MISMATCH:input_pin_sha256"),
                ({"input_manifest_sha256": "0" * 64}, "CONTRACT_PIN_MISMATCH:input_manifest_sha256"),
                ({"instruction_sha256": "0" * 64}, "CONTRACT_PIN_MISMATCH:instruction_sha256"),
                ({"policy_sha256": "0" * 64}, "CONTRACT_POLICY_MISMATCH:policy_sha256"),
            ):
                trace = rt.run_roundtrip(td + "/" + want.split(":")[1], contract_overrides=override)
                self.assertEqual(trace.get("failed_at"), "CONTRACT_PIN_BINDING", override)
                self.assertIn(want, trace["failure"]["reason_codes"])
                root = td + "/" + want.split(":")[1]
                self.assertEqual(rt.LocalMailbox(root).messages("CASE-SYN-RT-01"), [])
                self.assertFalse(DurableStore(root).approval_consumed("APR-SYN-RT-01"))
                self.assertNotIn("PICKLE_REQUEST_CREATED", [s["step"] for s in trace["steps"]])
        # 계약에서 핀 필드 자체가 없으면 사전검사가 FAIL_CLOSED.
        ct = valid_contract()
        del ct["input_pin_sha256"]
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CONTRACT_PIN_MISSING:input_pin_sha256", r["reason_codes"])
        # 매니페스트가 주어지면 사전검사에서 핀 불일치를 잡는다.
        manifest = input_pin.build_input_manifest(CASE_ID, {"input/a.txt": b"a\n"}, "synthetic instruction")
        ct2 = valid_contract()
        r2 = bg.preflight(ct2, verified_account_state(), manifest=manifest)
        self.assertEqual(r2["decision"], c.FAIL_CLOSED)
        self.assertIn("CONTRACT_PIN_MISMATCH:input_pin_sha256", r2["reason_codes"])

    def test_r11f01_t02_unauthorized_task_step_yields_zero_consumable_requests(self):
        """R11F01-T02 승인되지 않은 업무 단계 → 소비 가능한 요청 0"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, task_overrides={"request": "recovery_check"})
            self.assertEqual(trace.get("failed_at"), "TASK_MESSAGE_AUTHORITY")
            self.assertIn("UNAUTHORIZED_TASK_MESSAGE:audit_request", trace["failure"]["reason_codes"])
            self.assertEqual(rt.LocalMailbox(td).messages("CASE-SYN-RT-01"), [])
            self.assertNotIn("PICKLE_REQUEST_CREATED", [s["step"] for s in trace["steps"]])
        # 미정의 업무 단계는 단일 강제 경로에서 거부된다.
        g = bg.BudgetGuard(valid_contract(), now=NOW)
        g.run_preflight(verified_account_state())
        g.consume_approval("APR-SYN-01")
        g.start_case(CASE_ID)
        r = g.start_task(CASE_ID, "unauthorized_free_audit")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("UNKNOWN_TASK_TYPE", r["reason_codes"])
        self.assertIsNone(g.active_task)
        ta = rt.validate_task_message_authority("initial_audit", "developer_response")
        self.assertEqual(ta["decision"], c.FAIL_CLOSED)

    def test_r11f01_t03_invocation_start_failure_halts_downstream(self):
        """R11F01-T03 호출 시작 실패 → 후속 감사 진행 금지(메시지 0·다음 단계 0)"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, guard_factory=_FirstInvocationFailsGuard)
            self.assertEqual(trace.get("failed_at"), "INVOCATION_BEGIN")
            self.assertIn("SIMULATED_INVOCATION_START_FAILED", trace["failure"]["reason_codes"])
            self.assertEqual(rt.LocalMailbox(td).messages("CASE-SYN-RT-01"), [])
            steps = [s["step"] for s in trace["steps"]]
            self.assertNotIn("PICKLE_REQUEST_CREATED", steps)
            self.assertNotIn("AUDITOR_RESULT_CREATED", steps)
            self.assertNotIn("COLLECTOR_FIRST_RECORD", steps)
        # 요청 예산 소진 시 두 번째 호출(반론) 시작이 거부되고 후속 메시지가 공개되지 않는다.
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, contract_overrides={"max_model_service_requests": 1})
            self.assertEqual(trace.get("failed_at"), "INVOCATION_BEGIN")
            self.assertIn("MODEL_SERVICE_REQUESTS_EXHAUSTED", trace["failure"]["reason_codes"])
            msgs = rt.LocalMailbox(td).messages("CASE-SYN-RT-01")
            self.assertEqual(len(msgs), 3)
            self.assertNotIn("PICKLE_REBUTTAL_SUBMITTED", [s["step"] for s in trace["steps"]])
            self.assertFalse(any((m.get("payload") or {}).get("kind") == "developer_response" for m in msgs))

    def test_r11f01_t04_first_record_failure_no_delivery_published(self):
        """R11F01-T04 최초 기록 실패 → 확정 결과 공개 0(RECORDED 전달 메시지 미게시)"""
        with tempfile.TemporaryDirectory() as td:
            store = _FailingFirstRecordStore(td)
            trace = rt.run_roundtrip(td, store=store)
            self.assertEqual(trace.get("failed_at"), "COLLECTOR_FIRST_RECORD")
            self.assertIn("SIMULATED_FIRST_RECORD_WRITE_FAILURE", trace["failure"]["reason_codes"])
            msgs = rt.LocalMailbox(td).messages("CASE-SYN-RT-01")
            self.assertEqual(len(msgs), 2)
            self.assertFalse(any((m.get("payload") or {}).get("kind") == "result_delivery" for m in msgs))
            self.assertNotIn("COLLECTOR_DELIVERY_PUBLISHED", [s["step"] for s in trace["steps"]])
            self.assertFalse(DurableStore(td).has_final("CASE-SYN-RT-01"))

    def test_r11f01_t05_rereview_evidence_failure_no_rereview_delivery(self):
        """R11F01-T05 재검토 증거 기록 실패 → 재검토 확정 공개 0"""
        with tempfile.TemporaryDirectory() as td:
            store = _FailingRereviewEvidenceStore(td)
            trace = rt.run_roundtrip(td, store=store)
            self.assertEqual(trace.get("failed_at"), "COLLECTOR_EVIDENCE")
            self.assertIn("SIMULATED_EVIDENCE_DISK_FULL", trace["failure"]["evidence"]["reason_codes"])
            self.assertFalse(trace["failure"]["rereview_delivery_published"])
            msgs = rt.LocalMailbox(td).messages("CASE-SYN-RT-01")
            self.assertEqual(len(msgs), 5)
            self.assertFalse(any((m.get("payload") or {}).get("kind") == "rereview_delivery" for m in msgs))
            self.assertNotIn("COLLECTOR_REREVIEW_RECORD_APPENDED", [s["step"] for s in trace["steps"]])
            self.assertEqual([e["event"] for e in DurableStore(td).read_evidence("CASE-SYN-RT-01")], ["FIRST_RECORD"])

    def test_r11f01_t06_missing_receipt_not_delivery_confirmed(self):
        """R11F01-T06 수신 확인 유실 → 전달 완료 승격 금지(불확실 상태 구분)"""
        gate = tg.TransmissionGate(valid_policy())
        calls = []

        def no_receipt_sender(destination, data):
            calls.append(bytes(data))
            return {"sent_bytes": bytes(data)}

        r = gate.transmit(DEST, {"kind": "audit_result"}, no_receipt_sender, channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("RECEIPT_CONFIRMATION_MISSING", r["reason_codes"])
        self.assertEqual(r["details"]["transmission_state"], "SENT_RECEIPT_MISSING")
        self.assertFalse(r["details"]["delivery_confirmed"])
        self.assertEqual(len(calls), 1)

        # 송신 예외는 '송신 후 불확실'로, 사전 차단은 '미송신'으로 구분된다.
        def raising_sender(destination, data):
            raise RuntimeError("synthetic transport response lost")

        r2 = gate.transmit(DEST, {"kind": "audit_result"}, raising_sender, channel="audit_result")
        self.assertEqual(r2["decision"], c.FAIL_CLOSED)
        self.assertIn("SENDER_ERROR", r2["reason_codes"])
        self.assertEqual(r2["details"]["transmission_state"], "SEND_OUTCOME_UNCERTAIN")
        self.assertFalse(r2["details"]["delivery_confirmed"])

        def spy(destination, data):
            calls.append(data)
            return None

        r3 = gate.transmit({"scheme": "https", "host": "unapproved-host.invalid", "port": 443}, {"kind": "audit_result"}, spy, channel="audit_result")
        self.assertEqual(r3["decision"], c.FAIL_CLOSED)
        self.assertEqual(r3["details"]["transmission_state"], "NOT_SENT_BLOCKED")
        self.assertFalse(r3["details"]["delivery_confirmed"])

        # 정상 수신 해시 일치 시에만 SENT_CONFIRMED
        recv = tg.SyntheticReceiver()
        r4 = gate.transmit(DEST, {"kind": "audit_result"}, recv.send, channel="audit_result")
        self.assertEqual(r4["decision"], c.PASS)
        self.assertEqual(r4["details"]["transmission_state"], "SENT_CONFIRMED")
        self.assertTrue(r4["details"]["delivery_confirmed"])


# ---------------------------------------------------------------------------
# R1-F02 — T07~T09
# ---------------------------------------------------------------------------


class TestR1F02MeteringAndLockout(unittest.TestCase):
    def test_r11f02_t07_inflight_and_final_metering_counted_once(self):
        """R11F02-T07 실행 중 계량과 종료 후 정산 → 동일 사용량 1회 반영"""
        g = _ready_guard()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        self.assertEqual(g.begin_metered_request("INV-1")["decision"], c.PASS)
        self.assertEqual(g.write_output("INV-1", b"x" * 2000)["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(metered_requests=1, output_bytes=2000))
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(g.ledger["metered_requests"], 1)
        self.assertEqual(g.ledger["output_bytes"], 2000)
        self.assertEqual(g.reconciliation[-1]["applied_delta"], {"metered_requests": 0, "output_bytes": 0})
        self.assertTrue(g.reconciliation[-1]["match"])

    def test_r11f02_t08_metering_mismatch_preserves_uncertainty_and_usage(self):
        """R11F02-T08 계량 간 불일치 → 불확실성과 사용량 보존(임의 하향 금지)"""
        # 관측 1 < 보고 3 → 보수적 최대값 3을 반영하고 불일치 플래그.
        g = _ready_guard()
        g.begin_invocation("INV-1")
        g.begin_metered_request("INV-1")
        r = g.end_invocation("INV-1", _usage(metered_requests=3))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("METERING_RECONCILIATION_MISMATCH:metered_requests", r["reason_codes"])
        self.assertIn("USAGE_RECONCILIATION_UNCERTAIN", r["reason_codes"])
        self.assertEqual(g.ledger["metered_requests"], 3)
        self.assertEqual(g.state, "INCOMPLETE")
        self.assertTrue(r["details"]["usage_settled"])
        self.assertFalse(g.reconciliation[-1]["match"])

        # 관측 2 > 보고 1 → 이미 소모한 관측량을 낮추지 않는다.
        g2 = _ready_guard()
        g2.begin_invocation("INV-1")
        g2.begin_metered_request("INV-1")
        g2.begin_metered_request("INV-1")
        r2 = g2.end_invocation("INV-1", _usage(metered_requests=1))
        self.assertEqual(r2["decision"], c.FAIL_CLOSED)
        self.assertEqual(g2.ledger["metered_requests"], 2)
        self.assertEqual(g2.reconciliation[-1]["reconciled_final"]["metered_requests"], 2)
        self.assertIn("METERING_RECONCILIATION_MISMATCH:metered_requests", r2["reason_codes"])

        # 출력 바이트 불일치 — 관측 100 > 보고 0 → 100 유지·불일치 보존.
        g3 = _ready_guard()
        g3.begin_invocation("INV-1")
        g3.write_output("INV-1", b"y" * 100)
        r3 = g3.end_invocation("INV-1", _usage(output_bytes=0))
        self.assertEqual(r3["decision"], c.FAIL_CLOSED)
        self.assertIn("METERING_RECONCILIATION_MISMATCH:output_bytes", r3["reason_codes"])
        self.assertEqual(g3.ledger["output_bytes"], 100)
        self.assertEqual(g3.state, "INCOMPLETE")

    def test_r11f02_t09_post_stop_inflight_requests_rejected(self):
        """R11F02-T09 시간·승인 만료 후 진행 중 호출 → 후속 서비스 요청 거부·기존 사용량 정산만 허용"""
        g = _ready_guard(max_elapsed_seconds=600)
        g.begin_invocation("INV-1", now="2027-01-01T18:30:00+09:00")
        tick = g.tick_time("2027-01-01T18:41:00+09:00")
        self.assertEqual(tick["decision"], c.FAIL_CLOSED)
        self.assertIn("HARD_TIME_LIMIT_TERMINATED", tick["reason_codes"])
        self.assertEqual(g.state, "STOPPED")

        before = dict(g.ledger)
        r_req = g.begin_metered_request("INV-1")
        self.assertEqual(r_req["decision"], c.FAIL_CLOSED)
        self.assertIn("TERMINAL_STATE_LOCKOUT:STOPPED", r_req["reason_codes"])
        r_out = g.write_output("INV-1", b"z" * 10)
        self.assertEqual(r_out["decision"], c.FAIL_CLOSED)
        self.assertIn("TERMINAL_STATE_LOCKOUT:STOPPED", r_out["reason_codes"])
        self.assertEqual(g.ledger["metered_requests"], before["metered_requests"])
        self.assertEqual(g.ledger["output_bytes"], before["output_bytes"])

        # 이미 발생한 사용량 정산은 보존하되 정상 완료로 반환하지 않는다.
        settle = g.end_invocation("INV-1", _usage(metered_requests=0, output_bytes=0, business_total_usage=5_000))
        self.assertEqual(settle["decision"], c.FAIL_CLOSED)
        self.assertIn("TERMINAL_STATE_LOCKOUT:STOPPED", settle["reason_codes"])
        self.assertIn("USAGE_SETTLED_ONLY", settle["reason_codes"])
        self.assertTrue(settle["details"]["usage_settled"])
        self.assertEqual(g.ledger["business_total_usage"], 5_000)

        # 승인 만료 중단도 동일하게 닫힌다.
        g2 = _ready_guard()
        g2.begin_invocation("INV-1", now="2027-01-01T18:59:00+09:00")
        t2 = g2.tick_time("2027-01-01T19:00:30+09:00")
        self.assertIn("APPROVAL_EXPIRED_WHILE_RUNNING", t2["reason_codes"])
        self.assertEqual(g2.begin_metered_request("INV-1")["decision"], c.FAIL_CLOSED)


# ---------------------------------------------------------------------------
# R1-F03 — T10~T13
# ---------------------------------------------------------------------------


class TestR1F03PersistenceAndRecovery(unittest.TestCase):
    def test_r11f03_t10_state_persistence_failure_blocks_new_execution(self):
        """R11F03-T10 상태 기록 실패·저장 공간 부족 → 신규 실행 차단(정상 처리 금지)"""
        with tempfile.TemporaryDirectory() as td:
            for mode in ("decision", "raise"):
                store = _FailingWriteStateStore(os.path.join(td, mode), mode=mode)
                g = bg.BudgetGuard(valid_contract(), store=store, now=NOW)
                self.assertEqual(g.run_preflight(verified_account_state())["decision"], c.PASS)
                self.assertEqual(g.consume_approval("APR-SYN-01")["decision"], c.PASS)
                sc = g.start_case(CASE_ID)
                self.assertEqual(sc["decision"], c.FAIL_CLOSED, mode)
                self.assertIn("STATE_PERSISTENCE_FAILED", sc["reason_codes"])
                self.assertTrue(g.persistence_failed)
                self.assertEqual(g.state, "INCOMPLETE")
                st = g.start_task(CASE_ID, "initial_audit")
                self.assertEqual(st["decision"], c.FAIL_CLOSED)
        with tempfile.TemporaryDirectory() as td:
            # 호출 시작 직전 상태 저장 실패 → 호출 시작 거부·진행 중 아님.
            store = _FailingWriteStateStore(td, mode="ok")
            g = bg.BudgetGuard(valid_contract(), store=store, now=NOW)
            g.run_preflight(verified_account_state())
            g.consume_approval("APR-SYN-01")
            g.start_case(CASE_ID)
            g.start_task(CASE_ID, "initial_audit")
            store.mode = "raise"
            inv = g.begin_invocation("INV-1")
            self.assertEqual(inv["decision"], c.FAIL_CLOSED)
            self.assertIn("STATE_PERSISTENCE_FAILED", inv["reason_codes"])
            self.assertEqual(g.state, "INCOMPLETE")
            self.assertIsNone(g.in_flight)
        with tempfile.TemporaryDirectory() as td:
            # 종료 정산 상태 저장 실패 → 정상 완료 반환 금지, 사용량은 장부에 보존.
            store = _FailingWriteStateStore(td, mode="ok")
            g = bg.BudgetGuard(valid_contract(), store=store, now=NOW)
            g.run_preflight(verified_account_state())
            g.consume_approval("APR-SYN-01")
            g.start_case(CASE_ID)
            g.start_task(CASE_ID, "initial_audit")
            g.begin_invocation("INV-1")
            store.mode = "decision"
            end = g.end_invocation("INV-1", _usage())
            self.assertEqual(end["decision"], c.FAIL_CLOSED)
            self.assertIn("STATE_PERSISTENCE_FAILED", end["reason_codes"])
            self.assertTrue(end["details"]["usage_settled"])
            self.assertEqual(g.ledger["business_total_usage"], 5_000)
        # OutcomeTracker 상태 저장 실패도 정상 완료로 처리하지 않는다.
        with tempfile.TemporaryDirectory() as td:
            store = _FailingWriteStateStore(td, mode="raise")
            out = bg.OutcomeTracker("CASE-SYN-PERSIST-01", store=store).apply({"started": True})
            self.assertFalse(out["state_persisted"])
            self.assertEqual(out["status"], "INCOMPLETE")
            self.assertIn("STATE_PERSISTENCE_FAILED", out["conditions"])
            self.assertTrue(out["uncertain_preserved"])

    def test_r11f03_t11_partial_commit_first_record_without_evidence_incomplete(self):
        """R11F03-T11 최초 기록과 증거 간 중단 → 정상 복구 PASS 금지·재작성 금지"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            first = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(first["decision"], c.PASS)
            # 확정 결과만 있고 최초 증거 없음 → 불완전.
            os.remove(store.evidence_path(CASE_ID))
            v = store.verify_final(CASE_ID)
            self.assertEqual(v["decision"], c.FAIL_CLOSED)
            self.assertIn("FIRST_RECORD_EVIDENCE_MISSING", v["reason_codes"])
            self.assertIn("INCOMPLETE_COMMIT_STATE", v["reason_codes"])
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            # 최초 증거만 있고 확정 파일 없음 → 불완전·재작성 금지.
            os.remove(store.final_path(CASE_ID))
            v2 = store.verify_final(CASE_ID)
            self.assertEqual(v2["decision"], c.FAIL_CLOSED)
            self.assertIn("FINAL_RECORD_MISSING", v2["reason_codes"])
            self.assertIn("EVIDENCE_WITHOUT_FINAL_RECORD", v2["reason_codes"])
            again = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(again["decision"], c.FAIL_CLOSED)
            self.assertIn("PRIOR_FIRST_RECORD_IN_EVIDENCE", again["reason_codes"])
            self.assertFalse(store.has_final(CASE_ID))
        # 사건과 다른 증거 원장 레코드는 거부한다.
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            store.append_evidence(CASE_ID, {"event": "FIRST_RECORD"})
            path = store.evidence_path(CASE_ID)
            with open(path, encoding="utf-8") as fh:
                lines = [json.loads(x) for x in fh if x.strip()]
            lines[0]["case_id"] = "CASE-SYN-OTHER"
            with open(path, "w", encoding="utf-8") as fh:
                for e in lines:
                    fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
            ve = store.verify_evidence(CASE_ID)
            self.assertEqual(ve["decision"], c.FAIL_CLOSED)
            self.assertIn("EVIDENCE_CASE_MISMATCH:1", ve["reason_codes"])
        # 상태 읽기: 미존재 vs 손상 vs 읽기 실패 구분.
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            self.assertEqual(store.read_state_ex(CASE_ID)["status"], "MISSING")
            with open(store.state_path(CASE_ID), "w", encoding="utf-8") as fh:
                fh.write("{partial")
            self.assertEqual(store.read_state_ex(CASE_ID)["status"], "CORRUPT")
            with mock.patch("builtins.open", side_effect=OSError("simulated read error")):
                self.assertEqual(store.read_state_ex(CASE_ID)["status"], "READ_ERROR")

    def test_r11f03_t12_missing_last_evidence_blocks_recovery_complete(self):
        """R11F03-T12 재검토 후 마지막 증거 누락 → 복구 완전성 확인 실패"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace)
            store = DurableStore(td)
            path = store.evidence_path("CASE-SYN-RT-01")
            with open(path, encoding="utf-8") as fh:
                lines = [x for x in fh if x.strip()]
            self.assertEqual(len(lines), 2)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(lines[0])
            rec = rt.recover_case(td, "CASE-SYN-RT-01")
            self.assertFalse(rec["recovery_complete"])
            self.assertTrue(any("REREVIEW_RECORD" in r for r in rec["recovery_reasons"]), rec["recovery_reasons"])
            self.assertTrue(any(r.startswith("REREVIEW_EVIDENCE_MISSING") for r in rec["recovery_reasons"]), rec["recovery_reasons"])
            self.assertEqual(rec["evidence_events"], ["FIRST_RECORD"])

    def test_r11f03_t13_rejected_metering_restored_in_fresh_process(self):
        """R11F03-T13 새 프로세스에서 거부 계량 복구 → 원래 거부 기록 확인"""
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            g = bg.BudgetGuard(valid_contract(), store=store, now=NOW)
            g.run_preflight(verified_account_state())
            g.consume_approval("APR-SYN-01")
            g.start_case(CASE_ID)
            g.start_task(CASE_ID, "initial_audit")
            g.begin_invocation("INV-1")
            r = g.end_invocation("INV-1", _usage(output_tokens=1.5))
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertEqual(g.state, "INCOMPLETE")
            self.assertEqual(len(g.rejected_metering), 1)
            # 같은 프로세스의 새 객체에서도 영속 상태에서 복원된다.
            g_same_proc = bg.BudgetGuard.recover(valid_contract(), DurableStore(td), CASE_ID, now=NOW)
            self.assertEqual(g_same_proc.recovery_state_status, "OK")
            self.assertEqual(len(g_same_proc.rejected_metering), 1)
            self.assertEqual(g_same_proc.rejected_metering[0]["invocation_id"], "INV-1")
            # 별도 OS 프로세스에서 사건 ID만으로 복구.
            proc = subprocess.run(
                [sys.executable, os.path.join(PKG, "src", "process_runner.py"), "recover_state", td, CASE_ID, "APR-SYN-01"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertTrue(out["fresh_process"])
            self.assertNotEqual(out["pid"], os.getpid())
            self.assertEqual(out["state_status"], "OK")
            self.assertEqual(out["recovered_state_status"], "OK")
            self.assertEqual(out["guard_state"], "INCOMPLETE")
            self.assertEqual(out["rejected_metering_count"], 1)
            rm = out["rejected_metering"][0]
            self.assertEqual(rm["invocation_id"], "INV-1")
            self.assertIn("USAGE_FIELD_INVALID:output_tokens", rm["reason_codes"])
            self.assertEqual(rm["usage"]["output_tokens"], 1.5)
            self.assertEqual(out["ledger"]["business_total_usage"], 0)
            self.assertEqual(out["invocation_attempt_without_prerequisites"]["decision"], c.FAIL_CLOSED)


# ---------------------------------------------------------------------------
# R1-F04 — T14~T16
# ---------------------------------------------------------------------------


class TestR1F04IncidentAndAcceptance(unittest.TestCase):
    def test_r11f04_t14_incident_priority_with_uncertain_start(self):
        """R11F04-T14 실행 시작 불명확과 사고 동시 발생 → 사고 상태 우선·불확실성 동시 보존"""
        for flag in ("unauthorized_write", "input_change_trace", "sensitive_transmission_suspected", "pre_run_state_write_conflict"):
            signals = {flag: True}
            r = bg.classify_outcome(signals)
            self.assertEqual(r["status"], "INCIDENT_BLOCKED", flag)
            self.assertTrue(r["uncertain_preserved"], flag)
            self.assertTrue(r["execution_start_uncertain"], flag)
            self.assertIn("EXECUTION_START_UNCERTAIN", r["preserved_conditions"])
            self.assertIn("INCIDENT_BLOCKED", r["preserved_conditions"])
            self.assertIn("INCOMPLETE", r["preserved_conditions"])
            self.assertIn(flag.upper(), r["preserved_conditions"])
            self.assertTrue(r["automatic_acceptance_forbidden"])
        # 사고 신호가 없으면 기존처럼 INCOMPLETE + 시작 불확실성.
        r0 = bg.classify_outcome({"output_normal": True})
        self.assertEqual(r0["status"], "INCOMPLETE")
        self.assertTrue(r0["execution_start_uncertain"])
        self.assertTrue(r0["uncertain_preserved"])
        # 사고 + 시작 불명확 조합에서도 자동 인수 금지.
        tracker = bg.OutcomeTracker("CASE-SYN-R11-T14")
        out = tracker.apply({"sensitive_transmission_suspected": True})
        self.assertEqual(out["status"], "INCIDENT_BLOCKED")
        self.assertTrue(out["uncertain_preserved"])

    def test_r11f04_t15_acceptance_requires_case_bound_review_hk_and_evidence(self):
        """R11F04-T15 사건 ID 누락·불일치·증거 불일치 HK 결정 → 인수 거부 (R11-S01 대상·원장 필수로 보강)"""
        rec_sha = "a" * 64
        ev_sha = "b" * 64
        ev_ver = c.decision(True, [], {"case_id": CASE_ID, "record_sha256": rec_sha, "evidence_head_sha256": ev_sha})
        ledger_entry = bg.make_synthetic_hk_authority_entry(
            proof_ref="HK-PROOF-R11-01",
            decision_id="HK-DEC-R11-01",
            case_id=CASE_ID,
            record_sha256=rec_sha,
            evidence_head_sha256=ev_sha,
        )
        # 정상 결속은 PASS.
        ok = bg.transition_case_state(
            "COMPLETED_REVIEW_REQUIRED",
            "PILOT_ACCEPTED",
            case_id=CASE_ID,
            independent_review=dict(_valid_review(), record_sha256=rec_sha, evidence_head_sha256=ev_sha),
            hk_decision=dict(_valid_hk(), record_sha256=rec_sha, evidence_head_sha256=ev_sha),
            target_record_sha256=rec_sha,
            target_evidence_head_sha256=ev_sha,
            evidence_verification=ev_ver,
            authority_ledger=[ledger_entry],
            now=NOW,
        )
        self.assertEqual(ok["decision"], c.PASS, ok["reason_codes"])
        self.assertEqual(ok["details"]["bound_record_sha256"], rec_sha)

        # 최종 인수 전이는 사건 ID 필수.
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", independent_review=_valid_review(), hk_decision=_valid_hk())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CASE_ID_REQUIRED_FOR_ACCEPTANCE", r["reason_codes"])

        # 독립 심사 사건 ID 누락 금지.
        rev = _valid_review()
        del rev["case_id"]
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id=CASE_ID, independent_review=rev, hk_decision=_valid_hk())
        self.assertIn("REVIEW_CASE_ID_MISSING", r["reason_codes"])

        # 독립 심사 다른 사건 → 거부.
        r = bg.transition_case_state(
            "COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id=CASE_ID, independent_review=_valid_review("CASE-SYN-OTHER"), hk_decision=_valid_hk()
        )
        self.assertIn("REVIEW_CASE_MISMATCH", r["reason_codes"])

        # HK 결정 사건 ID 누락·불일치 → 거부.
        hk = _valid_hk()
        del hk["case_id"]
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id=CASE_ID, independent_review=_valid_review(), hk_decision=hk)
        self.assertIn("HK_DECISION_CASE_ID_MISSING", r["reason_codes"])
        r = bg.transition_case_state(
            "COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id=CASE_ID, independent_review=_valid_review(), hk_decision=_valid_hk("CASE-SYN-OTHER")
        )
        self.assertIn("HK_DECISION_CASE_MISMATCH", r["reason_codes"])

        # HK_DIRECT 자기 표기만 있고 출처·유효성 증명이 없으면 인정하지 않는다.
        hk2 = _valid_hk()
        del hk2["decision_source"]
        del hk2["authority_proof_ref"]
        del hk2["decision_valid"]
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id=CASE_ID, independent_review=_valid_review(), hk_decision=hk2)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("HK_DECISION_SOURCE_UNVERIFIED", r["reason_codes"])
        self.assertIn("HK_AUTHORITY_PROOF_MISSING", r["reason_codes"])
        self.assertIn("HK_DECISION_VALIDITY_UNCONFIRMED", r["reason_codes"])

        # 인수 대상 결과·증거와 독립 심사 참조 불일치.
        r = bg.transition_case_state(
            "COMPLETED_REVIEW_REQUIRED",
            "PILOT_ACCEPTED",
            case_id=CASE_ID,
            independent_review=dict(_valid_review(), record_sha256="c" * 64, evidence_head_sha256="d" * 64),
            hk_decision=dict(_valid_hk(), record_sha256="c" * 64),
            target_record_sha256="a" * 64,
            target_evidence_head_sha256="b" * 64,
        )
        self.assertIn("REVIEW_RECORD_MISMATCH", r["reason_codes"])
        self.assertIn("REVIEW_EVIDENCE_MISMATCH", r["reason_codes"])
        self.assertIn("HK_DECISION_RECORD_MISMATCH", r["reason_codes"])

        # 기존 사고·중단·불확실 조건 또는 종료 가드 상태에서 인수 전이 금지.
        r = bg.transition_case_state(
            "COMPLETED_REVIEW_REQUIRED",
            "PILOT_ACCEPTED",
            case_id=CASE_ID,
            independent_review=_valid_review(),
            hk_decision=_valid_hk(),
            current_conditions=["INCOMPLETE", "USAGE_UNVERIFIED"],
        )
        self.assertIn("ACCEPTANCE_FROM_TERMINAL_CONDITION_FORBIDDEN:INCOMPLETE", r["reason_codes"])
        r = bg.transition_case_state(
            "COMPLETED_REVIEW_REQUIRED",
            "PILOT_ACCEPTED",
            case_id=CASE_ID,
            independent_review=_valid_review(),
            hk_decision=_valid_hk(),
            current_guard_state="STOPPED",
        )
        self.assertIn("ACCEPTANCE_FROM_TERMINAL_GUARD_STATE:STOPPED", r["reason_codes"])

        # 실제 확정 기록 해시·증거 머리를 사건에서 읽어 결속한 인수는 PASS한다.
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace)
            rec = rt.recover_case(td, "CASE-SYN-RT-01")
            ev_ver = bg.verify_acceptance_evidence(DurableStore(td), "CASE-SYN-RT-01")
            self.assertEqual(ev_ver["decision"], c.PASS, ev_ver["reason_codes"])
            self.assertEqual(ev_ver["details"]["record_sha256"], rec["final_record_sha256"])
            self.assertEqual(ev_ver["details"]["evidence_head_sha256"], rec["evidence_head_sha256"])
            ledger_entry = bg.make_synthetic_hk_authority_entry(
                proof_ref="HK-PROOF-R11-01",
                decision_id="HK-DEC-R11-01",
                case_id="CASE-SYN-RT-01",
                record_sha256=rec["final_record_sha256"],
                evidence_head_sha256=rec["evidence_head_sha256"],
            )
            bound = bg.transition_case_state(
                "COMPLETED_REVIEW_REQUIRED",
                "PILOT_ACCEPTED",
                case_id="CASE-SYN-RT-01",
                independent_review=dict(
                    _valid_review("CASE-SYN-RT-01"),
                    record_sha256=rec["final_record_sha256"],
                    evidence_head_sha256=rec["evidence_head_sha256"],
                ),
                hk_decision=dict(
                    _valid_hk("CASE-SYN-RT-01"),
                    record_sha256=rec["final_record_sha256"],
                    evidence_head_sha256=rec["evidence_head_sha256"],
                ),
                target_record_sha256=rec["final_record_sha256"],
                target_evidence_head_sha256=rec["evidence_head_sha256"],
                evidence_verification=ev_ver,
                authority_ledger=[ledger_entry],
                now=NOW,
            )
            self.assertEqual(bound["decision"], c.PASS, bound["reason_codes"])
            self.assertTrue(rec["final_record_sha256"])
            self.assertTrue(rec["evidence_head_sha256"])

    def test_r11f04_t16_execution_locked_after_outcome_requires_new_approval(self):
        """R11F04-T16 정상 종료 후 기존 실행 권한 재사용 → 승인 범위 외 실행 거부·재시작 유지"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace, trace.get("failure"))
            self.assertEqual(trace["guard_state"], "ACTIVE")
            self.assertTrue(trace["outcome_locked"])
            self.assertEqual(trace["guard_outcome_status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertFalse(trace["additional_execution_allowed"])
            outcome_step = [s for s in trace["steps"] if s["step"] == "OUTCOME_CLASSIFIED"][0]
            self.assertTrue(outcome_step["outcome_locked"])
            self.assertTrue(outcome_step["post_outcome_invocation_denied"])
            self.assertIn("OUTCOME_LOCKOUT:COMPLETED_REVIEW_REQUIRED", outcome_step["post_outcome_reason_codes"])
            rec = rt.recover_case(td, "CASE-SYN-RT-01")
            self.assertTrue(rec["recovery_complete"])
            self.assertTrue(rec["outcome_locked"])
            self.assertFalse(rec["additional_execution_allowed"])
            self.assertEqual(rec["case_outcome_status"], "COMPLETED_REVIEW_REQUIRED")
            # 새 객체 복구 후에도 기존 승인 재사용·추가 호출이 거부된다.
            g = bg.BudgetGuard.recover(rt.synthetic_contract("CASE-SYN-RT-01"), DurableStore(td), "CASE-SYN-RT-01", now=NOW)
            self.assertEqual(g.state, "ACTIVE")
            self.assertTrue(g.outcome_locked)
            inv = g.begin_invocation("INV-AFTER-RECOVERY")
            self.assertEqual(inv["decision"], c.FAIL_CLOSED)
            self.assertIn("OUTCOME_LOCKOUT:COMPLETED_REVIEW_REQUIRED", inv["reason_codes"])
            # R11-S02: 종료·결과 잠금 상태 객체의 재사전검사는 상태를 되돌릴 수 없다.
            re_pf = g.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)
            self.assertEqual(re_pf["decision"], c.FAIL_CLOSED)
            self.assertIn("OUTCOME_LOCKED_REENTRY_FORBIDDEN:COMPLETED_REVIEW_REQUIRED", re_pf["reason_codes"])
            self.assertIn("PREFLIGHT_REENTRY_FORBIDDEN:ACTIVE", re_pf["reason_codes"])
            ap = g.consume_approval("APR-SYN-RT-01")
            self.assertEqual(ap["decision"], c.FAIL_CLOSED)
            self.assertIn("APPROVAL_ALREADY_CONSUMED", ap["reason_codes"])


class TestFailureTraceLogs(unittest.TestCase):
    def test_r11_p02_failure_traces_recorded_to_logs(self):
        """R11-P02 실패·부분 기록 trace 요약을 logs/failure-traces.json에 기록"""
        traces = {}
        with tempfile.TemporaryDirectory() as td:
            t = rt.run_roundtrip(td + "/pin", contract_overrides={"input_pin_sha256": "0" * 64})
            traces["T01_contract_pin_mismatch"] = {
                "failed_at": t.get("failed_at"),
                "reason_codes": t.get("failure", {}).get("reason_codes"),
                "messages_published": len(rt.LocalMailbox(td + "/pin").messages("CASE-SYN-RT-01")),
                "approval_consumed": DurableStore(td + "/pin").approval_consumed("APR-SYN-RT-01"),
            }
            t = rt.run_roundtrip(td + "/task", task_overrides={"request": "recovery_check"})
            traces["T02_unauthorized_task_step"] = {
                "failed_at": t.get("failed_at"),
                "reason_codes": t.get("failure", {}).get("reason_codes"),
                "messages_published": len(rt.LocalMailbox(td + "/task").messages("CASE-SYN-RT-01")),
            }
            t = rt.run_roundtrip(td + "/inv", guard_factory=_FirstInvocationFailsGuard)
            traces["T03_invocation_start_failure"] = {
                "failed_at": t.get("failed_at"),
                "reason_codes": t.get("failure", {}).get("reason_codes"),
                "messages_published": len(rt.LocalMailbox(td + "/inv").messages("CASE-SYN-RT-01")),
                "steps": [s["step"] for s in t.get("steps", [])],
            }
            t = rt.run_roundtrip(td + "/rec", store=_FailingFirstRecordStore(td + "/rec"))
            traces["T04_first_record_failure"] = {
                "failed_at": t.get("failed_at"),
                "reason_codes": t.get("failure", {}).get("reason_codes"),
                "messages_published": len(rt.LocalMailbox(td + "/rec").messages("CASE-SYN-RT-01")),
                "final_record_present": DurableStore(td + "/rec").has_final("CASE-SYN-RT-01"),
            }
            t = rt.run_roundtrip(td + "/rev", store=_FailingRereviewEvidenceStore(td + "/rev"))
            traces["T05_rereview_evidence_failure"] = {
                "failed_at": t.get("failed_at"),
                "reason_codes": ((t.get("failure") or {}).get("evidence") or {}).get("reason_codes"),
                "reason_codes_note": "R11-M02 교정: failure.evidence.reason_codes를 명시적으로 기록",
                "messages_published": len(rt.LocalMailbox(td + "/rev").messages("CASE-SYN-RT-01")),
                "rereview_delivery_published": (t.get("failure") or {}).get("rereview_delivery_published"),
                "evidence_events": [e["event"] for e in DurableStore(td + "/rev").read_evidence("CASE-SYN-RT-01")],
            }
            t = rt.run_roundtrip(td + "/stop", contract_overrides={"max_model_service_requests": 1})
            traces["T03b_second_invocation_blocked"] = {
                "failed_at": t.get("failed_at"),
                "reason_codes": t.get("failure", {}).get("reason_codes"),
                "messages_published": len(rt.LocalMailbox(td + "/stop").messages("CASE-SYN-RT-01")),
            }
            # 부분 기록(최초 기록 후 증거 삭제) 복구 거절 trace.
            t = rt.run_roundtrip(td + "/partial")
            store = DurableStore(td + "/partial")
            os.remove(store.evidence_path("CASE-SYN-RT-01"))
            rec = rt.recover_case(td + "/partial", "CASE-SYN-RT-01")
            traces["T11_partial_commit_recovery"] = {
                "recovery_complete": rec["recovery_complete"],
                "recovery_reasons": rec["recovery_reasons"],
                "final_record_valid": rec["final_record_valid"],
                "evidence_chain_valid": rec["evidence_chain_valid"],
            }
            # 마지막 증거 누락 복구 거절 trace.
            t = rt.run_roundtrip(td + "/lastev")
            store = DurableStore(td + "/lastev")
            path = store.evidence_path("CASE-SYN-RT-01")
            with open(path, encoding="utf-8") as fh:
                lines = [x for x in fh if x.strip()]
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(lines[0])
            rec = rt.recover_case(td + "/lastev", "CASE-SYN-RT-01")
            traces["T12_missing_last_evidence"] = {
                "recovery_complete": rec["recovery_complete"],
                "recovery_reasons": rec["recovery_reasons"],
                "evidence_events": rec["evidence_events"],
            }
        os.makedirs(LOGS, exist_ok=True)
        out = {
            "schema": "iaas.failure_traces.2",
            "scope": "OFFLINE_SYNTHETIC_FAILURE_PATHS",
            "case_id": "CASE-SYN-RT-01",
            "external_transmission_count": 0,
            "network_calls": 0,
            "traces": traces,
        }
        with open(os.path.join(LOGS, "failure-traces.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2, sort_keys=True)
            fh.write("\n")
        self.assertEqual(traces["T01_contract_pin_mismatch"]["messages_published"], 0)
        self.assertEqual(traces["T04_first_record_failure"]["messages_published"], 2)
        self.assertEqual(traces["T05_rereview_evidence_failure"]["messages_published"], 5)
        self.assertFalse(traces["T11_partial_commit_recovery"]["recovery_complete"])
        self.assertFalse(traces["T12_missing_last_evidence"]["recovery_complete"])


if __name__ == "__main__":
    unittest.main()
