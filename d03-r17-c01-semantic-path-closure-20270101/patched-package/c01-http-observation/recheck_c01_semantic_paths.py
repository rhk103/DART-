#!/usr/bin/env python3
"""EXT-R17-C01 의미 경로 재검증 — 02-C01-SEMANTIC-RECHECK.json 생성.

· v4 계약 생성기와 별개로, R17-C v2 원래 계약의 condition 에서 유도한 업무 객체·필드 경로를
  v4 매핑 필드와 전수(79요구) 대조한다: mismatch · unmapped · duplicate.
· 같은 저장 관측값(results/rerun 6파일)을 v4 계약으로 개별 단언 단위 재평가해 158/158 · 4/4 · 24/24 를 확인한다.
· HTTP/Node/DB/Chromium 재실행 없음 — 저장 관측값 재사용만 한다.
· verify_c01.py 결과(results/c01-counterexample-verification-v4.json)의 추가 표적 10건을 그대로 싣는다.
"""
from __future__ import annotations
import copy, hashlib, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
EVAL_PATH = os.path.join(PKG, "c02-expectation-independence", "r17g_http_eval.py")
R17C_V2 = os.environ.get("D03_R17C_V2_CONTRACT", "/workspace/downloads/d03-p2r17-c-gate-assurance-20270101/scripts/r17_http_observation_contract.json")
R17G_REMAP = os.environ.get("D03_R17G_REMAP", "/workspace/downloads/d03-p2r17-g-final-integrated-20270101/results/r17g-http-observation-remap.json")
V3_CONTRACT = os.environ.get("D03_PREV_V3_CONTRACT", "/workspace/downloads/d03-r17-targeted-fix-b01-c01-c02-20270101/c01-http-observation/r17fix-http-observation-contract-v3-h27-h30.json")
V4_CONTRACT = os.path.join(HERE, "r17fix-http-observation-contract-v4-h27-h30.json")
SAVED_ROOT = os.environ.get("D03_C01_SAVED_OBSERVATIONS", os.path.join(HERE, "results", "rerun"))
COUNTEREXAMPLE = os.environ.get("D03_C01_COUNTEREXAMPLE_OUT", os.path.join(HERE, "results", "c01-counterexample-verification-v4.json"))
OUT = os.environ.get("D03_C01_RECHECK_OUT", os.path.join(HERE, "results", "c01-semantic-recheck.json"))

def sha_file(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

spec = importlib.util.spec_from_file_location("r17g_http_eval_patched", EVAL_PATH)
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)

v2 = json.load(open(R17C_V2, encoding="utf-8"))
remap = json.load(open(R17G_REMAP, encoding="utf-8"))
v3 = json.load(open(V3_CONTRACT, encoding="utf-8"))
v4 = json.load(open(V4_CONTRACT, encoding="utf-8"))
ce = json.load(open(COUNTEREXAMPLE, encoding="utf-8")) if os.path.isfile(COUNTEREXAMPLE) else None

# ── 독립 source-path 유도기(생성기와 별개 구현) ──────────────────────────────
JS_NAME = {"st": "feasibleMinStatus", "fState": "feasibilityState", "oState": "optimizationState",
           "reason": "reason", "min": "possibleTotalMin", "max": None, "maxSt": "feasibleMaximumStatus",
           "fc": "fundingComparison", "clb": "conservativeLowerBound", "basis": "fundingComparisonBasis",
           "budget": "searchBudget", "steps": "searchSteps", "acc": "acceptedInterpretations",
           "fmr": "feasibleMaximumRatioPercent", "pmr": "possibleMaxRatioPercent",
           "kind": "possibleMaxRatioPercentKind", "rur": "relaxedUpperBoundRatioPercent",
           "detailFull": "detail", "errorFull": "error"}
