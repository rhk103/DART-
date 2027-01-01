#!/usr/bin/env python3
"""EXT-R17-C01 v4 반례 검증 — H27~H30 v4 관측 계약(79요구·2관계) 기준선 통과 + 관측 변조 거부.

v3(da2174d8) 대비:
  · 계약을 v4(EXT-TF-01 교정: 원래 업무 객체별 상태 경로)로 평가한다.
  · 기존 11케이스(C01-00~C01-10) 유지 + 원문 재감사 최소 추가 반례 10건(TF-C01-01~10) 추가.
  · 평가 결과는 요구/관계를 개별 단언(assertion) 단위로 집계한다(필드명 집합 축소 없음).
  · 저장 관측값(results/rerun, R17-G 후보 트리 재실행 결과)을 그대로 재사용한다 — HTTP 재실행 없음.
"""
from __future__ import annotations
import copy, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
EVAL_PATH = os.path.join(PKG, "c02-expectation-independence", "r17g_http_eval.py")
ORIG_EVAL_PATH = os.environ.get("D03_R17G_ORIG_EVAL", "/workspace/downloads/d03-p2r17-g-final-integrated-20270101/scripts/r17g_http_eval.py")
CONTRACT = os.path.join(HERE, "r17fix-http-observation-contract-v4-h27-h30.json")
RERUN = os.environ.get("D03_C01_SAVED_OBSERVATIONS", os.path.join(HERE, "results", "rerun"))
OUT = os.environ.get("D03_C01_COUNTEREXAMPLE_OUT", os.path.join(HERE, "results", "c01-counterexample-verification-v4.json"))

spec = importlib.util.spec_from_file_location("r17g_http_eval_patched", EVAL_PATH)
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
spec_o = importlib.util.spec_from_file_location("r17g_http_eval_orig", ORIG_EVAL_PATH)
HO = importlib.util.module_from_spec(spec_o); spec_o.loader.exec_module(HO)

contract = json.load(open(CONTRACT, encoding="utf-8"))
SET_FILES = {
    "r16a": ("r16a-{phase}/r16a-verify.json", ["FIN-H27"]),
    "r16aBudget3": ("r16a-budget3-{phase}/r16a-budget-verify.json", ["FIN-H28"]),
    "r16aBudget4": ("r16a-budget4-{phase}/r16a-budget-verify.json", ["FIN-H29", "FIN-H30"]),
}

def load_results():
    out = {}
    for phase in ("post", "fs"):
        out[phase] = {}
        for set_name, (tmpl, _cids) in SET_FILES.items():
            out[phase][set_name] = json.load(open(os.path.join(RERUN, tmpl.format(phase=phase)), encoding="utf-8"))
    return out

def evaluate(results, contract_doc=contract, evaluator=H):
    """요구·관계를 개별 단언 단위로 평가한다(필드명 집합으로 축소하지 않음)."""
    violations = []
    totals = {"req": 0, "req_ok": 0, "rel": 0, "rel_ok": 0}
    for phase in ("post", "fs"):
        for set_name, (_tmpl, case_ids) in SET_FILES.items():
            doc = results[phase][set_name]
            cases = {c["caseId"]: c for c in doc["cases"]}
            for cid in case_ids:
                checks = cases[cid]["checks"]
                for idx, sp in (contract_doc["checks"].get(set_name, {}).get(cid, {}) or {}).items():
                    k = int(idx)
                    ch = checks[k]
                    obs = ch.get("observation")
                    key = f"{phase}:{set_name}/{cid}/{k}"
                    if not isinstance(obs, dict):
                        violations.append({"check": key, "kind": "OBSERVATION", "assertionIndex": None, "field": "(observation)",
                                           "code": "HTTP_OBSERVATION_FIELD_MISSING", "detail": "observation missing"})
                        continue
                    for ai, r in enumerate(sp.get("requirements") or []):
                        totals["req"] += 1
                        errs = evaluator.eval_check(obs, {"requirements": [r], "relations": []})
                        if not errs:
                            totals["req_ok"] += 1
                        else:
                            e = errs[0]
                            violations.append({"check": key, "kind": "REQUIREMENT", "assertionIndex": ai, "field": r["field"],
                                               "operator": r["op"], "code": e[1], "detail": str(e[2])[:260]})
                    for ai, rel in enumerate(sp.get("relations") or []):
                        totals["rel"] += 1
                        errs = evaluator.eval_check(obs, {"requirements": [], "relations": [rel]})
                        if not errs:
                            totals["rel_ok"] += 1
                        else:
                            e = errs[0]
                            violations.append({"check": key, "kind": "RELATION", "assertionIndex": ai, "field": rel["op"],
                                               "operator": rel["op"], "code": e[1], "detail": str(e[2])[:260]})
    return violations, totals

