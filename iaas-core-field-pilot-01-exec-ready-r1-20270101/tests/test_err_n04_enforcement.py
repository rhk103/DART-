"""ER-N04 표적 반례 — 사후 계량·탐지 vs 실행 전/중 강제 차단 분리, 계량 단위·수치 검증."""
import unittest

import budget_guard as bg
import common as c
from _fixtures import CASE_ID, valid_contract, verified_account_state

NOW = "2027-01-01T18:30:00+09:00"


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


class TestUnitsAndLimits(unittest.TestCase):
    def test_ern04_n01_missing_contract_usage_unit_denied(self):
        """ERN04-N01 계약 승인 사용량 단위 누락 → USAGE_UNIT_MISSING"""
        ct = valid_contract()
        del ct["max_total_usage_unit"]
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_UNIT_MISSING:max_total_usage_unit", r["reason_codes"])

    def test_ern04_n02_contract_usage_unit_mismatch_denied(self):
        """ERN04-N02 계약 단위가 비캐시 입력으로 치환 → USAGE_UNIT_MISMATCH (동일시 금지)"""
        ct = valid_contract()
        ct["max_total_usage_unit"] = "uncached_input_tokens"
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_UNIT_MISMATCH:max_total_usage_unit", r["reason_codes"])

    def test_ern04_n03_account_remaining_unit_mismatch_denied(self):
        """ERN04-N03 계정 잔여량 단위 불일치 → USAGE_UNIT_MISMATCH:business_remaining_usage_unit"""
        s = verified_account_state()
        s["business_remaining_usage_unit"] = "uncached_input_tokens"
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_UNIT_MISMATCH:business_remaining_usage_unit", r["reason_codes"])

    def test_ern04_n04_account_remaining_unit_missing_denied(self):
        """ERN04-N04 계정 잔여량 단위 누락 → USAGE_UNIT_MISSING"""
        s = verified_account_state()
        del s["business_remaining_usage_unit"]
        r = bg.preflight(valid_contract(), s)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_UNIT_MISSING:business_remaining_usage_unit", r["reason_codes"])

    def test_ern04_n05_contract_limit_exceeds_remaining_usage_denied(self):
        """ERN04-N05 계약 상한 > 확인된 잔여량 → CONTRACT_LIMIT_EXCEEDS_REMAINING_USAGE"""
        ct = valid_contract()
        ct["max_total_usage"] = 300_000
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CONTRACT_LIMIT_EXCEEDS_REMAINING_USAGE", r["reason_codes"])

    def test_ern04_n06_auxiliary_uncached_limit_missing_denied(self):
        """ERN04-N06 보조 비캐시 입력 상한 누락 → INVALID_LIMIT"""
        ct = valid_contract()
        del ct["auxiliary_uncached_input_limit"]
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INVALID_LIMIT:auxiliary_uncached_input_limit", r["reason_codes"])

    def test_ern04_n07_auxiliary_unit_mismatch_denied(self):
        """ERN04-N07 보조 지표 단위 불일치 → USAGE_UNIT_MISMATCH:auxiliary_uncached_input_unit"""
        ct = valid_contract()
        ct["auxiliary_uncached_input_unit"] = "tokens"
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_UNIT_MISMATCH:auxiliary_uncached_input_unit", r["reason_codes"])


