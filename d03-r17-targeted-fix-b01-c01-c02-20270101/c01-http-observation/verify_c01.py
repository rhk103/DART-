#!/usr/bin/env python3
"""EXT-R17-C01 반례 검증 — H27~H30 v3 관측 계약(79요구·2관계) 기준선 통과 + 관측 변조 거부."""
from __future__ import annotations
import copy, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
EVAL_PATH = os.path.join(PKG, "c02-expectation-independence", "r17g_http_eval.py")
ORIG_EVAL_PATH = "/workspace/downloads/d03-p2r17-g-final-integrated-20270101/scripts/r17g_http_eval.py"
CONTRACT = os.path.join(HERE, "r17fix-http-observation-contract-v3-h27-h30.json")
RERUN = os.path.join(HERE, "results", "rerun")
OUT = os.path.join(HERE, "results", "c01-counterexample-verification.json")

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

def evaluate(results, evaluator=H):
    violations = []
    totals = {"req": 0, "req_ok": 0, "rel": 0, "rel_ok": 0}
    for phase in ("post", "fs"):
        for set_name, (_tmpl, case_ids) in SET_FILES.items():
            doc = results[phase][set_name]
            cases = {c["caseId"]: c for c in doc["cases"]}
            for cid in case_ids:
                checks = cases[cid]["checks"]
                for idx, sp in (contract["checks"].get(set_name, {}).get(cid, {}) or {}).items():
                    k = int(idx)
                    ch = checks[k]
                    obs = ch.get("observation")
                    key = f"{phase}:{set_name}/{cid}/{k}"
                    if not isinstance(obs, dict):
                        violations.append({"check": key, "field": "(observation)", "code": "HTTP_OBSERVATION_FIELD_MISSING", "detail": "observation missing"})
                        continue
                    errs = evaluator.eval_check(obs, sp)
                    reqs = sp.get("requirements") or []; rels = sp.get("relations") or []
                    req_fields = {e[0] for e in errs if e[1] != "HTTP_OBSERVATION_RELATION_VIOLATION"}
                    rel_errs = [e for e in errs if e[1] == "HTTP_OBSERVATION_RELATION_VIOLATION"]
                    totals["req"] += len(reqs); totals["req_ok"] += len(reqs) - len(req_fields)
                    totals["rel"] += len(rels); totals["rel_ok"] += len(rels) - len(rel_errs)
                    for e in errs:
                        violations.append({"check": key, "field": e[0], "code": e[1], "detail": str(e[2])[:220]})
    return violations, totals

def get_check(results, phase, set_name, cid, idx):
    doc = results[phase][set_name]
    case = next(c for c in doc["cases"] if c["caseId"] == cid)
    return case["checks"][int(idx)]

base = load_results()
cases = []

# 기준선
v0, t0 = evaluate(base)
cases.append({
    "id": "C01-01", "title": "기준선 — 보완된 R17-G 후보 트리(d98fa61f)에서 새로 관측한 H27~H30 (post/fs)",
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

tamper_case("C01-02", "FIN-H28 보수적 하한 270억 → 260억 (금액 1건 변조)",
            lambda r: get_check(r, "post", "r16aBudget3", "FIN-H28", 1)["observation"]["financial"]["fields"].__setitem__("conservativeLowerBound", 26_000_000_000),
            "financial.fields.conservativeLowerBound")
tamper_case("C01-03", "FIN-H30 완화 상한 possibleTotalMax 180억 → 190억",
            lambda r: get_check(r, "post", "r16aBudget4", "FIN-H30", 0)["observation"]["financial"]["fields"].__setitem__("possibleTotalMax", 19_000_000_000),
            "financial.fields.possibleTotalMax")
tamper_case("C01-04", "FIN-H29 조달 판정 근거 RANGE_UNCONFIRMED 로 변조 — 금융 판단 근거 불일치",
            lambda r: get_check(r, "post", "r16aBudget4", "FIN-H29", 1)["observation"]["financial"]["fields"].__setitem__("fundingComparisonBasis", "RANGE_UNCONFIRMED"),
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
            lambda r: get_check(r, "post", "r16a", "FIN-H27", 5)["observation"]["financial"]["fields"].__setitem__("feasibleMaximum", 27_000_000_001),
            "financial.fields.feasibleMaximum")
tamper_case("C01-09", "FIN-H28 idx2 완화 비율 270 → 271 변조",
            lambda r: get_check(r, "post", "r16aBudget3", "FIN-H28", 2)["observation"]["financial"]["fields"].__setitem__("possibleMaxRatioPercent", 271),
            "financial.fields.possibleMaxRatioPercent")
tamper_case("C01-10", "FIN-H29 idx1 실현 최대 비율 null → 300 변조 (null 강제 위반)",
            lambda r: get_check(r, "post", "r16aBudget4", "FIN-H29", 1)["observation"]["financial"]["fields"].__setitem__("feasibleMaximumRatioPercent", 300),
            "financial.fields.feasibleMaximumRatioPercent")

# 원본 평가기는 필드 누락 검사를 먼저 해 ANY_OF_OR 요구를 평가하지 못한다(확장 필요 증명)
v_old, t_old = evaluate(base, HO)
old_missing = [x for x in v_old if x.get("code") == "HTTP_OBSERVATION_FIELD_MISSING" and x.get("field") == "financial.fields.feasibleMinProof.reason"]
cases.append({
    "id": "C01-00", "title": "원본 R17-G 평가기로 v3 계약 평가 — ANY_OF_OR 미지원(필드 누락으로 오판) 확인",
    "expected": "원본 평가기는 ANY_OF_OR 요구를 HTTP_OBSERVATION_FIELD_MISSING 으로 거부 → 평가기 확장 필요",
    "pass": len(old_missing) == 2, "violations": v_old[:3], "totals": t_old,
})

summary = {
    "schema": "d03-r17fix-c01-counterexample-verification-v1",
    "task": "EXT-R17-C01 — H27~H30 관측 보완·독립 정답 대조 계약 반례 검증",
    "contractSha256": hashlib.sha256(open(CONTRACT, "rb").read()).hexdigest(),
    "evaluatorPatched": EVAL_PATH,
    "caseCount": len(cases),
    "passCount": sum(1 for c in cases if c["pass"]),
    "allPass": all(c["pass"] for c in cases),
    "cases": cases,
}
json.dump(summary, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"caseCount": summary["caseCount"], "passCount": summary["passCount"], "allPass": summary["allPass"]}, ensure_ascii=False))
for c in cases:
    print(("PASS" if c["pass"] else "FAIL"), c["id"], c["title"], "|", c["expected"], "| viol=", len(c["violations"]))
sys.exit(0 if summary["allPass"] else 1)
