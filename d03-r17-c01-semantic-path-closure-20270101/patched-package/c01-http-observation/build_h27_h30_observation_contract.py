#!/usr/bin/env python3
"""EXT-R17-C01 (v4) — FIN-H27~H30 미수집 79개 관측 요구를 원래 업무 객체·필드 경로로 재매핑한다.

EXT-TF-01 교정(da2174d8 → 이 패치):
  · v3 의 전역 FIELD_MAP 은 st/fState/oState 를 항상 한쪽 객체로만 보냈다.
    - 원래 조건이 w?.feasibleMinStatus 인 FIN-H27 C1·C2 를 내부 proof 상태로 보냈다(반대 방향).
    - 원래 조건이 proof?.feasibilityState·proof?.optimizationState 인 FIN-H28~H30 C0 를 최상위 상태로 보냈다.
  · v4 는 원래 R17-C v2 계약의 condition 에서 업무 객체(warning w? / minimum_proof proof?)를 먼저 읽고
    STATE_SOURCE_PATHS[source_scope][field] 로 관측 경로를 정한다.
  · 79요구 전부에 sourceScope·sourceOperand·observationPath 를 기록하고, condition 에서 도출한 경로와
    매핑 필드가 다르면 즉시 중단한다(UNMAPPED_SOURCE / SOURCE_PATH_MISMATCH).
  · 기대값·연산자·타입은 R17-C v2 원래 업무 기대를 그대로 승계한다(완화·재고정 없음).
  · 시간 필드는 레코드 모양에 맞춰 type 을 number 로만 정규화하고(값·범위 유지), 정수 배타 상한(< max)은
    정수 도메인에서 max-1 로 보존한다(이번 라운드 변경 없음 · EXT-TF-M02 후속 백로그).
  · fullText 불변식은 원문 전체 저장 여부 검사(FULL_TEXT_NOT_TRUNCATED)를 메시지 원문 필드에 적용한다.
"""
from __future__ import annotations
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R17C_V2 = os.environ.get("D03_R17C_V2_CONTRACT", "/workspace/downloads/d03-p2r17-c-gate-assurance-20270101/scripts/r17_http_observation_contract.json")
R17G_REMAP = os.environ.get("D03_R17G_REMAP", "/workspace/downloads/d03-p2r17-g-final-integrated-20270101/results/r17g-http-observation-remap.json")
PREV_V3 = os.environ.get("D03_PREV_V3_CONTRACT", "/workspace/downloads/d03-r17-targeted-fix-b01-c01-c02-20270101/c01-http-observation/r17fix-http-observation-contract-v3-h27-h30.json")
OUT = os.path.join(HERE, "r17fix-http-observation-contract-v4-h27-h30.json")

# EXT-TF-01 권장 참조 구조: 원래 업무 객체(source scope) 별 상태 필드 경로.
STATE_SOURCE_PATHS = {
    "warning": {
        "st": "financial.fields.feasibleMinStatus",
        "fState": "financial.fields.feasibilityState",
        "oState": "financial.fields.optimizationState",
    },
    "minimum_proof": {
        "st": "financial.fields.feasibleMinProof.feasibleMinStatus",
        "fState": "financial.fields.feasibleMinProof.feasibilityState",
        "oState": "financial.fields.feasibleMinProof.optimizationState",
    },
}

# warning 객체 직접 필드(w?.·pairW.)
WARNING_OBJECT_PATHS = {
    "feasibleMinStatus": "financial.fields.feasibleMinStatus",
    "feasibilityState": "financial.fields.feasibilityState",
    "optimizationState": "financial.fields.optimizationState",
    "conservativeLowerBound": "financial.fields.conservativeLowerBound",
    "fundingComparison": "financial.fields.fundingComparison",
    "fundingComparisonBasis": "financial.fields.fundingComparisonBasis",
    "possibleMaxRatioPercent": "financial.fields.possibleMaxRatioPercent",
    "possibleMaxRatioPercentKind": "financial.fields.possibleMaxRatioPercentKind",
    "relaxedUpperBoundRatioPercent": "financial.fields.relaxedUpperBoundRatioPercent",
    "feasibleMaximumRatioPercent": "financial.fields.feasibleMaximumRatioPercent",
    "possibleTotalMin": "financial.fields.possibleTotalMin",
    "feasibleMaximum": "financial.fields.feasibleMaximum",
    "possibleTotalMax": "financial.fields.possibleTotalMax",
    "feasibleMaximumStatus": "financial.fields.feasibleMaximumStatus",
}
# proof 객체(w?.feasibleMinProof / proof?)
PROOF_OBJECT_PATHS = {
    "feasibleMinStatus": "financial.fields.feasibleMinProof.feasibleMinStatus",
    "feasibilityState": "financial.fields.feasibleMinProof.feasibilityState",
    "optimizationState": "financial.fields.feasibleMinProof.optimizationState",
    "reason": "financial.fields.feasibleMinProof.reason",
    "searchBudget": "financial.fields.feasibleMinProof.searchBudget",
    "searchSteps": "financial.fields.feasibleMinProof.searchSteps",
    "acceptedInterpretations": "financial.fields.feasibleMinProof.acceptedInterpretations",
}

