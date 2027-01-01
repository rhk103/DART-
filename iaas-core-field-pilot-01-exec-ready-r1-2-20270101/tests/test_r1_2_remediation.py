"""R1.2 표적 안전 통제 — R11-S01~S03 (Astra Handover v14.38 §7~§9, S01~S12 매핑).

S01~S12 매핑:
  S01 R12-S01  최종 인수에 대상 결과·증거 식별 정보 누락 → 거부
  S02 R12-S02  대상 증거 원장 확인 누락·불일치 → 거부
  S03 R12-S03  HK 결정·심사·증명이 다른 결과 버전 참조 → 거부
  S04 R12-S04  권한 증명 원문 미확인·신뢰 원장 없음 → 인수 불가
  S05 R12-S05  업무 종료 시 상태 저장 실패 → 해당 단계 성공 금지·전달 보존·정리 실패 동시 보존
  S06 R12-S06  중단·사고·결과 잠금 이후 재사전검사 → 기존 승인 실행 재개 금지
  S07 R12-S07  송신 후 수신 확인 유실·응답 유실 → 미송신·무비용 0 단정 금지
  S08 R12-S08  정상 종료 사건의 승인 소비 기록 누락 → 완전 복구 금지
  S09 R12-S09  정상 종료 사건의 결과 잠금 누락 → 완전 복구 금지
  S10 R11P02   최초 기록 실패 후 별도 OS 프로세스 교체 → 미공개·미완료 상태 유지
  S11 R12P02   재검토 증거 실패 후 별도 OS 프로세스 교체 → 허위 정상 복구 금지
  S12 R12-S12  출력 실행 중 관측 후 종료 정산 → 출력 1회 반영·상한 준수
"""
import copy
import json
import os
import tempfile
import unittest

import budget_guard as bg
import common as c
import synthetic_roundtrip as rt
from store import DurableStore

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(PKG, "logs")
NOW = "2027-01-01T18:30:00+09:00"
CASE = "CASE-SYN-RT-01"
PROOF_REF = "HK-PROOF-R12-01"
DECISION_ID = "HK-DEC-R12-01"
REVIEW_ID = "REV-R12-01"


def _ready_guard(store=None, **over):
    ct = rt.synthetic_contract(CASE)
    ct.update(over)
    g = bg.BudgetGuard(ct, store=store, now=NOW)
    assert g.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)["ok"]
    assert g.consume_approval("APR-SYN-RT-01")["ok"]
    assert g.start_case(CASE)["ok"]
    assert g.start_task(CASE, "initial_audit")["ok"]
    return g


def _accept_kwargs(td):
    """정상 왕복 산출물에서 실제 확정 결과·증거 해시와 합성 HK 권한 원장을 읽어 결속한다."""
    rec = rt.recover_case(td, CASE)
    store = DurableStore(td)
    ev = bg.verify_acceptance_evidence(store, CASE)
    assert ev["ok"], ev["reason_codes"]
    rec_sha = rec["final_record_sha256"]
    head_sha = rec["evidence_head_sha256"]
    review = {
        "review_record_id": REVIEW_ID,
        "reviewer_role": "AUDITOR",
        "independent": True,
        "findings_reviewed": True,
        "case_id": CASE,
        "record_sha256": rec_sha,
        "evidence_head_sha256": head_sha,
    }
    hk = {
        "decision_id": DECISION_ID,
        "authority": "HK",
        "decision": "ACCEPT",
        "origin": "HK_DIRECT",
        "decision_source": "HK_DIRECT_AUTHORITY",
        "authority_proof_ref": PROOF_REF,
        "decision_valid": True,
        "case_id": CASE,
        "record_sha256": rec_sha,
        "evidence_head_sha256": head_sha,
    }
    ledger_entry = bg.make_synthetic_hk_authority_entry(
        proof_ref=PROOF_REF,
        decision_id=DECISION_ID,
        case_id=CASE,
        record_sha256=rec_sha,
        evidence_head_sha256=head_sha,
    )
    return {
        "case_id": CASE,
        "independent_review": review,
        "hk_decision": hk,
        "target_record_sha256": rec_sha,
        "target_evidence_head_sha256": head_sha,
        "evidence_verification": ev,
        "authority_ledger": [ledger_entry],
        "now": NOW,
    }


