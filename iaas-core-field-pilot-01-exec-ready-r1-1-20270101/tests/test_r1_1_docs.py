"""R1.1 문서 정합 — 검토 요청서·보고서·HK 결정 카드 R1.1·케이스 매니페스트."""
import json
import os
import unittest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHRASE = "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"


def _read(name):
    with open(os.path.join(PKG, name), encoding="utf-8") as fh:
        return fh.read()


class TestR11Docs(unittest.TestCase):
    def test_r11doc_p01_decision_card_r1_1_updates_only_affected_fields(self):
        """R11DOC-P01 06-HK-DECISION-CARD-R1.1.md — 영향 필드(R1-F01~04·v14.37·MINOR)만 갱신"""
        doc = _read("06-HK-DECISION-CARD-R1.1.md")
        self.assertIn("IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1", doc)
        self.assertIn("v14.37", doc)
        self.assertIn("284b154f0f3e409ed435fd25b1c8e320b60b2176", doc)
        for item in ("R1-F01", "R1-F02", "R1-F03", "R1-F04"):
            self.assertIn(item, doc, item)
        self.assertIn("REMEDIATED_OFFLINE_SYNTHETIC_PASS", doc)
        for minor in ("R1-M01", "R1-M02", "R1-M03"):
            self.assertIn(minor, doc, minor)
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
        ):
            self.assertIn(phrase, doc, phrase)
        self.assertNotIn("FIELD_PILOT_ACCEPTED = true", doc)
        self.assertNotIn("approval_issued = true", doc)
        # 이전 R1 카드는 무수정 보존된다.
        old = _read("06-HK-DECISION-CARD-R1.md")
        self.assertIn("06 — HK 최종 결정 카드 R1 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1`)", old)

    def test_r11doc_p02_review_request_carries_standard_phrase_and_scope(self):
        """R11DOC-P02 01-REVIEW-REQUEST.md — 표준 문구 원문·R1-F01~04·경계 플래그·원본 무수정"""
        req = _read("01-REVIEW-REQUEST.md")
        self.assertIn(PHRASE, req)
        self.assertIn("IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1", req)
        for item in ("R1-F01", "R1-F02", "R1-F03", "R1-F04", "T01", "T16"):
            self.assertIn(item, req, item)
        for flag in ("approval_issued = false", "field_pilot_authorized = false", "d03_mixed = false", "iaas_only = true", "EXECUTION = BLOCKED"):
            self.assertIn(flag, req, flag)
        self.assertIn("원본 무수정", req)
        self.assertIn("rhk103/DART-", req)

    def test_r11doc_p03_report_covers_remediation_and_limits(self):
        """R11DOC-P03 02-REPORT.md — R1-F01~04·T01~16·별도 프로세스 복구·합성 vs 실환경 한계"""
        report = _read("02-REPORT.md")
        for item in ("R1-F01", "R1-F02", "R1-F03", "R1-F04"):
            self.assertIn(item, report, item)
        for t in range(1, 17):
            self.assertIn(f"T{t:02d}", report, f"T{t:02d}")
        self.assertIn("별도 OS 프로세스", report)
        self.assertIn("logs/process-recovery-trace.json", report)
        self.assertIn("logs/failure-traces.json", report)
        self.assertIn("06-HK-DECISION-CARD-R1.1.md", report)
        self.assertIn("PASS_0_HITS", report)
        self.assertIn("UNVERIFIED", report)
        self.assertIn("313", report)
        self.assertIn("337", report)
        self.assertIn("rhk103/DART-` push 보류", report)

    def test_r11doc_p04_case_manifest_r1_1_identity_and_baseline(self):
        """R11DOC-P04 00-CASE-MANIFEST.json — R1.1 식별자·v14.37·R1-F 상태·경계 플래그·313 보존"""
        with open(os.path.join(PKG, "00-CASE-MANIFEST.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        self.assertEqual(m["case_id"], "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1")
        self.assertEqual(m["parent_iaas_commit"], "284b154f0f3e409ed435fd25b1c8e320b60b2176")
        self.assertFalse(m["d03_mixed"])
        self.assertFalse(m["approval_issued"])
        self.assertFalse(m["field_pilot_authorized"])
        self.assertTrue(m["iaas_only"])
        self.assertEqual(m["baselines"]["astra_reply"]["handover_version"], "v14.37")
        self.assertEqual(
            m["baselines"]["astra_reply"]["sha256"],
            "1d0a8a07af97631ef2d770f6c955e7b0abce19be3a884fb7c239425088123ace",
        )
        for item in ("R1-F01", "R1-F02", "R1-F03", "R1-F04"):
            self.assertEqual(m["remediation_status"][item]["status"], "REMEDIATED_OFFLINE_SYNTHETIC_PASS", item)
        self.assertTrue(m["inherited_regression"]["preserved"])
        self.assertEqual(m["inherited_regression"]["baseline_total"], 313)
        self.assertEqual(m["test_summary"]["total"], 337)
        self.assertEqual(m["test_summary"]["passed"], 337)
        self.assertEqual(m["test_summary"]["failed"], 0)
        self.assertEqual(m["test_summary"]["verdict"], "SYNTHETIC_PASS")


if __name__ == "__main__":
    unittest.main()
