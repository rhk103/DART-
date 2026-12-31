#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
R4-CE-01~12 상태 기반 평가 단독 실행 스크립트.

verify_r2_2_integrated.py의 상태 평가 함수(evaluate_entry_state·validate_a2_payload·
evaluate_consumption_eligibility·check_s04_order·check_s08_required)를 그대로 재사용해
입력 상태(evidence/entry-state-inputs-r4-ce.json)·fixtures/에서 R4-CE-01~12를 계산하고
evidence/r4-ce-01-12-state-evaluation.json에 기록한다.
정상 모델 수락과 결함 모델 거부를 각각 기록하며, 하나라도 실패하면 종료코드 1이다.

사용: python3 run_r4_ce_state_evaluation.py [out.json]
"""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def _load_verifier():
    path = os.path.join(HERE, "verify_r2_2_integrated.py")
    spec = importlib.util.spec_from_file_location("verify_r2_2_integrated", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "evidence", "r4-ce-01-12-state-evaluation.json")
    v = _load_verifier()
    ctx = v.load_context()
    recs = v.build_ce_evidence(ctx)
    doc = v.write_ce_evidence(recs, out)
    for r in recs:
        co = r["computed_output"]
        if isinstance(co, dict) and "derived_state" in co:
            detail = "%s / %s (rule=%s)" % (co["derived_state"], co["decision"], co["matched_rule_id"])
        else:
            detail = "see computed_output"
        print("%s finding=%s match=%s normal_accepted=%s defect_rejected=%s | %s" % (
            r["id"], r["finding"], r["match"], r["normal_model_accepted"], r["defect_model_rejected"], detail))
    s = doc["summary"]
    print("SUMMARY total=%d match=%d normal_model_accepted=%d defect_model_rejected=%d all_pass=%s" % (
        s["total"], s["match"], s["normal_model_accepted"], s["defect_model_rejected"], s["all_pass"]))
    return 0 if s["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
