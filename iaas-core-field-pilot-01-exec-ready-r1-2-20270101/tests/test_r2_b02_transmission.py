"""R2-B02 — 분석·텔레메트리·비인가 외부 전송 통제 합성 시험 (긍정·부정)."""
import copy
import unittest

import common as c
import transmission_guard as tg
from _fixtures import APPROVED_HOST, valid_policy


def _mk_host(*parts):
    return ".".join(parts)


class TestPolicyEvaluation(unittest.TestCase):
    def test_b02_p01_valid_policy_passes(self):
        """B02-P01 명시적 비활성 5종 + 비-Git + 비밀파일 0 + deny-by-default 허용목록 → PASS"""
        r = tg.evaluate_policy(valid_policy())
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(r["details"]["cli_effective_telemetry"], "UNVERIFIED")

    def test_b02_p02_approved_destination_allowed(self):
        """B02-P02 허용목록 정확 일치 목적지(https 443) → ALLOW"""
        r = tg.check_egress(valid_policy(), {"scheme": "https", "host": APPROVED_HOST, "port": 443})
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])

    def test_b02_p03_clean_outbound_text_passes(self):
        """B02-P03 비밀값 없는 오류 메시지 외부 전송 전 검사 → PASS"""
        r = tg.scan_outbound_text(valid_policy(), "audit failed: input manifest hash mismatch at step 3", channel="error_message")
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])

    def test_b02_n01_policy_missing_fails_closed(self):
        """B02-N01 정책 객체 없음 → FAIL_CLOSED POLICY_MISSING"""
        r = tg.evaluate_policy(None)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("POLICY_MISSING", r["reason_codes"])

    def test_b02_n02_analytics_config_absent_fails_closed(self):
        """B02-N02 analytics 설정 부재 = 비활성 아님 → FAIL_CLOSED ANALYTICS_POLICY_MISSING"""
        p = valid_policy()
        del p["analytics"]
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ANALYTICS_POLICY_MISSING", r["reason_codes"])

    def test_b02_n03_analytics_enabled_true_fails_closed(self):
        """B02-N03 analytics 명시 활성 → FAIL_CLOSED ANALYTICS_ENABLED"""
        p = valid_policy()
        p["analytics"]["enabled"] = True
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ANALYTICS_ENABLED", r["reason_codes"])

    def test_b02_n04_analytics_not_explicit_fails_closed(self):
        """B02-N04 explicit 표시 없는 비활성 주장 → FAIL_CLOSED ANALYTICS_NOT_EXPLICIT"""
        p = valid_policy()
        del p["analytics"]["explicit"]
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ANALYTICS_NOT_EXPLICIT", r["reason_codes"])

    def test_b02_n05_telemetry_enabled_unset_fails_closed(self):
        """B02-N05 telemetry.enabled 미지정(None) → FAIL_CLOSED TELEMETRY_ENABLED"""
        p = valid_policy()
        del p["telemetry"]["enabled"]
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TELEMETRY_ENABLED", r["reason_codes"])

    def test_b02_n06_telemetry_enabled_true_fails_closed(self):
        """B02-N06 telemetry 활성 → FAIL_CLOSED TELEMETRY_ENABLED"""
        p = valid_policy()
        p["telemetry"]["enabled"] = True
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TELEMETRY_ENABLED", r["reason_codes"])

    def test_b02_n07_otel_enabled_true_fails_closed(self):
        """B02-N07 otel 활성 → FAIL_CLOSED OTEL_ENABLED"""
        p = valid_policy()
        p["otel"]["enabled"] = True
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OTEL_ENABLED", r["reason_codes"])

    def test_b02_n08_usage_tracking_enabled_fails_closed(self):
        """B02-N08 usage_tracking 활성 → FAIL_CLOSED USAGE_TRACKING_ENABLED"""
        p = valid_policy()
        p["usage_tracking"]["enabled"] = True
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("USAGE_TRACKING_ENABLED", r["reason_codes"])

    def test_b02_n09_error_reporting_enabled_fails_closed(self):
        """B02-N09 error_reporting 활성 → FAIL_CLOSED ERROR_REPORTING_ENABLED"""
        p = valid_policy()
        p["error_reporting"]["enabled"] = True
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ERROR_REPORTING_ENABLED", r["reason_codes"])

    def test_b02_n10_effective_config_unverified_fails_closed(self):
        """B02-N10 설치 버전 유효 설정 출처 미확인 → FAIL_CLOSED EFFECTIVE_CONFIG_UNVERIFIED"""
        p = valid_policy()
        p["effective_config_source_verified"] = False
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("EFFECTIVE_CONFIG_UNVERIFIED", r["reason_codes"])

    def test_b02_n11_git_repo_fails_closed(self):
        """B02-N11 작업 폴더가 Git 저장소 내부 → FAIL_CLOSED GIT_REPO_NOT_ISOLATED"""
        p = valid_policy()
        p["workspace"]["is_git_repo"] = True
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("GIT_REPO_NOT_ISOLATED:is_git_repo", r["reason_codes"])

    def test_b02_n12_dot_git_present_fails_closed(self):
        """B02-N12 `.git` 존재(제거 미확인) → FAIL_CLOSED GIT_REPO_NOT_ISOLATED"""
        p = valid_policy()
        p["workspace"]["dot_git_absent"] = False
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("GIT_REPO_NOT_ISOLATED:dot_git_absent", r["reason_codes"])

    def test_b02_n13_skip_git_repo_check_missing_fails_closed(self):
        """B02-N13 --skip-git-repo-check 미지정 → FAIL_CLOSED GIT_REPO_NOT_ISOLATED"""
        p = valid_policy()
        p["workspace"]["skip_git_repo_check"] = False
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("GIT_REPO_NOT_ISOLATED:skip_git_repo_check", r["reason_codes"])

    def test_b02_n14_dot_env_present_fails_closed(self):
        """B02-N14 .env 존재 → FAIL_CLOSED SECRET_FILE_PRESENT"""
        p = valid_policy()
        p["secret_files"]["dot_env_count"] = 1
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_FILE_PRESENT:dot_env_count", r["reason_codes"])

    def test_b02_n15_key_file_present_fails_closed(self):
        """B02-N15 키 파일 존재 → FAIL_CLOSED SECRET_FILE_PRESENT"""
        p = valid_policy()
        p["secret_files"]["key_file_count"] = 2
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_FILE_PRESENT:key_file_count", r["reason_codes"])

    def test_b02_n16_secret_pattern_hit_fails_closed(self):
        """B02-N16 입력 스냅샷 비밀 패턴 검출 → FAIL_CLOSED SECRET_FILE_PRESENT"""
        p = valid_policy()
        p["secret_files"]["secret_pattern_hits"] = 1
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_FILE_PRESENT:secret_pattern_hits", r["reason_codes"])

    def test_b02_n17_secret_exclusion_rule_missing_fails_closed(self):
        """B02-N17 제외 규칙에 `.env` 누락 → FAIL_CLOSED SECRET_EXCLUSION_RULE_MISSING"""
        p = valid_policy()
        p["secret_files"]["excluded_patterns"].remove(".env")
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_EXCLUSION_RULE_MISSING:.env", r["reason_codes"])

    def test_b02_n18_egress_allow_all_fails_closed(self):
        """B02-N18 egress 모드 allow_all → FAIL_CLOSED EGRESS_MODE_NOT_DENY_BY_DEFAULT"""
        p = valid_policy()
        p["egress"]["mode"] = "allow_all"
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("EGRESS_MODE_NOT_DENY_BY_DEFAULT", r["reason_codes"])

    def test_b02_n19_egress_policy_missing_fails_closed(self):
        """B02-N19 egress 정책 부재 → FAIL_CLOSED EGRESS_POLICY_MISSING"""
        p = valid_policy()
        del p["egress"]
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("EGRESS_POLICY_MISSING", r["reason_codes"])

    def test_b02_n20_allowlist_empty_fails_closed(self):
        """B02-N20 허용목록 빈 배열 → FAIL_CLOSED ALLOWLIST_EMPTY"""
        p = valid_policy()
        p["egress"]["allowlist"] = []
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ALLOWLIST_EMPTY", r["reason_codes"])

    def test_b02_n21_allowlist_wildcard_fails_closed(self):
        """B02-N21 허용목록 와일드카드 호스트 → FAIL_CLOSED ALLOWLIST_WILDCARD_FORBIDDEN"""
        p = valid_policy()
        p["egress"]["allowlist"].append({"scheme": "https", "host": "*.vendor.invalid", "port": 443})
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("ALLOWLIST_WILDCARD_FORBIDDEN") for x in r["reason_codes"]))

    def test_b02_n22_allowlist_http_scheme_fails_closed(self):
        """B02-N22 허용목록 평문 http → FAIL_CLOSED ALLOWLIST_SCHEME_NOT_HTTPS"""
        p = valid_policy()
        p["egress"]["allowlist"][0]["scheme"] = "http"
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("ALLOWLIST_SCHEME_NOT_HTTPS") for x in r["reason_codes"]))

    def test_b02_n23_allowlist_port_80_fails_closed(self):
        """B02-N23 허용목록 포트 80 → FAIL_CLOSED ALLOWLIST_PORT_NOT_ALLOWED"""
        p = valid_policy()
        p["egress"]["allowlist"][0]["port"] = 80
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("ALLOWLIST_PORT_NOT_ALLOWED") for x in r["reason_codes"]))

    def test_b02_n24_allowlist_ip_literal_fails_closed(self):
        """B02-N24 허용목록에 IP 리터럴 → FAIL_CLOSED ALLOWLIST_IP_LITERAL_FORBIDDEN"""
        p = valid_policy()
        p["egress"]["allowlist"].append({"scheme": "https", "host": _mk_host("203", "0", "113", "10"), "port": 443})
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("ALLOWLIST_IP_LITERAL_FORBIDDEN") for x in r["reason_codes"]))

    def test_b02_n25_allowlist_localhost_fails_closed(self):
        """B02-N25 허용목록 localhost → FAIL_CLOSED ALLOWLIST_LOCALHOST_FORBIDDEN"""
        p = valid_policy()
        p["egress"]["allowlist"].append({"scheme": "https", "host": "localhost", "port": 443})
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertTrue(any(x.startswith("ALLOWLIST_LOCALHOST_FORBIDDEN") for x in r["reason_codes"]))

    def test_b02_n26_subprocess_network_not_blocked_fails_closed(self):
        """B02-N26 감사 하위 프로세스 네트워크 차단 미확인 → FAIL_CLOSED SUBPROCESS_NETWORK_NOT_BLOCKED"""
        p = valid_policy()
        p["subprocess_network_allowed"] = True
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SUBPROCESS_NETWORK_NOT_BLOCKED", r["reason_codes"])

    def test_b02_n27_output_secret_scan_not_enforced_fails_closed(self):
        """B02-N27 출력·오류 비밀 검사 미강제 → FAIL_CLOSED OUTPUT_SECRET_SCAN_NOT_ENFORCED"""
        p = valid_policy()
        p["output_secret_scan_required"] = False
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTPUT_SECRET_SCAN_NOT_ENFORCED", r["reason_codes"])


