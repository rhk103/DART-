"""문서 정합 검증 — 로그 파일명 일치(ER-M01)·표준 문구·매니페스트 경계 플래그 (R1.1 갱신)."""
import glob
import json
import os
import unittest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(PKG, "logs")


def _read(name):
    with open(os.path.join(PKG, name), encoding="utf-8") as fh:
        return fh.read()


class TestDocsConsistency(unittest.TestCase):
    def test_doc_p01_report_references_actual_log_filename(self):
        """DOC-P01 02-REPORT.md의 실행 로그 파일명이 logs/의 실제 단일 run-*.log와 정확히 일치(ER-M01)"""
        logs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(LOGS, "run-*.log")))
        self.assertEqual(len(logs), 1, logs)
        actual = f"logs/{logs[0]}"
        report = _read("02-REPORT.md")
        self.assertIn(actual, report)
        self.assertNotIn("182657", report)
        self.assertEqual(glob.glob(os.path.join(LOGS, "run-182657*.log")), [])

    def test_doc_p02_report_mentions_present_files_and_evidence(self):
        """DOC-P02 보고서가 05-SENSITIVE-SCAN.json·SHA256SUMS.txt·trace 파일명을 실제 파일과 일치 표기"""
        report = _read("02-REPORT.md")
        for rel in (
            "05-SENSITIVE-SCAN.json",
            "SHA256SUMS.txt",
            "logs/test-results.json",
            "logs/roundtrip-trace.json",
            "logs/recovery-trace.json",
            "logs/failure-traces.json",
            "logs/process-recovery-trace.json",
            "06-HK-DECISION-CARD-R1.md",
            "06-HK-DECISION-CARD-R1.1.md",
        ):
            self.assertTrue(os.path.exists(os.path.join(PKG, rel)), rel)
            self.assertIn(rel, report, rel)

    def test_doc_p03_test_results_log_file_matches_actual(self):
        """DOC-P03 logs/test-results.json의 log_file이 실제 로그 파일과 일치·R1.1 케이스 ID"""
        path = os.path.join(LOGS, "test-results.json")
        if not os.path.isfile(path):
            self.skipTest("test-results.json은 최초 시험 종료 시 생성된다")
        with open(path, encoding="utf-8") as fh:
            res = json.load(fh)
        logs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(LOGS, "run-*.log")))
        self.assertEqual(res["log_file"], f"logs/{logs[0]}")
        self.assertTrue(os.path.isfile(os.path.join(PKG, res["log_file"])))
        self.assertEqual(res["case_id"], "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2")
        self.assertGreaterEqual(res["total"], 313)

    def test_doc_p04_review_request_contains_standard_phrase_verbatim(self):
        """DOC-P04 01-REVIEW-REQUEST.md에 표준 문구가 토씨 그대로 포함·R1.1 항목 포함"""
        req = _read("01-REVIEW-REQUEST.md")
        phrase = "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"
        self.assertIn(phrase, req)
        self.assertIn("IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1", req)
        for item in ("ER-N01", "ER-N02", "ER-N03", "ER-N04", "ER-N05", "B-03", "B-10", "B-11", "B-12", "R1-F01", "R1-F02", "R1-F03", "R1-F04"):
            self.assertIn(item, req, item)

    def test_doc_p05_case_manifest_boundary_and_parent(self):
        """DOC-P05 00-CASE-MANIFEST.json: parent=16755e04…(v14.38), d03_mixed false, approval_issued false, iaas_only true"""
        with open(os.path.join(PKG, "00-CASE-MANIFEST.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        self.assertEqual(m["parent_iaas_commit"], "16755e04282bfd63a533cc53fb7810ce08d97e04")
        self.assertFalse(m["d03_mixed"])
        self.assertFalse(m["approval_issued"])
        self.assertFalse(m["field_pilot_authorized"])
        self.assertTrue(m["iaas_only"])
        self.assertEqual(m["case_id"], "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2")
        self.assertEqual(m["baselines"]["astra_reply"]["handover_version"], "v14.38")
        for item in ("R1-F01", "R1-F02", "R1-F03", "R1-F04"):
            self.assertEqual(m["remediation_status"][item]["status"], "REMEDIATED_OFFLINE_SYNTHETIC_PASS")
        for item in ("R11-S01", "R11-S02", "R11-S03"):
            self.assertEqual(m["r12_remediation_status"][item]["status"], "REMEDIATED_OFFLINE_SYNTHETIC_PASS")
        for item in ("B-03", "B-10", "B-11", "B-12"):
            self.assertTrue(m["execution_ready_items"][item]["implemented_offline"])
        self.assertTrue(m["inherited_regression"]["preserved"])
        self.assertEqual(m["inherited_regression"]["baseline_total"], 337)

    def test_doc_p06_report_records_er_m01_m02_and_limits(self):
        """DOC-P06 보고서에 ER-M01·ER-M02 정합과 합성 vs 실환경 한계 구분이 기재"""
        report = _read("02-REPORT.md")
        self.assertIn("ER-M01", report)
        self.assertIn("ER-M02", report)
        self.assertIn("UNVERIFIED", report)
        self.assertIn("BUSINESS_REMAINING_USAGE", report)
        self.assertIn("rhk103/DART-` push 보류", report)


if __name__ == "__main__":
    unittest.main()
