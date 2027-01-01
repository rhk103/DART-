#!/usr/bin/env python3
"""EXT-R17-C01 — H27~H30 v4 관측 계약을 저장된 r16a 관측 결과(post/fs)에 대해 재평가한다.

· 평가는 보완된 평가기(../c02-expectation-independence/r17g_http_eval.py: ANY_OF_OR·고정 독립 oracle 결박 포함)를
  그대로 사용한다.
· 요구·관계를 개별 단언(assertion) 단위로 평가해 실패를 필드명 집합으로 축소하지 않는다(EXT-TF-M06 회계 보완).
· HTTP 재실행 없음 — 저장 관측값을 재사용한다.
· 결과는 results/c01-h27-h30-evaluation-v4.json 에 기록한다.
"""
from __future__ import annotations
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EVAL_PATH = os.path.join(os.path.dirname(HERE), "c02-expectation-independence", "r17g_http_eval.py")
spec = importlib.util.spec_from_file_location("r17g_http_eval_patched", EVAL_PATH)
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)

RESULTS_ROOT = os.environ.get("D03_C01_SAVED_OBSERVATIONS", os.path.join(HERE, "results", "rerun"))
CONTRACT = os.path.join(HERE, "r17fix-http-observation-contract-v4-h27-h30.json")
OUT = os.environ.get("D03_C01_EVAL_OUT", os.path.join(HERE, "results", "c01-h27-h30-evaluation-v4.json"))

SET_FILES = {
    "r16a": ("r16a-{phase}/r16a-verify.json", ["FIN-H27"]),
    "r16aBudget3": ("r16a-budget3-{phase}/r16a-budget-verify.json", ["FIN-H28"]),
    "r16aBudget4": ("r16a-budget4-{phase}/r16a-budget-verify.json", ["FIN-H29", "FIN-H30"]),
}

contract = json.load(open(CONTRACT, encoding="utf-8"))
out = {
    "schema": "d03-r17fix-c01-h27-h30-evaluation-v4",
    "task": "EXT-R17-C01 — FIN-H27~H30 v4 계약(원래 업무 객체·필드 경로) 저장 관측 재평가",
    "evaluator": EVAL_PATH,
    "contract": CONTRACT,
    "resultsRoot": RESULTS_ROOT,
    "httpRerun": False,
    "phases": {},
    "violations": [],
    "totals": {"requirementEvaluations": 0, "requirementsVerified": 0, "relationEvaluations": 0, "relationsVerified": 0,
               "checksEvaluated": 0, "checkObservationsMissing": 0},
}

for phase in ("post", "fs"):
    phase_rec = {}
    for set_name, (tmpl, case_ids) in SET_FILES.items():
        doc = json.load(open(os.path.join(RESULTS_ROOT, tmpl.format(phase=phase)), encoding="utf-8"))
        cases = {c["caseId"]: c for c in doc["cases"]}
        for cid in case_ids:
            checks = cases[cid]["checks"]
            for idx, spec_check in (contract["checks"].get(set_name, {}).get(cid, {}) or {}).items():
                k = int(idx)
                ch = checks[k] if k < len(checks) else None
                obs = ch.get("observation") if isinstance(ch, dict) else None
                key = f"{phase}:{set_name}/{cid}/{k}"
                if not isinstance(obs, dict):
                    out["totals"]["checkObservationsMissing"] += 1
                    out["violations"].append({"check": key, "kind": "OBSERVATION", "assertionIndex": None,
                                              "code": "HTTP_OBSERVATION_FIELD_MISSING", "detail": "check.observation missing"})
                    continue
                out["totals"]["checksEvaluated"] += 1
                reqs = spec_check.get("requirements") or []
                rels = spec_check.get("relations") or []
                req_ok = 0; rel_ok = 0
                for ai, r in enumerate(reqs):
                    out["totals"]["requirementEvaluations"] += 1
                    errs = H.eval_check(obs, {"requirements": [r], "relations": []})
                    if not errs:
                        req_ok += 1
                        out["totals"]["requirementsVerified"] += 1
                    else:
                        e = errs[0]
                        out["violations"].append({"check": key, "kind": "REQUIREMENT", "assertionIndex": ai,
                                                  "field": r["field"], "operator": r["op"], "code": e[1], "detail": str(e[2])[:300]})
                for ai, rel in enumerate(rels):
                    out["totals"]["relationEvaluations"] += 1
                    errs = H.eval_check(obs, {"requirements": [], "relations": [rel]})
                    if not errs:
                        rel_ok += 1
                        out["totals"]["relationsVerified"] += 1
                    else:
                        e = errs[0]
                        out["violations"].append({"check": key, "kind": "RELATION", "assertionIndex": ai,
                                                  "operator": rel["op"], "code": e[1], "detail": str(e[2])[:300]})
                phase_rec[key] = {
                    "requirements": len(reqs), "requirementsVerified": req_ok,
                    "relations": len(rels), "relationsVerified": rel_ok,
                    "observationPresent": True,
                }
    out["phases"][phase] = phase_rec

out["allVerified"] = (len(out["violations"]) == 0
                      and out["totals"]["requirementsVerified"] == out["totals"]["requirementEvaluations"]
                      and out["totals"]["relationsVerified"] == out["totals"]["relationEvaluations"]
                      and out["totals"]["requirementEvaluations"] == 79 * 2
                      and out["totals"]["relationEvaluations"] == 2 * 2
                      and out["totals"]["checksEvaluated"] == 24)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"totals": out["totals"], "violationCount": len(out["violations"]), "allVerified": out["allVerified"], "firstViolations": out["violations"][:10]}, ensure_ascii=False))
sys.exit(0 if out["allVerified"] else 1)
