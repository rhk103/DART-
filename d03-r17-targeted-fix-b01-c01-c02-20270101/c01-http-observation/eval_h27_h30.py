#!/usr/bin/env python3
"""EXT-R17-C01 — H27~H30 v3 관측 계약을 새 r16a 관측 결과(post/fs)에 대해 평가한다.

평가는 보완된 평가기(../c02-expectation-independence/r17g_http_eval.py: ANY_OF_OR·고정 독립 oracle 결박 포함)를
그대로 사용한다. 결과는 이 패키지 results/c01-h27-h30-evaluation.json 에 기록한다.
"""
from __future__ import annotations
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EVAL_PATH = os.path.join(os.path.dirname(HERE), "c02-expectation-independence", "r17g_http_eval.py")
spec = importlib.util.spec_from_file_location("r17g_http_eval_patched", EVAL_PATH)
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)

RESULTS_ROOT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/.tmp/d03_r17fix/http/results"
CONTRACT = os.path.join(HERE, "r17fix-http-observation-contract-v3-h27-h30.json")
OUT = os.path.join(HERE, "results", "c01-h27-h30-evaluation.json")

SET_FILES = {
    "r16a": ("r16a-{phase}/r16a-verify.json", ["FIN-H27"]),
    "r16aBudget3": ("r16a-budget3-{phase}/r16a-budget-verify.json", ["FIN-H28"]),
    "r16aBudget4": ("r16a-budget4-{phase}/r16a-budget-verify.json", ["FIN-H29", "FIN-H30"]),
}

contract = json.load(open(CONTRACT, encoding="utf-8"))
out = {
    "schema": "d03-r17fix-c01-h27-h30-evaluation-v1",
    "task": "EXT-R17-C01 — FIN-H27~H30 미수집 79개 요구 관측 보완 후 평가",
    "evaluator": EVAL_PATH,
    "contract": CONTRACT,
    "resultsRoot": RESULTS_ROOT,
    "phases": {},
    "violations": [],
    "totals": {"requirementEvaluations": 0, "requirementsVerified": 0, "relationEvaluations": 0, "relationsVerified": 0, "checksEvaluated": 0, "checkObservationsMissing": 0},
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
                    out["violations"].append({"check": key, "code": "HTTP_OBSERVATION_FIELD_MISSING", "detail": "check.observation missing"})
                    continue
                out["totals"]["checksEvaluated"] += 1
                reqs = spec_check.get("requirements") or []
                rels = spec_check.get("relations") or []
                errs = H.eval_check(obs, spec_check)
                req_fields = {e[0] for e in errs if e[1] != "HTTP_OBSERVATION_RELATION_VIOLATION"}
                rel_errs = [e for e in errs if e[1] == "HTTP_OBSERVATION_RELATION_VIOLATION"]
                out["totals"]["requirementEvaluations"] += len(reqs)
                out["totals"]["requirementsVerified"] += len(reqs) - len(req_fields)
                out["totals"]["relationEvaluations"] += len(rels)
                out["totals"]["relationsVerified"] += len(rels) - len(rel_errs)
                for e in errs:
                    out["violations"].append({"check": key, "field": e[0], "code": e[1], "detail": str(e[2])[:300]})
                phase_rec[key] = {
                    "requirements": len(reqs), "requirementsVerified": len(reqs) - len(req_fields),
                    "relations": len(rels), "relationsVerified": len(rels) - len(rel_errs),
                    "observationPresent": True,
                    "businessSample": {
                        "feasibilityState": (obs.get("financial") or {}).get("fields", {}).get("feasibilityState") if isinstance(obs.get("financial"), dict) else None,
                        "optimizationState": (obs.get("financial") or {}).get("fields", {}).get("optimizationState") if isinstance(obs.get("financial"), dict) else None,
                        "fundingComparison": (obs.get("financial") or {}).get("fields", {}).get("fundingComparison") if isinstance(obs.get("financial"), dict) else None,
                        "fundingComparisonBasis": (obs.get("financial") or {}).get("fields", {}).get("fundingComparisonBasis") if isinstance(obs.get("financial"), dict) else None,
                    },
                }
    out["phases"][phase] = phase_rec

out["allVerified"] = (len(out["violations"]) == 0
                      and out["totals"]["requirementsVerified"] == out["totals"]["requirementEvaluations"]
                      and out["totals"]["relationsVerified"] == out["totals"]["relationEvaluations"]
                      and out["totals"]["requirementEvaluations"] == 79 * 2
                      and out["totals"]["relationEvaluations"] == 2 * 2)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"totals": out["totals"], "violationCount": len(out["violations"]), "allVerified": out["allVerified"], "firstViolations": out["violations"][:10]}, ensure_ascii=False, indent=1))
sys.exit(0 if out["allVerified"] else 1)
