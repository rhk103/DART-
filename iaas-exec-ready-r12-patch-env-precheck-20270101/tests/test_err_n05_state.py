"""ER-N05 표적 반례 — 자동 PILOT_ACCEPTED 제거·사고 신호 우선·복합 장애 보존·단조 상태."""
import itertools
import tempfile
import unittest

import budget_guard as bg
import common as c
from store import DurableStore


def _valid_review(case_id="CASE-SYN-01"):
    return {
        "review_record_id": "REV-SYN-01",
        "reviewer_role": "AUDITOR",
        "independent": True,
        "findings_reviewed": True,
        "case_id": case_id,
    }


def _valid_hk(case_id="CASE-SYN-01"):
    return {
        "decision_id": "HK-DEC-SYN-01",
        "authority": "HK",
        "decision": "ACCEPT",
        "origin": "HK_DIRECT",
        # R1-F04: origin 자기 표기 외에 별도 출처·유효성 증명 필드가 필요하다.
        "decision_source": "HK_DIRECT_AUTHORITY",
        "authority_proof_ref": "HK-PROOF-SYN-01",
        "decision_valid": True,
        "case_id": case_id,
    }


class TestClassifyOutcome(unittest.TestCase):
    def test_ern05_n01_automatic_pilot_accepted_never_returned_sweep(self):
        """ERN05-N01 신호 조합 전수(3×2^8=768)에서 PILOT_ACCEPTED 자동 반환 0건"""
        flags = [
            "unauthorized_write",
            "sensitive_transmission_suspected",
            "input_change_trace",
            "usage_unverified",
            "ledger_record_failed",
            "timeout",
            "approval_expired_while_running",
            "approval_duplicate_uncertain",
        ]
        seen = set()
        for started in (True, False, None):
            for bits in itertools.product((False, True), repeat=len(flags)):
                sig = {"started": started}
                sig.update(dict(zip(flags, bits)))
                r = bg.classify_outcome(sig)
                seen.add(r["status"])
                self.assertNotEqual(r["status"], "PILOT_ACCEPTED", sig)
                self.assertTrue(r["automatic_acceptance_forbidden"])
        self.assertIn("COMPLETED_REVIEW_REQUIRED", seen)

    def test_ern05_n02_all_verified_review_not_required_still_review_required(self):
        """ERN05-N02 모든 검증 신호 + review_required=False여도 COMPLETED_REVIEW_REQUIRED"""
        r = bg.classify_outcome({"started": True, "all_verified": True, "review_required": False, "output_normal": True})
        self.assertEqual(r["status"], "COMPLETED_REVIEW_REQUIRED")

    def test_ern05_n03_sensitive_suspected_without_normal_output_is_incident(self):
        """ERN05-N03 민감정보 전송 의심 — 정상 출력 신호 없어도 INCIDENT_BLOCKED"""
        r = bg.classify_outcome({"started": True, "sensitive_transmission_suspected": True})
        self.assertEqual(r["status"], "INCIDENT_BLOCKED")

    def test_ern05_n04_usage_unverified_without_normal_output_is_incomplete(self):
        """ERN05-N04 사용량 미확인 — 정상 출력 신호 없어도 INCOMPLETE"""
        r = bg.classify_outcome({"started": True, "usage_unverified": True})
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertTrue(r["uncertain_preserved"])

    def test_ern05_n05_ledger_failure_without_result_secured_is_incomplete(self):
        """ERN05-N05 원장 기록 실패 — 결과 확보 신호 없어도 INCOMPLETE(불확실성 보존)"""
        r = bg.classify_outcome({"started": True, "ledger_record_failed": True})
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertTrue(r["uncertain_preserved"])
        self.assertIn("LEDGER_RECORD_FAILED", r["preserved_conditions"])

    def test_ern05_n06_start_unknown_not_refused_before_start(self):
        """ERN05-N06 실행 시작 여부 불명(started 누락) → INCOMPLETE, REFUSED_BEFORE_START 단정 금지"""
        r = bg.classify_outcome({"output_normal": True})
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertTrue(r["execution_start_uncertain"])
        self.assertNotEqual(r["status"], "REFUSED_BEFORE_START")

    def test_ern05_n07_prestart_conflict_incident_priority(self):
        """ERN05-N07 started=False + 비인가 쓰기 신호 충돌 → 사고 신호 우선 INCIDENT_BLOCKED"""
        r = bg.classify_outcome({"started": False, "unauthorized_write": True})
        self.assertEqual(r["status"], "INCIDENT_BLOCKED")
        self.assertIn("PRE_START_STATE_CONFLICT", r["preserved_conditions"])

    def test_ern05_n08_stop_and_approval_uncertainty_both_preserved(self):
        """ERN05-N08 중단(timeout) + 승인 소비 불확실 동시 → STOPPED + 불확실성 보존"""
        r = bg.classify_outcome({"started": True, "timeout": True, "approval_consumption_uncertain": True})
        self.assertEqual(r["status"], "STOPPED")
        self.assertTrue(r["uncertain_preserved"])
        self.assertIn("STOPPED", r["preserved_conditions"])
        self.assertIn("APPROVAL_CONSUMPTION_UNCERTAIN", r["preserved_conditions"])

    def test_ern05_n09_composite_failure_preserves_all_conditions(self):
        """ERN05-N09 원장 실패 + 사용량 불명 + 결과 확보 동시 → INCOMPLETE, 두 조건 모두 보존"""
        r = bg.classify_outcome({"started": True, "ledger_record_failed": True, "usage_unverified": True, "result_secured": True})
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertIn("LEDGER_RECORD_FAILED", r["preserved_conditions"])
        self.assertIn("USAGE_UNVERIFIED", r["preserved_conditions"])
        self.assertTrue(r["uncertain_preserved"])

    def test_ern05_n10_incident_beats_stop_and_incomplete_with_all_preserved(self):
        """ERN05-N10 사고+중단+불완전 복합 → INCIDENT_BLOCKED 최우선, STOPPED/INCOMPLETE 조건 보존"""
        r = bg.classify_outcome(
            {
                "started": True,
                "sensitive_transmission_suspected": True,
                "timeout": True,
                "usage_unverified": True,
            }
        )
        self.assertEqual(r["status"], "INCIDENT_BLOCKED")
        for cond in ("INCIDENT_BLOCKED", "STOPPED", "INCOMPLETE", "USAGE_UNVERIFIED"):
            self.assertIn(cond, r["preserved_conditions"])

    def test_ern05_n11_signals_non_dict_preserves_uncertainty(self):
        """ERN05-N11 신호 객체 비정상(None) → INCOMPLETE + 불확실성 보존"""
        r = bg.classify_outcome(None)
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertTrue(r["uncertain_preserved"])


