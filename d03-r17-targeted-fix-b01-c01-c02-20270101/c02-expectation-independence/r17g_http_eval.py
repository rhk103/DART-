#!/usr/bin/env python3
"""D-03 P2-R17-G — HTTP observation contract evaluator (typed operators + relations).

Used by make_final_gate_matrix_r17g.py to independently re-judge the R17-A observation records
(check.observation) against the re-fixed v2 observation contract, and by the contract dry-run.
"""
from __future__ import annotations
import hashlib, json, re

MISSING = object()

# EXT-R17-C02 §12.2: F16-17 조달금액 ±1원 경계의 고정 독립 기준(제품 관측값으로 대체되지 않는다).
F16_17_INDEPENDENT_MIN = 18_000_000_000
F16_17_INDEPENDENT_MAX = 27_000_000_000
F16_17_FIXED_LIMITS = (17_999_999_999, 18_000_000_000, 18_000_000_001,
                       26_999_999_999, 27_000_000_000, 27_000_000_001)


def canon(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=True)


def is_num(v):
    return (type(v) is int or type(v) is float) and v == v and v not in (float("inf"), float("-inf"))


def type_ok(v, typ):
    if typ in ("integer", "null", "string", "boolean", "number", "array", "object"):
        if typ == "null":
            return v is None
        if typ == "integer":
            return type(v) is int
        if typ == "number":
            return is_num(v)
        if typ == "string":
            return type(v) is str
        if typ == "boolean":
            return type(v) is bool
        if typ == "array":
            return type(v) is list
        if typ == "object":
            return type(v) is dict
    if "|" in typ:
        return any(type_ok(v, t) for t in typ.split("|"))
    return False


def lookup(root, path):
    cur = root
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return MISSING
    return cur


def _range_ok(v, rng):
    return is_num(v) and rng["min"] <= v <= rng["max"]


def apply_op(value, spec):
    """Returns (ok, code). Strict JSON type check happens before value comparison."""
    op = spec["op"]
    typ = spec.get("type")
    exp = spec.get("expected")
    if op == "TYPE_ONLY":
        return (bool(type_ok(value, typ)), "HTTP_OBSERVATION_TYPE_MISMATCH" if not type_ok(value, typ) else None)
    if type_ok(value, typ) is False and op not in ("FULL_TEXT_NOT_TRUNCATED",):
        return False, "HTTP_OBSERVATION_TYPE_MISMATCH"
    if op == "EQ":
        ok = canon(value) == canon(exp) and (type(value) is type(exp) or (is_num(value) and is_num(exp)))
        if type(exp) is not type(value):
            if not (is_num(exp) and is_num(value)):
                ok = False
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "IS_NULL":
        ok = value is None
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "IN":
        ok = any(canon(value) == canon(x) for x in exp)
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "CONTAINS":
        ok = type(value) is str and exp in value
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "NOT_CONTAINS":
        ok = type(value) is str and exp not in value
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "REGEX_NOT_MATCH":
        ok = type(value) is str and re.search(exp, value) is None
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "RANGE":
        ok = _range_ok(value, exp)
        return ok, None if ok else "HTTP_OBSERVATION_RELATION_VIOLATION"
    if op == "GTE":
        ok = is_num(value) and value >= exp
        return ok, None if ok else "HTTP_OBSERVATION_RELATION_VIOLATION"
    if op == "LEN_EQ":
        ok = isinstance(value, (list, str)) and len(value) == exp
        return ok, None if ok else "HTTP_OBSERVATION_RELATION_VIOLATION"
    if op == "NOT_EQUAL":
        ok = canon(value) != canon(exp)
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "ALL_ITEMS_EQ":
        ok = type(value) is list and len(value) > 0 and all(canon(x) == canon(exp) for x in value)
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "ALL_ITEMS_RANGE":
        ok = type(value) is list and all(_range_ok(x, exp) for x in value)
        return ok, None if ok else "HTTP_OBSERVATION_RELATION_VIOLATION"
    if op == "MAX_LT":
        ok = type(value) is list and len(value) > 0 and all(is_num(x) for x in value) and max(value) < exp
        return ok, None if ok else "HTTP_OBSERVATION_RELATION_VIOLATION"
    if op == "ALL_ITEMS_TRUE_FIELD":
        f = exp["field"]
        ok = type(value) is list and all(lookup(x, f) is True for x in value)
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "ALL_ITEMS_EQ_OBJECT_FIELD":
        f = exp["field"]
        if "notEqual" in exp:
            ok = type(value) is list and all(lookup(x, f) != exp["notEqual"] for x in value)
        else:
            ok = type(value) is list and all(lookup(x, f) == exp["equal"] for x in value)
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "EACH_OBJECT_STR_FIELD":
        f = exp["field"] if isinstance(exp, dict) else exp
        ok = type(value) is list and all(type(lookup(x, f)) is str and lookup(x, f) not in ("", "__ABSENT__") for x in value)
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "ARRAY_FIELD_SORTED_EQ":
        f = exp["field"]; want = exp["sorted"]
        try:
            vals = sorted(lookup(x, f) for x in value)
            ok = vals == want
        except Exception:
            ok = False
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "FULL_TEXT_NOT_TRUNCATED":
        ok = type(value) is str and len(value) > 0 and not value.rstrip().endswith(("…", "...")) and "미리보기" not in value
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    if op == "ARRAY_SOME_FIELD_PREFIX":
        f, pre = exp["field"], exp["prefix"]
        ok = type(value) is list and any(type(lookup(x, f)) is str and lookup(x, f).startswith(pre) for x in value)
        return ok, None if ok else "HTTP_OBSERVATION_VALUE_MISMATCH"
    return False, "HTTP_OBSERVATION_UNSUPPORTED_OPERATOR"