WARN_NAMES = {"feasibleMinStatus", "conservativeLowerBound", "fundingComparison", "fundingComparisonBasis",
              "possibleMaxRatioPercent", "possibleMaxRatioPercentKind", "relaxedUpperBoundRatioPercent",
              "feasibleMaximumRatioPercent", "possibleTotalMin", "feasibleMaximum", "possibleTotalMax",
              "feasibleMaximumStatus", "feasibilityState", "optimizationState"}
PROOF_NAMES = {"feasibleMinStatus", "feasibilityState", "optimizationState", "reason", "searchBudget",
               "searchSteps", "acceptedInterpretations"}
STATE_FIELDS = {"st", "fState", "oState"}
PROOF_TOKEN = re.compile(r"(?<![A-Za-z0-9_])proof\??\.([A-Za-z]+)")
NESTED_TOKEN = re.compile(r"(?<![A-Za-z0-9_])(?:w|pairW)\??\.feasibleMinProof\??\.([A-Za-z]+)")
WARN_TOKEN = re.compile(r"(?<![A-Za-z0-9_])(?:w|pairW)\??\.([A-Za-z]+)")

def independent_expected_path(field, condition, sibling_fields):
    c = condition or ""
    if field in ("status", "bytes", "durationMs"):
        return field if ({"status": "res.status", "bytes": "bytes", "durationMs": "res.durationMs"}[field] in c) else None
    if field in ("statuses", "durations", "wallMs"):
        return field
    if field == "wcodes":
        return "allWarningCodes" if "conflictWarnings" in c else None
    if field == "errorFull":
        return "messages.error" if "res.json?.error" in c else None
    if field == "fullText":
        return "messages.error" if ("errorFull" in sibling_fields and "detailFull" not in sibling_fields) else "messages.detail"
    m = PROOF_TOKEN.search(c)
    if m:
        n = m.group(1)
        if field in STATE_FIELDS:
            return f"financial.fields.feasibleMinProof.{JS_NAME[field]}" if n == JS_NAME[field] else None
        return f"financial.fields.feasibleMinProof.{n}" if n in PROOF_NAMES else None
    m = NESTED_TOKEN.search(c)
    if m:
        n = m.group(1)
        return f"financial.fields.feasibleMinProof.{n}" if n in PROOF_NAMES else None
    m = WARN_TOKEN.search(c)
    if m:
        n = m.group(1)
        if field == "detailFull":
            return "messages.detail" if n == "detail" else None
        if field in STATE_FIELDS:
            return f"financial.fields.{JS_NAME[field]}" if n == JS_NAME[field] else None
        if field == "max":
            return f"financial.fields.{n}" if n in ("feasibleMaximum", "possibleTotalMax") else None
        if n != JS_NAME.get(field):
            return None
        return f"financial.fields.{n}" if n in WARN_NAMES else None
    return None

# ── 79요구 전수 대조 (v4 · v3) ───────────────────────────────────────────────
def audit_contract(doc):
    mismatches = []; unmapped = []; dup = {}
    duplicates = []
    per_check_index = {}
    for entry in remap["notCaptured"]:
        s, cid, idx = entry["r17cCheck"].split("/")
        sp = v2["checks"][s][cid][idx]
        reqs = sp["requirements"]
        i = per_check_index.get((s, cid, idx), 0)
        per_check_index[(s, cid, idx)] = i + 1
        src = reqs[i]
        # 원래 요구와 remap 항목이 같은지 확인
        if not (src["field"] == entry["field"] and src["op"] == entry["op"] and
                json.dumps(src.get("expected"), sort_keys=True, ensure_ascii=False) == json.dumps(entry["expected"], sort_keys=True, ensure_ascii=False)):
            unmapped.append({"r17cCheck": entry["r17cCheck"], "field": entry["field"], "reason": "SOURCE_REQUIREMENT_ORDER_MISMATCH"})
            continue
        sibling_fields = {r["field"] for r in reqs}
        expected = independent_expected_path(src["field"], src.get("condition", ""), sibling_fields)
        mapped = doc["checks"][s][cid][idx]["requirements"][i]
        mapped_field = mapped["field"]
        if expected is None:
            unmapped.append({"r17cCheck": entry["r17cCheck"], "field": entry["field"], "condition": src.get("condition", "")})
        elif expected != mapped_field:
            mismatches.append({"r17cCheck": entry["r17cCheck"], "field": entry["field"], "condition": src.get("condition", ""),
                               "expectedFromCondition": expected, "mappedField": mapped_field})
        dk = (s, cid, idx, mapped_field, mapped["op"], json.dumps(mapped["expected"], sort_keys=True, ensure_ascii=False))
        if dk in dup:
            duplicates.append({"check": f"{s}/{cid}/{idx}", "first": dup[dk], "duplicate": {"index": i, "r17cField": entry["field"]}})
        else:
            dup[dk] = {"index": i, "r17cField": entry["field"]}
    return {"mismatches": mismatches, "unmapped": unmapped, "duplicates": duplicates}

