#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
R5-CE-01~10 상태 기반 평가 단독 실행 스크립트.

verify_r2_3_integrated.py의 상태 평가 함수(evaluate_entry_state_r2_3·evaluate_consumption_eligibility_r2_3·
evaluate_dispatch_eligibility_r2_3·validate_a2_payload_r2_3·validate_anchor_observations_r2_3·run_connected_normal_path)를
그대로 재사용해 evidence/r5-ce-inputs.json·fixtures/에서 R5-CE-01~10을 계산하고
evidence/r5-ce-01-10-state-evaluation.json에 기록한다.

사용: python3 run_r5_ce_state_evaluation.py [out.json]
"""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def _load_verifier():
    path = os.path.join(HERE, "verify_r2_3_integrated.py")
    spec = importlib.util.spec_from_file_location("verify_r2_3_integrated", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "evidence", "r5-ce-01-10-state-evaluation.json")
    v = _load_verifier()
    ctx = v.load_context()
    recs = v.build_r5_ce_records(ctx)
    doc = v.write_r5_ce_evidence(recs, out)
    for r in recs:
        print("%s finding=%s match=%s normal_accepted=%s defect_rejected=%s | cases=%d" % (
            r["id"], r["finding"], r["match"], r["normal_model_accepted"], r["defect_model_rejected"], len(r.get("cases", []))))
    s = doc["summary"]
    print("SUMMARY total=%d match=%d normal_model_accepted=%d defect_model_rejected=%d all_pass=%s" % (
        s["total"], s["match"], s["normal_model_accepted"], s["defect_model_rejected"], s["all_pass"]))
    return 0 if s["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
