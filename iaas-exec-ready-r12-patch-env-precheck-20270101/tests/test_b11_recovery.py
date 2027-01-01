"""B-11 표적 반례 — 중단·재시작·동시성·독립 복구 시험 (CORE-05 설계 대응)."""
import concurrent.futures
import json
import os
import tempfile
import threading
import unittest

import budget_guard as bg
import common as c
import isolation
import synthetic_roundtrip as rt
from _fixtures import CASE_ID, build_final_chain, valid_contract, verified_account_state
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


class TestInterruptionAndDurability(unittest.TestCase):
    def test_b11_n01_crash_after_record_before_response_retry_denied(self):
        """B11-N01 기록 성공·응답 유실 후 재시도 → 덮어쓰기 거부, 원본 보존"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            first = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(first["decision"], c.PASS, first["reason_codes"])
            # 응답을 잃었다고 가정하고 같은 요청을 다시 보낸다.
            retry = isolation.record_finalized_result(DurableStore(td), CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(retry["decision"], c.FAIL_CLOSED)
            self.assertIn("FINALIZED_RECORD_OVERWRITE_DENIED", retry["reason_codes"])
            self.assertTrue(DurableStore(td).verify_final(CASE_ID)["ok"])
            self.assertEqual(len([e for e in store.read_evidence(CASE_ID) if e["event"] == "FIRST_RECORD"]), 1)

    def test_b11_n02_orphan_temp_file_ignored_on_recovery(self):
        """B11-N02 원자적 링크 직전 중단으로 남은 임시 파일 → 복구가 final로 오인하지 않음"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            orphan = os.path.join(store.tmp_dir, ".tmp-orphan")
            with open(orphan, "wb") as fh:
                fh.write(b'{"partial": true')
            v = store.verify_final(CASE_ID)
            self.assertEqual(v["decision"], c.PASS, v["reason_codes"])
            self.assertIsNotNone(store.read_final(CASE_ID))

    def test_b11_n03_corrupt_partial_final_detected(self):
        """B11-N03 final.json 부분 기록(손상 JSON) → FINAL_RECORD_CORRUPT (정상 기록 아님)"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            with open(store.final_path(CASE_ID), "w", encoding="utf-8") as fh:
                fh.write('{"case_id": "CASE-SYN-01", "record": ')
            v = store.verify_final(CASE_ID)
            self.assertEqual(v["decision"], c.FAIL_CLOSED)
            self.assertIn("FINAL_RECORD_CORRUPT", v["reason_codes"])

    def test_b11_n04_final_replacement_with_recomputed_self_hash_detected(self):
        """B11-N04 확정 기록 교체(자체 해시 재계산 포함) → 증거 원장 불일치 FINAL_RECORD_EVIDENCE_MISMATCH"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            path = store.final_path(CASE_ID)
            with open(path, encoding="utf-8") as fh:
                env = json.load(fh)
            env["record"]["payload"]["result"]["conclusion"] = "TAMPERED_WITH_HASH"
            env["record_sha256"] = c.canonical_sha256(env["record"])
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(env, fh)
            v = store.verify_final(CASE_ID)
            self.assertEqual(v["decision"], c.FAIL_CLOSED)
            self.assertIn("FINAL_RECORD_EVIDENCE_MISMATCH", v["reason_codes"])

    def test_b11_n05_evidence_line_tampered_detected(self):
        """B11-N05 독립 증거 원장 레코드 변조 → EVIDENCE_HASH_MISMATCH"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            path = store.evidence_path(CASE_ID)
            with open(path, encoding="utf-8") as fh:
                lines = [json.loads(x) for x in fh if x.strip()]
            lines[0]["data"]["record_sha256"] = "0" * 64
            with open(path, "w", encoding="utf-8") as fh:
                for e in lines:
                    fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
            v = store.verify_evidence(CASE_ID)
            self.assertEqual(v["decision"], c.FAIL_CLOSED)
            self.assertTrue(any(x.startswith("EVIDENCE_HASH_MISMATCH") for x in v["reason_codes"]), v["reason_codes"])

    def test_b11_n06_evidence_line_deleted_detected(self):
        """B11-N06 독립 증거 원장 레코드 삭제 → EVIDENCE_CHAIN_BROKEN/EVIDENCE_SEQ_INVALID"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            store.append_evidence(CASE_ID, {"event": "E1"})
            store.append_evidence(CASE_ID, {"event": "E2"})
            path = store.evidence_path(CASE_ID)
            with open(path, encoding="utf-8") as fh:
                lines = [x for x in fh if x.strip()]
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(lines[1])
            v = store.verify_evidence(CASE_ID)
            self.assertEqual(v["decision"], c.FAIL_CLOSED)
            self.assertIn("EVIDENCE_SEQ_INVALID:1", v["reason_codes"])

    def test_b11_n07_concurrent_first_record_single_winner(self):
        """B11-N07 8개 동시 최초 기록 → 정확히 1건 PASS·7건 FAIL_CLOSED, 원장 FIRST_RECORD 1건"""
        with tempfile.TemporaryDirectory() as td:
            chain = build_final_chain()
            barrier = threading.Barrier(8)

            def worker(_i):
                store = DurableStore(td)
                barrier.wait()
                return isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)["decision"]

            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
                results = list(ex.map(worker, range(8)))
            self.assertEqual(results.count(c.PASS), 1, results)
            self.assertEqual(results.count(c.FAIL_CLOSED), 7, results)
            store = DurableStore(td)
            self.assertTrue(store.verify_final(CASE_ID)["ok"])
            self.assertEqual(len([e for e in store.read_evidence(CASE_ID) if e["event"] == "FIRST_RECORD"]), 1)

    def test_b11_n08_concurrent_approval_consumption_single_winner(self):
        """B11-N08 8개 동시 승인 소비 → 정확히 1건 PASS, 나머지 APPROVAL_ALREADY_CONSUMED"""
        with tempfile.TemporaryDirectory() as td:
            barrier = threading.Barrier(8)

            def worker(_i):
                g = bg.BudgetGuard(valid_contract(), store=DurableStore(td), now=NOW)
                g.run_preflight(verified_account_state())
                barrier.wait()
                r = g.consume_approval("APR-SYN-01")
                return r["decision"], "APPROVAL_ALREADY_CONSUMED" in r["reason_codes"]

            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
                results = list(ex.map(worker, range(8)))
            decisions = [d for d, _ in results]
            self.assertEqual(decisions.count(c.PASS), 1, results)
            self.assertEqual(decisions.count(c.FAIL_CLOSED), 7, results)
            self.assertTrue(all(flag for d, flag in results if d == c.FAIL_CLOSED))
            self.assertTrue(DurableStore(td).approval_consumed("APR-SYN-01"))

    def test_b11_n09_concurrent_evidence_append_chain_intact(self):
        """B11-N09 8개 동시 증거 추가 → 8건 모두 기록, seq 1..8 해시 체인 정합"""
        with tempfile.TemporaryDirectory() as td:
            barrier = threading.Barrier(8)

            def worker(i):
                store = DurableStore(td)
                barrier.wait()
                return store.append_evidence(CASE_ID, {"event": "CONCURRENT", "n": i})["decision"]

            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
                results = list(ex.map(worker, range(8)))
            self.assertEqual(results, [c.PASS] * 8)
            store = DurableStore(td)
            ev = store.read_evidence(CASE_ID)
            self.assertEqual(len(ev), 8)
            self.assertEqual([e["seq"] for e in ev], list(range(1, 9)))
            self.assertTrue(store.verify_evidence(CASE_ID)["ok"])


