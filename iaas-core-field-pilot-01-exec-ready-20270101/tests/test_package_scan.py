"""패키지 민감정보 스캔 합성 시험 — 0건(PASS_0_HITS)과 패턴 수·boolean 키 1:1 확인."""
import json
import os
import unittest

import sensitive_scan

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestSensitiveScan(unittest.TestCase):
    def test_scan_p01_package_files_zero_hits(self):
        """SCAN-P01 패키지 게시 파일 전수 스캔 → 0건"""
        scan = sensitive_scan.scan_package(PKG)
        offending = [f for f in scan["scanned_files"] if f["hits"]]
        self.assertEqual(offending, [], f"민감정보 패턴 검출: {offending}")
        self.assertEqual(scan["total_hits"], 0)
        self.assertEqual(scan["result"], "PASS_0_HITS")

    def test_scan_p02_pattern_defs_self_match_none(self):
        """SCAN-P02 스캔기 자신의 정규식 원문도 패턴에 걸리지 않음"""
        with open(os.path.join(PKG, "src", "sensitive_scan.py"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertEqual(sensitive_scan.scan_text(text), [])

    def test_scan_p03_manifest_one_to_one_when_present(self):
        """SCAN-P03 05-SENSITIVE-SCAN.json(생성 후) 패턴 목록 수 == boolean 키 수, PASS_0_HITS"""
        path = os.path.join(PKG, "05-SENSITIVE-SCAN.json")
        if not os.path.isfile(path):
            self.skipTest("05-SENSITIVE-SCAN.json은 시험 실행 뒤 생성된다(사후 검증 스크립트가 재확인)")
        with open(path, encoding="utf-8") as fh:
            m = json.load(fh)
        self.assertEqual(m["result"], "PASS_0_HITS")
        self.assertEqual(m["total_hits"], 0)
        self.assertEqual(m["patterns_checked_count"], m["pattern_boolean_key_count"])
        self.assertEqual(list(m["pattern_boolean_check"].keys()), m["patterns_checked"])
        self.assertTrue(m["pattern_count_boolean_keys_one_to_one"])
        self.assertTrue(all(v is False for v in m["pattern_boolean_check"].values()))
        self.assertEqual(m["scanned_files_count"], len(m["scanned_files"]))

    def test_scan_p04_known_secret_text_is_detected(self):
        """SCAN-P04 양성 대조군: 합성 비밀값 문자열은 스캐너가 실제로 검출한다"""
        fake = "sk-" + "ZzYyXxWwVvUuTtSsRrQqPpOo"
        self.assertIn("openai_style_key", sensitive_scan.scan_text(f"value={fake}"))
        fake_addr = "person" + "@" + "example.invalid"
        self.assertIn("email_address", sensitive_scan.scan_text(f"mail {fake_addr}"))
        fake_ip = ".".join(["198", "51", "100", "7"])
        self.assertIn("ipv4_literal", sensitive_scan.scan_text(f"host {fake_ip}"))


if __name__ == "__main__":
    unittest.main()
