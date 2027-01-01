"""R12-N01 표적 회귀시험 — 인수용 증거 검증 상세 객체의 필수 3대 식별값 검증.

Astra Handover v14.39 §5.2 R12-N01 최소 수정 요구 매핑:
  1. 증거 검증 상세 객체의 유효한 구조 확인                     → R12N01-T01
  2. 사건 ID·확정 결과·증거 원장 최종값 모두 필수화             → R12N01-T03·T04·T05·T06
  3. 각 필수값이 검증 대상과 정확히 일치해야만 다음 검사로 진행 → R12N01-T07
  4. 누락·미확인·불일치 시 인수 거부                            → R12N01-T01~T07
  5. 해당 조건에 대한 표적 회귀시험 추가                        → 본 시험 모듈
  6. 검증 실패 표시 결과 거부                                   → R12N01-T02
  7. 모든 필수값 존재·일치 시 다른 조건 충족 후 인수 수용       → R12N01-T08
"""
import copy
import tempfile
import unittest

import budget_guard as bg
import common as c
import synthetic_roundtrip as rt
from store import DurableStore

NOW = "2027-01-01T18:30:00+09:00"
CASE = "CASE-SYN-RT-01"
PROOF_REF = "HK-PROOF-R12-N01-01"
DECISION_ID = "HK-DEC-R12-N01-01"
REVIEW_ID = "REV-R12-N01-01"


def _accept_kwargs(td):
    """정상 왕복 산출물에서 실제 확정 결과·증거 해시와 합성 HK 권한 원장을 읽어 결속한다."""
    rec = rt.recover_case(td, CASE)
    store = DurableStore(td)
    ev = bg.verify_acceptance_evidence(store, CASE)
    assert ev["ok"], ev["reason_codes"]
    rec_sha = rec["final_record_sha256"]
    head_sha = rec["evidence_head_sha256"]
    review = {
        "review_record_id": REVIEW_ID,
        "reviewer_role": "AUDITOR",
        "independent": True,
        "findings_reviewed": True,
        "case_id": CASE,
        "record_sha256": rec_sha,
        "evidence_head_sha256": head_sha,
    }
    hk = {
        "decision_id": DECISION_ID,
        "authority": "HK",
        "decision": "ACCEPT",
        "origin": "HK_DIRECT",
        "decision_source": "HK_DIRECT_AUTHORITY",
        "authority_proof_ref": PROOF_REF,
        "decision_valid": True,
        "case_id": CASE,
        "record_sha256": rec_sha,
        "evidence_head_sha256": head_sha,
    }
    ledger_entry = bg.make_synthetic_hk_authority_entry(
        proof_ref=PROOF_REF,
        decision_id=DECISION_ID,
        case_id=CASE,
        record_sha256=rec_sha,
        evidence_head_sha256=head_sha,
    )
    return {
        "case_id": CASE,
        "independent_review": review,
        "hk_decision": hk,
        "target_record_sha256": rec_sha,
        "target_evidence_head_sha256": head_sha,
        "evidence_verification": ev,
        "authority_ledger": [ledger_entry],
        "now": NOW,
    }


def _transition(kwargs):
    return bg.transition_case_state("COMPLETED_REVIEW_REQUIRED", "PILOT_ACCEPTED", **kwargs)


