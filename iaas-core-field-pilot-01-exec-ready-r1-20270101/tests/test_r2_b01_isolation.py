"""R2-B01 — 감시·수집·증거 격리 합성 시험 (긍정·부정)."""
import copy
import unittest

import common as c
import isolation
from _fixtures import WATCH_A, WATCH_B, PILOT_ROOT, CASE_ID, build_chain, build_final_chain, valid_isolation_spec


class TestPathSeparation(unittest.TestCase):
    def test_b01_p01_valid_spec_passes_with_honest_boundary_notes(self):
        """B01-P01 유효 분리 spec → PASS, 단 /tmp·OS 경계는 UNVERIFIED 주석 유지"""
        r = isolation.validate_path_separation(valid_isolation_spec())
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        notes = r["details"]["boundary_notes"]
        self.assertIn("WATCHER_TMP_ACCESS=UNVERIFIED", notes)
        self.assertIn("OS_BOUNDARY=UNVERIFIED_OPERATIONAL_BOUNDARY", notes)
        self.assertEqual(r["details"]["verdict_scope"], "SYNTHETIC_ONLY_OPERATIONAL_BOUNDARY_UNVERIFIED")

    def test_b01_n01_pilot_root_inside_watch_path_fails_closed(self):
        """B01-N01 파일럿 루트가 감시 경로 내부 → FAIL_CLOSED PILOT_OVERLAPS_WATCH"""
        spec = valid_isolation_spec()
        spec["pilot_roots"]["evidence_store"] = f"{WATCH_A}/evidence"
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PILOT_OVERLAPS_WATCH:evidence_store", r["reason_codes"])

    def test_b01_n02_watch_path_inside_pilot_root_fails_closed(self):
        """B01-N02 감시 경로가 파일럿 루트 내부 → FAIL_CLOSED"""
        spec = valid_isolation_spec()
        spec["watch_paths"] = [WATCH_A, f"{PILOT_ROOT}/input/watch-sub"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PILOT_OVERLAPS_WATCH:input", r["reason_codes"])

    def test_b01_n03_path_traversal_fails_closed(self):
        """B01-N03 경로 탈출(`..`) → FAIL_CLOSED PATH_TRAVERSAL"""
        spec = valid_isolation_spec()
        spec["pilot_roots"]["auditor_output"] = f"{PILOT_ROOT}/auditor-out/../../../home/opc/dart-collab/to-codex"
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("PILOT_ROOT:auditor_output:PATH_TRAVERSAL") for x in r["reason_codes"]), r["reason_codes"])

    def test_b01_n04_relative_path_fails_closed(self):
        """B01-N04 상대경로 → FAIL_CLOSED PATH_NOT_ABSOLUTE"""
        spec = valid_isolation_spec()
        spec["role_write_roots"]["AUDITOR"] = ["auditor-out"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any("PATH_NOT_ABSOLUTE" in x for x in r["reason_codes"]))

    def test_b01_n05_evidence_store_equals_result_slot_fails_closed(self):
        """B01-N05 증거 저장소 = 결과 슬롯 → FAIL_CLOSED 격리 위반"""
        spec = valid_isolation_spec()
        spec["pilot_roots"]["evidence_store"] = spec["pilot_roots"]["result_slot"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("PILOT_ROOT_NOT_DISTINCT:") for x in r["reason_codes"]))

    def test_b01_n06_evidence_store_nested_in_result_slot_fails_closed(self):
        """B01-N06 증거 저장소가 결과 슬롯 하위 → FAIL_CLOSED"""
        spec = valid_isolation_spec()
        spec["pilot_roots"]["evidence_store"] = f"{PILOT_ROOT}/results/evidence"
        spec["role_write_roots"]["COLLECTOR"] = [f"{PILOT_ROOT}/results", f"{PILOT_ROOT}/results/evidence", f"{PILOT_ROOT}/collector-work"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PILOT_ROOT_NOT_DISTINCT:result_slot~evidence_store", r["reason_codes"])

    def test_b01_n07_auditor_write_outside_output_fails_closed(self):
        """B01-N07 감사자 쓰기 범위가 결과 슬롯·증거까지 확장 → FAIL_CLOSED AUDITOR_WRITE_OUTSIDE_OUTPUT"""
        spec = valid_isolation_spec()
        spec["role_write_roots"]["AUDITOR"] = [f"{PILOT_ROOT}/auditor-out", f"{PILOT_ROOT}/results"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUDITOR_WRITE_OUTSIDE_OUTPUT", r["reason_codes"])

    def test_b01_n08_developer_write_to_result_slot_fails_closed(self):
        """B01-N08 개발자(PICKLE)가 확정 결과 슬롯에 쓰기 → FAIL_CLOSED DEVELOPER_WRITES_FORBIDDEN_TARGET"""
        spec = valid_isolation_spec()
        spec["role_write_roots"]["PICKLE"] = [f"{PILOT_ROOT}/requests", f"{PILOT_ROOT}/results"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DEVELOPER_WRITES_FORBIDDEN_TARGET", r["reason_codes"])

    def test_b01_n09_developer_write_to_evidence_fails_closed(self):
        """B01-N09 개발자(PICKLE)가 독립 증거에 쓰기 → FAIL_CLOSED"""
        spec = valid_isolation_spec()
        spec["role_write_roots"]["PICKLE"] = [f"{PILOT_ROOT}/evidence"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DEVELOPER_WRITES_FORBIDDEN_TARGET", r["reason_codes"])

    def test_b01_n10_collector_write_to_watch_path_fails_closed(self):
        """B01-N10 수집기가 감시 경로에 쓰기 → FAIL_CLOSED COLLECTOR_WRITES_FORBIDDEN_TARGET"""
        spec = valid_isolation_spec()
        spec["role_write_roots"]["COLLECTOR"] = [f"{PILOT_ROOT}/results", WATCH_A]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("COLLECTOR_WRITES_FORBIDDEN_TARGET", r["reason_codes"])

    def test_b01_n11_collector_write_to_auditor_output_fails_closed(self):
        """B01-N11 수집기가 감사자 출력 채널에 직접 쓰기 → FAIL_CLOSED"""
        spec = valid_isolation_spec()
        spec["role_write_roots"]["COLLECTOR"] = [f"{PILOT_ROOT}/auditor-out"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("COLLECTOR_WRITES_FORBIDDEN_TARGET", r["reason_codes"])

    def test_b01_n12_watcher_write_root_overlaps_pilot_fails_closed(self):
        """B01-N12 watcher 쓰기 루트가 파일럿 경로를 덮음 → FAIL_CLOSED WATCHER_WRITES_PILOT"""
        spec = valid_isolation_spec()
        spec["role_write_roots"]["WATCHER"] = [WATCH_A, PILOT_ROOT]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("WATCHER_WRITES_PILOT", r["reason_codes"])

    def test_b01_n13_watcher_access_root_contains_pilot_fails_closed(self):
        """B01-N13 watcher 접근 루트가 파일럿 경로 포함 → FAIL_CLOSED WATCHER_ACCESS_PILOT"""
        spec = valid_isolation_spec()
        spec["watcher_access_roots"] = ["/home/opc/dart-collab", "/srv/iaas-pilot"]
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("WATCHER_ACCESS_PILOT", r["reason_codes"])

    def test_b01_n14_unproven_tmp_denial_fails_closed(self):
        """B01-N14 OS 강제 없이 /tmp 쓰기 불가 주장 → FAIL_CLOSED WATCHER_TMP_DENIAL_UNPROVEN"""
        spec = valid_isolation_spec()
        spec["watcher_tmp_access"] = "DENIED"
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("WATCHER_TMP_DENIAL_UNPROVEN", r["reason_codes"])

    def test_b01_n15_unproven_os_boundary_claim_fails_closed(self):
        """B01-N15 OS 경계 강제 없이 '감시기→파일럿 쓰기 불가 PROVEN' 주장 → FAIL_CLOSED"""
        spec = valid_isolation_spec()
        spec["watch_pilot_directory_write_denied"] = "PROVEN"
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("UNPROVEN_OS_BOUNDARY_CLAIM", r["reason_codes"])

    def test_b01_n16_same_identity_chmod_independence_claim_fails_closed(self):
        """B01-N16 동일 opc 계정인데 권한 독립성 PASS 주장 → FAIL_CLOSED CHMOD_INDEPENDENCE_CLAIM_FORBIDDEN"""
        spec = valid_isolation_spec()
        spec["same_os_identity"] = True
        spec["permission_independence_claim"] = "PASS"
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CHMOD_INDEPENDENCE_CLAIM_FORBIDDEN", r["reason_codes"])

    def test_b01_n17_watch_log_unchanged_as_zero_execution_proof_fails_closed(self):
        """B01-N17 watch.log 신규 0줄을 실행 부재 증거로 사용 → FAIL_CLOSED WATCH_LOG_NOT_PROOF"""
        spec = valid_isolation_spec()
        spec["watch_log_unchanged_as_zero_execution_proof"] = True
        r = isolation.validate_path_separation(spec)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("WATCH_LOG_NOT_PROOF", r["reason_codes"])


class TestAccessMatrix(unittest.TestCase):
    def test_b01_p02_recommended_matrix_valid(self):
        """B01-P02 권고 권한 매트릭스 자체 검증 → PASS"""
        r = isolation.validate_access_matrix(isolation.RECOMMENDED_MATRIX)
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])

    def test_b01_p03_auditor_may_output_and_pickle_may_read_result(self):
        """B01-P03 감사자 출력·PICKLE 결과 읽기·수집기 최초 기록 허용"""
        m = isolation.RECOMMENDED_MATRIX
        self.assertEqual(isolation.authorize(m, "AUDITOR", "auditor_output_channel", "output")["decision"], c.PASS)
        self.assertEqual(isolation.authorize(m, "PICKLE", "finalized_result_slot", "read")["decision"], c.PASS)
        self.assertEqual(isolation.authorize(m, "COLLECTOR", "finalized_result_slot", "first_record")["decision"], c.PASS)
        self.assertEqual(isolation.authorize(m, "COLLECTOR", "auditor_output_channel", "receive")["decision"], c.PASS)

    def test_b01_n18_matrix_auditor_result_write_fails_closed(self):
        """B01-N18 매트릭스에 감사자→확정 결과 슬롯 쓰기 → FAIL_CLOSED AUDITOR_DIRECT_WRITE_FORBIDDEN"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["AUDITOR"]["finalized_result_slot"] = {"first_record"}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUDITOR_DIRECT_WRITE_FORBIDDEN:finalized_result_slot", r["reason_codes"])

    def test_b01_n19_matrix_auditor_evidence_write_fails_closed(self):
        """B01-N19 매트릭스에 감사자→독립 증거 쓰기 → FAIL_CLOSED"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["AUDITOR"]["evidence_ledger"] = {"append"}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("AUDITOR_DIRECT_WRITE_FORBIDDEN:evidence_ledger", r["reason_codes"])

    def test_b01_n20_matrix_pickle_result_write_fails_closed(self):
        """B01-N20 매트릭스에 PICKLE→확정 결과 쓰기/삭제 → FAIL_CLOSED DEVELOPER_WRITE_FORBIDDEN"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["PICKLE"]["finalized_result_slot"] = {"read", "modify"}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DEVELOPER_WRITE_FORBIDDEN:finalized_result_slot", r["reason_codes"])

    def test_b01_n21_matrix_collector_overwrite_fails_closed(self):
        """B01-N21 매트릭스에 수집기 결과 슬롯 modify → FAIL_CLOSED COLLECTOR_OVERWRITE_FORBIDDEN"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["COLLECTOR"]["finalized_result_slot"] = {"first_record", "read", "modify"}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("COLLECTOR_OVERWRITE_FORBIDDEN", r["reason_codes"])

    def test_b01_n22_matrix_watcher_permission_fails_closed(self):
        """B01-N22 매트릭스에 watcher 권한 부여 → FAIL_CLOSED WATCHER_PERMISSION_FORBIDDEN"""
        m = copy.deepcopy(isolation.RECOMMENDED_MATRIX)
        m["WATCHER"]["request_slot"] = {"read"}
        r = isolation.validate_access_matrix(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("WATCHER_PERMISSION_FORBIDDEN") for x in r["reason_codes"]))

    def test_b01_n23_auditor_direct_result_write_denied(self):
        """B01-N23 감사자가 확정 결과 슬롯에 직접 쓰기 → FAIL_CLOSED ROLE_ACTION_DENIED"""
        r = isolation.authorize(isolation.RECOMMENDED_MATRIX, "AUDITOR", "finalized_result_slot", "write")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("ROLE_ACTION_DENIED") for x in r["reason_codes"]))

    def test_b01_n24_pickle_modify_finalized_result_denied(self):
        """B01-N24 PICKLE이 확정 결과 변경 시도 → FAIL_CLOSED"""
        r = isolation.authorize(isolation.RECOMMENDED_MATRIX, "PICKLE", "finalized_result_slot", "modify")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)

    def test_b01_n25_collector_modify_existing_record_denied(self):
        """B01-N25 수집기가 기존 기록 변경 시도 → FAIL_CLOSED"""
        r = isolation.authorize(isolation.RECOMMENDED_MATRIX, "COLLECTOR", "existing_record", "modify")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)

    def test_b01_n26_watcher_access_any_pilot_resource_denied(self):
        """B01-N26 watcher가 파일럿 자원 접근 시도 → FAIL_CLOSED"""
        for res in ("request_slot", "approved_input", "auditor_output_channel", "finalized_result_slot", "evidence_ledger"):
            r = isolation.authorize(isolation.RECOMMENDED_MATRIX, "WATCHER", res, "read")
            self.assertEqual(r["decision"], c.FAIL_CLOSED, res)

    def test_b01_n27_cross_case_write_denied(self):
        """B01-N27 교차 사건 결과 쓰기(사건 B 메시지를 사건 A 슬롯에) → FAIL_CLOSED CROSS_CASE_WRITE_DENIED"""
        r = isolation.authorize(
            isolation.RECOMMENDED_MATRIX,
            "COLLECTOR",
            "finalized_result_slot",
            "first_record",
            case_id="CASE-SYN-01",
            target_case_id="CASE-SYN-02",
        )
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CROSS_CASE_WRITE_DENIED", r["reason_codes"])

    def test_b01_n28_collector_result_overwrite_denied(self):
        """B01-N28 확정 결과 슬롯 덮어쓰기 → FAIL_CLOSED FINALIZED_RECORD_OVERWRITE_DENIED"""
        store = {}
        chain = build_final_chain()
        first = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
        self.assertEqual(first["decision"], c.PASS, first["reason_codes"])
        second = isolation.record_finalized_result(store, CASE_ID, chain[-1], "COLLECTOR", isolation.RECOMMENDED_MATRIX, chain=chain)
        self.assertEqual(second["decision"], c.FAIL_CLOSED)
        self.assertIn("FINALIZED_RECORD_OVERWRITE_DENIED", second["reason_codes"])

    def test_b01_n29_auditor_record_finalized_result_denied(self):
        """B01-N29 감사자가 확정 결과 슬롯에 직접 기록 시도 → FAIL_CLOSED"""
        store = {}
        chain = build_final_chain()
        r = isolation.record_finalized_result(store, CASE_ID, chain[-1], "AUDITOR", isolation.RECOMMENDED_MATRIX, chain=chain)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertNotIn(CASE_ID, store)

    def test_b01_n30_pickle_record_finalized_result_denied(self):
        """B01-N30 PICKLE이 확정 결과 슬롯에 직접 기록 시도 → FAIL_CLOSED"""
        store = {}
        chain = build_final_chain()
        r = isolation.record_finalized_result(store, CASE_ID, chain[-1], "PICKLE", isolation.RECOMMENDED_MATRIX, chain=chain)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertNotIn(CASE_ID, store)


