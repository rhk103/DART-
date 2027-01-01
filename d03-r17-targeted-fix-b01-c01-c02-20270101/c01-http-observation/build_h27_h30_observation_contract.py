#!/usr/bin/env python3
"""EXT-R17-C01 — FIN-H27~H30 미수집 79개 관측 요구를 기존 R17-A 관측 레코드 모양(check.observation)으로 매핑한 v3 계약 생성.

원칙:
  · 기대값·연산자·타입은 R17-C v2 관측 계약의 원래 업무 기대를 그대로 승계한다(완화·(재)고정 없음).
  · 필드 경로만 바뀐 R17-A 레코드 모양(observation.financial.fields / messages / 타이밍 객체)으로 옮긴다.
  · 시간 필드는 레코드 모양에 맞춰 type 을 number 로만 정규화하고(값·범위 유지), 배타 상한(< max)은 정수 도메인에서 max-1 로 보존한다.
  · fullText 불변식은 원문 전체 저장 여부 검사(FULL_TEXT_NOT_TRUNCATED)를 메시지 원문 필드에 적용한다.
  · 원인: FIN-H27 idx3 의 ANY_OF_OR(reason == AMBIGUOUS_ROW_IDENTITY OR errorFull contains DUPLICATE_ARRAY_IDENTITY)는
    평가기 ANY_OF_OR 연산자(C02 평가기 패치 포함)로 그대로 평가한다.
"""
from __future__ import annotations
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R17C_V2 = "/workspace/downloads/d03-p2r17-c-gate-assurance-20270101/scripts/r17_http_observation_contract.json"
R17G_REMAP = "/workspace/downloads/d03-p2r17-g-final-integrated-20270101/results/r17g-http-observation-remap.json"
OUT = os.path.join(HERE, "r17fix-http-observation-contract-v3-h27-h30.json")

v2 = json.load(open(R17C_V2, encoding="utf-8"))
remap = json.load(open(R17G_REMAP, encoding="utf-8"))
assert len(remap["notCaptured"]) == 79, len(remap["notCaptured"])

FIELD_MAP = {
    "status": "status", "bytes": "bytes", "durationMs": "durationMs",
    "st": "financial.fields.feasibleMinProof.feasibleMinStatus",
    "reason": "financial.fields.feasibleMinProof.reason",
    "wcodes": "allWarningCodes", "errorFull": "messages.error", "detailFull": "messages.detail",
    "statuses": "statuses", "durations": "durations", "wallMs": "wallMs",
    "min": "financial.fields.possibleTotalMin",
    "maxSt": "financial.fields.feasibleMaximumStatus",
    "fc": "financial.fields.fundingComparison", "clb": "financial.fields.conservativeLowerBound",
    "basis": "financial.fields.fundingComparisonBasis",
    "budget": "financial.fields.feasibleMinProof.searchBudget",
    "steps": "financial.fields.feasibleMinProof.searchSteps",
    "acc": "financial.fields.feasibleMinProof.acceptedInterpretations",
    "fState": "financial.fields.feasibilityState", "oState": "financial.fields.optimizationState",
    "fmr": "financial.fields.feasibleMaximumRatioPercent", "pmr": "financial.fields.possibleMaxRatioPercent",
    "kind": "financial.fields.possibleMaxRatioPercentKind", "rur": "financial.fields.relaxedUpperBoundRatioPercent",
}
# "max" 는 시나리오마다 의미가 다르다(원래 R17-C v2 계약의 condition 이 가리키는 필드).
MAX_TARGET = {
    ("r16a", "FIN-H27", "5"): "financial.fields.feasibleMaximum",
    ("r16aBudget3", "FIN-H28", "2"): "financial.fields.feasibleMaximum",
    ("r16aBudget4", "FIN-H30", "0"): "financial.fields.possibleTotalMax",
}
TIME_FIELDS = {"durationMs", "durations", "wallMs"}
REL_SCALAR = {"rur": "financial.fields.relaxedUpperBoundRatioPercent", "pmr": "financial.fields.possibleMaxRatioPercent"}
REL_ARRAY = {"durations": "durations"}
REL_TARGET = {"wallMs": "wallMs"}


def find_source_requirement(set_name, cid, idx, entry):
    sp = v2["checks"][set_name][cid][idx]
    for r in sp["requirements"]:
        if r["field"] == entry["field"] and r["op"] == entry["op"] and json.dumps(r.get("expected"), sort_keys=True, ensure_ascii=False) == json.dumps(entry["expected"], sort_keys=True, ensure_ascii=False):
            return r
    raise SystemExit(f"source requirement not found for {entry}")