def _transition(kwargs):
    return bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", **kwargs)


class _TaskEndFailingStore(DurableStore):
    """end_task 상태 영속(active_task=None·tasks_started 존재)에서만 1회 실패하는 저장소."""

    def __init__(self, root):
        super().__init__(root)
        self.failed = False

    def write_state(self, case_id, state):
        if (
            not self.failed
            and state.get("tasks_started")
            and state.get("active_task") is None
            and state.get("state") == "ACTIVE"
        ):
            self.failed = True
            return c.decision(False, ["STATE_WRITE_FAILED", "STATE_WRITE_ERROR:OSError"], {"persisted": False})
        return super().write_state(case_id, state)


class _BeginFailAndEndTaskFailGuard(bg.BudgetGuard):
    """호출 시작 실패 + 정리(end_task) 실패 동시 발생 — 최초 실패와 정리 실패 모두 보존 확인."""

    def begin_invocation(self, invocation_id, *, now=None):
        if invocation_id == "INV-RT-1":
            return c.decision(False, ["SIMULATED_INVOCATION_START_FAILED"], {"invocation_id": invocation_id})
        return super().begin_invocation(invocation_id, now=now)

    def end_task(self, task_type=None):
        super().end_task(task_type)
        return c.decision(False, ["SIMULATED_TASK_END_CLEANUP_FAILURE"], {"persisted": False})


class _NoReceiptMailbox(rt.LocalMailbox):
    """메일박스에는 기록되지만 수신 확인 해시가 돌아오지 않는 합성 메일박스."""

    def read_receipt(self, case_id, message_id):
        return None


class TestR12S01AcceptanceTargetBinding(unittest.TestCase):
    def test_r12_s01_acceptance_requires_target_record_and_evidence_identity(self):
        """R12-S01 S01 최종 인수에 대상 결과·증거 식별 정보 누락 → 거부"""
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td)
            kw = _accept_kwargs(td)
            ok = _transition(copy.deepcopy(kw))
            self.assertEqual(ok["decision"], c.PASS, ok["reason_codes"])
            self.assertEqual(ok["details"]["bound_record_sha256"], kw["target_record_sha256"])
            self.assertEqual(ok["details"]["bound_evidence_head_sha256"], kw["target_evidence_head_sha256"])

            for missing_key, want in (
                ("target_record_sha256", "ACCEPTANCE_TARGET_RECORD_REQUIRED"),
                ("target_evidence_head_sha256", "ACCEPTANCE_TARGET_EVIDENCE_HEAD_REQUIRED"),
            ):
                bad = copy.deepcopy(kw)
                del bad[missing_key]
                r = _transition(bad)
                self.assertEqual(r["decision"], c.FAIL_CLOSED, missing_key)
                self.assertIn(want, r["reason_codes"])
                for bad_val in ("", "abc", "z" * 64, None):
                    bad2 = copy.deepcopy(kw)
                    bad2[missing_key] = bad_val
                    r2 = _transition(bad2)
                    self.assertEqual(r2["decision"], c.FAIL_CLOSED, (missing_key, bad_val))
                    self.assertIn(want, r2["reason_codes"])