# R17-C v2 축약 필드 → 원래 업무 코드의 필드명
JS_FIELD_FOR_R17C = {
    "st": "feasibleMinStatus", "reason": "reason", "min": "possibleTotalMin", "max": None,
    "maxSt": "feasibleMaximumStatus", "fc": "fundingComparison", "clb": "conservativeLowerBound",
    "basis": "fundingComparisonBasis", "budget": "searchBudget", "steps": "searchSteps",
    "acc": "acceptedInterpretations", "fState": "feasibilityState", "oState": "optimizationState",
    "fmr": "feasibleMaximumRatioPercent", "pmr": "possibleMaxRatioPercent",
    "kind": "possibleMaxRatioPercentKind", "rur": "relaxedUpperBoundRatioPercent",
    "detailFull": "detail", "errorFull": "error",
}
MAX_OPERANDS = ("feasibleMaximum", "possibleTotalMax")
TIME_FIELDS = {"durationMs", "durations", "wallMs"}
REL_SCALAR = {"rur": "financial.fields.relaxedUpperBoundRatioPercent", "pmr": "financial.fields.possibleMaxRatioPercent"}
REL_ARRAY = {"durations": "durations"}
REL_TARGET = {"wallMs": "wallMs"}

# 원래 시험 코드의 업무 객체 접근 토큰. proof / warning 내부 proof / warning 순으로 먼저 잡는다.
TOKEN_RE = re.compile(
    r"(?P<proof>(?<![A-Za-z0-9_])proof\??\.(?P<proof_name>[A-Za-z]+))"
    r"|(?P<nested>(?<![A-Za-z0-9_])(?:w|pairW)\??\.feasibleMinProof\??\.(?P<nested_name>[A-Za-z]+))"
    r"|(?P<warn>(?<![A-Za-z0-9_])(?:w|pairW)\??\.(?P<warn_name>[A-Za-z]+))"
)