def map_requirement(set_name, cid, idx, r):
    f = r["field"]
    out = {"r17cField": f, "r17cOp": r["op"], "r17cExpected": r.get("expected"), "condition": r.get("condition", "")}
    if f == "fullText":
        # 원문 전체 저장 여부: error 원문만 있는 FIN-H27 idx3 은 messages.error, 나머지는 messages.detail
        field = "messages.error" if (cid == "FIN-H27" and idx == "3") else "messages.detail"
        out.update({"field": field, "type": "string", "op": "FULL_TEXT_NOT_TRUNCATED", "expected": True})
        return out
    if r["op"] == "ANY_OF_OR":
        branches = []
        for br in r["expected"]:
            bf = {"reason": "financial.fields.feasibleMinProof.reason", "errorFull": "messages.error"}[br["field"]]
            branches.append({"field": bf, "op": br["op"], "type": "string", "expected": br["expected"]})
        out.update({"field": FIELD_MAP[f], "type": "string", "op": "ANY_OF_OR", "expected": branches})
        return out
    if f == "max":
        field = MAX_TARGET[(set_name, cid, idx)]
    else:
        field = FIELD_MAP[f]
    typ = r["type"]
    if f in TIME_FIELDS and typ == "integer":
        typ = "number"  # 레코드 모양 정규화(R17-A 관측 레코드는 단조 시계 실수값 보존)
    exp = r.get("expected")
    if r["op"] in ("RANGE", "ALL_ITEMS_RANGE") and exp is None:
        lo = r["min"]; hi = r["max"]
        if not r.get("maxInclusive", True):
            hi = hi - 1  # 정수 도메인에서 배타 상한(< max) 보존
        exp = {"min": lo, "max": hi}
    out.update({"field": field, "type": typ, "op": r["op"], "expected": exp})
    return out


def map_relation(set_name, cid, idx, rel):
    op = rel["op"]
    if op == "MAX_LE_TARGET":
        return {"op": "MAX_LE_TARGET", "array": REL_ARRAY[rel["array"]], "target": REL_TARGET[rel["target"]],
                "tolerance": rel.get("tolerance", 0), "condition": rel.get("condition", "")}
    if op == "EQ_NUM":
        return {"op": "EQ_NUM", "a": REL_SCALAR[rel["a"]], "b": REL_SCALAR[rel["b"]], "condition": rel.get("condition", "")}
    raise SystemExit(f"unmapped relation op {op}")


contract = {
    "schema": "d03-r17fix-http-observation-contract-v3-h27-h30",
    "task": "EXT-R17-C01 — FIN-H27~H30 미수집 79개 금융 관측 요구의 기존 r16a 관측 레코드 재매핑",
    "sourceContract": "d03-r17c-http-observation-contract-v2 (r17_http_observation_contract.json)",
    "sourceRemap": "d03-r17g-http-observation-remap.json (notCaptured 79건)",
    "recordShape": "R17-A 관측 레코드 모양(check.observation: status, durationMs, financial{fields,fieldPresence}, allWarningCodes, messages{detail,error}, 시나리오별 타이밍/bytes 객체)을 r16a_verify.mjs·r16a_budget_verify.mjs 에 동일하게 적용",
    "checks": {},
    "remapDisclosure": [],
    "relationsDisclosure": [],
    "totals": {},
}
by_check = {}
for entry in remap["notCaptured"]:
    set_name, cid, idx = entry["r17cCheck"].split("/")
    check_key = f"{set_name}/{cid}/{idx}"
    src = find_source_requirement(set_name, cid, idx, entry)
    mapped = map_requirement(set_name, cid, idx, src)
    by_check.setdefault(check_key, {"set": set_name, "caseId": cid, "checkIndex": int(idx), "requirements": [], "relations": []})
    by_check[check_key]["requirements"].append(mapped)
    contract["remapDisclosure"].append({
        "r17cCheck": entry["r17cCheck"], "r17cField": entry["field"], "r17cOp": entry["op"], "r17cExpected": entry["expected"],
        "mappedField": mapped["field"], "mappedOp": mapped["op"], "mappedExpected": mapped["expected"], "mappedType": mapped["type"],
    })
# relations of the same source checks (R17-C v2 relations for FIN-H27/4 and FIN-H28/2)
for set_name, cid, idx in (("r16a", "FIN-H27", "4"), ("r16aBudget3", "FIN-H28", "2")):
    check_key = f"{set_name}/{cid}/{idx}"
    for rel in v2["checks"][set_name][cid][idx].get("relations", []):
        mrel = map_relation(set_name, cid, idx, rel)
        by_check[check_key]["relations"].append(mrel)
        contract["relationsDisclosure"].append({"r17cCheck": check_key, "r17cOp": rel["op"], "r17cCondition": rel.get("condition", ""), "mapped": mrel})
# order checks deterministically
order = []
for entry in remap["notCaptured"]:
    k = entry["r17cCheck"]
    set_name, cid, idx = k.split("/")
    ck = f"{set_name}/{cid}/{idx}"
    if ck not in order:
        order.append(ck)
for ck in order:
    set_name, cid, idx = ck.split("/")
    contract["checks"].setdefault(set_name, {}).setdefault(cid, {})[idx] = by_check[ck]
contract["totals"] = {
    "checks": len(order),
    "requirements": sum(len(v["requirements"]) for v in by_check.values()),
    "relations": sum(len(v["relations"]) for v in by_check.values()),
    "r17cNotCaptured": len(remap["notCaptured"]),
    "mapped1to1": sum(len(v["requirements"]) for v in by_check.values()) == len(remap["notCaptured"]),
}
json.dump(contract, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(contract["totals"], ensure_ascii=False))