class TestExplicitAcceptanceTransition(unittest.TestCase):
    def test_ern05_n12_automatic_acceptance_without_review_or_hk_denied(self):
        """ERN05-N12 독립 심사·HK 결정 없는 PILOT_ACCEPTED 전이 → FAIL_CLOSED"""
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id="CASE-SYN-01")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INDEPENDENT_REVIEW_MISSING", r["reason_codes"])
        self.assertIn("HK_DECISION_MISSING", r["reason_codes"])
        self.assertIn("AUTOMATIC_ACCEPTANCE_FORBIDDEN", r["reason_codes"])

    def test_ern05_n13_review_without_hk_denied(self):
        """ERN05-N13 독립 심사만 있고 HK 결정 없음 → HK_DECISION_MISSING"""
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id="CASE-SYN-01", independent_review=_valid_review())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("HK_DECISION_MISSING", r["reason_codes"])

    def test_ern05_n14_hk_without_independent_review_denied(self):
        """ERN05-N14 HK 결정만 있고 독립 심사 없음 → INDEPENDENT_REVIEW_MISSING"""
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id="CASE-SYN-01", hk_decision=_valid_hk())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INDEPENDENT_REVIEW_MISSING", r["reason_codes"])

    def test_ern05_n15_self_review_by_pickle_denied(self):
        """ERN05-N15 PICKLE 자가 심사를 독립 심사로 제출 → SELF_REVIEW_FORBIDDEN"""
        rev = _valid_review()
        rev["reviewer_role"] = "PICKLE"
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id="CASE-SYN-01", independent_review=rev, hk_decision=_valid_hk())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SELF_REVIEW_FORBIDDEN", r["reason_codes"])

    def test_ern05_n16_non_hk_or_non_direct_decision_denied(self):
        """ERN05-N16 비-HK 권한·비직접 출처 HK 결정 → HK_AUTHORITY_REQUIRED / HK_DECISION_ORIGIN_INVALID"""
        hk = _valid_hk()
        hk["authority"] = "PICKLE"
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id="CASE-SYN-01", independent_review=_valid_review(), hk_decision=hk)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("HK_AUTHORITY_REQUIRED", r["reason_codes"])

        hk2 = _valid_hk()
        hk2["origin"] = "RELAYED"
        r2 = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id="CASE-SYN-01", independent_review=_valid_review(), hk_decision=hk2)
        self.assertEqual(r2["decision"], c.FAIL_CLOSED)
        self.assertIn("HK_DECISION_ORIGIN_INVALID", r2["reason_codes"])

    def test_ern05_n17_decision_for_other_case_denied(self):
        """ERN05-N17 다른 사건의 HK 결정 → HK_DECISION_CASE_MISMATCH"""
        hk = _valid_hk(case_id="CASE-SYN-OTHER")
        r = bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", case_id="CASE-SYN-01", independent_review=_valid_review(), hk_decision=hk)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("HK_DECISION_CASE_MISMATCH", r["reason_codes"])

    def test_ern05_n18_transition_from_non_completed_denied(self):
        """ERN05-N18 STOPPED에서 PILOT_ACCEPTED 전이 → ACCEPTANCE_ONLY_FROM_COMPLETED_REVIEW_REQUIRED"""
        r = bg.transition_case_state("STOPPED", "PILOT_ACCEPTED", case_id="CASE-SYN-01", independent_review=_valid_review(), hk_decision=_valid_hk())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_ONLY_FROM_COMPLETED_REVIEW_REQUIRED", r["reason_codes"])

    def test_ern05_p01_explicit_review_and_hk_decision_transition_passes(self):
        """ERN05-P01 독립 심사 + 유효 HK 결정 결속 시에만 PILOT_ACCEPTED 전이 PASS (R11-S01 대상 해시·권한 원장 필수)"""
        rec_sha = "a" * 64
        ev_sha = "b" * 64
        entry = bg.make_synthetic_hk_authority_entry(
            proof_ref="HK-PROOF-SYN-01",
            decision_id="HK-DEC-SYN-01",
            case_id="CASE-SYN-01",
            record_sha256=rec_sha,
            evidence_head_sha256=ev_sha,
        )
        r = bg.transition_case_state(
            "COMPLETED_REVIEW_REQUIRED",
            "PILOT_ACCEPTED",
            case_id="CASE-SYN-01",
            independent_review=dict(_valid_review(), record_sha256=rec_sha, evidence_head_sha256=ev_sha),
            hk_decision=dict(_valid_hk(), record_sha256=rec_sha, evidence_head_sha256=ev_sha),
            target_record_sha256=rec_sha,
            target_evidence_head_sha256=ev_sha,
            evidence_verification=c.decision(
                True, [], {"case_id": "CASE-SYN-01", "record_sha256": rec_sha, "evidence_head_sha256": ev_sha}
            ),
            authority_ledger=[entry],
            now="2027-01-01T18:30:00+09:00",
        )
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(r["details"]["bound_review_id"], "REV-SYN-01")
        self.assertEqual(r["details"]["bound_hk_decision_id"], "HK-DEC-SYN-01")

    def test_ern05_n19_downgrade_from_incident_denied(self):
        """ERN05-N19 INCIDENT_BLOCKED → COMPLETED_REVIEW_REQUIRED 하향 전이 → DOWNGRADE_FORBIDDEN"""
        r = bg.transition_case_state("INCIDENT_BLOCKED", "COMPLETED_REVIEW_REQUIRED")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DOWNGRADE_FORBIDDEN:INCIDENT_BLOCKED->COMPLETED_REVIEW_REQUIRED", r["reason_codes"])