class TestEgressEnforcement(unittest.TestCase):
    def test_b02_n28_unapproved_destination_denied(self):
        """B02-N28 허용목록 밖 목적지 → FAIL_CLOSED DESTINATION_NOT_ALLOWLISTED"""
        r = tg.check_egress(valid_policy(), {"scheme": "https", "host": "telemetry.unapproved.invalid", "port": 443})
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DESTINATION_NOT_ALLOWLISTED", r["reason_codes"])

    def test_b02_n29_subdomain_suffix_spoof_denied(self):
        """B02-N29 허용 호스트를 접미사로 붙인 위장 도메인 → FAIL_CLOSED DESTINATION_NOT_ALLOWLISTED"""
        spoof = f"{APPROVED_HOST}.evil.invalid"
        r = tg.check_egress(valid_policy(), {"scheme": "https", "host": spoof, "port": 443})
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DESTINATION_NOT_ALLOWLISTED", r["reason_codes"])

    def test_b02_n30_http_destination_denied(self):
        """B02-N30 목적지 평문 http → FAIL_CLOSED SCHEME_NOT_ALLOWED"""
        r = tg.check_egress(valid_policy(), {"scheme": "http", "host": APPROVED_HOST, "port": 443})
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SCHEME_NOT_ALLOWED", r["reason_codes"])

    def test_b02_n31_ip_destination_denied(self):
        """B02-N31 목적지가 IP 리터럴 → FAIL_CLOSED IP_LITERAL_DESTINATION_DENIED"""
        r = tg.check_egress(valid_policy(), {"scheme": "https", "host": _mk_host("203", "0", "113", "10"), "port": 443})
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("IP_LITERAL_DESTINATION_DENIED", r["reason_codes"])

    def test_b02_n32_host_with_embedded_port_denied(self):
        """B02-N32 호스트에 포트·경로 혼입 → FAIL_CLOSED DESTINATION_INVALID"""
        r = tg.check_egress(valid_policy(), {"scheme": "https", "host": f"{APPROVED_HOST}:443", "port": 443})
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DESTINATION_INVALID", r["reason_codes"])

    def test_b02_n33_egress_with_invalid_policy_fails_closed(self):
        """B02-N33 정책 미충족 상태에서 허용목록 목적지 → FAIL_CLOSED EGRESS_DENIED_POLICY_INVALID"""
        p = valid_policy()
        p["analytics"] = {"explicit": True, "enabled": True}
        r = tg.check_egress(p, {"scheme": "https", "host": APPROVED_HOST, "port": 443})
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("EGRESS_DENIED_POLICY_INVALID", r["reason_codes"])

    def test_b02_n34_outbound_text_with_key_fails_closed(self):
        """B02-N34 오류 메시지에 API 키 형태 비밀값 → FAIL_CLOSED OUTBOUND_SECRET_RISK (원문 미반환)"""
        secret_like = "sk-" + "AbCdEfGhIjKlMnOpQrStUvWx"  # 합성 문자열(실제 키 아님)
        r = tg.scan_outbound_text(valid_policy(), f"error: auth failed using {secret_like}", channel="error_message")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTBOUND_SECRET_RISK", r["reason_codes"])
        self.assertTrue(r["details"]["masked"])
        self.assertNotIn("AbCdEfGhIjKlMnOpQrStUvWx", str(r))

    def test_b02_n35_outbound_text_with_bearer_fails_closed(self):
        """B02-N35 오류 메시지에 Bearer 토큰 → FAIL_CLOSED OUTBOUND_SECRET_RISK"""
        token = "Bearer " + "tok" * 10
        r = tg.scan_outbound_text(valid_policy(), f"header {token} rejected", channel="stderr")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTBOUND_SECRET_RISK", r["reason_codes"])

    def test_b02_n36_outbound_text_with_email_fails_closed(self):
        """B02-N36 오류 메시지에 이메일 주소 → FAIL_CLOSED OUTBOUND_SECRET_RISK"""
        addr = "someone" + "@" + "example.invalid"
        r = tg.scan_outbound_text(valid_policy(), f"login failed for {addr}", channel="error_message")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTBOUND_SECRET_RISK", r["reason_codes"])


if __name__ == "__main__":
    unittest.main()