class TestR12S02EvidenceVerificationBinding(unittest.TestCase):
    def test_r12_s02_acceptance_requires_verified_target_evidence_state(self):
        """R12-S02 S02 대상 증거 원장 확인 누락·불일치 → 인수 거부"""
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td)
            kw = _accept_kwargs(td)

            # 증거 확인 결과 누락 → 거부.
            bad = copy.deepcopy(kw)
            bad["evidence_verification"] = None
            r = _transition(bad)
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("ACCEPTANCE_EVIDENCE_VERIFICATION_REQUIRED", r["reason_codes"])

            # 확인 실패 결과 → 거부.
            bad2 = copy.deepcopy(kw)
            bad2["evidence_verification"] = c.decision(False, ["FINAL_RECORD_TAMPERED"], {})
            r2 = _transition(bad2)
            self.assertEqual(r2["decision"], c.FAIL_CLOSED)
            self.assertIn("ACCEPTANCE_EVIDENCE_UNVERIFIED", r2["reason_codes"])
            self.assertIn("FINAL_RECORD_TAMPERED", r2["reason_codes"])

            # 확인 결과의 해시가 인수 대상 해시와 다름 → 거부.
            bad3 = copy.deepcopy(kw)
            bad3["evidence_verification"] = c.decision(
                True,
                [],
                {"case_id": CASE, "record_sha256": "c" * 64, "evidence_head_sha256": "d" * 64},
            )
            r3 = _transition(bad3)
            self.assertEqual(r3["decision"], c.FAIL_CLOSED)
            self.assertIn("ACCEPTANCE_EVIDENCE_RECORD_MISMATCH", r3["reason_codes"])
            self.assertIn("ACCEPTANCE_EVIDENCE_HEAD_MISMATCH", r3["reason_codes"])

            # 실제 증거 원장을 훼손하면 verify_acceptance_evidence 자체가 FAIL_CLOSED.
            store = DurableStore(td)
            path = store.evidence_path(CASE)
            with open(path, encoding="utf-8") as fh:
                lines = [x for x in fh if x.strip()]
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(lines[0])
            tampered = bg.verify_acceptance_evidence(store, CASE)
            self.assertEqual(tampered["decision"], c.FAIL_CLOSED)
            self.assertTrue(any("REREVIEW_RECORD" in x for x in tampered["reason_codes"]), tampered["reason_codes"])


class TestR12S03SameVersionBinding(unittest.TestCase):
    def test_r12_s03_decision_review_and_proof_bound_to_same_result_version(self):
        """R12-S03 S03 HK 결정·심사·증명이 다른 결과 버전 참조 → 거부"""
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td)
            kw = _accept_kwargs(td)
            other_rec = "e" * 64
            other_head = "f" * 64

            # HK 결정이 다른 확정 결과 버전 참조.
            bad = copy.deepcopy(kw)
            bad["hk_decision"]["record_sha256"] = other_rec
            r = _transition(bad)
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("HK_DECISION_RECORD_MISMATCH", r["reason_codes"])
            bad_l = copy.deepcopy(kw)
            bad_l["authority_ledger"][0]["record_sha256"] = other_rec
            r_l = _transition(bad_l)
            self.assertIn("HK_AUTHORITY_PROOF_RECORD_MISMATCH", r_l["reason_codes"])

            # HK 결정이 다른 증거 버전 참조.
            bad2 = copy.deepcopy(kw)
            bad2["hk_decision"]["evidence_head_sha256"] = other_head
            r2 = _transition(bad2)
            self.assertEqual(r2["decision"], c.FAIL_CLOSED)
            self.assertIn("HK_DECISION_EVIDENCE_MISMATCH", r2["reason_codes"])
            bad_l2 = copy.deepcopy(kw)
            bad_l2["authority_ledger"][0]["evidence_head_sha256"] = other_head
            r_l2 = _transition(bad_l2)
            self.assertIn("HK_AUTHORITY_PROOF_EVIDENCE_MISMATCH", r_l2["reason_codes"])

            # 독립 심사가 다른 버전 참조.
            bad3 = copy.deepcopy(kw)
            bad3["independent_review"]["record_sha256"] = other_rec
            bad3["independent_review"]["evidence_head_sha256"] = other_head
            r3 = _transition(bad3)
            self.assertEqual(r3["decision"], c.FAIL_CLOSED)
            self.assertIn("REVIEW_RECORD_MISMATCH", r3["reason_codes"])
            self.assertIn("REVIEW_EVIDENCE_MISMATCH", r3["reason_codes"])

            # 심사·HK 결정에 대상 해시 참조 자체가 없으면 거부(선택적 조건 아님).
            bad4 = copy.deepcopy(kw)
            del bad4["hk_decision"]["evidence_head_sha256"]
            del bad4["independent_review"]["evidence_head_sha256"]
            r4 = _transition(bad4)
            self.assertIn("HK_DECISION_EVIDENCE_REFERENCE_MISSING", r4["reason_codes"])
            self.assertIn("REVIEW_EVIDENCE_REFERENCE_MISSING", r4["reason_codes"])