def get_check(results, phase, set_name, cid, idx):
    doc = results[phase][set_name]
    case = next(c for c in doc["cases"] if c["caseId"] == cid)
    return case["checks"][int(idx)]

def fields_of(results, phase, set_name, cid, idx):
    return get_check(results, phase, set_name, cid, idx)["observation"]["financial"]["fields"]

base = load_results()
cases = []

# ── 기준선 ──────────────────────────────────────────────────────────────────
v0, t0 = evaluate(base)
cases.append({
    "id": "C01-01", "title": "기준선 — v4 계약으로 저장 관측값(H27~H30 post/fs) 재평가",
    "expected": "79요구×2단계=158건 + 관계 2×2=4건 전건 통과",
    "pass": len(v0) == 0 and t0 == {"req": 158, "req_ok": 158, "rel": 4, "rel_ok": 4},
    "violations": v0[:5], "totals": t0,
})

def tamper_case(cid, title, mutate, expect_field, expect_code=None):
    r = copy.deepcopy(base)
    mutate(r)
    v, t = evaluate(r)
    hit = [x for x in v if x.get("field") == expect_field and (expect_code is None or x.get("code") == expect_code)]
    cases.append({
        "id": cid, "title": title, "expected": f"거부: field={expect_field}" + (f" code={expect_code}" if expect_code else ""),
        "pass": len(v) > 0 and len(hit) > 0, "violations": v[:5], "totals": t,
    })

# ── 기존 v3 반례 10건 유지 ───────────────────────────────────────────────────
tamper_case("C01-02", "FIN-H28 보수적 하한 270억 → 260억 (금액 1건 변조)",
            lambda r: fields_of(r, "post", "r16aBudget3", "FIN-H28", 1).__setitem__("conservativeLowerBound", 26_000_000_000),
            "financial.fields.conservativeLowerBound")
tamper_case("C01-03", "FIN-H30 완화 상한 possibleTotalMax 180억 → 190억",
            lambda r: fields_of(r, "post", "r16aBudget4", "FIN-H30", 0).__setitem__("possibleTotalMax", 19_000_000_000),
            "financial.fields.possibleTotalMax")
tamper_case("C01-04", "FIN-H29 조달 판정 근거 RANGE_UNCONFIRMED 로 변조 — 금융 판단 근거 불일치",
            lambda r: fields_of(r, "post", "r16aBudget4", "FIN-H29", 1).__setitem__("fundingComparisonBasis", "RANGE_UNCONFIRMED"),
            "financial.fields.fundingComparisonBasis")
tamper_case("C01-05", "FIN-H27 idx3 오류 원문에서 DUPLICATE_ARRAY_IDENTITY 제거 — ANY_OF_OR 두 분기 모두 미충족",
            lambda r: get_check(r, "post", "r16a", "FIN-H27", 3)["observation"]["messages"].__setitem__("error", get_check(r, "post", "r16a", "FIN-H27", 3)["observation"]["messages"]["error"].replace("DUPLICATE_ARRAY_IDENTITY", "REDACTED")),
            "financial.fields.feasibleMinProof.reason", "HTTP_OBSERVATION_VALUE_MISMATCH")
tamper_case("C01-06", "FIN-H28 idx0 금융 필드 누락(financial=null) — 필수 관측 필드 결손",
            lambda r: get_check(r, "post", "r16aBudget3", "FIN-H28", 0)["observation"].__setitem__("financial", None),
            "financial.fields.feasibleMinProof.feasibleMinStatus")
tamper_case("C01-07", "FIN-H27 idx4 wallMs 를 최대 개별 시간보다 작게 변조 — MAX_LE_TARGET 관계 위반",
            lambda r: get_check(r, "post", "r16a", "FIN-H27", 4)["observation"].__setitem__("wallMs", max(get_check(r, "post", "r16a", "FIN-H27", 4)["observation"]["durations"]) - 1),
            "MAX_LE_TARGET", "HTTP_OBSERVATION_RELATION_VIOLATION")
tamper_case("C01-08", "FIN-H27 idx5 실현 최대 270억+1원 변조",
            lambda r: fields_of(r, "post", "r16a", "FIN-H27", 5).__setitem__("feasibleMaximum", 27_000_000_001),
            "financial.fields.feasibleMaximum")
