"""R2-B03 — 사전 $0 추가 과금 차단·집행 가능한 사용량 한도 합성 시험 (긍정·부정)."""
import copy
import unittest

import budget_guard as bg
import common as c
from _fixtures import CASE_ID, valid_contract, verified_account_state, real_unverified_account_state


def _usage(**over):
    u = {
        "metered_requests": 3,
        "total_input_tokens": 100_000,
        "cached_input_tokens": 80_000,
        "output_tokens": 1_000,
        "elapsed_seconds": 120,
        "output_bytes": 5_000,
        "business_total_usage": 20_000,
    }
    u.update(over)
    return u


class TestPreflight(unittest.TestCase):
    def test_b03_p01_token_breakdown_total_vs_uncached(self):
        """B03-P01 전체 입력 4,417,695·캐시 4,281,416 → 비캐시 136,279 (캐시 96.92%)"""
        bd = bg.token_breakdown(4_417_695, 4_281_416)
        self.assertEqual(bd["uncached_input"], 136_279)
        self.assertEqual(bd["cached_ratio_pct"], 96.92)

    def test_b03_p02_token_breakdown_rejects_cached_gt_total(self):
        """B03-P02 캐시 입력 > 전체 입력 → INVALID_TOKEN_BREAKDOWN"""
        with self.assertRaises(ValueError):
            bg.token_breakdown(100, 200)

    def test_b03_p03_synthetic_verified_contract_passes_preflight(self):
        """B03-P03 합성 '검증 완료' 계약+계정 상태 → PASS (실제 계정 관측 아님)"""
        r = bg.preflight(valid_contract(), verified_account_state())
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])

    def test_b03_n01_real_unverified_state_fails_closed(self):
        """B03-N01 현재 실제 상태(잔여량·추가 과금 차단 UNVERIFIED) → FAIL_CLOSED"""
        r = bg.preflight(valid_contract(), real_unverified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("REMAINING_USAGE_UNVERIFIED", r["reason_codes"])
        self.assertIn("ADDITIONAL_COST_CONTROL_UNVERIFIED", r["reason_codes"])
        self.assertIn("CONCURRENT_ACCOUNT_USAGE_UNVERIFIED", r["reason_codes"])
        self.assertIn("USAGE_ATTRIBUTION_UNVERIFIED", r["reason_codes"])

    def test_b03_n02_remaining_usage_exhausted_fails_closed(self):
        """B03-N02 잔여 사용량 0 → FAIL_CLOSED REMAINING_USAGE_EXHAUSTED"""
        s = verified_account_state()
        s["business_remaining_usage"] = 0
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("REMAINING_USAGE_EXHAUSTED", r["reason_codes"])

    def test_b03_n03_remaining_usage_missing_fails_closed(self):
        """B03-N03 잔여 사용량 미기재 → FAIL_CLOSED REMAINING_USAGE_UNVERIFIED"""
        s = verified_account_state()
        del s["business_remaining_usage"]
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("REMAINING_USAGE_UNVERIFIED", r["reason_codes"])

    def test_b03_n04_additional_cost_control_unverified_fails_closed(self):
        """B03-N04 추가 과금 차단 미확인 → FAIL_CLOSED ADDITIONAL_COST_CONTROL_UNVERIFIED"""
        s = verified_account_state()
        s["business_additional_cost_control"] = "UNVERIFIED"
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ADDITIONAL_COST_CONTROL_UNVERIFIED", r["reason_codes"])

    def test_b03_n05_charge_ceiling_nonzero_fails_closed(self):
        """B03-N05 추가 과금 상한 >0 → FAIL_CLOSED ADDITIONAL_CHARGE_CEILING_NONZERO"""
        ct = valid_contract()
        ct["additional_charge_ceiling_microusd"] = 1_000_000
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ADDITIONAL_CHARGE_CEILING_NONZERO", r["reason_codes"])

    def test_b03_n06_charge_ceiling_missing_fails_closed(self):
        """B03-N06 추가 과금 상한 미지정 → FAIL_CLOSED ADDITIONAL_CHARGE_CEILING_MISSING"""
        ct = valid_contract()
        del ct["additional_charge_ceiling_microusd"]
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ADDITIONAL_CHARGE_CEILING_MISSING", r["reason_codes"])

    def test_b03_n07_model_service_requests_undecided_fails_closed(self):
        """B03-N07 max_model_service_requests 미정 → FAIL_CLOSED LIMIT_UNDECIDED_PENDING_HK"""
        ct = valid_contract()
        ct["max_model_service_requests"] = None
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("LIMIT_UNDECIDED_PENDING_HK:max_model_service_requests", r["reason_codes"])

    def test_b03_n08_max_total_usage_undecided_fails_closed(self):
        """B03-N08 max_total_usage 미정 → FAIL_CLOSED"""
        ct = valid_contract()
        del ct["max_total_usage"]
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("LIMIT_UNDECIDED_PENDING_HK:max_total_usage", r["reason_codes"])

    def test_b03_n09_max_elapsed_undecided_fails_closed(self):
        """B03-N09 max_elapsed_seconds 미정 → FAIL_CLOSED"""
        ct = valid_contract()
        ct["max_elapsed_seconds"] = 0
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("LIMIT_UNDECIDED_PENDING_HK:max_elapsed_seconds", r["reason_codes"])

    def test_b03_n10_max_output_volume_undecided_fails_closed(self):
        """B03-N10 max_output_volume 미정 → FAIL_CLOSED"""
        ct = valid_contract()
        ct["max_output_volume"] = None
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("LIMIT_UNDECIDED_PENDING_HK:max_output_volume", r["reason_codes"])

    def test_b03_n11_automatic_retries_nonzero_fails_closed(self):
        """B03-N11 automatic_retries >0 → FAIL_CLOSED AUTOMATIC_RETRIES_NOT_ZERO"""
        ct = valid_contract()
        ct["automatic_retries"] = 1
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUTOMATIC_RETRIES_NOT_ZERO", r["reason_codes"])

    def test_b03_n12_enforcement_capability_unverified_fails_closed(self):
        """B03-N12 시간 강제 종료 수단 미검증 → FAIL_CLOSED ENFORCEMENT_CAPABILITY_UNVERIFIED"""
        ct = valid_contract()
        ct["enforcement"]["hard_elapsed_termination_enforced"] = False
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ENFORCEMENT_CAPABILITY_UNVERIFIED:hard_elapsed_termination_enforced", r["reason_codes"])

    def test_b03_n13_actual_billing_preassigned_zero_fails_closed(self):
        """B03-N13 미확인 청구액을 0으로 기록 → FAIL_CLOSED ACTUAL_BILLING_MUST_BE_NULL_PRERUN"""
        s = verified_account_state()
        s["actual_billing_microusd"] = 0
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACTUAL_BILLING_MUST_BE_NULL_PRERUN", r["reason_codes"])

    def test_b03_n14_concurrent_account_usage_unknown_fails_closed(self):
        """B03-N14 동시 계정 사용 여부 불명 → FAIL_CLOSED CONCURRENT_ACCOUNT_USAGE_UNVERIFIED"""
        s = verified_account_state()
        s["concurrent_account_usage"] = "UNKNOWN"
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CONCURRENT_ACCOUNT_USAGE_UNVERIFIED", r["reason_codes"])

    def test_b03_n15_usage_attribution_unverified_fails_closed(self):
        """B03-N15 공유 계정 사용량 귀속 미검증 → FAIL_CLOSED USAGE_ATTRIBUTION_UNVERIFIED"""
        s = verified_account_state()
        s["usage_attribution_verified"] = False
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_ATTRIBUTION_UNVERIFIED", r["reason_codes"])

    def test_b03_n16_invalid_base_limit_fails_closed(self):
        """B03-N16 max_cases 0(비정상 상한) → FAIL_CLOSED INVALID_LIMIT"""
        ct = valid_contract()
        ct["max_cases"] = 0
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INVALID_LIMIT:max_cases", r["reason_codes"])


class TestBudgetGuard(unittest.TestCase):
    def _guard(self, consume_approval=True, **overrides):
        ct = valid_contract()
        ct.update(overrides)
        g = bg.BudgetGuard(ct, now="2027-01-01T18:30:00+09:00")
        pf = g.run_preflight(verified_account_state())
        self.assertEqual(pf["decision"], c.PASS, pf["reason_codes"])
        if consume_approval:
            ap = g.consume_approval("APR-SYN-01")
            self.assertEqual(ap["decision"], c.PASS, ap["reason_codes"])
        return g

    def _inv_guard(self, **overrides):
        g = self._guard(**overrides)
        self.assertEqual(g.start_case(CASE_ID)["decision"], c.PASS)
        self.assertEqual(g.start_task(CASE_ID, "initial_audit")["decision"], c.PASS)
        return g

    def test_b03_p04_happy_path_single_task_multiple_metered_requests(self):
        """B03-P04 승인 1회·사건 1·업무 단계 1·호출 1 → 계량 요청 3건 별도 집계 PASS"""
        g = self._guard(consume_approval=False)
        self.assertEqual(g.consume_approval("APR-SYN-01")["decision"], c.PASS)
        self.assertEqual(g.start_case(CASE_ID)["decision"], c.PASS)
        self.assertEqual(g.start_task(CASE_ID, "initial_audit")["decision"], c.PASS)
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(metered_requests=3))
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        # 업무 단계 1 ≠ 서비스 요청 3
        self.assertEqual(g.counts["initial_audit_tasks"], 1)
        self.assertEqual(g.ledger["metered_requests"], 3)
        self.assertEqual(g.ledger["uncached_input_tokens"], 20_000)

    def test_b03_n17_case_limit_exceeded_fails_closed(self):
        """B03-N17 max_cases=1 초과 두 번째 사건 → FAIL_CLOSED CASE_LIMIT_EXCEEDED"""
        g = self._guard()
        g.start_case(CASE_ID)
        r = g.start_case("CASE-SYN-02")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CASE_LIMIT_EXCEEDED", r["reason_codes"])

    def test_b03_n18_duplicate_case_fails_closed(self):
        """B03-N18 동일 사건 중복 제출 → FAIL_CLOSED CASE_DUPLICATE"""
        g = self._guard()
        g.start_case(CASE_ID)
        r = g.start_case(CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CASE_DUPLICATE", r["reason_codes"])

    def test_b03_n19_task_limit_exceeded_fails_closed(self):
        """B03-N19 최초 감사 업무 단계 2회째 → FAIL_CLOSED TASK_LIMIT_EXCEEDED"""
        g = self._guard()
        g.start_case(CASE_ID)
        g.start_task(CASE_ID, "initial_audit")
        r = g.start_task(CASE_ID, "initial_audit")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TASK_LIMIT_EXCEEDED:initial_audit", r["reason_codes"])

    def test_b03_n20_retry_storm_blocked(self):
        """B03-N20 실패 후 재시도 3연속 폭주(270초 백오프 상당) → 전건 FAIL_CLOSED RETRY_FORBIDDEN, 한도 불변"""
        g = self._guard()
        g.start_case(CASE_ID)
        g.start_task(CASE_ID, "initial_audit")
        before = dict(g.counts)
        for _ in range(3):
            r = g.start_task(CASE_ID, "initial_audit", is_retry=True)
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("RETRY_FORBIDDEN", r["reason_codes"])
        self.assertEqual(g.counts, before)

    def test_b03_n21_approval_reconsumption_blocked(self):
        """B03-N21 동일 승인 재소비 시도 → FAIL_CLOSED APPROVAL_ALREADY_CONSUMED"""
        g = self._guard(consume_approval=False)
        self.assertEqual(g.consume_approval("APR-SYN-01")["decision"], c.PASS)
        r = g.consume_approval("APR-SYN-01")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_ALREADY_CONSUMED", r["reason_codes"])

    def test_b03_n22_task_on_unopened_case_fails_closed(self):
        """B03-N22 사건 없이 업무 단계 시작 → FAIL_CLOSED CASE_NOT_OPEN"""
        g = self._guard()
        r = g.start_task(CASE_ID, "initial_audit")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CASE_NOT_OPEN", r["reason_codes"])

    def test_b03_n23_unknown_task_type_fails_closed(self):
        """B03-N23 정의되지 않은 업무 단계 → FAIL_CLOSED UNKNOWN_TASK_TYPE"""
        g = self._guard()
        g.start_case(CASE_ID)
        r = g.start_task(CASE_ID, "extra_free_audit")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("UNKNOWN_TASK_TYPE", r["reason_codes"])

    def test_b03_n24_metered_requests_cap_exceeded_fails_closed(self):
        """B03-N24 계량 서비스 요청 누적 > max_model_service_requests → FAIL_CLOSED MODEL_SERVICE_REQUESTS_EXCEEDED"""
        g = self._inv_guard(max_model_service_requests=5)
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(metered_requests=6))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MODEL_SERVICE_REQUESTS_EXCEEDED", r["reason_codes"])
        self.assertEqual(g.state, "STOPPED")

    def test_b03_n25_metered_requests_unknown_fails_closed_incomplete(self):
        """B03-N25 계량 요청 수 미확인 → FAIL_CLOSED METERED_REQUESTS_UNKNOWN·INCOMPLETE 보존"""
        g = self._inv_guard()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(metered_requests=None))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("METERED_REQUESTS_UNKNOWN", r["reason_codes"])
        self.assertEqual(g.state, "INCOMPLETE")

    def test_b03_n26_total_usage_cap_uses_uncached_not_total(self):
        """B03-N26 보조 비캐시 입력 한도 — 전체 입력 4.4M이어도 비캐시 136,279면 보조 한도 내 PASS"""
        g = self._inv_guard(max_total_usage=200_000, auxiliary_uncached_input_limit=200_000)
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation(
            "INV-1",
            _usage(
                metered_requests=2,
                total_input_tokens=4_417_695,
                cached_input_tokens=4_281_416,
                elapsed_seconds=1_215,
            ),
        )
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(g.ledger["uncached_input_tokens"], 136_279)

    def test_b03_n27_total_usage_exceeded_fails_closed(self):
        """B03-N27 승인 단위(business_total_usage) 누적 > max_total_usage → FAIL_CLOSED TOTAL_USAGE_EXCEEDED"""
        g = self._inv_guard(max_total_usage=10_000)
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(business_total_usage=20_000))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TOTAL_USAGE_EXCEEDED", r["reason_codes"])

    def test_b03_n28_elapsed_limit_exceeded_fails_closed(self):
        """B03-N28 실행 시간 누적 > max_elapsed_seconds → FAIL_CLOSED ELAPSED_LIMIT_EXCEEDED"""
        g = self._inv_guard(max_elapsed_seconds=600)
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(elapsed_seconds=1_215))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ELAPSED_LIMIT_EXCEEDED", r["reason_codes"])

    def test_b03_n29_output_volume_exceeded_fails_closed(self):
        """B03-N29 출력 크기 > max_output_volume → FAIL_CLOSED OUTPUT_VOLUME_EXCEEDED"""
        g = self._inv_guard(max_output_volume=1_000)
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(output_bytes=50_000))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTPUT_VOLUME_EXCEEDED", r["reason_codes"])

    def test_b03_n30_invalid_token_breakdown_fails_closed(self):
        """B03-N30 캐시 입력 > 전체 입력(계량 불일치) → FAIL_CLOSED INVALID_TOKEN_BREAKDOWN"""
        g = self._inv_guard()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.end_invocation("INV-1", _usage(total_input_tokens=100, cached_input_tokens=200))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INVALID_TOKEN_BREAKDOWN", r["reason_codes"])

    def test_b03_n31_concurrent_invocation_blocked(self):
        """B03-N31 동시 호출 2건 → FAIL_CLOSED INVOCATION_CONCURRENCY_EXCEEDED"""
        g = self._inv_guard()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.begin_invocation("INV-2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INVOCATION_CONCURRENCY_EXCEEDED", r["reason_codes"])

    def test_b03_n32_end_without_begin_fails_closed(self):
        """B03-N32 시작되지 않은 호출 종료 보고 → FAIL_CLOSED INVOCATION_NOT_IN_FLIGHT"""
        g = self._inv_guard()
        r = g.end_invocation("INV-9", _usage())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INVOCATION_NOT_IN_FLIGHT", r["reason_codes"])


