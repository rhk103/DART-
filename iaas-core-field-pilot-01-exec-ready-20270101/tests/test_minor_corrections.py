"""R2-M01~M03 비차단 MINOR 교정 문안 기계 검증."""
import os
import re
import unittest

import budget_guard as bg

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(name):
    with open(os.path.join(PKG, name), encoding="utf-8") as fh:
        return fh.read()


class TestMinorCorrections(unittest.TestCase):
    def test_m01_corrected_terms_present(self):
        """M01-P01 교정 문안에 전체 입력·캐시 입력·비캐시 입력 136,279·96.92%가 있다"""
        doc = _read("04-R2-MINOR-CORRECTIONS.md")
        self.assertIn("비캐시 입력 **136,279**", doc)
        self.assertIn("전체 입력 **4,417,695**", doc)
        self.assertIn("캐시 입력 **4,281,416**", doc)
        self.assertIn("96.92%", doc)

    def test_m01_wrong_new_input_phrase_not_used_as_correction(self):
        """M01-P02 'input 신규 4,417,695'는 이전(잘못된 표기) 인용으로만 등장한다"""
        doc = _read("04-R2-MINOR-CORRECTIONS.md")
        # 교정 문안(> `...`)에는 '신규 4,417,695'가 없어야 한다.
        corrected_lines = [ln for ln in doc.splitlines() if ln.startswith("> `") and "비캐시" in ln]
        self.assertTrue(corrected_lines)
        for ln in corrected_lines:
            self.assertNotIn("신규 4,417,695", ln)

    def test_m01_uncached_arithmetic_matches_guard(self):
        """M01-P03 4,417,695 - 4,281,416 = 136,279, 캐시 비중 96.92% (예산 가드 계산과 일치)"""
        bd = bg.token_breakdown(4_417_695, 4_281_416)
        self.assertEqual(bd["uncached_input"], 136_279)
        self.assertEqual(bd["cached_ratio_pct"], 96.92)

    def test_m02_seven_pattern_keys_one_to_one(self):
        """M02-P01 교정 문안의 비밀값 패턴 7종 이름이 원본 JSON boolean 키 7개와 1:1 일치"""
        doc = _read("04-R2-MINOR-CORRECTIONS.md")
        keys = [
            "auth_token_assignment",
            "openai_style_key",
            "bearer_token",
            "github_token",
            "private_key_block",
            "ipv4_literal",
            "email_address",
        ]
        m = re.search(r"비밀값 패턴 7종\(([^)]+)\)", doc)
        self.assertIsNotNone(m, "교정 문안의 패턴 7종 목록을 찾지 못함")
        listed = [x.strip() for x in m.group(1).split(",")]
        self.assertEqual(len(listed), 7)
        self.assertEqual(listed, keys)
        self.assertEqual(len(set(listed)), len(keys))

    def test_m02_corrected_markdown_does_not_claim_eight(self):
        """M02-P02 교정 문안은 '8종 전부 false' 주장을 교정본으로 쓰지 않는다"""
        doc = _read("04-R2-MINOR-CORRECTIONS.md")
        corrected_lines = [ln for ln in doc.splitlines() if ln.startswith("> `비밀값 패턴 7종")]
        self.assertTrue(corrected_lines)
        for ln in corrected_lines:
            self.assertIn("7종", ln)
            self.assertNotIn("8종 전부 false", ln)
        self.assertIn("8종' 표기는 JSON 명시 키보다 1종 많아 정정", doc)

    def test_m03_corrected_reference_points_to_section2_item5(self):
        """M03-P01 M04 추적 참조가 `01` §2 항목 5(스캔·체크섬)로 정정됨"""
        doc = _read("04-R2-MINOR-CORRECTIONS.md")
        self.assertIn("`01` §2 항목 5(스캔·체크섬)", doc)
        self.assertIn("§5`는 존재하지 않는다", doc)

    def test_m03_request_sections_are_1_to_4_and_scope_in_item5(self):
        """M03-P02 이 패키지 요청서는 §1~§4 구성이고 스캔 범위 문구는 §2 항목 5에 있다"""
        req = _read("01-REVIEW-REQUEST.md")
        heads = re.findall(r"^## (\d+)\.", req, flags=re.M)
        self.assertEqual(heads, ["1", "2", "3", "4"])
        self.assertIn("5. **스캔·체크섬**", req)
        self.assertIn("실제 감사 입력", req)


if __name__ == "__main__":
    unittest.main()