tamper_case("C01-09", "FIN-H28 idx2 완화 비율 270 → 271 변조",
            lambda r: fields_of(r, "post", "r16aBudget3", "FIN-H28", 2).__setitem__("possibleMaxRatioPercent", 271),
            "financial.fields.possibleMaxRatioPercent")
tamper_case("C01-10", "FIN-H29 idx1 실현 최대 비율 null → 300 변조 (null 강제 위반)",
            lambda r: fields_of(r, "post", "r16aBudget4", "FIN-H29", 1).__setitem__("feasibleMaximumRatioPercent", 300),
            "financial.fields.feasibleMaximumRatioPercent")

# 원본 평가기는 ANY_OF_OR 요구를 평가하지 못한다(확장 필요 증명)
v_old, t_old = evaluate(base, contract, HO)
old_missing = [x for x in v_old if x.get("code") == "HTTP_OBSERVATION_FIELD_MISSING" and x.get("field") == "financial.fields.feasibleMinProof.reason"]
cases.append({
    "id": "C01-00", "title": "원본 R17-G 평가기로 v4 계약 평가 — ANY_OF_OR 미지원(필드 누락으로 오판) 확인",
    "expected": "원본 평가기는 ANY_OF_OR 요구를 HTTP_OBSERVATION_FIELD_MISSING 으로 거부 → 평가기 확장 필요",
    "pass": len(old_missing) == 2, "violations": v_old[:3], "totals": t_old,
})

# ── EXT-TF-01 추가 표적 반례 10건 (v8.54 §5.7 TF-C01-01~10) ──────────────────
v3_contract = json.load(open(os.environ.get("D03_PREV_V3_CONTRACT", "/workspace/downloads/d03-r17-targeted-fix-b01-c01-c02-20270101/c01-http-observation/r17fix-http-observation-contract-v3-h27-h30.json"), encoding="utf-8"))

def targeted_case(cid, title, mutate, expect_field, expect_code=None, expect_v3_accepted=True, positive_control=False):
    r = copy.deepcopy(base)
    if mutate:
        mutate(r)
    v4, t4 = evaluate(r, contract, H)
    v3, t3 = evaluate(r, v3_contract, H)
    if positive_control:
        ok = len(v4) == 0 and t4 == {"req": 158, "req_ok": 158, "rel": 4, "rel_ok": 4} and t4 == t3 and len(v3) == 0
        cases.append({"id": cid, "title": title, "expected": "정상 대조(무변조) — v4 158/158·4/4 유지, v3 동일",
                      "pass": ok, "v4": {"violations": len(v4), "totals": t4}, "v3": {"violations": len(v3), "totals": t3},
                      "violations": v4[:5]})
        return
    hit = [x for x in v4 if x.get("field") == expect_field and (expect_code is None or x.get("code") == expect_code)]
    v3_accepted = len(v3) == 0
    ok = len(v4) > 0 and len(hit) > 0 and (v3_accepted == expect_v3_accepted)
    cases.append({
        "id": cid, "title": title,
        "expected": f"v4 거부: field={expect_field}" + (f" code={expect_code}" if expect_code else "") + f" · v3 {'수용(결함 미검출)' if expect_v3_accepted else '거부'}",
        "pass": ok,
        "v4": {"rejected": len(v4) > 0, "hit": bool(hit), "totals": t4,
               "violation": (hit[0] if hit else (v4[0] if v4 else None))},
        "v3": {"rejected": len(v3) > 0, "violations": len(v3), "totals": t3},
    })

targeted_case("TF-C01-01", "FIN-H28 proof.feasibilityState 만 변조(최상위 NOT_ESTABLISHED 유지)",
              lambda r: fields_of(r, "post", "r16aBudget3", "FIN-H28", 0)["feasibleMinProof"].__setitem__("feasibilityState", "PROVEN_FEASIBLE"),
              "financial.fields.feasibleMinProof.feasibilityState")
targeted_case("TF-C01-02", "FIN-H28 proof.optimizationState 만 변조(최상위 NOT_RUN 유지)",
              lambda r: fields_of(r, "post", "r16aBudget3", "FIN-H28", 0)["feasibleMinProof"].__setitem__("optimizationState", "PARTIAL"),
              "financial.fields.feasibleMinProof.optimizationState")