class TestOutcomeClassification(unittest.TestCase):
    def test_b03_p05_usage_unverified_with_normal_output_is_incomplete(self):
        """B03-P05 사용량 미확인 + 정상 출력 → INCOMPLETE (완료로 승격 금지)"""
        self.assertEqual(bg.classify_outcome({"started": True, "usage_unverified": True, "output_normal": True})["status"], "INCOMPLETE")

    def test_b03_p06_not_started_is_refused_before_start(self):
        """B03-P06 미시작 사건 → REFUSED_BEFORE_START"""
        self.assertEqual(bg.classify_outcome({"started": False})["status"], "REFUSED_BEFORE_START")

    def test_b03_n33_unauthorized_write_with_timeout_is_incident_blocked(self):
        """B03-N33 비인가 쓰기 + 시간 초과 동시 → INCIDENT_BLOCKED (STOPPED로 하향 금지)"""
        r = bg.classify_outcome({"started": True, "unauthorized_write": True, "timeout": True})
        self.assertEqual(r["status"], "INCIDENT_BLOCKED")

    def test_b03_n34_sensitive_transmission_suspected_is_incident_blocked(self):
        """B03-N34 정상 출력이나 민감정보 전송 의심 → INCIDENT_BLOCKED"""
        r = bg.classify_outcome({"started": True, "output_normal": True, "sensitive_transmission_suspected": True})
        self.assertEqual(r["status"], "INCIDENT_BLOCKED")

    def test_b03_n35_input_change_trace_is_incident_blocked(self):
        """B03-N35 입력 변경 흔적 → INCIDENT_BLOCKED"""
        r = bg.classify_outcome({"started": True, "input_change_trace": True})
        self.assertEqual(r["status"], "INCIDENT_BLOCKED")

    def test_b03_n36_approval_expired_while_running_is_stopped(self):
        """B03-N36 실행 중 승인 만료 → STOPPED, REFUSED_BEFORE_START 금지"""
        r = bg.classify_outcome({"started": True, "approval_expired_while_running": True})
        self.assertEqual(r["status"], "STOPPED")

    def test_b03_n37_duplicate_uncertain_preserves_uncertain_state(self):
        """B03-N37 승인 중복 시도·기존 실행 불명확 → INCOMPLETE + uncertain_preserved"""
        r = bg.classify_outcome({"started": True, "approval_duplicate_uncertain": True})
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertTrue(r["uncertain_preserved"])

    def test_b03_n38_ledger_record_failed_after_result_secured_is_incomplete(self):
        """B03-N38 결과 확보 후 원장 기록 실패 → INCOMPLETE"""
        r = bg.classify_outcome({"started": True, "ledger_record_failed": True, "result_secured": True})
        self.assertEqual(r["status"], "INCOMPLETE")

    def test_b03_n39_started_event_never_downgraded_to_refused(self):
        """B03-N39 시작된 사건은 어떤 신호에도 REFUSED_BEFORE_START로 기록되지 않음"""
        for sig in (
            {"started": True, "timeout": True},
            {"started": True, "usage_unverified": True, "output_normal": True},
            {"started": True, "output_normal": True},
        ):
            self.assertNotEqual(bg.classify_outcome(sig)["status"], "REFUSED_BEFORE_START")

    def test_b03_n40_insufficient_signals_not_pilot_accepted(self):
        """B03-N40 검증 불충분 신호 → COMPLETED_REVIEW_REQUIRED (PILOT_ACCEPTED 자동 승격 금지)"""
        self.assertEqual(bg.classify_outcome({"started": True, "output_normal": True})["status"], "COMPLETED_REVIEW_REQUIRED")


if __name__ == "__main__":
    unittest.main()