def _sum_field(arr, field):
    tot = 0
    for x in arr:
        v = lookup(x, field)
        if not is_num(v):
            return None
        tot += v
    return tot


def apply_relation(obs, rel):
    """Returns (ok, detail)."""
    op = rel["op"]
    if op == "SUM_FIELD_EQ":
        arr = lookup(obs, rel["array"])
        tgt = lookup(obs, rel["target"])
        if type(arr) is not list or not is_num(tgt):
            return False, "operand missing"
        s = _sum_field(arr, rel["field"])
        return (s is not None and s == tgt), f"sum={s} target={tgt}"
    if op == "LEN_EQ":
        a = lookup(obs, rel["a"]); b = lookup(obs, rel["b"])
        ok = isinstance(a, list) and isinstance(b, list) and len(a) == len(b)
        return ok, f"len({rel['a']})={len(a) if isinstance(a, list) else None} len({rel['b']})={len(b) if isinstance(b, list) else None}"
    if op == "UNIQUE_FIELD":
        arr = lookup(obs, rel["array"])
        if type(arr) is not list:
            return False, "array missing"
        vals = [lookup(x, rel["field"]) for x in arr]
        ok = all(v is not MISSING and v is not None for v in vals) and len(set(canon(v) for v in vals)) == len(vals)
        return ok, f"n={len(vals)} unique={len(set(canon(v) for v in vals))}"
    if op == "REFS_IN":
        arr = lookup(obs, rel["array"]); tgt = lookup(obs, rel["targetArray"])
        if type(arr) is not list or type(tgt) is not list:
            return False, "operand missing"
        allowed = {canon(lookup(x, rel["targetField"])) for x in tgt}
        ok = all(canon(lookup(x, rel["field"])) in allowed for x in arr)
        return ok, f"refs={len(arr)} allowed={len(allowed)}"
    if op == "EQ_NUM":
        a = lookup(obs, rel["a"]); b = lookup(obs, rel["b"])
        ok = is_num(a) and is_num(b) and a == b
        return ok, f"{rel['a']}={a} {rel['b']}={b}"
    if op == "MAX_LE_TARGET":
        arr = lookup(obs, rel["array"]); tgt = lookup(obs, rel["target"])
        if type(arr) is not list or len(arr) == 0 or not all(is_num(x) for x in arr) or not is_num(tgt):
            return False, "operand missing"
        tol = rel.get("tolerance", 0)
        ok = max(arr) <= tgt + tol
        return ok, f"max={max(arr)} target={tgt} tol={tol}"
    if op == "NO_ITEM_FIELD_EQ":
        arr = lookup(obs, rel["array"])
        if type(arr) is not list:
            return False, "array missing"
        ok = all(lookup(x, rel["field"]) != rel["value"] for x in arr)
        return ok, f"items={len(arr)}"
    if op == "CASES_ORACLE_MATCH":
        cases = lookup(obs, "cases")
        if type(cases) is not list or len(cases) == 0:
            return False, "cases missing"
        # 고정 독립 기준 결박(EXT-R17-C02): 선언된 독립 oracle 자체가 고정값과 같아야 한다
        oracle = lookup(obs, "independentOracle")
        if not isinstance(oracle, dict):
            return False, "independentOracle missing"
        o_min = oracle.get("min"); o_max = oracle.get("max")
        if not (is_num(o_min) and o_min == F16_17_INDEPENDENT_MIN and is_num(o_max) and o_max == F16_17_INDEPENDENT_MAX):
            return False, f"independentOracle mismatch obs=({o_min},{o_max}) fixed=({F16_17_INDEPENDENT_MIN},{F16_17_INDEPENDENT_MAX})"
        # 실제 조달금액 목록은 고정 독립 최소·최대 기준 ±1원 6개와 정확히 같아야 한다
        lims = []
        for c in cases:
            lim = c.get("limit") if isinstance(c, dict) else None
            if type(lim) is not int:
                return False, "limit missing/non-integer"
            lims.append(lim)
        if len(lims) != len(F16_17_FIXED_LIMITS) or sorted(lims) != sorted(F16_17_FIXED_LIMITS):
            return False, f"limits mismatch obs={lims} fixed={list(F16_17_FIXED_LIMITS)}"
        ok = True
        for c in cases:
            lim = c.get("limit"); exp = c.get("expected") or {}
            o = c.get("observation") or {}
            f = lookup(o, "financial.fields")
            mn = lookup(o, "financial.fields.possibleTotalMin"); mx = lookup(o, "financial.fields.feasibleMaximum")
            if not (type(f) is dict and is_num(mn) and is_num(mx)):
                ok = False; break
            # 관측 최소·최대는 제품 관측이 아니라 고정 독립 기준과 정확히 같아야 한다
            if mn != F16_17_INDEPENDENT_MIN or mx != F16_17_INDEPENDENT_MAX:
                ok = False; break
            # 최종 판정 기대값도 고정 독립 기준에서 계산한다(관측 최소·최대로 재계산하지 않는다)
            if lim < F16_17_INDEPENDENT_MIN:
                want = ("DEFINITE_EXCESS", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING")
            elif lim >= F16_17_INDEPENDENT_MAX:
                want = ("WITHIN", "FEASIBLE_MAXIMUM_WITHIN_FUNDING")
            else:
                want = ("POSSIBLE_EXCESS", "FEASIBLE_RANGE_EXCEEDS_FUNDING")
            got = (f.get("fundingComparison"), f.get("fundingComparisonBasis"))
            decl = (exp.get("fundingComparison"), exp.get("fundingComparisonBasis"))
            if got != want or decl != want or c.get("pass") is not True:
                ok = False; break
        return ok, f"cases={len(cases)} fixed_min={F16_17_INDEPENDENT_MIN} fixed_max={F16_17_INDEPENDENT_MAX}"
    if op == "CONCURRENT_PAIRWISE_PRESERVED":
        conc = lookup(obs, "concurrent")
        if type(conc) is not list or len(conc) == 0:
            return False, "concurrent missing"
        ok = True
        for item in conc:
            f = lookup(item, "financial.fields")
            if not isinstance(f, dict):
                ok = False; break
            if not (f.get("possibleTotalMin") == 18000000000 and f.get("feasibleMaximum") == 27000000000
                    and f.get("feasibleMaximumStatus") == "EXACT" and f.get("fundingComparison") == "DEFINITE_EXCESS"):
                ok = False; break
        return ok, f"items={len(conc)}"
    if op == "CONCURRENT_EQUALS_STANDALONE":
        sa = lookup(obs, "standalone"); conc = lookup(obs, "concurrent")
        if not isinstance(sa, dict) or type(conc) is not list or len(conc) == 0:
            return False, "operand missing"
        sf = lookup(sa, "financial.fields")
        def biz(obs_item):
            f = lookup(obs_item, "financial.fields") or {}
            keys = ("possibleTotalMin", "possibleTotalMax", "feasibleMaximum", "feasibleMaximumStatus", "feasibleMinStatus",
                    "feasibilityState", "optimizationState", "fundingComparison", "fundingComparisonBasis",
                    "possibleMaxRatioPercent", "possibleMaxRatioPercentKind", "feasibleMaximumRatioPercent",
                    "relaxedUpperBoundRatioPercent", "conservativeLowerBound")
            return {k: f.get(k) for k in keys}
        ok = all(canon(biz(x)) == canon(biz(sa)) for x in conc)
        return ok, "business fields compared"
    return False, f"unsupported relation {op}"


def eval_check(obs, spec):
    """Returns list of (field, code, detail) violations for one check observation."""
    errs = []
    for r in spec.get("requirements", []):
        if r["op"] == "ANY_OF_OR":
            # EXT-R17-C01: 기존 계약의 OR 요구(예: feasibleMinProof.reason == AMBIGUOUS_ROW_IDENTITY
            # OR messages.error 가 DUPLICATE_ARRAY_IDENTITY 포함)를 관측 레코드에서 그대로 평가한다.
            branches = r.get("expected") or []
            matched = False
            for br in branches:
                bv = lookup(obs, br["field"])
                if bv is MISSING:
                    continue
                bok, _bcode = apply_op(bv, {"op": br["op"], "type": br.get("type", "string"), "expected": br.get("expected")})
                if bok:
                    matched = True; break
            if not matched:
                errs.append((r["field"], "HTTP_OBSERVATION_VALUE_MISMATCH", f"ANY_OF_OR no branch matched: {str(r.get('expected'))[:120]}"))
            continue
        v = lookup(obs, r["field"])
        if v is MISSING:
            errs.append((r["field"], "HTTP_OBSERVATION_FIELD_MISSING", f"missing; expected {r['op']} {str(r.get('expected'))[:60]}"))
            continue
        if r["op"] == "EQ_NUM_ARRAY_MAX":
            arr = lookup(obs, r["expected"]["array"])
            ok = is_num(v) and type(arr) is list and len(arr) > 0 and max(arr) == v
            if not ok:
                errs.append((r["field"], "HTTP_OBSERVATION_RELATION_VIOLATION", f"{v} != max({r['expected']['array']})={max(arr) if isinstance(arr,list) and arr else None}"))
            continue
        ok, code = apply_op(v, r)
        if not ok:
            errs.append((r["field"], code or "HTTP_OBSERVATION_VALUE_MISMATCH", f"obs={str(v)[:60]} exp={r['op']} {str(r.get('expected'))[:60]}"))
    for rel in spec.get("relations", []):
        ok, det = apply_relation(obs, rel)
        if not ok:
            errs.append((rel["op"], "HTTP_OBSERVATION_RELATION_VIOLATION", det))
    return errs