class TestMessageChain(unittest.TestCase):
    def test_b01_p04_ten_field_fields_exact(self):
        """B01-P04 메시지 식별 10필드 정의 == 검증기 요구 필드 10개"""
        self.assertEqual(len(isolation.MESSAGE_ID_FIELDS), 10)
        self.assertEqual(
            set(isolation.MESSAGE_ID_FIELDS),
            {
                "case_id", "message_id", "parent_message_id", "sequence", "sender_role",
                "receiver_role", "payload_sha256", "created_at", "received_at", "processing_state",
            },
        )

    def test_b01_p05_valid_chain_passes(self):
        """B01-P05 6단계 합성 체인(요청→감사자출력→수집기전달 반복) → PASS"""
        r = isolation.validate_message_chain(build_chain(6), CASE_ID)
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(r["details"]["message_count"], 6)

    def test_b01_n31_missing_field_fails_closed(self):
        """B01-N31 10필드 중 하나 누락 → FAIL_CLOSED MISSING_FIELD"""
        chain = build_chain(3)
        del chain[1]["payload_sha256"]
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("MISSING_FIELD:payload_sha256") for x in r["reason_codes"]), r["reason_codes"])

    def test_b01_n32_tampered_payload_fails_closed(self):
        """B01-N32 전송 후 페이로드 변조(해시 불일치) → FAIL_CLOSED PAYLOAD_HASH_MISMATCH"""
        chain = build_chain(3)
        chain[1]["payload"]["step"] = 999
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("PAYLOAD_HASH_MISMATCH") for x in r["reason_codes"]))

    def test_b01_n33_replay_duplicate_message_id_fails_closed(self):
        """B01-N33 동일 메시지 재전송(중복 message_id) → FAIL_CLOSED DUPLICATE_MESSAGE_ID"""
        chain = build_chain(3)
        replay = copy.deepcopy(chain[0])
        chain.append(replay)
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("DUPLICATE_MESSAGE_ID") for x in r["reason_codes"]))

    def test_b01_n34_duplicate_sequence_fails_closed(self):
        """B01-N34 중복 sequence → FAIL_CLOSED DUPLICATE_SEQUENCE/OUT_OF_ORDER"""
        chain = build_chain(4)
        chain[2]["sequence"] = 2
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any("DUPLICATE_SEQUENCE" in x or "SEQUENCE_OUT_OF_ORDER" in x for x in r["reason_codes"]), r["reason_codes"])

    def test_b01_n35_sequence_gap_fails_closed(self):
        """B01-N35 순번 건너뜀 → FAIL_CLOSED SEQUENCE_GAP"""
        chain = build_chain(3)
        chain[2]["sequence"] = 5
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("SEQUENCE_GAP") for x in r["reason_codes"]))

    def test_b01_n36_sequence_inversion_fails_closed(self):
        """B01-N36 순번 역전(2→1) → FAIL_CLOSED"""
        chain = build_chain(2)
        chain[1]["sequence"] = 1
        # 순번 역전 시 부모·역할도 어긋난다 — 어느 하나라도 FAIL_CLOSED
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any("SEQUENCE" in x for x in r["reason_codes"]))

    def test_b01_n37_cross_case_message_fails_closed(self):
        """B01-N37 다른 사건 결과를 체인에 삽입 → FAIL_CLOSED CROSS_CASE_MESSAGE"""
        chain = build_chain(3)
        other = build_chain(1, case_id="CASE-SYN-02")[0]
        other["sequence"] = 4
        other["parent_message_id"] = chain[-1]["message_id"]
        other["message_id"] = "MSG-SYN-0004"
        sent, recv = isolation.ROLE_CYCLE[3 % 3]
        other["sender_role"], other["receiver_role"] = sent, recv
        other["created_at"] = "2027-01-01T18:00:04+09:00"
        other["received_at"] = "2027-01-01T18:00:05+09:00"
        chain.append(other)
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("CROSS_CASE_MESSAGE") for x in r["reason_codes"]))

    def test_b01_n38_wrong_parent_fails_closed(self):
        """B01-N38 부모 메시지 연결 불일치 → FAIL_CLOSED PARENT_MISMATCH"""
        chain = build_chain(4)
        chain[2]["parent_message_id"] = chain[0]["message_id"]
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("PARENT_MISMATCH") for x in r["reason_codes"]))

    def test_b01_n39_unknown_parent_fails_closed(self):
        """B01-N39 존재하지 않는 부모 참조 → FAIL_CLOSED UNKNOWN_PARENT"""
        chain = build_chain(3)
        chain[1]["parent_message_id"] = "MSG-SYN-9999"
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("UNKNOWN_PARENT") for x in r["reason_codes"]))

    def test_b01_n40_auditor_direct_to_pickle_fails_closed(self):
        """B01-N40 감사자→PICKLE 직접 결과 전달(수집기 우회) → FAIL_CLOSED ROLE_PAIR_NOT_ALLOWED"""
        chain = build_chain(2)
        chain[1]["sender_role"] = "AUDITOR"
        chain[1]["receiver_role"] = "PICKLE"
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("ROLE_PAIR_NOT_ALLOWED") for x in r["reason_codes"]))

    def test_b01_n41_received_before_created_fails_closed(self):
        """B01-N41 수신 시각 < 생성 시각 → FAIL_CLOSED RECEIVED_BEFORE_CREATED"""
        chain = build_chain(2)
        chain[0]["received_at"] = "2027-01-01T17:59:00+09:00"
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("RECEIVED_BEFORE_CREATED") for x in r["reason_codes"]))

    def test_b01_n42_invalid_processing_state_fails_closed(self):
        """B01-N42 정의되지 않은 처리 상태 → FAIL_CLOSED INVALID_PROCESSING_STATE"""
        chain = build_chain(2)
        chain[0]["processing_state"] = "WHATEVER"
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("INVALID_PROCESSING_STATE") for x in r["reason_codes"]))

    def test_b01_n43_unknown_extra_field_fails_closed(self):
        """B01-N43 10필드 밖 알 수 없는 필드 추가 → FAIL_CLOSED UNKNOWN_FIELD"""
        chain = build_chain(2)
        chain[0]["relay_via"] = "manual-copy"
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("UNKNOWN_FIELD:relay_via") for x in r["reason_codes"]))

    def test_b01_n44_root_parent_not_null_fails_closed(self):
        """B01-N44 최초 메시지에 부모 지정 → FAIL_CLOSED ROOT_PARENT_NOT_NULL"""
        chain = build_chain(2)
        chain[0]["parent_message_id"] = "MSG-SYN-0000"
        r = isolation.validate_message_chain(chain, CASE_ID)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ROOT_PARENT_NOT_NULL", r["reason_codes"])


if __name__ == "__main__":
    unittest.main()
