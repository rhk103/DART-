"""ER-N03 표적 반례 — 사전검사·승인·사건·업무·호출·원장의 단일 강제 경로."""
import tempfile
import unittest

import budget_guard as bg
import common as c
from _fixtures import CASE_ID, valid_contract, verified_account_state
from store import DurableStore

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


class TestSingleEnforcedPath(unittest.TestCase):
    def _g(self, *, store=None, now=NOW, **over):
        ct = valid_contract()
        ct.update(over)
        return bg.BudgetGuard(ct, store=store, now=now)

    def _ready(self, *, store=None, **over):
        g = self._g(store=store, **over)
        self.assertEqual(g.run_preflight(verified_account_state())["decision"], c.PASS)
        self.assertEqual(g.consume_approval(ct_approval := "APR-SYN-01")["decision"], c.PASS)
        self.assertEqual(g.start_case(CASE_ID)["decision"], c.PASS)
        self.assertEqual(g.start_task(CASE_ID, "initial_audit")["decision"], c.PASS)
        return g

    def test_ern03_n01_preflight_required_before_approval(self):
        """ERN03-N01 사전검사 없이 승인 소비 → PREFLIGHT_REQUIRED"""
        g = self._g()
        r = g.consume_approval("APR-SYN-01")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PREFLIGHT_REQUIRED", r["reason_codes"])

    def test_ern03_n02_preflight_required_before_invocation(self):
        """ERN03-N02 사전검사 없이 호출 시작 → PREFLIGHT_REQUIRED"""
        g = self._g()
        r = g.begin_invocation("INV-1")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PREFLIGHT_REQUIRED", r["reason_codes"])

    def test_ern03_n03_case_requires_consumed_approval(self):
        """ERN03-N03 승인 소비 없이 사건 시작 → APPROVAL_NOT_CONSUMED"""
        g = self._g()
        g.run_preflight(verified_account_state())
        r = g.start_case(CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_NOT_CONSUMED", r["reason_codes"])

    def test_ern03_n04_task_requires_consumed_approval(self):
        """ERN03-N04 승인 소비 없이 업무 단계 시작 → APPROVAL_NOT_CONSUMED"""
        g = self._g()
        g.run_preflight(verified_account_state())
        r = g.start_task(CASE_ID, "initial_audit")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_NOT_CONSUMED", r["reason_codes"])

    def test_ern03_n05_invocation_requires_open_case(self):
        """ERN03-N05 사건 없이 호출 시작 → CASE_NOT_OPEN"""
        g = self._g()
        g.run_preflight(verified_account_state())
        g.consume_approval("APR-SYN-01")
        r = g.begin_invocation("INV-1")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CASE_NOT_OPEN", r["reason_codes"])

    def test_ern03_n06_invocation_requires_active_task(self):
        """ERN03-N06 업무 단계 없이 호출 시작 → TASK_NOT_ACTIVE"""
        g = self._g()
        g.run_preflight(verified_account_state())
        g.consume_approval("APR-SYN-01")
        g.start_case(CASE_ID)
        r = g.begin_invocation("INV-1")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TASK_NOT_ACTIVE", r["reason_codes"])

    def test_ern03_n07_contract_mutation_after_preflight_denied(self):
        """ERN03-N07 사전검사 후 계약 객체 변조 → CONTRACT_MUTATED_AFTER_PREFLIGHT"""
        g = self._g()
        g.run_preflight(verified_account_state())
        g.contract["max_total_usage"] = 10_000_000
        r = g.consume_approval("APR-SYN-01")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CONTRACT_MUTATED_AFTER_PREFLIGHT", r["reason_codes"])
        r2 = g.begin_invocation("INV-1")
        self.assertIn("CONTRACT_MUTATED_AFTER_PREFLIGHT", r2["reason_codes"])

    def test_ern03_n08_approval_contract_mismatch_denied(self):
        """ERN03-N08 다른 승인 ID로 소비 시도 → APPROVAL_CONTRACT_MISMATCH"""
        g = self._g()
        g.run_preflight(verified_account_state())
        r = g.consume_approval("APR-OTHER-99")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_CONTRACT_MISMATCH", r["reason_codes"])

    def test_ern03_n09_approval_window_before_and_after_denied(self):
        """ERN03-N09 승인 유효 창 전후 → APPROVAL_NOT_YET_VALID / APPROVAL_EXPIRED"""
        g = self._g(now="2027-01-01T17:59:00+09:00")
        g.run_preflight(verified_account_state())
        r = g.consume_approval("APR-SYN-01")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_NOT_YET_VALID", r["reason_codes"])

        g2 = self._g(now="2027-01-01T19:01:00+09:00")
        g2.run_preflight(verified_account_state())
        r2 = g2.consume_approval("APR-SYN-01")
        self.assertEqual(r2["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_EXPIRED", r2["reason_codes"])

    def test_ern03_n10_invocation_outside_window_denied(self):
        """ERN03-N10 승인 소비 후 유효 창 밖 호출 → APPROVAL_EXPIRED"""
        g = self._ready()
        r = g.begin_invocation("INV-1", now="2027-01-01T19:00:01+09:00")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_EXPIRED", r["reason_codes"])

    def test_ern03_n11_missing_time_unverified_denied(self):
        """ERN03-N11 시각 미제공(유효 창 확인 불가) → APPROVAL_TIME_UNVERIFIED"""
        g = self._g(now=None)
        g.run_preflight(verified_account_state())
        r = g.consume_approval("APR-SYN-01")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_TIME_UNVERIFIED", r["reason_codes"])

    def test_ern03_n12_invalid_window_denied(self):
        """ERN03-N12 종료<시작 승인 창 → APPROVAL_WINDOW_INVALID"""
        g = self._g(approval_valid_from="2027-01-01T19:00:00+09:00", approval_valid_until="2027-01-01T18:00:00+09:00")
        g.run_preflight(verified_account_state())
        r = g.consume_approval("APR-SYN-01")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("APPROVAL_WINDOW_INVALID", r["reason_codes"])

    def test_ern03_n13_terminal_stopped_locks_out_new_invocation(self):
        """ERN03-N13 STOPPED 이후 같은 승인으로 신규 호출 → TERMINAL_STATE_LOCKOUT:STOPPED"""
        g = self._ready()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        g.end_invocation("INV-1", _usage(metered_requests=99))
        self.assertEqual(g.state, "STOPPED")
        r = g.begin_invocation("INV-2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TERMINAL_STATE_LOCKOUT:STOPPED", r["reason_codes"])
        r_task = g.start_task(CASE_ID, "developer_response")
        self.assertIn("TERMINAL_STATE_LOCKOUT:STOPPED", r_task["reason_codes"])

    def test_ern03_n14_terminal_incomplete_locks_out_new_invocation(self):
        """ERN03-N14 INCOMPLETE(계량 미확인) 이후 신규 호출 → TERMINAL_STATE_LOCKOUT:INCOMPLETE"""
        g = self._ready()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        g.end_invocation("INV-1", _usage(metered_requests=None))
        self.assertEqual(g.state, "INCOMPLETE")
        r = g.begin_invocation("INV-2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TERMINAL_STATE_LOCKOUT:INCOMPLETE", r["reason_codes"])

    def test_ern03_n15_terminal_incident_locks_out_new_invocation(self):
        """ERN03-N15 INCIDENT_BLOCKED 상태에서 신규 호출 → TERMINAL_STATE_LOCKOUT:INCIDENT_BLOCKED"""
        g = self._ready()
        g.state = "INCIDENT_BLOCKED"
        r = g.begin_invocation("INV-1")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TERMINAL_STATE_LOCKOUT:INCIDENT_BLOCKED", r["reason_codes"])

    def test_ern03_n16_invocation_id_reuse_denied(self):
        """ERN03-N16 종료된 호출 ID 재사용 → INVOCATION_ID_REUSED"""
        g = self._ready()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        self.assertEqual(g.end_invocation("INV-1", _usage())["decision"], c.PASS)
        r = g.begin_invocation("INV-1")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INVOCATION_ID_REUSED", r["reason_codes"])

    def test_ern03_n17_durable_approval_single_use_across_restart(self):
        """ERN03-N17 영속 저장소 승인 소비 — 새 실행 객체에서 동일 승인 재소비 → APPROVAL_ALREADY_CONSUMED"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            g1 = self._g(store=store)
            self.assertEqual(g1.run_preflight(verified_account_state())["decision"], c.PASS)
            self.assertEqual(g1.consume_approval("APR-SYN-01")["decision"], c.PASS)
            g2 = self._g(store=DurableStore(td))
            self.assertEqual(g2.run_preflight(verified_account_state())["decision"], c.PASS)
            r = g2.consume_approval("APR-SYN-01")
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("APPROVAL_ALREADY_CONSUMED", r["reason_codes"])
            self.assertTrue(store.approval_consumed("APR-SYN-01"))

    def test_ern03_n18_task_already_active_denied(self):
        """ERN03-N18 업무 단계 종료 전 다른 업무 단계 시작 → TASK_ALREADY_ACTIVE"""
        g = self._ready()
        r = g.start_task(CASE_ID, "developer_response")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("TASK_ALREADY_ACTIVE") for x in r["reason_codes"]), r["reason_codes"])

    def test_ern03_n19_pilot_base_limit_enlargement_denied(self):
        """ERN03-N19 파일럿 고정 상한 확대(initial_audit=2) → PILOT_CONTRACT_LIMIT_EXCEEDED"""
        ct = valid_contract()
        ct["max_initial_audit_tasks"] = 2
        r = bg.preflight(ct, verified_account_state())
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PILOT_CONTRACT_LIMIT_EXCEEDED:max_initial_audit_tasks", r["reason_codes"])

    def test_ern03_n20_concurrent_invocation_blocked(self):
        """ERN03-N20 호출 진행 중 추가 호출 시작 → INVOCATION_CONCURRENCY_EXCEEDED"""
        g = self._ready()
        self.assertEqual(g.begin_invocation("INV-1")["decision"], c.PASS)
        r = g.begin_invocation("INV-2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INVOCATION_CONCURRENCY_EXCEEDED", r["reason_codes"])


if __name__ == "__main__":
    unittest.main()