class TestOutcomeTrackerMonotonic(unittest.TestCase):
    def test_ern05_n20_incident_not_downgraded_by_later_normal_signal(self):
        """ERN05-N20 사고 후 정상 신호 → INCIDENT_BLOCKED 유지(하향 금지)"""
        tr = bg.OutcomeTracker("CASE-SYN-01")
        first = tr.apply({"started": True, "sensitive_transmission_suspected": True})
        self.assertEqual(first["status"], "INCIDENT_BLOCKED")
        second = tr.apply({"started": True, "output_normal": True})
        self.assertEqual(second["status"], "INCIDENT_BLOCKED")
        self.assertIn("INCIDENT_BLOCKED", second["conditions"])
        self.assertIn("SENSITIVE_TRANSMISSION_SUSPECTED", second["conditions"])

    def test_ern05_n21_tracker_severity_rises_and_never_auto_accepts(self):
        """ERN05-N21 정상 완료 후 불완전 신호 → INCOMPLETE 상승, PILOT_ACCEPTED 미반환"""
        tr = bg.OutcomeTracker("CASE-SYN-01")
        self.assertEqual(tr.apply({"started": True, "output_normal": True})["status"], "COMPLETED_REVIEW_REQUIRED")
        r = tr.apply({"started": True, "usage_unverified": True})
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertNotEqual(r["status"], "PILOT_ACCEPTED")

    def test_ern05_n22_tracker_persists_across_restart(self):
        """ERN05-N22 사고 상태 영속 후 재시작(새 tracker) → 사고 유지·정상 신호로 하향 불가"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            tr1 = bg.OutcomeTracker("CASE-SYN-01", store=store)
            tr1.apply({"started": True, "unauthorized_write": True})
            tr2 = bg.OutcomeTracker("CASE-SYN-01", store=DurableStore(td))
            self.assertEqual(tr2.status, "INCIDENT_BLOCKED")
            r = tr2.apply({"started": True, "output_normal": True})
            self.assertEqual(r["status"], "INCIDENT_BLOCKED")
            self.assertTrue(r["uncertain_preserved"] or "INCIDENT_BLOCKED" in r["conditions"])


if __name__ == "__main__":
    unittest.main()