class TestMeteringValidationAndPreemption(unittest.TestCase):
    def _ready(self, **over):
        ct = valid_contract()
        ct.update(over)
        g = bg.BudgetGuard(ct, now=NOW)
        self.assertEqual(g.run_preflight(verified_account_state())["decision"], c.PASS)
        self.assertEqual(g.consume_approval("APR-SYN-01")["decision"], c.PASS)
        self.assertEqual(g.start_case(CASE_ID)["decision"], c.PASS)
        self.assertEqual(g.start_task(CASE_ID, "initial_audit")["decision"], c.PASS)
        return g

    def test_ern04_n08_uncached_aux_limit_exceeded(self):
        """ERN04-N08 비캐시 입력 보조 상한 초과 → AUX_UNCACHED_INPUT_LIMIT_EXCEEDED (별도 지표)"""
        g = self._ready(auxiliary_uncached_input_limit=10_000)
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(total_input_tokens=100_000, cached_input_tokens=80_000, business_total_usage=5_000))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUX_UNCACHED_INPUT_LIMIT_EXCEEDED", r["reason_codes"])
        self.assertEqual(g.ledger["business_total_usage"], 5_000)

    def test_ern04_n09_uncached_not_conflated_with_business_total(self):
        """ERN04-N09 비캐시 136,279 > max_total_usage 10,000이라도 business_total 5,000이면 총사용량 PASS"""
        g = self._ready(max_total_usage=10_000, auxiliary_uncached_input_limit=200_000)
        g.begin_invocation("INV-1")
        r = g.end_invocation(
            "INV-1",
            _usage(total_input_tokens=4_417_695, cached_input_tokens=4_281_416, business_total_usage=5_000, elapsed_seconds=60),
        )
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(g.ledger["uncached_input_tokens"], 136_279)
        self.assertEqual(g.ledger["business_total_usage"], 5_000)

    def test_ern04_n10_business_total_exceeds_even_when_uncached_small(self):
        """ERN04-N10 비캐시가 작아도 승인 단위 business_total_usage 초과 → TOTAL_USAGE_EXCEEDED"""
        g = self._ready(max_total_usage=10_000)
        g.begin_invocation("INV-1")
        r = g.end_invocation(
            "INV-1",
            _usage(total_input_tokens=1_000, cached_input_tokens=900, business_total_usage=10_001),
        )
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TOTAL_USAGE_EXCEEDED", r["reason_codes"])

    def test_ern04_n11_float_output_tokens_rejected_without_ledger_change(self):
        """ERN04-N11 output_tokens 실수(1.5) → USAGE_FIELD_INVALID, 장부 무변경·INCOMPLETE"""
        g = self._ready()
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(output_tokens=1.5))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_FIELD_INVALID:output_tokens", r["reason_codes"])
        self.assertEqual(g.ledger["business_total_usage"], 0)
        self.assertEqual(g.ledger["metered_requests"], 0)
        self.assertEqual(g.ledger["invocations"], [])
        self.assertEqual(g.state, "INCOMPLETE")
        self.assertEqual(len(g.rejected_metering), 1)

    def test_ern04_n12_negative_elapsed_rejected_without_ledger_change(self):
        """ERN04-N12 elapsed_seconds 음수 → USAGE_FIELD_INVALID:elapsed_seconds, 장부 무변경"""
        g = self._ready()
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(elapsed_seconds=-1))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_FIELD_INVALID:elapsed_seconds", r["reason_codes"])
        self.assertEqual(g.ledger["elapsed_seconds"], 0.0)
        self.assertEqual(g.state, "INCOMPLETE")

    def test_ern04_n13_nan_elapsed_rejected(self):
        """ERN04-N13 elapsed_seconds NaN(비유한) → USAGE_FIELD_INVALID:elapsed_seconds"""
        g = self._ready()
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(elapsed_seconds=float("nan")))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_FIELD_INVALID:elapsed_seconds", r["reason_codes"])

    def test_ern04_n14_inf_elapsed_rejected(self):
        """ERN04-N14 elapsed_seconds inf(비유한) → USAGE_FIELD_INVALID:elapsed_seconds"""
        g = self._ready()
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(elapsed_seconds=float("inf")))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_FIELD_INVALID:elapsed_seconds", r["reason_codes"])

    def test_ern04_n15_bool_elapsed_rejected(self):
        """ERN04-N15 elapsed_seconds True(불리언) → USAGE_FIELD_INVALID:elapsed_seconds"""
        g = self._ready()
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(elapsed_seconds=True))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_FIELD_INVALID:elapsed_seconds", r["reason_codes"])

    def test_ern04_n16_negative_output_bytes_rejected(self):
        """ERN04-N16 output_bytes 음수 → USAGE_FIELD_INVALID:output_bytes, 장부 무변경"""
        g = self._ready()
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(output_bytes=-10))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_FIELD_INVALID:output_bytes", r["reason_codes"])
        self.assertEqual(g.ledger["output_bytes"], 0)

    def test_ern04_n17_missing_business_total_meter_rejected(self):
        """ERN04-N17 business_total_usage 누락 → BUSINESS_TOTAL_USAGE_METER_UNVERIFIED, 장부 무변경"""
        g = self._ready()
        g.begin_invocation("INV-1")
        u = _usage()
        del u["business_total_usage"]
        r = g.end_invocation("INV-1", u)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_FIELD_INVALID:business_total_usage", r["reason_codes"])
        self.assertIn("BUSINESS_TOTAL_USAGE_METER_UNVERIFIED", r["reason_codes"])
        self.assertEqual(g.ledger["business_total_usage"], 0)

    def test_ern04_n18_invalid_metering_cannot_decrease_prior_ledger(self):
        """ERN04-N18 정상 계량 후 음수 계량 → 기존 누적 유지·감소 불가"""
        g = self._ready()
        g.begin_invocation("INV-1")
        self.assertEqual(g.end_invocation("INV-1", _usage(business_total_usage=7_000))["decision"], c.PASS)
        g.end_task("initial_audit")
        g.start_task(CASE_ID, "developer_response")
        g.begin_invocation("INV-2")
        r = g.end_invocation("INV-2", _usage(business_total_usage=-50_000))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertEqual(g.ledger["business_total_usage"], 7_000)

    def test_ern04_n19_preemptive_service_request_cap_blocks_before_send(self):
        """ERN04-N19 begin_metered_request 상한 초과 → 사전 차단(청구 전) MODEL_SERVICE_REQUESTS_EXCEEDED"""
        g = self._ready(max_model_service_requests=2)
        g.begin_invocation("INV-1")
        self.assertEqual(g.begin_metered_request("INV-1")["decision"], c.PASS)
        self.assertEqual(g.begin_metered_request("INV-1")["decision"], c.PASS)
        r = g.begin_metered_request("INV-1")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MODEL_SERVICE_REQUESTS_EXCEEDED", r["reason_codes"])
        self.assertTrue(r["details"]["preemptive"])
        self.assertEqual(g.ledger["metered_requests"], 2)
        self.assertEqual(g.state, "STOPPED")

    def test_ern04_n20_exhausted_request_budget_blocks_new_invocation_before_start(self):
        """ERN04-N20 요청 예산 소진 상태에서 신규 호출 시작 → MODEL_SERVICE_REQUESTS_EXHAUSTED"""
        g = self._ready(max_model_service_requests=1)
        g.begin_invocation("INV-1")
        g.end_invocation("INV-1", _usage(metered_requests=1))
        g.end_task("initial_audit")
        g.start_task(CASE_ID, "developer_response")
        r = g.begin_invocation("INV-2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MODEL_SERVICE_REQUESTS_EXHAUSTED", r["reason_codes"])

    def test_ern04_n21_hard_time_limit_terminates_running_case(self):
        """ERN04-N21 실행 중 하드 시간 상한 초과 tick → HARD_TIME_LIMIT_TERMINATED·STOPPED"""
        g = self._ready(max_elapsed_seconds=600)
        g.begin_invocation("INV-1", now="2027-01-01T18:30:00+09:00")
        self.assertEqual(g.tick_time("2027-01-01T18:35:00+09:00")["decision"], c.PASS)
        r = g.tick_time("2027-01-01T18:41:00+09:00")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("HARD_TIME_LIMIT_TERMINATED", r["reason_codes"])
        self.assertEqual(g.state, "STOPPED")
        self.assertEqual(g.begin_invocation("INV-2")["decision"], c.FAIL_CLOSED)

    def test_ern04_n22_running_approval_expiry_tick_stops(self):
        """ERN04-N22 실행 중 승인 유효 창 경과 tick → APPROVAL_EXPIRED_WHILE_RUNNING·STOPPED"""
        g = self._ready()
        g.begin_invocation("INV-1", now="2027-01-01T18:59:00+09:00")
        r = g.tick_time("2027-01-01T19:00:30+09:00")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_EXPIRED_WHILE_RUNNING", r["reason_codes"])
        self.assertEqual(g.state, "STOPPED")

    def test_ern04_n23_output_cap_preemptively_blocks_chunk(self):
        """ERN04-N23 출력 상한 초과 전 write_output → OUTPUT_CAP_ENFORCEMENT_BLOCKED, 장부 무변경"""
        g = self._ready(max_output_volume=100)
        g.begin_invocation("INV-1")
        self.assertEqual(g.write_output("INV-1", b"a" * 60)["decision"], c.PASS)
        r = g.write_output("INV-1", b"b" * 50)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTPUT_CAP_ENFORCEMENT_BLOCKED", r["reason_codes"])
        self.assertEqual(g.ledger["output_bytes"], 60)
        self.assertEqual(g.write_output("INV-1", b"c" * 40)["decision"], c.PASS)
        self.assertEqual(g.ledger["output_bytes"], 100)

    def test_ern04_n24_exhausted_output_budget_blocks_new_invocation(self):
        """ERN04-N24 출력 예산 소진 후 신규 호출 시작 → OUTPUT_BUDGET_EXHAUSTED"""
        g = self._ready(max_output_volume=100)
        g.begin_invocation("INV-1")
        g.write_output("INV-1", b"a" * 100)
        g.end_invocation("INV-1", _usage(output_bytes=0))
        g.end_task("initial_audit")
        g.start_task(CASE_ID, "developer_response")
        r = g.begin_invocation("INV-2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTPUT_BUDGET_EXHAUSTED", r["reason_codes"])

    def test_ern04_n25_detection_is_not_enforcement(self):
        """ERN04-N25 종료 후 초과 탐지는 detection_only로 표시되고 실행 전 통제를 대체하지 않음"""
        g = self._ready(max_total_usage=10_000)
        g.begin_invocation("INV-1")
        r = g.end_invocation("INV-1", _usage(business_total_usage=12_000))
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(r["details"]["detection_only"])
        self.assertTrue(r["details"]["detected_after_completion"])
        st = g.enforcement_status()
        self.assertEqual(st["separation"]["accounting"], "IMPLEMENTED_SYNTHETIC")
        self.assertEqual(st["separation"]["detection"], "IMPLEMENTED_SYNTHETIC")
        self.assertEqual(st["separation"]["real_account_remaining_usage"], "UNVERIFIED")
        self.assertEqual(st["real_account_enforcement"], "UNVERIFIED")
        self.assertIn("output_cap", st["separation"]["enforcement"])

    def test_ern04_n26_usage_exhausted_blocks_new_invocation(self):
        """ERN04-N26 총사용량 예산 소진 후 신규 호출 → TOTAL_USAGE_BUDGET_EXHAUSTED"""
        g = self._ready(max_total_usage=10_000)
        g.begin_invocation("INV-1")
        self.assertEqual(g.end_invocation("INV-1", _usage(business_total_usage=10_000))["decision"], c.PASS)
        g.end_task("initial_audit")
        g.start_task(CASE_ID, "developer_response")
        r = g.begin_invocation("INV-2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TOTAL_USAGE_BUDGET_EXHAUSTED", r["reason_codes"])


if __name__ == "__main__":
    unittest.main()