class TestR12S04AuthorityProofResolution(unittest.TestCase):
    def test_r12_s04_authority_proof_must_resolve_to_valid_trusted_hk_decision(self):
        """R12-S04 S04 권한 증명 원문 미확인·신뢰 원장 없음 → 인수 불가"""
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td)
            kw = _accept_kwargs(td)

            # 신뢰 권한 증명 계층 없음 → 최종 인수 비활성(FAIL_CLOSED).
            bad = copy.deepcopy(kw)
            bad["authority_ledger"] = None
            r = _transition(bad)
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("HK_AUTHORITY_LEDGER_UNAVAILABLE", r["reason_codes"])

            bad_empty = copy.deepcopy(kw)
            bad_empty["authority_ledger"] = []
            self.assertIn("HK_AUTHORITY_LEDGER_UNAVAILABLE", _transition(bad_empty)["reason_codes"])

            # 참조가 원장에서 해석되지 않음.
            bad2 = copy.deepcopy(kw)
            bad2["hk_decision"]["authority_proof_ref"] = "HK-PROOF-UNKNOWN"
            r2 = _transition(bad2)
            self.assertEqual(r2["decision"], c.FAIL_CLOSED)
            self.assertIn("HK_AUTHORITY_PROOF_UNRESOLVED", r2["reason_codes"])

            # 원장 항목이 다른 결정 ID·비-HK·철회·무효·만료 → 인수 불가.
            for mutate, want in (
                (lambda e: e.update({"decision_id": "HK-DEC-OTHER"}), "HK_AUTHORITY_PROOF_DECISION_MISMATCH"),
                (lambda e: e.update({"authority": "PICKLE"}), "HK_AUTHORITY_PROOF_NOT_HK"),
                (lambda e: e.update({"decision": "REJECT"}), "HK_AUTHORITY_PROOF_NOT_ACCEPT"),
                (lambda e: e.update({"revoked": True}), "HK_AUTHORITY_PROOF_REVOKED"),
                (lambda e: e.update({"proof_valid": False}), "HK_AUTHORITY_PROOF_INVALID"),
                (lambda e: e.update({"valid_until": "2027-01-01T18:00:00+09:00", "valid_from": "2027-01-01T17:00:00+09:00"}), "HK_AUTHORITY_PROOF_EXPIRED"),
            ):
                badx = copy.deepcopy(kw)
                mutate(badx["authority_ledger"][0])
                rx = _transition(badx)
                self.assertEqual(rx["decision"], c.FAIL_CLOSED, want)
                self.assertIn(want, rx["reason_codes"])
                self.assertIn("AUTOMATIC_ACCEPTANCE_FORBIDDEN", rx["reason_codes"])

            # 자기 표기 불리언(decision_valid/decision_source)만 있고 원장이 없으면 인정하지 않는다.
            bad3 = copy.deepcopy(kw)
            bad3["authority_ledger"] = []
            bad3["hk_decision"]["decision_valid"] = True
            bad3["hk_decision"]["decision_source"] = "HK_DIRECT_AUTHORITY"
            r3 = _transition(bad3)
            self.assertEqual(r3["decision"], c.FAIL_CLOSED)
            self.assertIn("HK_AUTHORITY_LEDGER_UNAVAILABLE", r3["reason_codes"])


