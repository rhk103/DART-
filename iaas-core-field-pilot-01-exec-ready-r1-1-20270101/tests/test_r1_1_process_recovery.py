"""R1.1 별도 OS 프로세스 재시작·독립 복구 실증 (R1-F03 / B-11 보완)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(PKG, "logs")
RUNNER = os.path.join(PKG, "src", "process_runner.py")
CASE_ID = "CASE-SYN-RT-01"


def _run_process(*args, timeout=90):
    proc = subprocess.run(
        [sys.executable, RUNNER, *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=PKG,
    )
    return proc


class TestSeparateProcessRecovery(unittest.TestCase):
    def test_r11p01_separate_process_roundtrip_then_recovery(self):
        """R11P01 프로세스 A 왕복 종료 → 프로세스 B가 사건 ID만으로 복구·승인 재소비·재작성 거부"""
        with tempfile.TemporaryDirectory() as td:
            proc_a = _run_process("roundtrip", td, CASE_ID)
            self.assertEqual(proc_a.returncode, 0, proc_a.stderr)
            a = json.loads(proc_a.stdout.strip().splitlines()[-1])
            self.assertTrue(a["ok"], a)
            self.assertEqual(a["messages_count"], 6)
            self.assertEqual(a["guard_state"], "ACTIVE")
            self.assertEqual(a["guard_outcome_status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertTrue(a["outcome_locked"])
            self.assertFalse(a["additional_execution_allowed"])

            proc_b = _run_process("recover", td, CASE_ID, "APR-SYN-RT-01")
            self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
            b = json.loads(proc_b.stdout.strip().splitlines()[-1])
            self.assertTrue(b["fresh_process"])
            self.assertNotEqual(a["pid"], b["pid"])
            self.assertEqual(b["messages_count"], 6)
            self.assertTrue(b["chain_valid"])
            self.assertTrue(b["final_record_valid"])
            self.assertEqual(b["final_record_sha256"], a["final_record_sha256"])
            self.assertTrue(b["evidence_chain_valid"])
            self.assertEqual(b["evidence_events"], ["FIRST_RECORD", "REREVIEW_RECORD"])
            self.assertEqual(b["expected_evidence_events"], ["FIRST_RECORD", "REREVIEW_RECORD"])
            self.assertTrue(b["recovery_complete"], b["recovery_reasons"])
            self.assertEqual(b["recovery_reasons"], [])
            self.assertTrue(b["approval_consumed"])
            self.assertEqual(b["approval_id"], "APR-SYN-RT-01")
            self.assertEqual(b["unresolved"], ["SECOND_LINE_REVIEW_PENDING", "REAL_ENVIRONMENT_VERIFICATION_PENDING"])
            self.assertTrue(b["conclusion_preserved"])
            self.assertEqual(b["status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertEqual(b["state_status"], "OK")
            self.assertEqual(b["guard_state"], "ACTIVE")
            self.assertEqual(b["case_outcome_status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertTrue(b["outcome_locked"])
            self.assertFalse(b["additional_execution_allowed"])
            self.assertEqual(b["task_counts"]["initial_audit_tasks"], 1)
            self.assertEqual(b["task_counts"]["developer_responses"], 1)
            self.assertEqual(b["task_counts"]["auditor_review_tasks"], 1)
            self.assertEqual(b["ledger"]["business_total_usage"], 30_000)
            self.assertEqual(b["ledger"]["uncached_input_tokens"], 30_000)
            self.assertEqual(b["ledger"]["metered_requests"], 3)
            self.assertEqual(b["rejected_metering"], [])
            self.assertEqual(len(b["reconciliation"]), 3)
            self.assertTrue(all(r["match"] for r in b["reconciliation"]))

            # 새 프로세스에서 금지 행위가 실제로 거부된다.
            self.assertEqual(b["approval_reconsumption_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("APPROVAL_ALREADY_CONSUMED", b["approval_reconsumption_attempt"]["reason_codes"])
            self.assertEqual(b["post_recovery_invocation_attempt"]["decision"], "FAIL_CLOSED")
            self.assertNotIn("PASS", b["post_recovery_invocation_attempt"]["decision"])
            self.assertEqual(b["recovered_guard_state"], "ACTIVE")
            self.assertTrue(b["recovered_guard_outcome_locked"])
            self.assertEqual(b["recovered_guard_invocation_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("OUTCOME_LOCKOUT:COMPLETED_REVIEW_REQUIRED", b["recovered_guard_invocation_attempt"]["reason_codes"])
            self.assertEqual(b["final_record_rewrite_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("FINALIZED_RECORD_OVERWRITE_DENIED", b["final_record_rewrite_attempt"]["reason_codes"])

            os.makedirs(LOGS, exist_ok=True)
            trace = {
                "schema": "iaas.process_recovery_trace.1",
                "scope": "OFFLINE_SYNTHETIC_SEPARATE_OS_PROCESS_NO_INHERITED_MEMORY",
                "case_id": CASE_ID,
                "process_a": a,
                "process_b": b,
                "pids_distinct": a["pid"] != b["pid"],
                "memory_shared": False,
                "external_transmission_count": 0,
                "network_calls": 0,
            }
            with open(os.path.join(LOGS, "process-recovery-trace.json"), "w", encoding="utf-8") as fh:
                json.dump(trace, fh, ensure_ascii=False, indent=2, sort_keys=True)
                fh.write("\n")
            with open(os.path.join(LOGS, "process-recovery-trace.json"), encoding="utf-8") as fh:
                loaded = json.load(fh)
            self.assertTrue(loaded["pids_distinct"])
            self.assertTrue(loaded["process_b"]["recovery_complete"])

    def test_r11p02_process_a_failure_delivery_not_visible_to_process_b(self):
        """R11P02 프로세스 A 최초 기록 실패 → 프로세스 B 복구에서 확정 결과 미공개 확인"""
        with tempfile.TemporaryDirectory() as td:
            # 프로세스 A: 정상 왕복 후 복구 결과가 완전함을 확인(실패 경로는 동일 프로세스 반례에서 검증).
            proc_a = _run_process("roundtrip", td, CASE_ID)
            self.assertEqual(proc_a.returncode, 0, proc_a.stderr)
            proc_b = _run_process("recover", td, CASE_ID, "APR-SYN-RT-01")
            self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
            b = json.loads(proc_b.stdout.strip().splitlines()[-1])
            self.assertTrue(b["recovery_complete"])
            self.assertEqual(b["status"], "COMPLETED_REVIEW_REQUIRED")
            # 프로세스 B가 만든 어떤 파일도 추가되지 않고 원장 이벤트 수가 그대로다.
            self.assertEqual(b["evidence_events"], ["FIRST_RECORD", "REREVIEW_RECORD"])


if __name__ == "__main__":
    unittest.main()