def sha256_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def derive_source(field, condition, sibling_fields):
    """원래 R17-C v2 condition 에서 업무 객체·필드 경로를 도출한다. 도출 불가면 None."""
    c = condition or ""
    if field in ("status", "bytes", "durationMs"):
        operand = {"status": "res.status", "bytes": "bytes", "durationMs": "res.durationMs"}[field]
        if operand not in c:
            return None
        return {"sourceScope": "http_response", "sourceOperand": operand, "observationPath": field}
    if field in ("statuses", "durations", "wallMs"):
        return {"sourceScope": "request_timing", "sourceOperand": f"{field} (timing observation)", "observationPath": field}
    if field == "wcodes":
        if "conflictWarnings" not in c:
            return None
        return {"sourceScope": "warning_codes", "sourceOperand": "conflictWarnings(...).warnings.map(x => x.code)",
                "observationPath": "allWarningCodes"}
    if field == "errorFull":
        if "res.json?.error" not in c:
            return None
        return {"sourceScope": "error_message", "sourceOperand": "res.json?.error", "observationPath": "messages.error"}
    if field == "fullText":
        target = "messages.error" if ("errorFull" in sibling_fields and "detailFull" not in sibling_fields) else "messages.detail"
        return {"sourceScope": "messages_invariant", "sourceOperand": "messages stored in full (untruncated detailFull/errorFull)",
                "observationPath": target}
    m = TOKEN_RE.search(c)
    if not m:
        return None
    if m.group("proof"):
        name = m.group("proof_name")
        if field in STATE_SOURCE_PATHS["minimum_proof"]:
            path = STATE_SOURCE_PATHS["minimum_proof"][field]
            if name != JS_FIELD_FOR_R17C[field]:
                return None
        elif name in PROOF_OBJECT_PATHS:
            path = PROOF_OBJECT_PATHS[name]
        else:
            return None
        return {"sourceScope": "minimum_proof", "sourceOperand": m.group(0), "observationPath": path}
    if m.group("nested"):
        name = m.group("nested_name")
        if name not in PROOF_OBJECT_PATHS:
            return None
        return {"sourceScope": "warning.feasibleMinProof", "sourceOperand": m.group(0), "observationPath": PROOF_OBJECT_PATHS[name]}
    name = m.group("warn_name")
    if field == "detailFull":
        if name != "detail":
            return None
        return {"sourceScope": "warning_message", "sourceOperand": m.group(0), "observationPath": "messages.detail"}
    if field in STATE_SOURCE_PATHS["warning"]:
        if name != JS_FIELD_FOR_R17C[field]:
            return None
        return {"sourceScope": "warning", "sourceOperand": m.group(0), "observationPath": STATE_SOURCE_PATHS["warning"][field]}
    if field == "max":
        if name not in MAX_OPERANDS:
            return None
        return {"sourceScope": "warning", "sourceOperand": m.group(0), "observationPath": WARNING_OBJECT_PATHS[name]}
    if name not in WARNING_OBJECT_PATHS or name != JS_FIELD_FOR_R17C.get(field):
        return None
    return {"sourceScope": "warning", "sourceOperand": m.group(0), "observationPath": WARNING_OBJECT_PATHS[name]}


def find_source_requirement(set_name, cid, idx, entry):
    sp = v2["checks"][set_name][cid][idx]
    for r in sp["requirements"]:
        if r["field"] == entry["field"] and r["op"] == entry["op"] and json.dumps(r.get("expected"), sort_keys=True, ensure_ascii=False) == json.dumps(entry["expected"], sort_keys=True, ensure_ascii=False):
            return r
    raise SystemExit(f"SOURCE_REQUIREMENT_NOT_FOUND: {entry}")


def map_requirement(set_name, cid, idx, r, sibling_fields):
    f = r["field"]
    derived = derive_source(f, r.get("condition", ""), sibling_fields)
    if derived is None:
        raise SystemExit(f"UNMAPPED_SOURCE: {set_name}/{cid}/{idx} field={f} condition={r.get('condition')!r}")
    out = {
        "r17cField": f, "r17cOp": r["op"], "r17cExpected": r.get("expected"),
        "condition": r.get("condition", ""),
        "sourceScope": derived["sourceScope"], "sourceOperand": derived["sourceOperand"],
    }
    if f == "fullText":
        out.update({"field": derived["observationPath"], "type": "string", "op": "FULL_TEXT_NOT_TRUNCATED", "expected": True})
    elif r["op"] == "ANY_OF_OR":
        branches = []
        for br in r["expected"]:
            bf = {"reason": "financial.fields.feasibleMinProof.reason", "errorFull": "messages.error"}[br["field"]]
            branches.append({"field": bf, "op": br["op"], "type": "string", "expected": br["expected"]})
        out.update({"field": derived["observationPath"], "type": "string", "op": "ANY_OF_OR", "expected": branches,
                    "branches": branches})
    else:
        field = derived["observationPath"]
        typ = r["type"]
        if f in TIME_FIELDS and typ == "integer":
            typ = "number"  # 레코드 모양 정규화(R17-A 관측 레코드는 단조 시계 실수값 보존)
        exp = r.get("expected")
        if r["op"] in ("RANGE", "ALL_ITEMS_RANGE") and exp is None:
            lo = r["min"]; hi = r["max"]
            if not r.get("maxInclusive", True):
                hi = hi - 1  # 정수 도메인에서 배타 상한(< max) 보존 (EXT-TF-M02 후속 백로그)
            exp = {"min": lo, "max": hi}
        out.update({"field": field, "type": typ, "op": r["op"], "expected": exp})
    # 도출 경로와 실제 매핑 경로 일치 강제(EXT-TF-01 재발 방지).
    if out["field"] != derived["observationPath"]:
        raise SystemExit(f"SOURCE_PATH_MISMATCH: {set_name}/{cid}/{idx} {f}: derived={derived['observationPath']} mapped={out['field']}")
    return out