class TestRestartRecovery(unittest.TestCase):
    def test_b11_n10_restart_approval_consumption_persists(self):
        """B11-N10 재시작(새 실행 객체) 후 동일 승인 재소비 차단"""
        with tempfile.TemporaryDirectory() as td:
            g1 = bg.BudgetGuard(valid_contract(), store=DurableStore(td), now=NOW)
            g1.run_preflight(verified_account_state())
            self.assertEqual(g1.consume_approval("APR-SYN-01")["decision"], c.PASS)
            self.assertEqual(g1.start_case(CASE_ID)["decision"], c.PASS)
            g1.start_task(CASE_ID, "initial_audit")
            g1.begin_invocation("INV-1")
            g1.end_invocation("INV-1", _usage())

            g2 = bg.BudgetGuard(valid_contract(), store=DurableStore(td), now=NOW)
            g2.run_preflight(verified_account_state())
            r = g2.consume_approval("APR-SYN-01")
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("APPROVAL_ALREADY_CONSUMED", r["reason_codes"])
            st = g2.start_case(CASE_ID)
            self.assertEqual(st["decision"], c.FAIL_CLOSED)
            self.assertIn("APPROVAL_NOT_CONSUMED", st["reason_codes"])

    def test_b11_n11_restart_after_stop_keeps_state_and_locks(self):
        """B11-N11 STOPPED 상태 영속 확인, 재시작에서 사건 상태·사용량 복원"""
        with tempfile.TemporaryDirectory() as td:
            g1 = bg.BudgetGuard(valid_contract(), store=DurableStore(td), now=NOW)
            g1.run_preflight(verified_account_state())
            g1.consume_approval("APR-SYN-01")
            g1.start_case(CASE_ID)
            g1.start_task(CASE_ID, "initial_audit")
            g1.begin_invocation("INV-1")
            g1.end_invocation("INV-1", _usage(metered_requests=99))
            self.assertEqual(g1.state, "STOPPED")
            state = DurableStore(td).read_state(CASE_ID)
            self.assertEqual(state["state"], "STOPPED")
            self.assertEqual(state["ledger"]["metered_requests"], 99)
            g2 = bg.BudgetGuard(valid_contract(), store=DurableStore(td), now=NOW)
            self.assertEqual(g2.begin_invocation("INV-2")["decision"], c.FAIL_CLOSED)

    def test_b11_p01_full_roundtrip_then_independent_recovery(self):
        """B11-P01 전체 왕복 후 새 객체에서 사건 ID만으로 독립 복구 — 요청·결과·반론·재검토·미해결·승인 소비"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace, trace.get("failure"))
            rec1 = rt.recover_case(td, "CASE-SYN-RT-01")
            rec2 = rt.recover_case(td, "CASE-SYN-RT-01")
            for key in (
                "case_id",
                "messages_count",
                "chain_valid",
                "final_record_valid",
                "final_record_sha256",
                "evidence_chain_valid",
                "evidence_events",
                "approval_consumed",
                "unresolved",
                "conclusion_preserved",
                "status",
                "task_counts",
            ):
                self.assertEqual(rec1[key], rec2[key], key)
            self.assertTrue(rec1["approval_consumed"])
            self.assertEqual(rec1["unresolved"], ["SECOND_LINE_REVIEW_PENDING", "REAL_ENVIRONMENT_VERIFICATION_PENDING"])
            self.assertEqual(rec1["status"], "COMPLETED_REVIEW_REQUIRED")
            self.assertEqual(rec1["final_record_sha256"], trace["final_record_sha256"])
            # 복구 trace를 logs/recovery-trace.json에 남긴다(B-11 증거).
            logs = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
            os.makedirs(logs, exist_ok=True)
            rec_trace = {
                "schema": "iaas.recovery_trace.1",
                "case_id": rec1["case_id"],
                "scope": "OFFLINE_SYNTHETIC_RESTART_RECOVERY",
                "messages_count": rec1["messages_count"],
                "chain_valid": rec1["chain_valid"],
                "final_record_valid": rec1["final_record_valid"],
                "final_record_sha256": rec1["final_record_sha256"],
                "evidence_chain_valid": rec1["evidence_chain_valid"],
                "evidence_events": rec1["evidence_events"],
                "approval_consumed": rec1["approval_consumed"],
                "unresolved": rec1["unresolved"],
                "conclusion_preserved": rec1["conclusion_preserved"],
                "status": rec1["status"],
                "task_counts": rec1["task_counts"],
            }
            with open(os.path.join(logs, "recovery-trace.json"), "w", encoding="utf-8") as fh:
                json.dump(rec_trace, fh, ensure_ascii=False, indent=2, sort_keys=True)
                fh.write("\n")
            with open(os.path.join(logs, "recovery-trace.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["status"], "COMPLETED_REVIEW_REQUIRED")

    def test_b11_n12_roundtrip_approval_reconsumption_blocked_after_restart(self):
        """B11-N12 왕복 후 재시작 프로세스에서 기존 승인 재소비 → APPROVAL_ALREADY_CONSUMED"""
        with tempfile.TemporaryDirectory() as td:
            trace = rt.run_roundtrip(td)
            self.assertNotIn("failed_at", trace)
            g = bg.BudgetGuard(rt.synthetic_contract("CASE-SYN-RT-01"), store=DurableStore(td), now=NOW)
            self.assertEqual(g.run_preflight(rt.SYNTHETIC_ACCOUNT_STATE)["decision"], c.PASS)
            r = g.consume_approval("APR-SYN-RT-01")
            self.assertEqual(r["decision"], c.FAIL_CLOSED)
            self.assertIn("APPROVAL_ALREADY_CONSUMED", r["reason_codes"])

    def test_b11_n13_composite_failure_uncertainty_persisted_and_recovered(self):
        """B11-N13 원장 기록 실패+사용량 불명+결과 확보 복합 장애 → INCOMPLETE, 재시작 복구에서 조건 보존"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            tr = bg.OutcomeTracker("CASE-SYN-COMP-01", store=store)
            out = tr.apply(
                {
                    "started": True,
                    "ledger_record_failed": True,
                    "result_secured": True,
                    "usage_unverified": True,
                }
            )
            self.assertEqual(out["status"], "INCOMPLETE")
            self.assertTrue(out["uncertain_preserved"])
            # 재시작: 새 tracker가 저장된 조건을 복원한다.
            tr2 = bg.OutcomeTracker("CASE-SYN-COMP-01", store=DurableStore(td))
            self.assertEqual(tr2.status, "INCOMPLETE")
            self.assertTrue(tr2.uncertain_preserved)
            self.assertIn("LEDGER_RECORD_FAILED", tr2.conditions)
            self.assertIn("USAGE_UNVERIFIED", tr2.conditions)

    def test_b11_n14_incident_monotonic_across_restart(self):
        """B11-N14 사고 조건 영속 후 재시작에서 정상 신호 적용 → INCIDENT_BLOCKED 유지"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            tr1 = bg.OutcomeTracker("CASE-SYN-INC-01", store=store)
            tr1.apply({"started": True, "input_change_trace": True})
            tr2 = bg.OutcomeTracker("CASE-SYN-INC-01", store=DurableStore(td))
            out = tr2.apply({"started": True, "output_normal": True})
            self.assertEqual(out["status"], "INCIDENT_BLOCKED")
            self.assertEqual(tr2.status, "INCIDENT_BLOCKED")

    def test_b11_n15_restart_recovery_state_includes_unresolved_and_failed_metering(self):
        """B11-N15 재시작 복구가 미결 항목과 거부된 계량 기록을 잃지 않음(영속 상태에서 새 객체 복원)"""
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
            state = DurableStore(td).read_state(CASE_ID)
            self.assertEqual(state["state"], "INCOMPLETE")
            self.assertEqual(state["ledger"]["business_total_usage"], 0)
            self.assertEqual(len(g.rejected_metering), 1)
            # R1-F03: 같은 프로세스의 새 객체도 영속 상태에서 거부 계량을 실제로 복원해야 한다.
            g_recovered = bg.BudgetGuard.recover(valid_contract(), DurableStore(td), CASE_ID, now=NOW)
            self.assertEqual(g_recovered.recovery_state_status, "OK")
            self.assertEqual(g_recovered.state, "INCOMPLETE")
            self.assertEqual(len(g_recovered.rejected_metering), 1)
            self.assertEqual(g_recovered.rejected_metering[0]["invocation_id"], "INV-1")
            self.assertIn("USAGE_FIELD_INVALID:output_tokens", g_recovered.rejected_metering[0]["reason_codes"])
            # 같은 상태에서 새 실행 객체는 선행 조건 없이 호출 불가
            g2 = bg.BudgetGuard(valid_contract(), store=DurableStore(td), now=NOW)
            r2 = g2.begin_invocation("INV-2")
            self.assertEqual(r2["decision"], c.FAIL_CLOSED)


if __name__ == "__main__":
    unittest.main()
