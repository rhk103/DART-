"""ER-N01 표적 반례 — 권한 매트릭스 기준선 고정·확정 기록 결속·영속 최초 기록."""
import copy
import json
import os
import tempfile
import unittest

import common as c
import isolation
from _fixtures import CASE_ID, build_final_chain
from store import DurableStore


class TestPolicyBaselineBinding(unittest.TestCase):
    def test_ern01_p01_baseline_matrix_has_pinned_sha(self):
        """ERN01-P01 기준선 매트릭스는 고정 SHA를 가지며 일치 시 PASS"""
        self.assertEqual(isolation.policy_sha256(isolation.RECOMMENDED_MATRIX), isolation.BASELINE_MATRIX_SHA256)
        r = isolation.validate_access_matrix(isolation.RECOMMENDED_MATRIX)
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(r["details"]["policy_sha256"], isolation.BASELINE_MATRIX_SHA256)

    def test_ern01_n01_unknown_action_extension_denied(self):
        """ERN01-N01 기준선에 없는 행위(relay) 확대 → authorize FAIL_CLOSED POLICY_NOT_VALIDATED"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["PICKLE"]["request_slot"].add("relay")
        r = isolation.authorize(m, "PICKLE", "request_slot", "create")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("POLICY_NOT_VALIDATED", r["reason_codes"])
        self.assertTrue(any(x.startswith("UNKNOWN_ACTION:PICKLE:request_slot") for x in r["reason_codes"]), r["reason_codes"])

    def test_ern01_n02_known_action_expanded_to_wrong_cell_denied(self):
        """ERN01-N02 기준선 셀에 없는 알려진 행위(read) 확대 → POLICY_PERMISSION_EXCEEDED"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["COLLECTOR"]["approved_input"] = {"least_necessary_read", "read"}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("POLICY_PERMISSION_EXCEEDED:COLLECTOR:approved_input:read", r["reason_codes"])
        self.assertIn("POLICY_NOT_BASELINE", r["reason_codes"])

    def test_ern01_n03_unknown_role_denied(self):
        """ERN01-N03 기준선에 없는 역할 추가 → UNKNOWN_ROLE_POLICY"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["RELAY"] = {res: set() for res in isolation.ACCESS_RESOURCES}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("UNKNOWN_ROLE_POLICY:RELAY", r["reason_codes"])

    def test_ern01_n04_unknown_resource_denied(self):
        """ERN01-N04 기준선에 없는 자원 추가 → UNKNOWN_RESOURCE_POLICY"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["HK"]["relay_channel"] = {"manage"}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("UNKNOWN_RESOURCE_POLICY:HK:relay_channel", r["reason_codes"])

    def test_ern01_n05_removed_baseline_permission_denied(self):
        """ERN01-N05 기준선 권한 임의 제거 → POLICY_BASELINE_PERMISSION_MISSING·POLICY_NOT_BASELINE"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["PICKLE"]["finalized_result_slot"] = set()
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("POLICY_BASELINE_PERMISSION_MISSING:PICKLE:finalized_result_slot:read", r["reason_codes"])
        self.assertIn("POLICY_NOT_BASELINE", r["reason_codes"])

    def test_ern01_n06_non_container_cell_denied(self):
        """ERN01-N06 자원 셀이 문자열/목록이 아닌 정수 → POLICY_CELL_INVALID"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["HK"]["request_slot"] = 7
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("POLICY_CELL_INVALID:HK:request_slot", r["reason_codes"])

    def test_ern01_n07_record_with_unvalidated_policy_denied(self):
        """ERN01-N07 확대된 권한표로 확정 기록 시도 → POLICY_NOT_VALIDATED, 저장소 무변경"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["COLLECTOR"]["finalized_result_slot"] = {"first_record", "read", "append"}
        store = {}
        chain = build_final_chain()
        r = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", m, chain=chain)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("POLICY_NOT_VALIDATED", r["reason_codes"])
        self.assertEqual(store, {})


class TestFinalRecordBinding(unittest.TestCase):
    def _record(self, chain=None, message=None, matrix=None, store=None, case_id=CASE_ID):
        chain = build_final_chain() if chain is None else chain
        return isolation.record_finalized_result(
            {} if store is None else store,
            case_id,
            chain[-1] if message is None else message,
            "COLLECTOR",
            isolation.RECOMMENDED_MATRIX if matrix is None else matrix,
            chain=chain,
        )

    def test_ern01_n08_event_case_mismatch_denied(self):
        """ERN01-N08 메시지 내부 case_id ≠ 기록 대상 사건 ID → EVENT_CASE_MISMATCH"""
        chain = build_final_chain()
        r = self._record(chain=chain, case_id="CASE-SYN-OTHER")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("EVENT_CASE_MISMATCH", r["reason_codes"])

    def test_ern01_n09_chain_not_validated_denied(self):
        """ERN01-N09 메시지 체인 미제공 → CHAIN_NOT_VALIDATED"""
        chain = build_final_chain()
        r = isolation.record_finalized_result({}, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CHAIN_NOT_VALIDATED", r["reason_codes"])

    def test_ern01_n10_tampered_payload_denied(self):
        """ERN01-N10 페이로드 변조(해시 불일치) → CHAIN_NOT_VALIDATED + PAYLOAD_HASH_MISMATCH"""
        chain = build_final_chain()
        chain[-1]["payload"]["result"]["findings"][0]["id"] = "TAMPERED"
        r = self._record(chain=chain, message=chain[-1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CHAIN_NOT_VALIDATED", r["reason_codes"])
        self.assertTrue(any(x.startswith("PAYLOAD_HASH_MISMATCH") for x in r["reason_codes"]), r["reason_codes"])

    def test_ern01_n11_message_not_chain_tail_denied(self):
        """ERN01-N11 확정 대상 메시지가 검증 체인의 마지막 원소가 아님 → MESSAGE_NOT_CHAIN_TAIL"""
        chain = build_final_chain()
        r = self._record(chain=chain, message=chain[1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MESSAGE_NOT_CHAIN_TAIL", r["reason_codes"])

    def test_ern01_n12_non_finalizable_state_denied(self):
        """ERN01-N12 처리 상태 RECEIVED(확정 가능 상태 아님) → RESULT_NOT_FINALIZABLE_STATE"""
        chain = build_final_chain()
        chain[-1]["processing_state"] = "RECEIVED"
        # 상태 변경으로 체인 해시는 그대로(10필드 중 상태는 해시 대상 아님) — 체인 검증은 통과한다.
        r = self._record(chain=chain, message=chain[-1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("RESULT_NOT_FINALIZABLE_STATE", r["reason_codes"])

    def test_ern01_n13_auditor_direct_result_message_denied(self):
        """ERN01-N13 감사자 출력(AUDITOR→COLLECTOR) 메시지를 최종 결과로 기록 시도 → FINAL_MESSAGE_NOT_COLLECTOR_RESULT"""
        chain = build_final_chain()
        chain2 = chain[:2]
        r = self._record(chain=chain2, message=chain2[-1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("FINAL_MESSAGE_NOT_COLLECTOR_RESULT", r["reason_codes"])

    def test_ern01_n14_result_differs_from_auditor_output_denied(self):
        """ERN01-N14 수집기가 감사자 원본 출력과 다른 결과를 전달 → RESULT_SOURCE_MISMATCH"""
        chain = build_final_chain()
        chain[-1]["payload"]["result"]["conclusion"] = "ACCEPTED_BY_COLLECTOR"
        chain[-1]["payload_sha256"] = c.canonical_sha256(chain[-1]["payload"])
        r = self._record(chain=chain, message=chain[-1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("RESULT_SOURCE_MISMATCH", r["reason_codes"])

    def test_ern01_n15_source_output_hash_mismatch_denied(self):
        """ERN01-N15 source_output_sha256 불일치 → AUDITOR_OUTPUT_HASH_MISMATCH"""
        chain = build_final_chain()
        chain[-1]["payload"]["source_output_sha256"] = "0" * 64
        chain[-1]["payload_sha256"] = c.canonical_sha256(chain[-1]["payload"])
        r = self._record(chain=chain, message=chain[-1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUDITOR_OUTPUT_HASH_MISMATCH", r["reason_codes"])

    def test_ern01_n16_source_output_missing_denied(self):
        """ERN01-N16 감사자 출력 출처 필드 누락 → AUDITOR_OUTPUT_SOURCE_MISSING"""
        chain = build_final_chain()
        del chain[-1]["payload"]["source_output_message_id"]
        chain[-1]["payload_sha256"] = c.canonical_sha256(chain[-1]["payload"])
        r = self._record(chain=chain, message=chain[-1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUDITOR_OUTPUT_SOURCE_MISSING", r["reason_codes"])

    def test_ern01_n17_source_points_to_non_auditor_channel_denied(self):
        """ERN01-N17 출처가 감사자 출력 채널이 아닌 요청 메시지 → AUDITOR_OUTPUT_SOURCE_NOT_AUDITOR_CHANNEL"""
        chain = build_final_chain()
        chain[-1]["payload"]["source_output_message_id"] = chain[0]["message_id"]
        chain[-1]["payload"]["source_output_sha256"] = chain[0]["payload_sha256"]
        chain[-1]["payload_sha256"] = c.canonical_sha256(chain[-1]["payload"])
        r = self._record(chain=chain, message=chain[-1])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUDITOR_OUTPUT_SOURCE_NOT_AUDITOR_CHANNEL", r["reason_codes"])


class TestDurableFinalRecord(unittest.TestCase):
    def test_ern01_p02_durable_first_record_and_evidence(self):
        """ERN01-P02 영속 저장소 최초 기록 → PASS, final.json+FIRST_RECORD 증거 생성, verify_final PASS"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            r = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
            self.assertTrue(r["details"]["durable"])
            self.assertTrue(store.has_final(CASE_ID))
            v = store.verify_final(CASE_ID)
            self.assertEqual(v["decision"], c.PASS, v["reason_codes"])
            ev = store.read_evidence(CASE_ID)
            self.assertEqual([e["event"] for e in ev], ["FIRST_RECORD"])
            self.assertEqual(ev[0]["data"]["record_sha256"], v["details"]["record_sha256"])

    def test_ern01_n18_durable_second_record_denied_without_rewrite(self):
        """ERN01-N18 영속 저장소 동일 사건 재기록 → FINALIZED_RECORD_OVERWRITE_DENIED, 원본 바이트 불변"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            first = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(first["decision"], c.PASS, first["reason_codes"])
            with open(store.final_path(CASE_ID), "rb") as fh:
                before = fh.read()
            second = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(second["decision"], c.FAIL_CLOSED)
            self.assertIn("FINALIZED_RECORD_OVERWRITE_DENIED", second["reason_codes"])
            with open(store.final_path(CASE_ID), "rb") as fh:
                after = fh.read()
            self.assertEqual(before, after)
            self.assertEqual([e["event"] for e in store.read_evidence(CASE_ID)], ["FIRST_RECORD"])

    def test_ern01_n19_tampered_final_file_detected(self):
        """ERN01-N19 확정 기록 파일 사후 교체(내용 변조) → verify_final FAIL_CLOSED FINAL_RECORD_TAMPERED"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            path = store.final_path(CASE_ID)
            with open(path, encoding="utf-8") as fh:
                env = json.load(fh)
            env["record"]["payload"]["result"]["conclusion"] = "TAMPERED"
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(env, fh)
            v = store.verify_final(CASE_ID)
            self.assertEqual(v["decision"], c.FAIL_CLOSED)
            self.assertIn("FINAL_RECORD_TAMPERED", v["reason_codes"])

    def test_ern01_n20_deleted_final_cannot_be_rewritten(self):
        """ERN01-N20 확정 기록 파일 삭제 후 재기록 시도 → PRIOR_FIRST_RECORD_IN_EVIDENCE로 차단"""
        with tempfile.TemporaryDirectory() as td:
            store = DurableStore(td)
            chain = build_final_chain()
            isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            os.remove(store.final_path(CASE_ID))
            v = store.verify_final(CASE_ID)
            self.assertEqual(v["decision"], c.FAIL_CLOSED)
            self.assertIn("FINAL_RECORD_MISSING", v["reason_codes"])
            again = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
            self.assertEqual(again["decision"], c.FAIL_CLOSED)
            self.assertIn("PRIOR_FIRST_RECORD_IN_EVIDENCE", again["reason_codes"])
            self.assertFalse(store.has_final(CASE_ID))


if __name__ == "__main__":
    unittest.main()