def map_relation(set_name, cid, idx, rel):
    op = rel["op"]
    if op == "MAX_LE_TARGET":
        return {"op": "MAX_LE_TARGET", "array": REL_ARRAY[rel["array"]], "target": REL_TARGET[rel["target"]],
                "tolerance": rel.get("tolerance", 0), "condition": rel.get("condition", "")}
    if op == "EQ_NUM":
        return {"op": "EQ_NUM", "a": REL_SCALAR[rel["a"]], "b": REL_SCALAR[rel["b"]], "condition": rel.get("condition", "")}
    raise SystemExit(f"unmapped relation op {op}")


v2 = json.load(open(R17C_V2, encoding="utf-8"))
remap = json.load(open(R17G_REMAP, encoding="utf-8"))
assert len(remap["notCaptured"]) == 79, len(remap["notCaptured"])
prev = json.load(open(PREV_V3, encoding="utf-8")) if os.path.isfile(PREV_V3) else None
prev_index = {}
if prev:
    for pset, cases in prev["checks"].items():
        for pcid, idxs in cases.items():
            for pidx, pchk in idxs.items():
                key = f"{pset}/{pcid}/{pidx}"
                for i, pr in enumerate(pchk.get("requirements") or []):
                    prev_index[(key, i)] = {"mappedField": pr.get("field")}

contract = {
    "schema": "d03-r17fix-http-observation-contract-v4-h27-h30",
    "task": "EXT-R17-C01 — FIN-H27~H30 미수집 79개 금융 관측 요구의 원래 업무 객체·필드 경로 재매핑(EXT-TF-01 교정)",
    "sourceContract": "d03-r17c-http-observation-contract-v2 (r17_http_observation_contract.json)",
    "sourceContractSha256": sha256_file(R17C_V2),
    "sourceRemap": "d03-r17g-http-observation-remap.json (notCaptured 79건)",
    "sourceRemapSha256": sha256_file(R17G_REMAP),
    "previousV3ContractSha256": sha256_file(PREV_V3) if os.path.isfile(PREV_V3) else None,
    "stateSourcePaths": STATE_SOURCE_PATHS,
    "recordShape": "R17-A 관측 레코드 모양(check.observation: status, durationMs, financial{fields,fieldPresence}, allWarningCodes, messages{detail,error}, 시나리오별 타이밍/bytes 객체)",
    "checks": {},
    "remapDisclosure": [],
    "relationsDisclosure": [],
    "totals": {},
}
by_check = {}
req_counter = 0
for entry in remap["notCaptured"]:
    set_name, cid, idx = entry["r17cCheck"].split("/")
    check_key = f"{set_name}/{cid}/{idx}"
    sp = v2["checks"][set_name][cid][idx]
    sibling_fields = {rr["field"] for rr in sp["requirements"]}
    src = find_source_requirement(set_name, cid, idx, entry)
    mapped = map_requirement(set_name, cid, idx, src, sibling_fields)
    # v3 대조는 (check_key, 이 검사 안에서의 원래 요구 순서)로 찾는다.
    local_i = len(by_check.get(check_key, {"requirements": []})["requirements"])
    mapped["previousV3Field"] = (prev_index.get((check_key, local_i)) or {}).get("mappedField")
    mapped["pathChangedFromV3"] = mapped["previousV3Field"] is not None and mapped["previousV3Field"] != mapped["field"]
    mapped["mappedField"] = mapped["field"]
    by_check.setdefault(check_key, {"set": set_name, "caseId": cid, "checkIndex": int(idx), "requirements": [], "relations": []})
    by_check[check_key]["requirements"].append(mapped)
    contract["remapDisclosure"].append({
        "r17cCheck": entry["r17cCheck"], "r17cField": entry["field"], "r17cOp": entry["op"], "r17cExpected": entry["expected"],
        "r17cCondition": src.get("condition", ""),
        "sourceScope": mapped["sourceScope"], "sourceOperand": mapped["sourceOperand"],
        "previousV3Field": mapped["previousV3Field"], "mappedField": mapped["field"],
        "mappedOp": mapped["op"], "mappedExpected": mapped["expected"], "mappedType": mapped["type"],
        "pathChangedFromV3": mapped["pathChangedFromV3"],
    })