a4 = audit_contract(v4)
a3 = audit_contract(v3)

# ── 저장 관측 재평가(개별 단언 단위) ──────────────────────────────────────────
SET_FILES = {
    "r16a": ("r16a-{phase}/r16a-verify.json", ["FIN-H27"]),
    "r16aBudget3": ("r16a-budget3-{phase}/r16a-budget-verify.json", ["FIN-H28"]),
    "r16aBudget4": ("r16a-budget4-{phase}/r16a-budget-verify.json", ["FIN-H29", "FIN-H30"]),
}
inputs = []
docs = {}
totals = {"checksEvaluated": 0, "observationsPresent": 0, "observationsMissing": 0,
          "requirementEvaluations": 0, "requirementsVerified": 0, "relationEvaluations": 0, "relationsVerified": 0}
violations = []
cross = {"observationsChecked": 0, "fieldPairsPresent": 0, "matched": 0, "mismatched": 0, "mismatchDetails": []}
for phase in ("post", "fs"):
    docs[phase] = {}
    for set_name, (tmpl, case_ids) in SET_FILES.items():
        rel = tmpl.format(phase=phase)
        p = os.path.join(SAVED_ROOT, rel)
        doc = json.load(open(p, encoding="utf-8"))
        docs[phase][set_name] = doc
        inputs.append({"phase": phase, "set": set_name, "path": p, "bytes": os.path.getsize(p), "sha256": sha_file(p)})
        cases = {c["caseId"]: c for c in doc["cases"]}
for phase in ("post", "fs"):
    for set_name, (tmpl, case_ids) in SET_FILES.items():
        doc = docs[phase][set_name]
        cases = {c["caseId"]: c for c in doc["cases"]}
        for cid in case_ids:
            checks = cases[cid]["checks"]
            for idx, sp in (v4["checks"].get(set_name, {}).get(cid, {}) or {}).items():
                k = int(idx)
                ch = checks[k] if k < len(checks) else None
                obs = ch.get("observation") if isinstance(ch, dict) else None
                key = f"{phase}:{set_name}/{cid}/{k}"
                if not isinstance(obs, dict):
                    totals["observationsMissing"] += 1
                    violations.append({"check": key, "code": "HTTP_OBSERVATION_FIELD_MISSING", "detail": "observation missing"})
                    continue
                totals["checksEvaluated"] += 1
                totals["observationsPresent"] += 1
                for ai, r in enumerate(sp.get("requirements") or []):
                    totals["requirementEvaluations"] += 1
                    errs = H.eval_check(obs, {"requirements": [r], "relations": []})
                    if not errs:
                        totals["requirementsVerified"] += 1
                    else:
                        violations.append({"check": key, "kind": "REQUIREMENT", "assertionIndex": ai,
                                           "field": r["field"], "operator": r["op"], "code": errs[0][1], "detail": str(errs[0][2])[:260]})
                for ai, rel in enumerate(sp.get("relations") or []):
                    totals["relationEvaluations"] += 1
                    errs = H.eval_check(obs, {"requirements": [], "relations": [rel]})
                    if not errs:
                        totals["relationsVerified"] += 1
                    else:
                        violations.append({"check": key, "kind": "RELATION", "assertionIndex": ai, "operator": rel["op"],
                                           "code": errs[0][1], "detail": str(errs[0][2])[:260]})
                # 최상위 ↔ proof 상태값 교차 확인(신규 계약 관계 아님 · 참고 증거)
                f = ((obs.get("financial") or {}).get("fields") or {}) if isinstance(obs.get("financial"), dict) else {}
                pf = f.get("feasibleMinProof") if isinstance(f.get("feasibleMinProof"), dict) else {}
                if f:
                    cross["observationsChecked"] += 1
                for name in ("feasibleMinStatus", "feasibilityState", "optimizationState"):
                    if name in f and isinstance(pf, dict) and name in pf:
                        cross["fieldPairsPresent"] += 1
                        if f[name] == pf[name]:
                            cross["matched"] += 1
                        else:
                            cross["mismatched"] += 1
                            cross["mismatchDetails"].append({"check": key, "field": name, "top": f[name], "proof": pf[name]})