class TestR12S05EndTaskPersistencePropagation(unittest.TestCase):
    def test_r12_s05_end_task_persistence_failure_blocks_step_success_and_preserves_delivery(self):
        """R12-S05 S05 업무 종료 시 상태 저장 실패 → 해당 단계 성공 금지·전달 보존·정리 실패 동시 보존"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, store=_TaskEndFailingStore(td))
            self.assertEqual(trace.get("failed_at"), "TASK_END")
            self.assertIn("STATE_PERSISTENCE_FAILED", trace["failure"]["reason_codes"])
            msgs = rt.LocalMailbox(td).messages(CASE)
            # 이미 발생한 전달은 삭제하지 않고 보존한다.
            self.assertEqual(len(msgs), 1)
            self.assertEqual((msgs[0].get("payload") or {}).get("kind"), "audit_request")
            self.assertTrue(trace["failure"]["details"]["delivery_preserved"])
            self.assertTrue(trace["failure"]["details"]["delivery_confirmed"])
            state = DurableStore(td).read_state(CASE)
            # 저장 실패로 INCOMPLETE 영속은 불가하므로 마지막 성공 상태(ACTIVE)가 남지만 정상 완료·결과 잠금은 없다.
            self.assertEqual(state["state"], "ACTIVE")
            self.assertFalse(state.get("outcome_locked"))
            self.assertNotEqual(state.get("case_outcome_status"), "COMPLETED_REVIEW_REQUIRED")
            # 후속 업무·결과 공개·정상 인수 상태 승격으로 진행되지 않는다.
            self.assertNotIn("PICKLE_REQUEST_CREATED", [s["step"] for s in trace["steps"]])
            rec = rt.recover_case(td, CASE)
            self.assertFalse(rec["recovery_complete"])
            self.assertNotEqual(rec["case_outcome_status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertEqual(rec["state_phase"], "IN_PROGRESS")

            # 호출 종료 성공 + 업무 종료 저장 실패 → 정상 단계 완료 금지(직접 가드).
            store = _TaskEndFailingStore(os.path.join(td, "direct"))
            g = _ready_guard(store=store)
            self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
            self.assertEqual(g.end_invocation("INV-1", rt.synthetic_usage())["decision"], c.PASS)
            et = g.end_task("initial_audit")
            self.assertEqual(et["decision"], c.FAIL_CLOSED)
            self.assertIn("STATE_PERSISTENCE_FAILED", et["reason_codes"])
            self.assertEqual(g.state, "INCOMPLETE")
            nxt = g.start_task(CASE, "developer_response")
            self.assertEqual(nxt["decision"], c.FAIL_CLOSED)

        # 최초 실행 실패 + 정리(end_task) 실패를 모두 보존한다.
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, guard_factory=_BeginFailAndEndTaskFailGuard)
            self.assertEqual(trace.get("failed_at"), "INVOCATION_BEGIN")
            self.assertIn("SIMULATED_INVOCATION_START_FAILED", trace["failure"]["reason_codes"])
            self.assertIn("SIMULATED_TASK_END_CLEANUP_FAILURE", trace["failure"]["reason_codes"])
            self.assertIn("SIMULATED_INVOCATION_START_FAILED", trace["failure"]["details"]["primary_reason_codes"])
            self.assertIn("SIMULATED_TASK_END_CLEANUP_FAILURE", trace["failure"]["details"]["cleanup_reason_codes"])
            self.assertEqual(rt.LocalMailbox(td).messages(CASE), [])


class TestR12S06PreflightReentryLockout(unittest.TestCase):
    def test_r12_s06_terminal_or_locked_state_cannot_be_reopened_by_repreflight(self):
        """R12-S06 S06 중단·사고·결과 잠금 이후 재사전검사 → 기존 승인 실행 재개 금지"""
        # 1) STOPPED 상태 영속 후 재사전검사 거부·기존 승인 재개 금지.
        with tempfile.TemporaryDirectory() as td:
            g = _ready_guard(store=DurableStore(td))
            g.begin_invocation("INV-1")
            g.end_invocation("INV-1", rt.synthetic_usage(metered_requests=99))
            self.assertEqual(g.state, "STOPPED")
            before = {"state": g.state, "ledger": copy.deepcopy(g.ledger), "consumed": list(g.consumed_approvals)}
            r = g.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("TERMINAL_STATE_REENTRY_FORBIDDEN:STOPPED", r["reason_codes"])
            self.assertFalse(g.preflight_passed)
            ap = g.consume_approval("APR-SYN-RT-01")
            self.assertEqual(ap["decision"], c.FAIL_CLOSED)
            self.assertIn("TERMINAL_STATE_LOCKOUT:STOPPED", ap["reason_codes"])
            self.assertEqual(g.state, before["state"])
            self.assertEqual(g.ledger, before["ledger"])

        # 2) 사고(INCIDENT_BLOCKED)·INCOMPLETE 상태도 동일.
        for bad_state in ("INCIDENT_BLOCKED", "INCOMPLETE"):
            g2 = _ready_guard()
            g2.state = bad_state
            r2 = g2.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)
            self.assertEqual(r2["decision"], c.FAIL_CLOSED)
            self.assertIn(f"TERMINAL_STATE_REENTRY_FORBIDDEN:{bad_state}", r2["reason_codes"])

        # 3) 사전검사 성공 상태의 재사전검사는 거부되고 이전 성공 상태를 재사용할 수 없다.
        g3 = bg.BudgetGuard(rt.synthetic_contract(CASE), now=NOW)
        self.assertEqual(g3.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)["decision"], c.PASS)
        re_pf = g3.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)
        self.assertEqual(re_pf["decision"], c.FAIL_CLOSED)
        self.assertIn("PREFLIGHT_REENTRY_FORBIDDEN:PREFLIGHT_PASSED", re_pf["reason_codes"])
        self.assertFalse(g3.preflight_passed)
        self.assertIsNone(g3.bound_contract_sha256)
        ap3 = g3.consume_approval("APR-SYN-RT-01")
        self.assertEqual(ap3["decision"], c.FAIL_CLOSED)
        self.assertIn("PREFLIGHT_REQUIRED", ap3["reason_codes"])

        # 4) 정상 종료(결과 잠금) 복구 객체의 재사전검사 → OUTCOME_LOCKED_REENTRY_FORBIDDEN.
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td, case_id=CASE)
            g4 = bg.BudgetGuard.recover(rt.synthetic_contract(CASE), DurableStore(td), CASE, now=NOW)
            self.assertTrue(g4.outcome_locked)
            r4 = g4.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)
            self.assertEqual(r4["decision"], c.FAIL_CLOSED)
            self.assertIn("OUTCOME_LOCKED_REENTRY_FORBIDDEN:COMPLETED_REVIEW_REQUIRED", r4["reason_codes"])
            self.assertIn("PREFLIGHT_REENTRY_FORBIDDEN:ACTIVE", r4["reason_codes"])
            self.assertFalse(g4.preflight_passed)
            inv4 = g4.begin_invocation("INV-AFTER-REPRE")
            self.assertEqual(inv4["decision"], c.FAIL_CLOSED)
            # 영속 상태의 결과 잠금은 변경되지 않는다.
            self.assertTrue(DurableStore(td).read_state(CASE)["outcome_locked"])


class TestR12S07UncertainPostSendAccounting(unittest.TestCase):
    def test_r12_s07_post_send_receipt_missing_or_lost_not_confirmed_zero_usage(self):
        """R12-S07 S07 송신 후 수신 확인 유실·응답 유실 → 미송신·무비용 0 단정 금지"""
        # 직접 가드: 송신 후 수신 확인 누락 → 0 사용량 정산 금지·불확실 상태 보존.
        g = _ready_guard()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        self.assertEqual(g.begin_metered_request("INV-1")["decision"], c.PASS)
        s = g.settle_uncertain_transmission("INV-1", "SENT_RECEIPT_MISSING", reason_codes=["RECEIPT_CONFIRMATION_MISSING"])
        self.assertEqual(s["decision"], c.FAIL_CLOSED)
        self.assertIn("POST_SEND_USAGE_UNCONFIRMED", s["reason_codes"])
        self.assertIn("RECEIPT_CONFIRMATION_MISSING", s["reason_codes"])
        self.assertFalse(s["details"]["usage_confirmed_zero"])
        self.assertEqual(s["details"]["usage_state"], "UNCONFIRMED_POST_SEND")
        self.assertEqual(g.ledger["metered_requests"], 1)  # 이미 관측된 요청은 보존(0으로 단정 금지)
        self.assertEqual(g.state, "INCOMPLETE")
        self.assertEqual(len(g.uncertain_transmissions), 1)

        # 송신 후 응답 유실 → 사용량·실행 여부 불확실.
        g2 = _ready_guard()
        g2.begin_invocation("INV-2")
        g2.begin_metered_request("INV-2")
        s2 = g2.settle_uncertain_transmission("INV-2", "SEND_OUTCOME_UNCERTAIN", reason_codes=["SENDER_ERROR"])
        self.assertEqual(s2["decision"], c.FAIL_CLOSED)
        self.assertIn("POST_SEND_OUTCOME_UNCERTAIN", s2["reason_codes"])
        self.assertEqual(s2["details"]["usage_state"], "UNCERTAIN_POST_SEND")
        self.assertFalse(s2["details"]["usage_confirmed_zero"])
        # 송신 전 차단 상태는 이 불확실 정산 경로로 처리할 수 없다.
        g3 = _ready_guard()
        g3.begin_invocation("INV-3")
        g3.begin_metered_request("INV-3")
        s3 = g3.settle_uncertain_transmission("INV-3", "NOT_SENT_BLOCKED")
        self.assertEqual(s3["decision"], c.FAIL_CLOSED)
        self.assertIn("NOT_A_POST_SEND_UNCERTAINTY", s3["reason_codes"])

        # 왕복 경로: 수신 확인이 돌아오지 않는 메일박스 → 송신 후 불확실, 0 사용량 정산 금지.
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, mailbox=_NoReceiptMailbox(td))
            self.assertEqual(trace.get("failed_at"), "TRANSMISSION")
            d = trace["failure"]["details"]
            self.assertEqual(d["transmission_state"], "SENT_RECEIPT_MISSING")
            self.assertFalse(d["usage_confirmed_zero"])
            self.assertIn("POST_SEND_USAGE_UNCONFIRMED", trace["failure"]["reason_codes"])
            self.assertEqual(trace["ledger_final"]["metered_requests"], 1)
            self.assertEqual(len(trace["uncertain_transmissions"]), 1)
            self.assertEqual(len(rt.LocalMailbox(td).messages(CASE)), 1)
            state = DurableStore(td).read_state(CASE)
            self.assertEqual(state["state"], "INCOMPLETE")
            self.assertEqual(len(state["uncertain_transmissions"]), 1)


class TestR12S08ApprovalConsumptionRequiredForRecovery(unittest.TestCase):
    def test_r12_s08_recovery_requires_approval_consumption_record(self):
        """R12-S08 S08 정상 종료 사건의 승인 소비 기록 누락 → 완전 복구 금지"""
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td, case_id=CASE)
            store = DurableStore(td)
            self.assertTrue(rt.recover_case(td, CASE)["recovery_complete"])
            os.remove(store.approval_path("APR-SYN-RT-01"))
            rec = rt.recover_case(td, CASE)
            self.assertFalse(rec["approval_consumed"])
            self.assertFalse(rec["recovery_complete"])
            self.assertIn("APPROVAL_CONSUMPTION_RECORD_MISSING", rec["recovery_reasons"])


class TestR12S09OutcomeLockRequiredForRecovery(unittest.TestCase):
    def test_r12_s09_recovery_requires_outcome_lock_for_completed_case(self):
        """R12-S09 S09 정상 종료 사건의 결과 잠금 누락 → 완전 복구 금지"""
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td, case_id=CASE)
            store = DurableStore(td)
            st = store.read_state(CASE)
            st["outcome_locked"] = False
            store.write_state(CASE, st)
            rec = rt.recover_case(td, CASE)
            self.assertFalse(rec["outcome_locked"])
            self.assertFalse(rec["recovery_complete"])
            self.assertTrue(
                any(x.startswith("OUTCOME_LOCK_MISSING") for x in rec["recovery_reasons"]),
                rec["recovery_reasons"],
            )

            # 사건 상태·승인 대상 불일치 → 복구 거부.
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td, case_id=CASE)
            store = DurableStore(td)
            ap = store.read_approval("APR-SYN-RT-01")
            ap["contract_sha256"] = "0" * 64
            with open(store.approval_path("APR-SYN-RT-01"), "w", encoding="utf-8") as fh:
                json.dump(ap, fh)
            rec = rt.recover_case(td, CASE)
            self.assertFalse(rec["recovery_complete"])
            self.assertTrue(rec["recovery_refused"])
            self.assertIn("APPROVAL_TARGET_CONTRACT_MISMATCH", rec["recovery_refused_reasons"])

        # 사고 사건을 정상 사건으로 복원하지 않는다.
        with tempfile.TemporaryDirectory() as td:
            rt.run_roundtrip(td, case_id=CASE)
            store = DurableStore(td)
            st = store.read_state(CASE)
            st["status"] = "INCIDENT_BLOCKED"
            st["conditions"] = ["INCIDENT_BLOCKED", "SENSITIVE_TRANSMISSION_SUSPECTED"]
            store.write_state(CASE, st)
            rec = rt.recover_case(td, CASE)
            self.assertFalse(rec["recovery_complete"])
            self.assertEqual(rec["state_phase"], "INCIDENT_BLOCKED")
            self.assertEqual(rec["status"], "INCIDENT_BLOCKED")
            self.assertIn("INCIDENT_PRESERVED_NORMAL_COMPLETION_FORBIDDEN", rec["recovery_reasons"])


class TestR12S12InflightOutputAndSettlement(unittest.TestCase):
    def test_r12_s12_inflight_output_observed_once_and_cap_enforced(self):
        """R12-S12 S12 출력 실행 중 관측 후 종료 정산 → 출력 1회 반영·상한 준수"""
        # 정상 왕복: 각 호출이 실행 중 write_output을 실제로 행사하고 종료 정산과 1회만 합산한다.
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, case_id=CASE)
            self.assertNotIn("failed_at", trace, trace.get("failure"))
            obs = trace["inflight_output_observations"]
            self.assertEqual(len(obs), 3)
            self.assertTrue(all(o["decision"] == c.PASS for o in obs))
            self.assertEqual([o["output_bytes_observed"] for o in obs], [2000, 4000, 6000])
            for rec in trace["metering_reconciliations"]:
                self.assertEqual(rec["observed"]["write_output_calls"], 1)
                self.assertEqual(rec["observed"]["output_bytes"], 2000)
                self.assertEqual(rec["reported"]["output_bytes"], 2000)
                self.assertEqual(rec["applied_delta"]["output_bytes"], 0)
                self.assertTrue(rec["match"])
            self.assertEqual(trace["ledger_final"]["output_bytes"], 6000)

        # 출력 상한: 상한 초과분은 반영 전 차단되고 관측분만 보존한다.
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, case_id=CASE, contract_overrides={"max_output_volume": 4500})
            self.assertEqual(trace.get("failed_at"), "OUTPUT_CAP")
            self.assertIn("OUTPUT_CAP_ENFORCEMENT_BLOCKED", trace["failure"]["reason_codes"])
            self.assertEqual(trace["failure"]["details"]["aborted_state"], "STOPPED")
            self.assertEqual(trace["ledger_final"]["output_bytes"], 4000)
            self.assertLessEqual(trace["ledger_final"]["output_bytes"], 4500)
            self.assertEqual(len(rt.LocalMailbox(td).messages(CASE)), 4)
            self.assertEqual(DurableStore(td).read_state(CASE)["state"], "STOPPED")

        # 직접 가드: 다중 청크 관측 후 종료 정산 → 1회 반영·상한 준수.
        g = _ready_guard(max_output_volume=1000)
        g.begin_invocation("INV-1")
        self.assertEqual(g.write_output("INV-1", b"a" * 600)["decision"], c.PASS)
        self.assertEqual(g.write_output("INV-1", b"b" * 400)["decision"], c.PASS)
        blocked = g.write_output("INV-1", b"c" * 50)
        self.assertEqual(blocked["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTPUT_CAP_ENFORCEMENT_BLOCKED", blocked["reason_codes"])
        self.assertEqual(g.ledger["output_bytes"], 1000)
        end = g.end_invocation("INV-1", rt.synthetic_usage(output_bytes=1000))
        self.assertEqual(end["decision"], c.PASS, end["reason_codes"])
        self.assertEqual(g.ledger["output_bytes"], 1000)
        self.assertEqual(g.reconciliation[-1]["applied_delta"]["output_bytes"], 0)
        self.assertTrue(g.reconciliation[-1]["match"])


if __name__ == "__main__":
    unittest.main()
