#!/usr/bin/env python3
"""D-03 P2-R17-G — honest contract re-fix for the R17 round.

Inputs (read-only):
  R17-C package : scripts/make_final_gate_matrix_r17g.py (v1 fixed HTTP assertion contract, 10 sets)
                  scripts/r17_http_observation_contract.json (v2 observation contract, EXT-R16-06/07)
  R17-A package : results/r17a-post/r17a-verify.json (R17-A observation record shape), r17a-verify.mjs
  R17-G evidence: results/<http>-{post,fs}/*.json (this round's actual observations)

Outputs (this package results/):
  r17g-http-assertion-contract.json      v1 fixed contract re-fixed to the R17-G observations
                                          (10 legacy sets unchanged except documented deltas + r17a structural set)
  r17g-http-assertion-contract-delta-vs-r17c.json   per-assertion deltas with before/after
  r17g-http-observation-contract.json    EXT-R16-06 v2 observation contract re-fixed to the ACTUAL
                                          R17-A observation record shape (check.observation.*)
  r17g-http-observation-remap.json       R17-C v2 requirement -> R17-A record field mapping accounting
"""
from __future__ import annotations
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)                       # /workspace/.tmp/d03_r17g
RES = os.path.join(BASE, "results")
R17C = "/workspace/downloads/d03-p2r17-c-gate-assurance-20270101"
R17A = "/workspace/downloads/d03-p2r17-a-product-financial-20270101"