all_verified = (len(violations) == 0 and totals["requirementEvaluations"] == 158 and totals["requirementsVerified"] == 158
                and totals["relationEvaluations"] == 4 and totals["relationsVerified"] == 4
                and totals["observationsPresent"] == 24 and totals["observationsMissing"] == 0)

targeted = [c for c in (ce or {}).get("cases", []) if c["id"].startswith("TF-C01-")]
legacy = [c for c in (ce or {}).get("cases", []) if c["id"].startswith("C01-")]

out = {
    "schema": "d03-r17-c01-semantic-recheck-v1",
    "case_id": "D03-R17-C01-CLOSURE-001",
    "audit_version": "v8.54-R17-TARGETED-REAUDIT",
    "prior_d03_commit": "da2174d87b5ae304aea4c9ce5cda9729d6a20292",
    "parent_audit_case_id": "D03-R17-TARGETED-FIX-001",
    "task": "EXT-R17-C01 — 원래 proof/warning 업무 객체 경로 교정(EXT-TF-01) · 저장 관측 재평가 · 추가 표적 반례 10건",
    "verdict": "C01_SEMANTIC_PATH_CLOSURE_VERIFIED" if (all_verified and not a4["mismatches"] and not a4["unmapped"] and not a4["duplicates"] and ce and ce.get("allPass")) else "NOT_VERIFIED",
    "d03_only": True, "iaas_mixed": False, "approval_issued": False, "operational_cutover_ready": False,
    "reused_saved_observations_only": True,
    "reruns": {"http": False, "node": False, "db54": False, "chromium": False},
    # 브리프 지정 필수 수치(평면 필드)
    "original_semantic_path_mismatches": len(a4["mismatches"]),
    "unmapped": len(a4["unmapped"]),
    "duplicate": len(a4["duplicates"]),
    "requirement_evaluations": totals["requirementEvaluations"],
    "requirements_verified": totals["requirementsVerified"],
    "relation_evaluations": totals["relationEvaluations"],
    "relations_verified": totals["relationsVerified"],
    "observation_instances": totals["observationsPresent"],
    "targeted_cases_count": len(targeted),
    "targeted_cases_passed": sum(1 for c in targeted if c["pass"]),
    "all_verified": bool(all_verified and not a4["mismatches"] and not a4["unmapped"] and not a4["duplicates"] and ce and ce.get("allPass")),
    # 상세
    "source_path_audit": {
        "source_requirements": len(remap["notCaptured"]),
        "after_fix_v4": {"mismatches": len(a4["mismatches"]), "unmapped": len(a4["unmapped"]), "duplicates": len(a4["duplicates"]),
                         "mismatch_details": a4["mismatches"], "unmapped_details": a4["unmapped"], "duplicate_details": a4["duplicates"]},
        "before_fix_v3": {"mismatches": len(a3["mismatches"]), "unmapped": len(a3["unmapped"]), "duplicates": len(a3["duplicates"]),
                          "mismatch_details": a3["mismatches"]},
        "corrected_requirement_count": len(a3["mismatches"]),
        "corrected_requirements": [c for c in v4["semanticAudit"]["changedFromV3"]],
    },
    "reevaluation": {
        "savedObservations": inputs,
        "evaluator": {"packagePath": "c02-expectation-independence/r17g_http_eval.py (d03-r17-targeted-fix-b01-c01-c02-20270101 @ da2174d8)", "sha256": sha_file(EVAL_PATH)},
        "contract": {"packagePath": "c01-http-observation/r17fix-http-observation-contract-v4-h27-h30.json", "sha256": sha_file(V4_CONTRACT)},
        "totals": totals,
        "violationCount": len(violations),
        "violations": violations[:20],
        "new_relations_separate_denominator": {
            "evaluations": 0, "verified": 0,
            "note": "원래 79요구에는 최상위 상태와 proof 상태의 일치를 요구하는 조건이 없어 신규 관계를 추가하지 않았다(판정 완화·추가 없음). 관측 24건의 양측 상태값 일치는 교차 증거로만 기록한다."
        },
    },
    "cross_layer_state_consistency": {**cross, "note": "참고 교차 확인 — 계약 요구/관계 분모에 포함하지 않음"},
    "targeted_cases": {
        "count": len(targeted), "passed": sum(1 for c in targeted if c["pass"]),
        "all_pass": bool(targeted) and all(c["pass"] for c in targeted),
        "note": "v8.54 §5.7 TF-C01-01~10. 01~09 는 v3 계약에서는 수용(결함 미검출)되던 단일 계층 변조·삭제이며 v4 는 거부한다.",
        "cases": targeted,
    },
    "legacy_counterexample_suite": {
        "count": len(legacy), "passed": sum(1 for c in legacy if c["pass"]),
        "all_pass": bool(legacy) and all(c["pass"] for c in legacy),
        "cases": [{"id": c["id"], "title": c["title"], "pass": c["pass"], "expected": c["expected"]} for c in legacy],
    },
    "counterexample_file": {"path": COUNTEREXAMPLE, "packagePath": "evidence/c01-counterexample-verification-v4.json", "sha256": sha_file(COUNTEREXAMPLE) if os.path.isfile(COUNTEREXAMPLE) else None},
    "inputs": {
        "r17c_v2_contract": {"path": R17C_V2, "sha256": sha_file(R17C_V2)},
        "r17g_remap": {"path": R17G_REMAP, "sha256": sha_file(R17G_REMAP)},
        "previous_v3_contract": {"path": V3_CONTRACT, "sha256": sha_file(V3_CONTRACT)},
    },
    "boundaries": {
        "product_candidate_tree": "d98fa61f623b9381c7f5689dc76ec7eb84b0a403",
        "product_algorithm_modified": False, "production_db_contacted": False,
        "approval_issued": False, "operational_cutover_ready": False, "iaas_mixed": False,
    },
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("verdict", "original_semantic_path_mismatches", "unmapped", "duplicate",
                                      "requirement_evaluations", "requirements_verified", "relation_evaluations",
                                      "relations_verified", "observation_instances", "targeted_cases_count",
                                      "targeted_cases_passed", "all_verified")}, ensure_ascii=False))
print("before_fix_v3_mismatches:", len(a3["mismatches"]), "cross:", cross["matched"], "/", cross["fieldPairsPresent"], "mismatched", cross["mismatched"])
sys.exit(0 if out["all_verified"] else 1)
