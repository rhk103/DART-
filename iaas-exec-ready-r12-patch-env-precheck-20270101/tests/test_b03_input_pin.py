"""B-03 표적 반례 — 입력 매니페스트·지시문 SHA-256 핀 결속 및 변조 차단."""
import copy
import unittest

import common as c
import input_pin

FILES = {
    "input/a.txt": b"synthetic input alpha\n",
    "input/b.txt": b"synthetic input beta\n",
}
INSTRUCTION = "synthetic instruction v1"


class TestInputPin(unittest.TestCase):
    def _manifest(self):
        return input_pin.build_input_manifest("CASE-SYN-01", FILES, INSTRUCTION)

    def test_b03_p01_manifest_and_verify_pass(self):
        """B03-P01 입력·지시문 고정 매니페스트 생성·검증 → PASS, 핀 해시 결정적"""
        m1 = self._manifest()
        m2 = self._manifest()
        self.assertEqual(m1["pin_sha256"], m2["pin_sha256"])
        self.assertEqual(m1["files_count"], 2)
        r = input_pin.verify_input_pin(m1, FILES, INSTRUCTION, expected_case_id="CASE-SYN-01")
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(r["details"]["pin_sha256"], m1["pin_sha256"])

    def test_b03_n01_file_content_tampered_denied(self):
        """B03-N01 입력 파일 내용 변조 → FILE_HASH_MISMATCH"""
        m = self._manifest()
        files = dict(FILES)
        files["input/a.txt"] = b"tampered input alpha\n"
        r = input_pin.verify_input_pin(m, files, INSTRUCTION)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("FILE_HASH_MISMATCH:input/a.txt", r["reason_codes"])

    def test_b03_n02_file_missing_denied(self):
        """B03-N02 입력 파일 누락 → FILE_MISSING"""
        m = self._manifest()
        files = {"input/a.txt": FILES["input/a.txt"]}
        r = input_pin.verify_input_pin(m, files, INSTRUCTION)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("FILE_MISSING:input/b.txt", r["reason_codes"])

    def test_b03_n03_unlisted_file_added_denied(self):
        """B03-N03 매니페스트에 없는 파일 추가 → UNLISTED_FILE_PRESENT"""
        m = self._manifest()
        files = dict(FILES)
        files["input/sneaky.txt"] = b"unapproved"
        r = input_pin.verify_input_pin(m, files, INSTRUCTION)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("UNLISTED_FILE_PRESENT:input/sneaky.txt", r["reason_codes"])

    def test_b03_n04_instruction_modified_denied(self):
        """B03-N04 지시문 변조 → INSTRUCTION_HASH_MISMATCH"""
        m = self._manifest()
        r = input_pin.verify_input_pin(m, FILES, "synthetic instruction v2")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("INSTRUCTION_HASH_MISMATCH", r["reason_codes"])

    def test_b03_n05_manifest_hash_tampered_denied(self):
        """B03-N05 매니페스트 본문 변조 후 해시 갱신 누락 → MANIFEST_HASH_MISMATCH"""
        m = self._manifest()
        m["files"][0]["sha256"] = "0" * 64
        r = input_pin.verify_input_pin(m, FILES, INSTRUCTION)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MANIFEST_HASH_MISMATCH", r["reason_codes"])

    def test_b03_n06_pin_hash_tampered_denied(self):
        """B03-N06 pin_sha256 변조 → PIN_TAMPERED"""
        m = self._manifest()
        m["pin_sha256"] = "f" * 64
        r = input_pin.verify_manifest_integrity(m)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PIN_TAMPERED", r["reason_codes"])

    def test_b03_n07_manifest_recomputed_with_tampered_file_still_rejected_against_files(self):
        """B03-N07 변조 파일로 매니페스트를 재계산해도 원본 파일과 불일치 → FILE_HASH_MISMATCH"""
        tampered = dict(FILES)
        tampered["input/a.txt"] = b"evil\n"
        evil_manifest = input_pin.build_input_manifest("CASE-SYN-01", tampered, INSTRUCTION)
        self.assertEqual(input_pin.verify_manifest_integrity(evil_manifest)["decision"], c.PASS)
        r = input_pin.verify_input_pin(evil_manifest, FILES, INSTRUCTION)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("FILE_HASH_MISMATCH:input/a.txt", r["reason_codes"])
        self.assertNotEqual(evil_manifest["pin_sha256"], self._manifest()["pin_sha256"])

    def test_b03_n08_pin_binding_mismatch_denied(self):
        """B03-N08 요청에 다른 핀 해시 → PIN_BINDING_MISMATCH"""
        m = self._manifest()
        r = input_pin.check_pin_binding(m, expected_pin_sha256="a" * 64, expected_manifest_sha256=m["manifest_sha256"])
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("PIN_BINDING_MISMATCH", r["reason_codes"])

    def test_b03_n09_manifest_binding_mismatch_denied(self):
        """B03-N09 요청에 다른 매니페스트 해시 → MANIFEST_BINDING_MISMATCH"""
        m = self._manifest()
        r = input_pin.check_pin_binding(m, expected_pin_sha256=m["pin_sha256"], expected_manifest_sha256="b" * 64)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MANIFEST_BINDING_MISMATCH", r["reason_codes"])

    def test_b03_n10_case_id_mismatch_denied(self):
        """B03-N10 다른 사건 ID로 검증 → MANIFEST_CASE_MISMATCH"""
        m = self._manifest()
        r = input_pin.verify_input_pin(m, FILES, INSTRUCTION, expected_case_id="CASE-SYN-OTHER")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MANIFEST_CASE_MISMATCH", r["reason_codes"])

    def test_b03_p02_binding_exact_match_passes(self):
        """B03-P02 승인 핀·매니페스트 해시 정확 일치 → PASS"""
        m = self._manifest()
        r = input_pin.check_pin_binding(m, expected_pin_sha256=m["pin_sha256"], expected_manifest_sha256=m["manifest_sha256"])
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])

    def test_b03_n11_empty_files_or_invalid_path_rejected(self):
        """B03-N11 입력 파일 없음·상위 경로 탈출 → 매니페스트 생성 거부"""
        with self.assertRaises(ValueError):
            input_pin.build_input_manifest("CASE-SYN-01", {}, INSTRUCTION)
        with self.assertRaises(ValueError):
            input_pin.build_input_manifest("CASE-SYN-01", {"../escape.txt": b"x"}, INSTRUCTION)

    def test_b03_n12_manifest_copy_tamper_does_not_affect_original(self):
        """B03-N12 원본 매니페스트와 사본 변조 — 사본만 MANIFEST_HASH_MISMATCH"""
        m = self._manifest()
        bad = copy.deepcopy(m)
        bad["instruction_sha256"] = "c" * 64
        self.assertEqual(input_pin.verify_manifest_integrity(m)["decision"], c.PASS)
        r = input_pin.verify_manifest_integrity(bad)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("MANIFEST_HASH_MISMATCH", r["reason_codes"])


if __name__ == "__main__":
    unittest.main()