sys.path.insert(0, os.path.join(R17C, "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location("r17c_matrix", os.path.join(R17C, "scripts", "make_final_gate_matrix_r17g.py"))
r17c = importlib.util.module_from_spec(spec); spec.loader.exec_module(r17c)
V1_BASE = json.loads(r17c.HTTP_ASSERTION_CONTRACT_JSON)
V2_BASE = json.load(open(os.path.join(R17C, "scripts", "r17_http_observation_contract.json"), encoding="utf-8"))
EQ_TYPES = V2_BASE["eqSha256ValueTypes"]

SET_PATHS = {
    "r16a": "results/r16a-%s/r16a-verify.json",
    "r16aBudget3": "results/r16a-budget3-%s/r16a-budget-verify.json",
    "r16aBudget4": "results/r16a-budget4-%s/r16a-budget-verify.json",
    "r15a": "results/r15a-%s/r15a-verify.json",
    "r14aDefault": "results/r14a-%s/r14a-verify-default.json",
    "r14aBudget3": "results/r14a-budget3-%s/r14a-verify-budget3.json",
    "r13a": "results/r13a-%s/r13a-verify.json",
    "r12a": "results/r12a-%s/r12a-verify.json",
    "r11a": "results/r11a-%s/r11a-verify.json",
    "d10b": "results/d10b-%s/r10b-verify.json",
}
PHASES = ("post", "fs")

# ── EXT-R17-C02 §11.3: 자동 기대 재고정 허용 목록 (사전 고정 — 결과 파일에서 추출하지 않는다) ──
# 자동 재고정은 "측정 계측값" searchSteps 의 승인된 12개 단언에만 허용한다.
# 금액·실현 가능성·판정·비율·소유권 근거·상태 등 업무 기대값은 제품 관측을 따라 바뀌지 않는다.
# (R17-G v8.48 외부 감사에서 공개된 델타 13건 = searchSteps 12건 + FIN-H27 타이머 구조 1건)
ALLOWED_MEASUREMENT_FIELDS = frozenset({"w.feasibleMinProof.searchSteps"})
APPROVED_MEASUREMENT_DELTA_IDS = frozenset({
    "R10B-01.C0.w.feasibleMinProof.searchSteps",
    "R10B-02.C0.w.feasibleMinProof.searchSteps",
    "R10B-05.C0.w.feasibleMinProof.searchSteps",
    "R10B-06.C0.w.feasibleMinProof.searchSteps",
    "R10B-07.C0.w.feasibleMinProof.searchSteps",
    "R10B-08.C0.w.feasibleMinProof.searchSteps",
    "OW-H01.C0.w.feasibleMinProof.searchSteps",
    "OW-H04.C0.w.feasibleMinProof.searchSteps",
    "R11-11H.C0.w.feasibleMinProof.searchSteps",
    "ZK-H01.C0.w.feasibleMinProof.searchSteps",
    "ZK-H02.C0.w.feasibleMinProof.searchSteps",
    "ZK-H03.C0.w.feasibleMinProof.searchSteps",
})


def allowed_expectation_refix(assertion_id, op, path, exp, obs):
    """실패한 기대 단언을 관측값으로 재고정해도 되는지 사전 허용 목록으로만 판정한다.

    허용 목록 밖의 EQ 불일치(금액·판정·비율·상태 등)는 결과를 따라 바꾸지 않고 즉시 중단한다.
    """
    if op != "EQ" or path not in ALLOWED_MEASUREMENT_FIELDS or assertion_id not in APPROVED_MEASUREMENT_DELTA_IDS:
        raise SystemExit(
            f"UNEXPECTED_CONTRACT_DELTA: {assertion_id} op={op} path={path} "
            f"observed={obs!r} expected={exp!r}")
    if type(exp) is not int or type(obs) is not int or exp < 0 or obs < 0:
        raise SystemExit(f"INVALID_MEASUREMENT: {assertion_id} before={exp!r} after={obs!r}")
    return True


def sha_name(n):
    return hashlib.sha256(re.sub(r"\d+(?:\.\d+)?ms", "<MS>", str(n)).encode("utf-8")).hexdigest()


def load(p):
    return json.load(open(p, encoding="utf-8"))


# ────────────────────────── 1) v1 contract re-fix (10 legacy sets) ──────────────────────────
v1 = json.loads(json.dumps(V1_BASE))
deltas = []
pins = {}
for sname, cs in v1.items():
    tmpl = SET_PATHS[sname]
    for lbl in PHASES:
        d = load(os.path.join(BASE, tmpl % lbl))
        cases = {c["caseId"]: c for c in d["cases"]}
        for cid, cspec in cs["checks"].items():
            c = cases[cid]
            for k, it in enumerate(cspec["items"]):
                ch = c["checks"][k]
                det = ch.get("detail") or {}
                if sname == "r16a" and cid == "FIN-H27" and k == 4 and lbl == "post":
                    # R17-A EXT-R16-03: FIN-H27 concurrent batch check name/detail re-fixed (timer measurement section)
                    obs_keys = sorted(det.keys())
                    if it.get("detailKeys") != obs_keys or it.get("nameSha256") != sha_name(ch["name"]):
                        delta_timer = {"set": sname, "caseId": cid, "checkIndex": k, "field": "__check__",
                                       "assertionId": f"{cid}.C{k}.__check__", "operator": "CHECK_IDENTITY",
                                       "before": {"nameSha256": it.get("nameSha256"), "detailKeys": it.get("detailKeys")},
                                       "after": {"nameSha256": sha_name(ch["name"]), "detailKeys": obs_keys},
                                       "phases": PHASES,
                                       "reason": "R17-A EXT-R16-03 timer measurement section fix: request preparation separated from the measured window, wall>=max enforced; check records maxDuration and prepareDurations",
                                       "kind": "R17A_TIMER_MEASUREMENT_SECTION_FIX"}
                        deltas.append(delta_timer)
                        it["nameSha256"] = sha_name(ch["name"]); it["detailKeys"] = obs_keys
                for fi, f in enumerate(it["fields"]):
                    path, op, exp = f
                    if op == "PAIR_SHA256":
                        if lbl == "post":
                            pins[f"{sname}|{cid}|{k}|post"] = {"before": det.get("before"), "after": det.get("after"), "phase": "post"}
                        else:
                            pins[f"{sname}|{cid}|{k}|fs"] = {"before": det.get("before"), "after": det.get("after"), "phase": "fs"}
                        continue
                    t = EQ_TYPES.get(f"{sname}|{cid}|{k}|{path}") if op == "EQ_SHA256" else None
                    ok, obs, code = r17c._apply_http_operator(det, op, path, exp, eq_sha_type=t)
                    if not ok:
                        assertion_id = f"{cid}.C{k}.{path}"
                        # EXT-R17-C02: 허용된 측정 필드(searchSteps)·승인된 델타 ID·정수 형상만 자동 재고정한다.
                        allowed_expectation_refix(assertion_id, op, path, exp, obs)
                        deltas.append({
                            "set": sname, "caseId": cid, "checkIndex": k, "field": path,
                            "assertionId": assertion_id, "operator": "EQ",
                            "before": exp, "after": obs, "phases": PHASES,
                            "reason": "R17-A EXT-R16-02 cost accounting strengthened (selected-amount set lookup, candidate key canonicalization, best-update copy cost charged to the search budget): observed searchSteps increased; verdict/business values unchanged",
                            "kind": "SEARCH_STEPS_COST_ACCOUNTING_DELTA",
                        })
                        it["fields"][fi] = [path, op, obs]
# attach pins + typed sha map to the v1 contract
v1_out = {
    "schema": "d03-r17g-http-assertion-contract-v1",
    "base": "d03-r16g-http-assertion-contract-v1 (R17-C package) re-fixed to R17-G evidence",
    "sets": v1,
    "pairBaselinePins": pins,
    "eqSha256ValueTypes": EQ_TYPES,
    "httpCheckNameNormalization": {"rule": "re.sub(r'\\d+ms', '<MS>', check name) before sha256"},
}
# dedupe delta rows by assertionId (post/fs both)
seen = {}
for d in deltas:
    seen.setdefault(d["assertionId"], d)
delta_list = sorted(seen.values(), key=lambda x: (x["set"], x["caseId"], x["checkIndex"], x["field"]))

# ────────────────────────── r17a structural set (12 cases / 27 checks) ──────────────────────────
r17a_post = load(os.path.join(BASE, "results/r17a-post/r17a-verify.json"))
r17a_fs = load(os.path.join(BASE, "results/r17a-fs/r17a-verify.json"))
r17a_set = {"caseIds": [], "passedCases": [], "checks": {}, "summary": {}}
for lbl, doc in (("post", r17a_post), ("fs", r17a_fs)):
    assert [c["caseId"] for c in doc["cases"]] == [c["caseId"] for c in r17a_post["cases"]], "r17a case order differs post/fs"
for c in r17a_post["cases"]:
    cid = c["caseId"]
    r17a_set["caseIds"].append(cid)
    r17a_set["checks"][cid] = {
        "titleSha256": hashlib.sha256(c["title"].encode("utf-8")).hexdigest(),
        "items": [{"nameSha256": sha_name(ch["name"]), "passRequired": True,
                   "fieldsCheckedRequired": True, "observationRequired": True,
                   "fieldsChecked": ch.get("fieldsChecked")} for ch in c["checks"]],
    }
    if c.get("pass") is True:
        r17a_set["passedCases"].append(cid)
r17a_set["summary"] = {"total": len(r17a_set["caseIds"]), "checks": sum(len(v["items"]) for v in r17a_set["checks"].values())}
v1_out["r17aSet"] = r17a_set
json.dump(v1_out, open(os.path.join(RES, "r17g-http-assertion-contract.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ────────────────────────── 2) v2 observation contract re-fix (EXT-R16-06) ──────────────────────────
# R17-A records the full observation under check.observation (financial.fields / fieldPresence / messages /
# timing objects). We translate every R17-C v2 requirement of the same trial scenario (FIN-H21..H26) to that
# record shape, preserving operator, expected value and JSON type. Checks not re-run in the R17-A observation
# suite (FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30) are recorded as NOT_CAPTURED_IN_R17A_RECORD.
FIELD_MAP = {
    "status": "status",
    "min": "financial.fields.possibleTotalMin",
    "max": "financial.fields.feasibleMaximum",
    "maxSt": "financial.fields.feasibleMaximumStatus",
    "fc": "financial.fields.fundingComparison",
    "basis": "financial.fields.fundingComparisonBasis",
    "legacyMax": "financial.fields.relaxedUpperBound",
    "relaxedUpperBound": "financial.fields.relaxedUpperBound",
    "acc": "financial.fields.feasibleMinProof.acceptedInterpretations",
    "steps": "financial.fields.feasibleMinProof.searchSteps",
    "ar": "financial.fields.feasibleMinProof.arithmeticUnrepresentableInterpretations",
    "st": "financial.fields.feasibleMinProof.feasibleMinStatus",
    "reason": "financial.fields.feasibleMinProof.reason",
    "fState": "financial.fields.feasibilityState",
    "oState": "financial.fields.optimizationState",
    "pmr": "financial.fields.possibleMaxRatioPercent",
    "fmr": "financial.fields.feasibleMaximumRatioPercent",
    "kind": "financial.fields.possibleMaxRatioPercentKind",
    "rur": "financial.fields.relaxedUpperBoundRatioPercent",
    "maxProof.max": "financial.fields.feasibleMaximum",
    "maxProof.complete": "financial.fields.feasibleMaximumProof.maximumSearchComplete",
    "complete": "financial.fields.feasibleMaximumProof.maximumSearchComplete",
    "maxProof.iar": "financial.fields.feasibleMaximumProof.interpretationArithmeticUnrepresentable",
    "maxProof.units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "maxProof.rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "maxProof.st": "financial.fields.feasibleMaximumProof.feasibleMaximumStatus",
    "maxProof.reason": "financial.fields.feasibleMaximumProof.reason",
    "durationMs": "durationMs",
    "detailFull": "messages.detail",
    "errorFull": "messages.error",
}
REL_ARRAY_MAP = {
    "maxProof.units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "maxProof.rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "durations": "durations",
}
REL_TARGET_MAP = {
    "max": "financial.fields.feasibleMaximum",
    "maxProof.max": "financial.fields.feasibleMaximum",
    "maxProof.units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "maxProof.rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "rows": "financial.fields.feasibleMaximumProof.assignmentByRow",
    "units": "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
    "wallMs": "wallMs",
}
REL_SCALAR_MAP = {
    "fmr": "financial.fields.feasibleMaximumRatioPercent",
    "pmr": "financial.fields.possibleMaxRatioPercent",
    "rur": "financial.fields.relaxedUpperBoundRatioPercent",
}

v2 = {
    "schema": "d03-r17g-http-observation-contract-v2-refixed",
    "supersedes": "d03-r17c-http-observation-contract-v2 (r16a legacy detail keys)",
    "recordShape": "R17-A r17a suite: check.observation {status, durationMs, financial:{fields, fieldPresence}, allWarningCodes, messages:{detail, error}} + case-specialized observation objects (F16-14 shapes, F16-15 timing, F16-16 concurrent/standalone, F16-17 oracle cases)",
    "checks": {},
    "remap": {},
}
remap_stats = {"r17cRequirements": 0, "mappedToR17ARecord": 0, "notCaptured": [], "legacyScenariosNotReRun": []}
for cid, idxs in V2_BASE["checks"]["r16a"].items():
    if cid not in ("FIN-H21", "FIN-H22", "FIN-H23", "FIN-H24", "FIN-H25", "FIN-H26"):
        continue
    for idx, sp in idxs.items():
        cid_r = cid
        reqs = []
        for r in sp["requirements"]:
            remap_stats["r17cRequirements"] += 1
            f = r["field"]
            if f in FIELD_MAP:
                rr = {"field": FIELD_MAP[f], "type": r["type"], "op": r["op"], "expected": r["expected"],
                      "from": f, "condition": r["condition"]}
                if rr["op"] == "ARRAY_FIELD_SORTED_EQ":
                    rr["op"] = "ARRAY_FIELD_SORTED_EQ"; rr["expected"] = {"field": "amount", "sorted": r["expected"]}
                if f == "durationMs":
                    rr["type"] = "number"
                    if rr["op"] == "RANGE" and rr["expected"] is None:
                        rr["expected"] = {"min": 0, "max": 15000}
                reqs.append(rr)
                remap_stats["mappedToR17ARecord"] += 1
            elif f in ("maxProof.n", "n"):
                reqs.append({"field": "financial.fields.feasibleMaximumProof.selectedUnitAmounts", "type": "array",
                             "op": "LEN_EQ", "expected": r["expected"], "from": f, "condition": r["condition"]})
                remap_stats["mappedToR17ARecord"] += 1
            elif f == "fullText":
                reqs.append({"field": "messages.detail", "type": "string", "op": "FULL_TEXT_NOT_TRUNCATED",
                             "expected": True, "from": f, "condition": r["condition"]})
                remap_stats["mappedToR17ARecord"] += 1
            else:
                raise SystemExit(f"unmapped v2 requirement field {f} at {cid} {idx}")
        rels = []
        for r in sp["relations"]:
            rr = dict(r)
            if rr["op"] == "SUM_FIELD_EQ":
                rr["array"] = REL_ARRAY_MAP[rr["array"]]; rr["target"] = REL_TARGET_MAP[rr["target"]]
            elif rr["op"] == "LEN_EQ":
                rr["a"] = REL_ARRAY_MAP[rr["a"]]; rr["b"] = REL_ARRAY_MAP[rr["b"]]
            elif rr["op"] == "UNIQUE_FIELD":
                rr["array"] = REL_ARRAY_MAP[rr["array"]]
            elif rr["op"] == "REFS_IN":
                rr["array"] = REL_ARRAY_MAP[rr["array"]]; rr["targetArray"] = REL_ARRAY_MAP[rr["targetArray"]]
            elif rr["op"] in ("EQ_NUM", "MAX_LE_TARGET"):
                if rr["op"] == "EQ_NUM":
                    rr["a"] = REL_SCALAR_MAP[rr["a"]]; rr["b"] = REL_SCALAR_MAP[rr["b"]]
                else:
                    rr["array"] = REL_ARRAY_MAP[rr["array"]]; rr["target"] = REL_TARGET_MAP[rr["target"]]
            else:
                raise SystemExit(f"unmapped relation op {rr['op']}")
            rels.append(rr)
        v2["checks"].setdefault(cid_r, {})[idx] = {
            "source": "r17a", "requirements": reqs, "relations": rels,
            "r17cSource": f"r16a/{cid}/{idx}",
        }
# scenarios only present in the legacy r16a family (not re-run by R17-A's observation suite)
for cid, idxs in V2_BASE["checks"]["r16a"].items():
    for idx, sp in idxs.items():
        if cid in ("FIN-H21", "FIN-H22", "FIN-H23", "FIN-H24", "FIN-H25", "FIN-H26"):
            continue
        for r in sp["requirements"]:
            remap_stats["notCaptured"].append({"r17cCheck": f"r16a/{cid}/{idx}", "field": r["field"], "op": r["op"],
                                               "expected": r["expected"], "reason": "scenario not re-run in the R17-A observation-bearing r17a suite; legacy r16a detail does not store the observation field"})
for s in ("r16aBudget3", "r16aBudget4"):
    for cid, idxs in V2_BASE["checks"][s].items():
        for idx, sp in idxs.items():
            for r in sp["requirements"]:
                remap_stats["notCaptured"].append({"r17cCheck": f"{s}/{cid}/{idx}", "field": r["field"], "op": r["op"],
                                                   "expected": r["expected"], "reason": "scenario not re-run in the R17-A observation-bearing r17a suite; legacy r16a_budget detail does not store the observation field"})

# ── r17a-suite-specific observation requirements (the 14 checks beyond FIN-H21..H26) ──
# Each requirement is written against the actual R17-A observation record shape and the trial conditions in
# R17-A's r17a_verify.mjs (check name / scenario). Expectations are business values, not copied outputs.
def R(field, typ, op, exp=None, condition=""):
    return {"field": field, "type": typ, "op": op, "expected": exp, "condition": condition}


v2["checks"]["FIN-H25B"] = {"0": {
    "source": "r17a", "requirements": [
        R("status", "integer", "EQ", 400, "status 400"),
        R("financial.fields.feasibleMinStatus", "string", "EQ", "CONSERVATIVE_ONLY", "F16-05 fractional input cannot exclude interpretations → minimum not EXACT"),
        R("financial.fields.feasibilityState", "string", "EQ", "PROVEN_FEASIBLE"),
        R("financial.fields.optimizationState", "string", "EQ", "PARTIAL"),
        R("financial.fields.fundingComparison", "string", "EQ", "UNKNOWN"),
    ], "relations": []}}
v2["checks"]["F16-14"] = {
    "0": {"source": "r17a", "requirements": [
        R("status", "integer", "EQ", 200, "row-count maximum shape under 512KB accepted"),
        R("bytes", "integer", "RANGE", {"min": 490000, "max": 524287}, "under 512KB limit"),
        R("rows", "integer", "EQ", 5200),
        R("durationMs", "number", "RANGE", {"min": 0, "max": 15000}),
    ], "relations": []},
    "1": {"source": "r17a", "requirements": [
        R("status", "integer", "EQ", 400, "dense-candidate shape under 512KB → business rejection, not 500"),
        R("bytes", "integer", "RANGE", {"min": 490000, "max": 524287}),
        R("financial.fields.feasibleMinStatus", "string", "EQ", "CONSERVATIVE_ONLY"),
        R("financial.fields.feasibilityState", "string", "EQ", "NOT_ESTABLISHED"),
        R("financial.fields.optimizationState", "string", "EQ", "NOT_RUN"),
        R("durationMs", "number", "RANGE", {"min": 0, "max": 15000}),
    ], "relations": []},
    "2": {"source": "r17a", "requirements": [
        R("status", "integer", "EQ", 413, "over 512KB rejected with 413 PAYLOAD_TOO_LARGE, not 500"),
        R("bytes", "integer", "RANGE", {"min": 524288, "max": 2000000}),
        R("messages.error", "string", "CONTAINS", "512KB"),
        R("durationMs", "number", "RANGE", {"min": 0, "max": 15000}),
    ], "relations": []},
    "3": {"source": "r17a", "requirements": [
        R("shapes", "array", "LEN_EQ", 3, "three input shapes recorded"),
        R("shapes", "array", "ALL_ITEMS_EQ_OBJECT_FIELD", {"field": "status", "notEqual": 500}),
    ], "relations": [{"op": "NO_ITEM_FIELD_EQ", "array": "shapes", "field": "status", "value": 500,
                      "condition": "500 internal error occurrences == 0"}]},
}
v2["checks"]["F16-17"] = {"0": {
    "source": "r17a", "requirements": [
        R("cases", "array", "LEN_EQ", 6, "six funding limits MIN-1..MAX+1"),
        R("independentOracle.min", "integer", "EQ", 18000000000),
        R("independentOracle.max", "integer", "EQ", 27000000000),
        R("cases", "array", "ALL_ITEMS_TRUE_FIELD", {"field": "pass"}),
        R("cases", "array", "EACH_OBJECT_STR_FIELD", {"field": "observation.financial.fields.fundingComparisonBasis"}),
    ], "relations": [{"op": "CASES_ORACLE_MATCH", "condition": "each of the 6 cases: observed fundingComparison/fundingComparisonBasis equals the independent oracle arithmetic on (limit, min, max)"}]}}
v2["checks"]["F16-18"] = {
    "0": {"source": "r17a", "requirements": [
        R("status", "integer", "EQ", 400),
        R("financial.fields.feasibleMaximumStatus", "string", "EQ", "EXACT"),
        R("financial.fields.possibleMaxRatioPercentKind", "string", "EQ", "EXACT_FEASIBLE_MAXIMUM"),
        R("financial.fields.feasibleMaximumRatioPercent", "number", "EQ", 225),
        R("financial.fields.possibleMaxRatioPercent", "number", "EQ", 225),
        R("financial.fields.relaxedUpperBoundRatioPercent", "number", "EQ", 450),
        R("messages.detail", "string", "CONTAINS", "· 가능한 최대 비율 225.0%"),
        R("messages.detail", "string", "NOT_CONTAINS", "450.0%"),
    ], "relations": [{"op": "EQ_NUM", "a": "financial.fields.feasibleMaximumRatioPercent", "b": "financial.fields.possibleMaxRatioPercent"}]},
    "1": {"source": "r17a", "requirements": [
        R("status", "integer", "EQ", 400),
        R("financial.fields.feasibleMaximumStatus", "string", "EQ", "RELAXED_UPPER_BOUND"),
        R("financial.fields.feasibleMaximum", "null", "IS_NULL", None),
        R("financial.fields.feasibleMaximumRatioPercent", "null", "IS_NULL", None),
        R("financial.fields.possibleMaxRatioPercentKind", "string", "EQ", "RELAXED_UPPER_BOUND_ESTIMATE"),
        R("financial.fields.relaxedUpperBoundRatioPercent", "number", "EQ", 36),
        R("messages.detail", "string", "CONTAINS", "실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 36.0%"),
        R("messages.detail", "string", "REGEX_NOT_MATCH", "[·] 가능한 최대 비율"),
    ], "relations": [{"op": "EQ_NUM", "a": "financial.fields.relaxedUpperBoundRatioPercent", "b": "financial.fields.possibleMaxRatioPercent"}]},
    "2": {"source": "r17a", "requirements": [
        R("status", "integer", "EQ", 400),
        R("financial.fields.feasibleMaximumStatus", "string", "EQ", "UNCONFIRMED"),
        R("financial.fields.feasibleMaximum", "null", "IS_NULL", None),
        R("financial.fields.feasibleMaximumRatioPercent", "null", "IS_NULL", None),
        R("financial.fields.relaxedUpperBoundRatioPercent", "null", "IS_NULL", None),
        R("financial.fields.possibleMaxRatioPercentKind", "null", "IS_NULL", None),
        R("messages.detail", "string", "NOT_CONTAINS", "540.0%"),
    ], "relations": []},
}
v2["checks"]["F16-15"] = {
    "0": {"source": "r17a", "requirements": [
        R("preparedCount", "integer", "EQ", 5),
        R("prepareDurationsMs", "array", "LEN_EQ", 5),
        R("batchStartedOffsetMs", "number", "EQ", 0),
        R("wallMs", "number", "RANGE", {"min": 0, "max": 30000}),
        R("durationsMs", "array", "LEN_EQ", 5),
        R("durationsMs", "array", "ALL_ITEMS_RANGE", {"min": 0, "max": 15000}),
    ], "relations": []},
    "1": {"source": "r17a", "requirements": [
        R("maxDurationMs", "number", "EQ_NUM_ARRAY_MAX", {"array": "durationsMs"}),
        R("wallMs", "number", "RANGE", {"min": 0, "max": 30000}),
    ], "relations": [{"op": "MAX_LE_TARGET", "array": "durationsMs", "target": "wallMs", "tolerance": 1,
                      "condition": "max(durationsMs) <= wallMs + 1 (monotonic performance.now; batch wall >= max individual)"}]},
    "2": {"source": "r17a", "requirements": [
        R("serverEntered", "integer", "EQ", 5),
        R("serverMaxInFlight", "integer", "GTE", 2),
    ], "relations": []},
}
v2["checks"]["F16-16"] = {
    "0": {"source": "r17a", "requirements": [
        R("concurrent", "array", "LEN_EQ", 2),
        R("concurrent", "array", "ALL_ITEMS_EQ_OBJECT_FIELD", {"field": "status", "notEqual": 500}),
        R("concurrent", "array", "EACH_OBJECT_STR_FIELD", {"field": "financial.fields.feasibleMaximumStatus"}),
    ], "relations": [{"op": "CONCURRENT_PAIRWISE_PRESERVED", "condition": "concurrent pairwise response keeps possibleTotalMin 18e9, feasibleMaximum 27e9 EXACT, DEFINITE_EXCESS"}]},
    "1": {"source": "r17a", "requirements": [
        R("standalone", "object", "TYPE_ONLY"),
        R("concurrent", "array", "LEN_EQ", 2),
    ], "relations": [{"op": "CONCURRENT_EQUALS_STANDALONE", "condition": "business fields of the concurrent request equal the standalone request"}]},
}

# expected-shape presence requirements shared by every r17a check (the record-shape contract itself)
v2["universal"] = {"requirements": [
    {"field": "observationPresent", "type": "boolean", "op": "EQ", "expected": True, "condition": "check.observation object present"},
    {"field": "fieldsCheckedPresent", "type": "boolean", "op": "EQ", "expected": True, "condition": "check.fieldsChecked non-empty array"},
]}
v2["remap"] = remap_stats
json.dump(v2, open(os.path.join(RES, "r17g-http-observation-contract.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(remap_stats, open(os.path.join(RES, "r17g-http-observation-remap.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ────────────────────────── 3) delta disclosure vs R17-C ──────────────────────────
delta = {
    "schema": "d03-r17g-http-contract-delta-vs-r17c-v1",
    "generatedAt": __import__("datetime").datetime.now(__import__("datetime").timezone(__import__("datetime").timedelta(hours=9))).isoformat(timespec="seconds"),
    "v1Contract": {
        "baseSets": 10, "baseAssertionsVerified": "3,348 field assertions (post+fs) + keys/pass/name assertions",
        "automaticExpectationRefixPolicy": {
            "enforced": True,
            "allowedMeasurementFields": sorted(ALLOWED_MEASUREMENT_FIELDS),
            "approvedMeasurementDeltaIds": sorted(APPROVED_MEASUREMENT_DELTA_IDS),
            "rule": "EXT-R17-C02: only predeclared measurement fields (searchSteps) on predeclared assertion IDs may be re-fixed; any other EQ mismatch raises UNEXPECTED_CONTRACT_DELTA and stops contract generation",
        },
        "changedFieldAssertions": delta_list,
        "changedFieldAssertionCount": len(delta_list),
        "changedReason": "R17-A EXT-R16-02 strengthened search-cost accounting (candidate key canonicalization, deferred Set lookup, best-update copy cost, leaf/constraint scan cost). searchSteps (a measured instrumentation counter, not a verdict/business value) increased; all verdict/state/amount fields unchanged.",
        "pairBaselinePins": {"count": len(pins), "note": "PAIR_SHA256 pins are dynamic state hashes bound to this round's observed before/after hashes (each round re-pins its own observed baseline); before==after and 64-hex still enforced"},
    },
    "v2ObservationContract": {
        "supersedes": "d03-r17c-http-observation-contract-v2 (r16a family legacy detail keys)",
        "recordShapeChanged": True,
        "r17cRequirements": remap_stats["r17cRequirements"],
        "mappedToR17ARecord": remap_stats["mappedToR17ARecord"],
        "notCapturedInR17ARecord": len(remap_stats["notCaptured"]),
        "note": "R17-A records full original observations in the r17a suite under check.observation (financial.fields/fieldPresence/messages/timing). The 98 requirements of FIN-H21..H26 are re-pointed 1:1 to that record shape with the same expected values/operators/types. Scenarios that R17-A did not re-run (FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30 = 79 requirements) remain NOT CAPTURED and are disclosed, not counted as verified.",
        "addedR17aSpecificChecks": sorted(list(v2["checks"].keys())),
    },
}
json.dump(delta, open(os.path.join(RES, "r17g-http-contract-delta-vs-r17c.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(json.dumps({
    "v1DeltaAssertions": len(delta_list), "pins": len(pins), "r17aCases": r17a_set["summary"],
    "v2Checks": {k: len(v) for k, v in v2["checks"].items()},
    "v2RequirementsTotal": sum(len(sp["requirements"]) for cs in v2["checks"].values() for sp in cs.values()),
    "v2RelationsTotal": sum(len(sp["relations"]) for cs in v2["checks"].values() for sp in cs.values()),
    "remap": {k: (len(v) if isinstance(v, list) else v) for k, v in remap_stats.items()},
}, ensure_ascii=False, indent=1))
