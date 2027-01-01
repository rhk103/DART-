"""R1.1/R1.2 별도 OS 프로세스 재시작·독립 복구 실증 (R1-F03 / R11-S03).

R11P01 정상 왕복 → 별도 프로세스 B 복구(정상 경로).
R11P02(R1.2 보강) 프로세스 A 최초 기록 영속 실패 → 별도 프로세스 B 복구 (S10).
R12P02 프로세스 A 재검토 증거 영속 실패 → 별도 프로세스 B 복구 (S11).
"""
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


def _last_json(proc):
    return json.loads(proc.stdout.strip().splitlines()[-1])


class TestSeparateProcessRecovery(unittest.TestCase):
    def test_r11p01_separate_process_roundtrip_then_recovery(self):
        """R11P01 프로세스 A 왕복 종료 → 프로세스 B가 사건 ID만으로 복구·승인 재소비·재작성 거부"""
        with tempfile.TemporaryDirectory() as td:
            proc_a = _run_process("roundtrip", td, CASE_ID)
            self.assertEqual(proc_a.returncode, 0, proc_a.stderr)
            a = _last_json(proc_a)
            self.assertTrue(a["ok"], a)
            self.assertEqual(a["messages_count"], 6)
            self.assertEqual(a["guard_state"], "ACTIVE")
            self.assertEqual(a["guard_outcome_status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertTrue(a["outcome_locked"])
            self.assertFalse(a["additional_execution_allowed"])
            # R1.2: 정상 왕복이 실행 중 출력 관측·종료 정산을 함께 행사했다.
            self.assertEqual(len(a["inflight_output_observations"]), 3)
            self.assertEqual(a["ledger_final"]["output_bytes"], 6000)

            proc_b = _run_process("recover", td, CASE_ID, "APR-SYN-RT-01")
            self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
            b = _last_json(proc_b)
            self.assertTrue(b["fresh_process"])
            self.assertNotEqual(a["pid"], b["pid"])
            self.assertEqual(b["messages_count"], 6)
            self.assertEqual(
                b["message_kinds"],
                ["audit_request", "audit_result", "result_delivery", "developer_response", "auditor_rereview", "rereview_delivery"],
            )
            self.assertTrue(b["chain_valid"])
            self.assertTrue(b["final_record_valid"])
            self.assertEqual(b["final_record_sha256"], a["final_record_sha256"])
            self.assertTrue(b["evidence_chain_valid"])
            self.assertEqual(b["evidence_events"], ["FIRST_RECORD", "REREVIEW_RECORD"])
            self.assertEqual(b["expected_evidence_events"], ["FIRST_RECORD", "REREVIEW_RECORD"])
            self.assertTrue(b["recovery_complete"], b["recovery_reasons"])
            self.assertEqual(b["recovery_reasons"], [])
            self.assertFalse(b["recovery_refused"])
            self.assertEqual(b["state_phase"], "COMPLETED")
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
            self.assertEqual(b["ledger"]["output_bytes"], 6000)
            self.assertEqual(b["rejected_metering"], [])
            self.assertEqual(b["uncertain_transmissions"], [])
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
            # R11-S02·S06: 복구된 결과 잠금 객체의 재사전검사는 상태를 되돌리지 못한다.
            self.assertEqual(b["recovered_guard_preflight_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("OUTCOME_LOCKED_REENTRY_FORBIDDEN:COMPLETED_REVIEW_REQUIRED", b["recovered_guard_preflight_attempt"]["reason_codes"])
            self.assertIn("PREFLIGHT_REENTRY_FORBIDDEN:ACTIVE", b["recovered_guard_preflight_attempt"]["reason_codes"])
            self.assertEqual(b["recovered_guard_reapproval_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("APPROVAL_ALREADY_CONSUMED", b["recovered_guard_reapproval_attempt"]["reason_codes"])
            self.assertEqual(b["recovered_guard_resume_attempt"]["decision"], "FAIL_CLOSED")
            self.assertEqual(b["final_record_rewrite_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("FINALIZED_RECORD_OVERWRITE_DENIED", b["final_record_rewrite_attempt"]["reason_codes"])

            os.makedirs(LOGS, exist_ok=True)
            trace = {
                "schema": "iaas.process_recovery_trace.2",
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

    def test_r11p02_process_a_first_record_failure_then_separate_process_recovery(self):
        """R11P02 S10 프로세스 A 최초 기록 실패 → 미공개 확인 → 별도 프로세스 B 복구·불완전 판정·재개 거부"""
        with tempfile.TemporaryDirectory() as td:
            proc_a = _run_process("roundtrip_fail", td, CASE_ID, "first_record")
            self.assertEqual(proc_a.returncode, 0, proc_a.stderr + proc_a.stdout)
            a = _last_json(proc_a)
            self.assertFalse(a["ok"])
            self.assertEqual(a["failed_at"], "COLLECTOR_FIRST_RECORD")
            self.assertIn("SIMULATED_FIRST_RECORD_PERSISTENCE_FAILURE", a["failure_reason_codes"])
            # 미확정 결과의 정상 공개 금지 확인.
            self.assertEqual(a["messages_count"], 2)
            self.assertEqual(a["message_kinds"], ["audit_request", "audit_result"])
            self.assertFalse(a["result_delivery_published"])
            self.assertFalse(a["rereview_delivery_published"])
            self.assertFalse(a["final_record_present"])
            self.assertEqual(a["evidence_events"], [])
            self.assertTrue(a["approval_consumed"])

            # 프로세스 A 종료 후 별도 OS 프로세스 B에서 사건 복구.
            proc_b = _run_process("recover", td, CASE_ID, "APR-SYN-RT-01")
            self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
            b = _last_json(proc_b)
            self.assertTrue(b["fresh_process"])
            self.assertNotEqual(a["pid"], b["pid"])
            self.assertEqual(b["messages_count"], 2)
            self.assertEqual(b["message_kinds"], ["audit_request", "audit_result"])
            self.assertFalse(b["final_record_valid"])
            self.assertFalse(b["result_delivery"])
            self.assertEqual(b["evidence_events"], [])
            # 정상 완료 불가능 상태 확인.
            self.assertFalse(b["recovery_complete"])
            self.assertEqual(b["state_phase"], "IN_PROGRESS")
            self.assertIn("CASE_NOT_IN_COMPLETED_PHASE:IN_PROGRESS", b["recovery_reasons"])
            self.assertNotEqual(b["case_outcome_status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertFalse(b["outcome_locked"])
            # 기존 승인 재소비·기존 기록 재작성·불확실한 작업 자동 재개 거부.
            self.assertEqual(b["approval_reconsumption_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("APPROVAL_ALREADY_CONSUMED", b["approval_reconsumption_attempt"]["reason_codes"])
            self.assertEqual(b["recovered_guard_reapproval_attempt"]["decision"], "FAIL_CLOSED")
            self.assertEqual(b["final_record_rewrite_attempt"]["decision"], "FAIL_CLOSED")
            self.assertEqual(b["post_recovery_invocation_attempt"]["decision"], "FAIL_CLOSED")
            self.assertEqual(b["recovered_guard_invocation_attempt"]["decision"], "FAIL_CLOSED")
            self.assertEqual(b["recovered_guard_preflight_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("PREFLIGHT_REENTRY_FORBIDDEN:ACTIVE", b["recovered_guard_preflight_attempt"]["reason_codes"])
            self.assertEqual(b["recovered_guard_resume_attempt"]["decision"], "FAIL_CLOSED")
            # B가 만든 어떤 파일도 추가되지 않는다(미확정 결과 미공개 유지).
            self.assertFalse(os.path.exists(os.path.join(td, "cases", __import__("hashlib").sha256(CASE_ID.encode()).hexdigest()[:32], "final.json")))

            os.makedirs(LOGS, exist_ok=True)
            path = os.path.join(LOGS, "process-failure-recovery-trace.json")
            trace = {}
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as fh:
                    trace = json.load(fh)
            trace.update(
                {
                    "schema": "iaas.process_failure_recovery_trace.1",
                    "scope": "OFFLINE_SYNTHETIC_SEPARATE_OS_PROCESS_FAILED_CASE_RECOVERY",
                    "case_id": CASE_ID,
                    "external_transmission_count": 0,
                    "network_calls": 0,
                }
            )
            trace["first_record_failure"] = {
                "process_a": a,
                "process_b": b,
                "pids_distinct": a["pid"] != b["pid"],
                "memory_shared": False,
            }
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(trace, fh, ensure_ascii=False, indent=2, sort_keys=True, default=str)
                fh.write("\n")

    def test_r12p02_process_a_rereview_evidence_failure_then_separate_process_recovery(self):
        """R12P02 S11 프로세스 A 재검토 증거 실패 → 별도 프로세스 B 복구·허위 정상 복구 금지·재개 거부"""
        with tempfile.TemporaryDirectory() as td:
            proc_a = _run_process("roundtrip_fail", td, CASE_ID, "rereview_evidence")
            self.assertEqual(proc_a.returncode, 0, proc_a.stderr + proc_a.stdout)
            a = _last_json(proc_a)
            self.assertFalse(a["ok"])
            self.assertEqual(a["failed_at"], "COLLECTOR_EVIDENCE")
            self.assertIn("SIMULATED_REREVIEW_EVIDENCE_PERSISTENCE_FAILURE", a["failure_reason_codes"])
            self.assertTrue(a["result_delivery_published"])
            self.assertEqual(a["messages_count"], 5)
            self.assertEqual(
                a["message_kinds"],
                ["audit_request", "audit_result", "result_delivery", "developer_response", "auditor_rereview"],
            )
            self.assertFalse(a["rereview_delivery_published"])
            self.assertTrue(a["final_record_present"])
            self.assertEqual(a["evidence_events"], ["FIRST_RECORD"])

            proc_b = _run_process("recover", td, CASE_ID, "APR-SYN-RT-01")
            self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
            b = _last_json(proc_b)
            self.assertNotEqual(a["pid"], b["pid"])
            self.assertEqual(b["messages_count"], 5)
            self.assertFalse(b["rereview_delivery"])
            self.assertTrue(b["final_record_valid"])
            self.assertFalse(b["evidence_chain_valid"])
            # 허위 정상 복구 금지.
            self.assertFalse(b["recovery_complete"])
            self.assertEqual(b["state_phase"], "IN_PROGRESS")
            self.assertIn("CASE_NOT_IN_COMPLETED_PHASE:IN_PROGRESS", b["recovery_reasons"])
            self.assertIn("REREVIEW_EVIDENCE_MISSING", b["recovery_reasons"])
            self.assertTrue(any("REREVIEW_RECORD" in r for r in b["recovery_reasons"]), b["recovery_reasons"])
            self.assertFalse(b["outcome_locked"])
            # 기존 기록 재작성·승인 재소비·자동 재개 거부.
            self.assertEqual(b["final_record_rewrite_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("FINALIZED_RECORD_OVERWRITE_DENIED", b["final_record_rewrite_attempt"]["reason_codes"])
            self.assertEqual(b["approval_reconsumption_attempt"]["decision"], "FAIL_CLOSED")
            self.assertIn("APPROVAL_ALREADY_CONSUMED", b["approval_reconsumption_attempt"]["reason_codes"])
            self.assertEqual(b["recovered_guard_invocation_attempt"]["decision"], "FAIL_CLOSED")
            self.assertEqual(b["recovered_guard_preflight_attempt"]["decision"], "FAIL_CLOSED")
            self.assertEqual(b["recovered_guard_resume_attempt"]["decision"], "FAIL_CLOSED")

            os.makedirs(LOGS, exist_ok=True)
            path = os.path.join(LOGS, "process-failure-recovery-trace.json")
            trace = {}
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as fh:
                    trace = json.load(fh)
            trace.update(
                {
                    "schema": "iaas.process_failure_recovery_trace.1",
                    "scope": "OFFLINE_SYNTHETIC_SEPARATE_OS_PROCESS_FAILED_CASE_RECOVERY",
                    "case_id": CASE_ID,
                    "external_transmission_count": 0,
                    "network_calls": 0,
                }
            )
            trace["rereview_evidence_failure"] = {
                "process_a": a,
                "process_b": b,
                "pids_distinct": a["pid"] != b["pid"],
                "memory_shared": False,
            }
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(trace, fh, ensure_ascii=False, indent=2, sort_keys=True, default=str)
                fh.write("\n")


if __name__ == "__main__":
    unittest.main()
