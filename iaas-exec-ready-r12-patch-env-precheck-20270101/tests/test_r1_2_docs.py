"""R1.2 문서 정합 — 검토 요청서·보고서·HK 결정 카드 R1.2·케이스 매니페스트."""
import json
import os
import unittest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHRASE = "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"
CASE_ID = "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2"
PARENT = "16755e04282bfd63a533cc53fb7810ce08d97e04"
V1438_SHA = "5fb897c509a7227db179b6cb5e4c4e3896b82600219dc4aba07ee5b4a335f827"


def _read(name):
    with open(os.path.join(PKG, name), encoding="utf-8") as fh:
        return fh.read()


class TestR12Docs(unittest.TestCase):
    def test_r12doc_p01_decision_card_r1_2_updates_only_affected_fields(self):
        """R12DOC-P01 06-HK-DECISION-CARD-R1.2.md — R11-S01~S03·v14.38·경계 플래그, 이전 카드 보존"""
        doc = _read("06-HK-DECISION-CARD-R1.2.md")
        self.assertIn(CASE_ID, doc)
        self.assertIn("v14.38", doc)
        self.assertIn(PARENT, doc)
        self.assertIn(V1438_SHA, doc)
        for item in ("R11-S01", "R11-S02", "R11-S03", "R11-M01", "R11-M02", "R11-M03"):
            self.assertIn(item, doc, item)
        self.assertIn("REMEDIATED_OFFLINE_SYNTHETIC_PASS", doc)
        for phrase in (
            "approval_issued = false",
            "approval_consumed = false",
            "field_pilot_authorized = false",
            "PILOT_EXECUTION_READY = false",
            "FIELD_PILOT_ACCEPTED = false",
            "EXECUTION = BLOCKED",
            "d03_mixed = false",
            "iaas_only = true",
            "max_model_service_requests = null",
            "max_total_usage = null",
            "max_elapsed_seconds = null",
            "max_output_volume = null",
            "BUSINESS_REMAINING_USAGE = UNVERIFIED",
            "HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV",
        ):
            self.assertIn(phrase, doc, phrase)
        self.assertNotIn("FIELD_PILOT_ACCEPTED = true", doc)
        self.assertNotIn("approval_issued = true", doc)
        # 이전 카드(R1·R1.1)는 무수정 보존된다.
        self.assertIn("06 — HK 최종 결정 카드 R1 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1`)", _read("06-HK-DECISION-CARD-R1.md"))
        self.assertIn("06 — HK 최종 결정 카드 R1.1 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1`)", _read("06-HK-DECISION-CARD-R1.1.md"))

    def test_r12doc_p02_review_request_carries_standard_phrase_and_scope(self):
        """R12DOC-P02 01-REVIEW-REQUEST.md — 표준 문구 원문·R11-S01~03·S01~S12·경계 플래그·원본 무수정"""
        req = _read("01-REVIEW-REQUEST.md")
        self.assertIn(PHRASE, req)
        self.assertIn(CASE_ID, req)
        self.assertIn(PARENT, req)
        self.assertIn(V1438_SHA, req)
        for item in ("R11-S01", "R11-S02", "R11-S03"):
            self.assertIn(item, req, item)
        for s in range(1, 13):
            self.assertIn(f"S{s:02d}", req, f"S{s:02d}")
        for flag in ("approval_issued = false", "field_pilot_authorized = false", "d03_mixed = false", "iaas_only = true", "EXECUTION = BLOCKED"):
            self.assertIn(flag, req, flag)
        self.assertIn("원본 무수정", req)
        self.assertIn("rhk103/DART-", req)

    def test_r12doc_p03_report_covers_r11_s_and_s01_s12_mapping(self):
        """R12DOC-P03 02-REPORT.md — R11-S01~03·S01~S12 매핑·별도 프로세스 실패 복구·회귀 337·352·합성 한계"""
        report = _read("02-REPORT.md")
        for item in ("R11-S01", "R11-S02", "R11-S03"):
            self.assertIn(item, report, item)
        for s in range(1, 13):
            self.assertIn(f"S{s:02d}", report, f"S{s:02d}")
        for t in ("R12-S01", "R12-S07", "R12-S12", "R11P02", "R12P02"):
            self.assertIn(t, report, t)
        for name in (
            "logs/process-failure-recovery-trace.json",
            "logs/process-recovery-trace.json",
            "logs/failure-traces.json",
            "logs/roundtrip-trace.json",
            "06-HK-DECISION-CARD-R1.2.md",
            "06-HK-DECISION-CARD-R1.1.md",
        ):
            self.assertIn(name, report, name)
        for phrase in ("PASS_0_HITS", "UNVERIFIED", "337", "352", "313", "rhk103/DART-` push 보류"):
            self.assertIn(phrase, report, phrase)

    def test_r12doc_p04_case_manifest_r1_2_identity_and_boundary(self):
        """R12DOC-P04 00-CASE-MANIFEST.json — R1.2 식별자·v14.38·R11-S 상태·경계 플래그·337 보존·352 집계"""
        with open(os.path.join(PKG, "00-CASE-MANIFEST.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        self.assertEqual(m["case_id"], CASE_ID)
        self.assertEqual(m["parent_iaas_commit"], PARENT)
        self.assertFalse(m["d03_mixed"])
        self.assertFalse(m["approval_issued"])
        self.assertFalse(m["field_pilot_authorized"])
        self.assertTrue(m["iaas_only"])
        self.assertEqual(m["baselines"]["astra_reply"]["handover_version"], "v14.38")
        self.assertEqual(m["baselines"]["astra_reply"]["sha256"], V1438_SHA)
        for item in ("R11-S01", "R11-S02", "R11-S03"):
            self.assertEqual(m["r12_remediation_status"][item]["status"], "REMEDIATED_OFFLINE_SYNTHETIC_PASS", item)
        self.assertTrue(m["inherited_regression"]["preserved"])
        self.assertEqual(m["inherited_regression"]["baseline_total"], 337)
        self.assertEqual(m["test_summary"]["total"], 352)
        self.assertEqual(m["test_summary"]["failed"], 0)
        self.assertEqual(m["test_summary"]["verdict"], "SYNTHETIC_PASS")


if __name__ == "__main__":
    unittest.main()