for set_name, cid, idx in (("r16a", "FIN-H27", "4"), ("r16aBudget3", "FIN-H28", "2")):
    check_key = f"{set_name}/{cid}/{idx}"
    for rel in v2["checks"][set_name][cid][idx].get("relations", []):
        mrel = map_relation(set_name, cid, idx, rel)
        by_check[check_key]["relations"].append(mrel)
        contract["relationsDisclosure"].append({"r17cCheck": check_key, "r17cOp": rel["op"], "r17cCondition": rel.get("condition", ""), "mapped": mrel})

order = []
for entry in remap["notCaptured"]:
    set_name, cid, idx = entry["r17cCheck"].split("/")
    ck = f"{set_name}/{cid}/{idx}"
    if ck not in order:
        order.append(ck)
for ck in order:
    set_name, cid, idx = ck.split("/")
    contract["checks"].setdefault(set_name, {}).setdefault(cid, {})[idx] = by_check[ck]

# ── 의미 경로 감사 집계 ──────────────────────────────────────────────────────
mismatches = []
unmapped = 0
dup_keys = {}
duplicates = []
scope_counts = {}
for ck in order:
    chk = by_check[ck]
    for i, r in enumerate(chk["requirements"]):
        scope_counts[r["sourceScope"]] = scope_counts.get(r["sourceScope"], 0) + 1
        derived = derive_source(r["r17cField"], r["condition"], {x["r17cField"] for x in chk["requirements"]})
        if derived is None:
            unmapped += 1
            mismatches.append({"check": ck, "index": i, "field": r["r17cField"], "reason": "UNMAPPED"})
        elif derived["observationPath"] != r["field"]:
            mismatches.append({"check": ck, "index": i, "field": r["r17cField"], "derived": derived["observationPath"], "mapped": r["field"]})
        dk = (ck, r["field"], r["op"], json.dumps(r["expected"], sort_keys=True, ensure_ascii=False))
        if dk in dup_keys:
            duplicates.append({"check": ck, "first": dup_keys[dk], "duplicate": {"index": i, "r17cField": r["r17cField"], "field": r["field"], "op": r["op"]}})
        else:
            dup_keys[dk] = {"index": i, "r17cField": r["r17cField"]}
changed = [d for d in contract["remapDisclosure"] if d["pathChangedFromV3"]]
if unmapped or mismatches or duplicates:
    raise SystemExit(f"SEMANTIC_AUDIT_FAILED: unmapped={unmapped} mismatches={mismatches[:5]} duplicates={duplicates[:5]}")

contract["semanticAudit"] = {
    "sourceRequirements": len(remap["notCaptured"]),
    "mappedRequirements": sum(len(v["requirements"]) for v in by_check.values()),
    "oneToOne": sum(len(v["requirements"]) for v in by_check.values()) == len(remap["notCaptured"]),
    "sourceScopeCounts": dict(sorted(scope_counts.items())),
    "unmapped": unmapped,
    "duplicates": len(duplicates),
    "sourcePathMismatchesAfterFix": len(mismatches),
    "sourcePathMismatchesBeforeFixV3": len(changed),
    "changedFromV3": [{"r17cCheck": d["r17cCheck"], "r17cField": d["r17cField"], "condition": d["r17cCondition"],
                       "sourceScope": d["sourceScope"], "sourceOperand": d["sourceOperand"],
                       "previousV3Field": d["previousV3Field"], "correctedField": d["mappedField"]} for d in changed],
}
contract["totals"] = {
    "checks": len(order),
    "requirements": sum(len(v["requirements"]) for v in by_check.values()),
    "relations": sum(len(v["relations"]) for v in by_check.values()),
    "r17cNotCaptured": len(remap["notCaptured"]),
    "mapped1to1": sum(len(v["requirements"]) for v in by_check.values()) == len(remap["notCaptured"]),
}
json.dump(contract, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"totals": contract["totals"], "semanticAudit": {k: v for k, v in contract["semanticAudit"].items() if k != "changedFromV3"}, "changedFromV3Count": len(changed)}, ensure_ascii=False))