targeted_case("TF-C01-03", "FIN-H29 proof.feasibilityState 만 변조(최상위 PROVEN_FEASIBLE 유지)",
              lambda r: fields_of(r, "post", "r16aBudget4", "FIN-H29", 0)["feasibleMinProof"].__setitem__("feasibilityState", "NOT_ESTABLISHED"),
              "financial.fields.feasibleMinProof.feasibilityState")
targeted_case("TF-C01-04", "FIN-H29 proof.optimizationState 만 변조(최상위 PARTIAL 유지)",
              lambda r: fields_of(r, "post", "r16aBudget4", "FIN-H29", 0)["feasibleMinProof"].__setitem__("optimizationState", "NOT_RUN"),
              "financial.fields.feasibleMinProof.optimizationState")
targeted_case("TF-C01-05", "FIN-H30 proof.feasibilityState 만 변조(최상위 PROVEN_FEASIBLE 유지)",
              lambda r: fields_of(r, "post", "r16aBudget4", "FIN-H30", 0)["feasibleMinProof"].__setitem__("feasibilityState", "NOT_ESTABLISHED"),
              "financial.fields.feasibleMinProof.feasibilityState")
targeted_case("TF-C01-06", "FIN-H30 proof.optimizationState 만 변조(최상위 PARTIAL 유지)",
              lambda r: fields_of(r, "post", "r16aBudget4", "FIN-H30", 0)["feasibleMinProof"].__setitem__("optimizationState", "NOT_RUN"),
              "financial.fields.feasibleMinProof.optimizationState")
targeted_case("TF-C01-07", "FIN-H27 C1 최상위 feasibleMinStatus 만 변조(proof CONSERVATIVE_ONLY 유지)",
              lambda r: fields_of(r, "post", "r16a", "FIN-H27", 1).__setitem__("feasibleMinStatus", "EXACT"),
              "financial.fields.feasibleMinStatus")
targeted_case("TF-C01-08", "FIN-H27 C2 최상위 feasibleMinStatus 만 변조(proof CONSERVATIVE_ONLY 유지)",
              lambda r: fields_of(r, "post", "r16a", "FIN-H27", 2).__setitem__("feasibleMinStatus", "EXACT"),
              "financial.fields.feasibleMinStatus")

def delete_proof_fstate(r):
    f = fields_of(r, "post", "r16aBudget3", "FIN-H28", 0)
    del f["feasibleMinProof"]["feasibilityState"]  # 원래 요구 대상 필드 삭제 · 최상위 NOT_ESTABLISHED 유지

targeted_case("TF-C01-09", "FIN-H28 원래 요구 대상 proof.feasibilityState 삭제(최상위 값 유지)",
              delete_proof_fstate, "financial.fields.feasibleMinProof.feasibilityState", "HTTP_OBSERVATION_FIELD_MISSING")
targeted_case("TF-C01-10", "정상 대조 원본 post/fs — 기존 결과 유지(무변조)",
              None, None, positive_control=True)

legacy = [c for c in cases if c["id"].startswith("C01-")]
targeted = [c for c in cases if c["id"].startswith("TF-C01-")]
summary = {
    "schema": "d03-r17fix-c01-counterexample-verification-v4",
    "task": "EXT-R17-C01 — 원래 업무 객체·필드 경로(v4) 계약 반례 검증 + EXT-TF-01 추가 표적 반례",
    "contractSha256": hashlib.sha256(open(CONTRACT, "rb").read()).hexdigest(),
    "evaluatorPatched": EVAL_PATH,
    "evaluatorPatchedSha256": hashlib.sha256(open(EVAL_PATH, "rb").read()).hexdigest(),
    "savedObservationsRoot": RERUN,
    "httpRerun": False,
    "caseCount": len(cases),
    "passCount": sum(1 for c in cases if c["pass"]),
    "allPass": all(c["pass"] for c in cases),
    "legacySuite": {"count": len(legacy), "passed": sum(1 for c in legacy if c["pass"]), "allPass": all(c["pass"] for c in legacy)},
    "targetedSuite": {"count": len(targeted), "passed": sum(1 for c in targeted if c["pass"]), "allPass": all(c["pass"] for c in targeted)},
    "cases": cases,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(summary, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"caseCount": summary["caseCount"], "passCount": summary["passCount"], "allPass": summary["allPass"],
                  "legacySuite": summary["legacySuite"], "targetedSuite": summary["targetedSuite"]}, ensure_ascii=False))
for c in cases:
    print(("PASS" if c["pass"] else "FAIL"), c["id"], c["title"], "|", c["expected"], "| viol=", len(c.get("violations", [])))
sys.exit(0 if summary["allPass"] else 1)
