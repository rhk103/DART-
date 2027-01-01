"""TRACK A — HK-E02-B Pickle App 실제 권한 관측 증빙 검증(익명화·원본 이미지 미포함)."""
import json
import os
import unittest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load():
    with open(os.path.join(PKG, "03-HK-E02-B-APP-PERMISSIONS.json"), encoding="utf-8") as fh:
        return json.load(fh)


class TestHK_E02_B_AppPermissions(unittest.TestCase):
    def test_a_p01_evidence_files_exist_and_json_parses(self):
        """A-P01 03-HK-E02-B-APP-PERMISSIONS.json/.md 존재·JSON 파싱 OK"""
        self.assertTrue(os.path.isfile(os.path.join(PKG, "03-HK-E02-B-APP-PERMISSIONS.json")))
        self.assertTrue(os.path.isfile(os.path.join(PKG, "03-HK-E02-B-APP-PERMISSIONS.md")))
        self.assertEqual(_load()["schema"], "iaas.hk_e02_b_app_permissions.1")

    def test_a_p02_permissions_match_observed_facts(self):
        """A-P02 관측 권한·저장소 범위가 제출 지시 내용과 일치"""
        d = _load()
        self.assertEqual(d["app"]["name"], "Pickle")
        self.assertEqual(d["app"]["developer"], "pickle-com")
        self.assertEqual(sorted(d["permissions"]["read"]), sorted(["checks", "commit statuses", "metadata"]))
        self.assertEqual(sorted(d["permissions"]["read_and_write"]), sorted(["actions", "code", "issues", "pull requests"]))
        self.assertEqual(d["repository_access"], "All repositories")
        self.assertEqual(d["observed_at_kst"], "2027-01-01T18:22:00+09:00")

    def test_a_p03_honest_verdict_partial_mitigation_required(self):
        """A-P03 정직 판정: 쓰기 권한 보유 인정 → HK-E02-B PARTIAL / MITIGATION_REQUIRED"""
        d = _load()
        self.assertEqual(d["verdict"]["HK_E02_B"], "PARTIAL_MITIGATION_REQUIRED")
        self.assertTrue(d["findings"]["app_holds_org_level_write"])
        self.assertFalse(d["findings"]["can_close_as_zero_non_hk_write"])
        self.assertTrue(d["verdict"]["separate_from_org_actions_policy"])

    def test_a_p04_raw_screenshot_not_included(self):
        """A-P04 원본 스크린샷 미포함·익명화 사실만 기록"""
        d = _load()
        self.assertFalse(d["raw_screenshot_included"])
        self.assertIn("미포함", d["raw_screenshot_note"])
        for fn in ("03-HK-E02-B-APP-PERMISSIONS.json", "03-HK-E02-B-APP-PERMISSIONS.md"):
            with open(os.path.join(PKG, fn), encoding="utf-8") as fh:
                text = fh.read().lower()
            for ext in (".png", ".jpg", ".jpeg", ".webp"):
                self.assertNotIn(ext, text)

    def test_a_p05_boundary_flags_closed(self):
        """A-P05 경계 플래그: 승인 미발급·설정 변경 0·GitHub 변경 0"""
        d = _load()
        self.assertFalse(d["boundary"]["approval_issued"])
        self.assertTrue(d["boundary"]["iaas_only"])
        self.assertFalse(d["boundary"]["d03_mixed"])
        self.assertFalse(d["boundary"]["settings_change_requested"])
        self.assertEqual(d["boundary"]["github_changes"], 0)


if __name__ == "__main__":
    unittest.main()
