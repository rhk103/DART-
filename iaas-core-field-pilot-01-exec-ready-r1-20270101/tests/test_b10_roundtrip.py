"""B-10 — 오프라인 합성 무중계 왕복 통합시험 (HK 중계 0회·네트워크 0회)."""
import json
import os
import tempfile
import unittest

import common as c
import synthetic_roundtrip as rt

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(PKG, "logs")


class TestSyntheticRoundtrip(unittest.TestCase):
    def test_b10_p01_full_roundtrip_no_relay_no_network(self):
        """B10-P01 요청→감사→기록→반론→재검토→최종기록 전체 왕복 PASS, HK 중계 0회"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace, trace.get("failure"))
            self.assertEqual(trace["hk_relay_count"], 0)
            self.assertEqual(trace["external_transmission_count"], 0)
            self.assertEqual(trace["network_calls"], 0)
            self.assertTrue(trace["synthetic_only"])
            steps = [s["step"] for s in trace["steps"]]
            for want in (
                "INPUT_PIN",
                "PICKLE_PREFLIGHT_APPROVAL_CASE_TASK",
                "PICKLE_REQUEST_CREATED",
                "AUDITOR_RESULT_CREATED",
                "COLLECTOR_FIRST_RECORD",
                "PICKLE_REBUTTAL_SUBMITTED",
                "AUDITOR_REREVIEW_CREATED",
                "COLLECTOR_REREVIEW_RECORD_APPENDED",
                "OUTCOME_CLASSIFIED",
            ):
                self.assertIn(want, steps)
            self.assertEqual(trace["recovered"]["status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertEqual(trace["guard_state"], "ACTIVE")
            self.assertEqual(trace["evidence_seq_last"], 2)

    def test_b10_p02_roundtrip_trace_persisted_to_logs(self):
        """B10-P02 정상 왕복 trace를 logs/roundtrip-trace.json에 기록·재독 확인"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
        os.makedirs(LOGS, exist_ok=True)
        out = os.path.join(LOGS, "roundtrip-trace.json")
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(trace, fh, ensure_ascii=False, indent=2, sort_keys=True)
            fh.write("\n")
        self.assertTrue(os.path.isfile(out))
        with open(out, encoding="utf-8") as fh:
            loaded = json.load(fh)
        self.assertEqual(loaded["case_id"], "CASE-SYN-RT-01")
        self.assertEqual(loaded["hk_relay_count"], 0)
        self.assertEqual(loaded["recovered"]["unresolved"], ["SECOND_LINE_REVIEW_PENDING", "REAL_ENVIRONMENT_VERIFICATION_PENDING"])

    def test_b10_p03_first_record_preserved_and_rereview_appended(self):
        """B10-P03 수집기 최초 확정 기록 재작성 차단·재검토는 증거로만 추가(결론 보존)"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace)
            rec_step = [s for s in trace["steps"] if s["step"] == "COLLECTOR_REREVIEW_RECORD_APPENDED"][0]
            self.assertTrue(rec_step["first_record_overwrite_denied"])
            self.assertIn("FINALIZED_RECORD_OVERWRITE_DENIED", rec_step["overwrite_reason_codes"])
            self.assertTrue(rec_step["conclusion_preserved"])
            rec = rt.recover_case(td, "CASE-SYN-RT-01")
            self.assertTrue(rec["final_record_valid"])
            self.assertTrue(rec["evidence_chain_valid"])
            self.assertEqual(rec["evidence_events"], ["FIRST_RECORD", "REREVIEW_RECORD"])
            self.assertTrue(rec["conclusion_preserved"])
            self.assertEqual(rec["result_delivery"]["conclusion"], "CONDITIONAL_SYNTHETIC")
            self.assertEqual(rec["rereview"]["conclusion"], "ORIGINAL_CONCLUSION_MAINTAINED")
            self.assertEqual(rec["rebuttal"]["rebuttal_id"], "REB-SYN-RT-01")

    def test_b10_p04_automatic_acceptance_denied_at_roundtrip_end(self):
        """B10-P04 왕복 종료 상태는 COMPLETED_REVIEW_REQUIRED, 자동 PILOT_ACCEPTED 시도 차단"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
        outcome = [s for s in trace["steps"] if s["step"] == "OUTCOME_CLASSIFIED"][0]
        self.assertEqual(outcome["status"], "COMPLETED_REVIEW_REQUIRED")
        self.assertTrue(outcome["automatic_acceptance_attempt_denied"])
        self.assertIn("AUTOMATIC_ACCEPTANCE_FORBIDDEN", outcome["automatic_acceptance_reason_codes"])

    def test_b10_p05_roundtrip_recovery_from_case_id_only(self):
        """B10-P05 새 저장소 객체에서 사건 ID만으로 요청·결과·반론·재검토·미해결·승인 소비 복원"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace)
            rec = rt.recover_case(td, "CASE-SYN-RT-01")
            self.assertEqual(rec["messages_count"], 6)
            self.assertTrue(rec["chain_valid"])
            self.assertTrue(rec["final_record_valid"])
            self.assertTrue(rec["evidence_chain_valid"])
            self.assertTrue(rec["approval_consumed"])
            self.assertEqual(rec["approval_id"], "APR-SYN-RT-01")
            self.assertEqual(rec["approval_record"]["contract_sha256"], c.canonical_sha256(rt.synthetic_contract("CASE-SYN-RT-01")))
            self.assertIsNotNone(rec["audit_request"])
            self.assertEqual(rec["audit_request"]["request_id"], "REQ-SYN-RT-01")
            self.assertEqual(rec["audit_result"]["conclusion"], "CONDITIONAL_SYNTHETIC")
            self.assertIsNotNone(rec["rebuttal"])
            self.assertIsNotNone(rec["rereview"])
            self.assertEqual(rec["unresolved"], ["SECOND_LINE_REVIEW_PENDING", "REAL_ENVIRONMENT_VERIFICATION_PENDING"])
            self.assertEqual(rec["status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertEqual(rec["task_counts"]["initial_audit_tasks"], 1)
            self.assertEqual(rec["task_counts"]["developer_responses"], 1)
            self.assertEqual(rec["task_counts"]["auditor_review_tasks"], 1)
            self.assertEqual(rec["ledger"]["business_total_usage"], 30_000)
            self.assertEqual(rec["ledger"]["uncached_input_tokens"], 30_000)

    def test_b10_n01_hk_relay_sender_rejected(self):
        """B10-N01 HK 중계 역할 송신 시도 → HK_RELAY_FORBIDDEN (무중계 강제)"""
        with tempfile.TemporaryDirectory() as td:
            mb = rt.LocalMailbox(td)
            msg = rt._mk_message("CASE-SYN-RT-01", 1, "MSG-HK-0001", None, {"kind": "audit_request"})
            msg["sender_role"] = "HK"
            r = mb.send(msg)
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("HK_RELAY_FORBIDDEN", r["reason_codes"])
            self.assertEqual(mb.hk_relay_rejections, 1)
            self.assertEqual(mb.messages("CASE-SYN-RT-01"), [])

    def test_b10_n02_tampered_input_at_request_denied_before_approval(self):
        """B10-N02 요청 직전 입력 변조 → INPUT_PIN_AT_REQUEST로 중단, 승인 소비·요청 0"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td, tamper_files_before_request={"input/alpha.txt": b"tampered at request\n"})
            self.assertEqual(trace.get("failed_at"), "INPUT_PIN_AT_REQUEST")
            self.assertIn("FILE_HASH_MISMATCH:input/alpha.txt", trace["failure"]["reason_codes"])
            self.assertNotIn("PICKLE_REQUEST_CREATED", [s["step"] for s in trace["steps"]])
            self.assertEqual(rt.LocalMailbox(td).messages("CASE-SYN-RT-01"), [])

    def test_b10_n03_replayed_request_message_denied(self):
        """B10-N03 동일 요청 메시지 재전송(중복 message_id) → 메일박스 체인 거부"""
        with tempfile.TemporaryDirectory() as td:
            mb = rt.LocalMailbox(td)
            msg = rt._mk_message("CASE-SYN-RT-01", 1, "MSG-RT-0001", None, {"kind": "audit_request"})
            self.assertEqual(mb.send(msg)["decision"], c.PASS)
            replay = mb.send(msg)
            self.assertEqual(replay["decision"], c.FAIL_CLOSED)
            self.assertIn("DUPLICATE_MESSAGE_ID@2", replay["reason_codes"])
            self.assertEqual(len(mb.messages("CASE-SYN-RT-01")), 1)


if __name__ == "__main__":
    unittest.main()
