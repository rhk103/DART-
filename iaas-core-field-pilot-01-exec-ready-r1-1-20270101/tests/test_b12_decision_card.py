"""B-12 — HK 최종 결정 카드 갱신판 검증 (검증값·미검증값 분리, HK-E02-B 완화 선택지)."""
import os
import unittest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _card():
    with open(os.path.join(PKG, "06-HK-DECISION-CARD-R1.md"), encoding="utf-8") as fh:
        return fh.read()


class TestHKDecisionCardR1(unittest.TestCase):
    def test_b12_p01_card_exists_with_case_identity(self):
        """B12-P01 06-HK-DECISION-CARD-R1.md 존재, R1 케이스 ID·부모 커밋·초안 표기"""
        doc = _card()
        self.assertIn("IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1", doc)
        self.assertIn("e46fa5e0edc75a9d3cb5f683ff5c09962e625c9c", doc)
        self.assertIn("DRAFT", doc)
        self.assertIn("승인 발급이 아니다", doc)

    def test_b12_p02_verified_values_are_labeled_offline_synthetic(self):
        """B12-P02 검증값은 오프라인·합성 한정으로 표기(실환경 검증으로 승격 금지)"""
        doc = _card()
        self.assertIn("검증값", doc)
        self.assertIn("오프라인", doc)
        self.assertIn("합성", doc)
        self.assertIn("SYNTHETIC_PASS", doc)
        self.assertIn("PASS_0_HITS", doc)
        for item in ("ER-N01", "ER-N02", "ER-N03", "ER-N04", "ER-N05", "B-03", "B-10", "B-11", "B-12"):
            self.assertIn(item, doc, item)

    def test_b12_p03_unverified_business_values_are_explicit(self):
        """B12-P03 미검증값(BUSINESS_REMAINING_USAGE 등)을 UNVERIFIED/null로 정직하게 분리"""
        doc = _card()
        for phrase in (
            "BUSINESS_REMAINING_USAGE = UNVERIFIED",
            "BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED",
            "CONCURRENT_ACCOUNT_USAGE = UNKNOWN",
            "actual_billing_microusd = null",
            "additional_charge_ceiling_microusd = 0",
            "CLI_EFFECTIVE_TELEMETRY = UNVERIFIED",
            "EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED",
            "OS_BOUNDARY = UNVERIFIED",
            "WATCHER_TMP_EFFECTIVE_WRITE_ACCESS = UNVERIFIED",
            "WATCH_PILOT_DIRECTORY_WRITE_DENIED = NOT_PROVEN",
            "REAL_INPUT_SENSITIVE_SCAN = UNVERIFIED",
            "max_model_service_requests = null",
            "max_total_usage = null",
            "max_elapsed_seconds = null",
            "max_output_volume = null",
            "CORE_VERIFIED = 0/5",
            "P01_P12_EXECUTION_VERIFIED = 0/12",
            "PRE_A = NOT_RUN",
            "PRE_B = NOT_RUN",
            "HK_D7 = NOT_ISSUED",
            "REAL_663 = NOT_RUN",
        ):
            self.assertIn(phrase, doc, phrase)

    def test_b12_p04_hk_e02_b_mitigation_options_honestly_split(self):
        """B12-P04 HK-E02-B 완화 A안(일시중지)·B안(저장소 범위)·C안(불권고) 분리, 미승인 표기"""
        doc = _card()
        self.assertIn("HK_E02-B = PARTIAL_MITIGATION_REQUIRED", doc)
        self.assertIn("A안", doc)
        self.assertIn("일시중지", doc)
        self.assertIn("B안", doc)
        self.assertIn("iaas-sim", doc)
        self.assertIn("iaas-evidence", doc)
        self.assertIn("C안", doc)
        self.assertIn("불권고", doc)
        self.assertIn("mitigation_authorized = false", doc)
        self.assertIn("app_suspended = NOT_CONFIRMED", doc)
        self.assertIn("actions", doc)
        self.assertIn("pull requests", doc)

    def test_b12_p05_boundary_flags_closed_not_authorized(self):
        """B12-P05 경계 플래그: 승인 미발급·실행 미승인·EXECUTION BLOCKED·승인 소비 0"""
        doc = _card()
        for phrase in (
            "approval_issued = false",
            "approval_consumed = false",
            "field_pilot_authorized = false",
            "PILOT_EXECUTION_READY = false",
            "FIELD_PILOT_ACCEPTED = false",
            "EXECUTION = BLOCKED",
            "iaas_only = true",
            "d03_mixed = false",
        ):
            self.assertIn(phrase, doc, phrase)

    def test_b12_p06_no_false_acceptance_claim(self):
        """B12-P06 카드에 자동 합격·승인 완료 주장 없음"""
        doc = _card()
        self.assertNotIn("PILOT_ACCEPTED 확정", doc)
        self.assertNotIn("실행 승인 완료", doc)
        self.assertNotIn("FIELD_PILOT_ACCEPTED = true", doc)
        self.assertNotIn("approval_issued = true", doc)

    def test_b12_p07_hk_undecided_limits_listed_as_decision_items(self):
        """B12-P07 HK 미결정 상한 4종이 결정 항목으로 명시되고 미확인 시 차단 명시"""
        doc = _card()
        for key in ("max_model_service_requests", "max_total_usage", "max_elapsed_seconds", "max_output_volume"):
            self.assertIn(key, doc, key)
        self.assertIn("결정 전까지", doc)
        self.assertIn("차단", doc)


if __name__ == "__main__":
    unittest.main()