class TestR12N01EvidenceDetails(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._td = tempfile.TemporaryDirectory()
        rt.run_roundtrip(cls._td.name)
        cls.base = _accept_kwargs(cls._td.name)

    @classmethod
    def tearDownClass(cls):
        cls._td.cleanup()

    def _kw(self):
        return copy.deepcopy(self.base)

    def _with_details(self, mutate):
        kw = self._kw()
        mutate(kw["evidence_verification"]["details"])
        return kw

    def test_r12_n01_t01_missing_or_invalid_details_object_denied(self):
        """R12N01-T01 증거 검증 상세 객체 누락·비매핑 구조 → 인수 거부"""
        # 상세 객체 키 자체 누락.
        kw = self._kw()
        del kw["evidence_verification"]["details"]
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_DETAILS_REQUIRED", r["reason_codes"])

        # 상세 객체 None.
        kw = self._kw()
        kw["evidence_verification"]["details"] = None
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_DETAILS_REQUIRED", r["reason_codes"])

        # 상세 객체가 매핑이 아닌 값(목록·문자열·숫자) → 구조 무효.
        for bad_details in ([], ["case_id"], "details", 123):
            kw = self._kw()
            kw["evidence_verification"]["details"] = bad_details
            r = _transition(kw)
            self.assertEqual(r["decision"], c.FAIL_CLOSED, bad_details)
            self.assertIn("ACCEPTANCE_EVIDENCE_DETAILS_INVALID", r["reason_codes"], bad_details)

        # 상세 객체 빈 매핑 → 세 필수값 모두 누락으로 거부.
        kw = self._kw()
        kw["evidence_verification"]["details"] = {}
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        for code in (
            "ACCEPTANCE_EVIDENCE_CASE_ID_REQUIRED",
            "ACCEPTANCE_EVIDENCE_RECORD_REQUIRED",
            "ACCEPTANCE_EVIDENCE_HEAD_REQUIRED",
        ):
            self.assertIn(code, r["reason_codes"])

    def test_r12_n01_t02_failed_verification_flag_denied(self):
        """R12N01-T02 증거 검증 실패 표시(ok/decision/상세 유효 플래그) → 인수 거부"""
        # ok False / decision FAIL_CLOSED.
        kw = self._kw()
        kw["evidence_verification"] = c.decision(False, ["FINAL_RECORD_TAMPERED"], kw["evidence_verification"]["details"])
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_UNVERIFIED", r["reason_codes"])

        # ok True지만 decision이 PASS가 아닌 불일치 결과.
        kw = self._kw()
        kw["evidence_verification"]["decision"] = c.FAIL_CLOSED
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_UNVERIFIED", r["reason_codes"])

        # ok/decision은 PASS 표시지만 상세 객체의 유효 플래그가 미확인(False/None) → 거부.
        for flag in ("final_record_valid", "evidence_chain_valid"):
            for bad in (False, None, "true"):
                kw = self._with_details(lambda d, flag=flag, bad=bad: d.__setitem__(flag, bad))
                r = _transition(kw)
                self.assertEqual(r["decision"], c.FAIL_CLOSED, (flag, bad))
                self.assertIn("ACCEPTANCE_EVIDENCE_UNVERIFIED", r["reason_codes"], (flag, bad))

    def test_r12_n01_t03_missing_case_id_denied(self):
        """R12N01-T03 증거 검증 상세의 사건 ID 누락·빈 값 → 인수 거부"""
        kw = self._with_details(lambda d: d.pop("case_id"))
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_CASE_ID_REQUIRED", r["reason_codes"])
        for bad in (None, "", "   ", 123, ["CASE-SYN-RT-01"]):
            kw = self._with_details(lambda d, bad=bad: d.__setitem__("case_id", bad))
            r = _transition(kw)
            self.assertEqual(r["decision"], c.FAIL_CLOSED, bad)
            self.assertIn("ACCEPTANCE_EVIDENCE_CASE_ID_REQUIRED", r["reason_codes"], bad)

    def test_r12_n01_t04_missing_finalized_record_ref_denied(self):
        """R12N01-T04 증거 검증 상세의 확정 결과 참조(record_sha256) 누락 → 인수 거부"""
        kw = self._with_details(lambda d: d.pop("record_sha256"))
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_RECORD_REQUIRED", r["reason_codes"])
        for bad in (None, "", "   ", 123, "a" * 63, "a" * 65, "A" * 64, "z" * 64):
            kw = self._with_details(lambda d, bad=bad: d.__setitem__("record_sha256", bad))
            r = _transition(kw)
            self.assertEqual(r["decision"], c.FAIL_CLOSED, bad)
            self.assertIn("ACCEPTANCE_EVIDENCE_RECORD_REQUIRED", r["reason_codes"], bad)

    def test_r12_n01_t05_missing_evidence_head_ref_denied(self):
        """R12N01-T05 증거 검증 상세의 증거 원장 최종값 참조(evidence_head_sha256) 누락 → 인수 거부"""
        kw = self._with_details(lambda d: d.pop("evidence_head_sha256"))
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_HEAD_REQUIRED", r["reason_codes"])
        for bad in (None, "", "   ", 123, "b" * 63, "b" * 65, "B" * 64, "q" * 64):
            kw = self._with_details(lambda d, bad=bad: d.__setitem__("evidence_head_sha256", bad))
            r = _transition(kw)
            self.assertEqual(r["decision"], c.FAIL_CLOSED, bad)
            self.assertIn("ACCEPTANCE_EVIDENCE_HEAD_REQUIRED", r["reason_codes"], bad)

    def test_r12_n01_t06_malformed_or_empty_detail_values_denied(self):
        """R12N01-T06 상세 필수값의 형식 오류·빈 값(공백·짧은 해시·비문자열) → 인수 거부"""
        hash_bad_values = ("", " ", "not-a-hash", "0" * 63, "0" * 65, "G" * 64, "0" * 64 + " ", ["0" * 64], 42)
        cases = {
            "case_id": ("ACCEPTANCE_EVIDENCE_CASE_ID_REQUIRED", ("", " ", ["CASE-SYN-RT-01"], 42)),
            "record_sha256": ("ACCEPTANCE_EVIDENCE_RECORD_REQUIRED", hash_bad_values),
            "evidence_head_sha256": ("ACCEPTANCE_EVIDENCE_HEAD_REQUIRED", hash_bad_values),
        }
        for field, (want, bad_values) in cases.items():
            for bad in bad_values:
                kw = self._with_details(lambda d, field=field, bad=bad: d.__setitem__(field, bad))
                r = _transition(kw)
                self.assertEqual(r["decision"], c.FAIL_CLOSED, (field, bad))
                self.assertIn(want, r["reason_codes"], (field, bad))

    def test_r12_n01_t07_mismatched_detail_values_denied(self):
        """R12N01-T07 상세 필수값이 인수 대상과 불일치(사건 ID·확정 결과·증거 최종값) → 인수 거부"""
        other_rec = "1" * 64
        other_head = "2" * 64
        other_case = "CASE-SYN-OTHER-01"
        if other_rec == self.base["target_record_sha256"]:
            other_rec = "3" * 64
        if other_head == self.base["target_evidence_head_sha256"]:
            other_head = "4" * 64

        # 각각 단독 불일치.
        kw = self._with_details(lambda d: d.__setitem__("case_id", other_case))
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_CASE_MISMATCH", r["reason_codes"])

        kw = self._with_details(lambda d: d.__setitem__("record_sha256", other_rec))
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_RECORD_MISMATCH", r["reason_codes"])

        kw = self._with_details(lambda d: d.__setitem__("evidence_head_sha256", other_head))
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_HEAD_MISMATCH", r["reason_codes"])

        # 세 값 모두 유효 형식이지만 전부 대상과 불일치.
        kw = self._with_details(
            lambda d: d.update({"case_id": other_case, "record_sha256": other_rec, "evidence_head_sha256": other_head})
        )
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        for code in (
            "ACCEPTANCE_EVIDENCE_CASE_MISMATCH",
            "ACCEPTANCE_EVIDENCE_RECORD_MISMATCH",
            "ACCEPTANCE_EVIDENCE_HEAD_MISMATCH",
        ):
            self.assertIn(code, r["reason_codes"])

        # 상세 값은 인수 대상과 일치하지만 다른 인수 대상 해시로 전이 시도해도 거부.
        kw = self._kw()
        kw["target_record_sha256"] = other_rec
        kw["target_evidence_head_sha256"] = other_head
        r = _transition(kw)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("ACCEPTANCE_EVIDENCE_RECORD_MISMATCH", r["reason_codes"])
        self.assertIn("ACCEPTANCE_EVIDENCE_HEAD_MISMATCH", r["reason_codes"])

    def test_r12_n01_t08_valid_matching_details_accepted(self):
        """R12N01-T08 상세 필수값 모두 존재·유효·대상 일치 + 다른 조건 충족 → 인수 PASS"""
        kw = self._kw()
        r = _transition(kw)
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(r["details"]["case_id"], CASE)
        self.assertEqual(r["details"]["bound_record_sha256"], kw["target_record_sha256"])
        self.assertEqual(r["details"]["bound_evidence_head_sha256"], kw["target_evidence_head_sha256"])

        # 실제 verify_acceptance_evidence 상세가 세 필수값을 모두 담고 대상과 일치.
        evd = kw["evidence_verification"]["details"]
        self.assertEqual(evd["case_id"], CASE)
        self.assertEqual(evd["record_sha256"], kw["target_record_sha256"])
        self.assertEqual(evd["evidence_head_sha256"], kw["target_evidence_head_sha256"])
        self.assertTrue(evd["final_record_valid"])
        self.assertTrue(evd["evidence_chain_valid"])

        # 직접 구성한 최소 유효 상세(세 필수값만)도 다른 조건 충족 시 PASS.
        kw2 = self._kw()
        kw2["evidence_verification"] = c.decision(
            True,
            [],
            {
                "case_id": CASE,
                "record_sha256": kw2["target_record_sha256"],
                "evidence_head_sha256": kw2["target_evidence_head_sha256"],
            },
        )
        r2 = _transition(kw2)
        self.assertEqual(r2["decision"], c.PASS, r2["reason_codes"])


if __name__ == "__main__":
    unittest.main()
