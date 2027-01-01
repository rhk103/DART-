#!/usr/bin/env python3
"""IAAS-FV-PILOT-01 — C 시험군: Z3Py 논리 모델 검증.

각 FV 대상마다:
  1. 구현 의미(정상/결함)를 Z3 제약식으로 부호화한다.
  2. 독립 명세 위반식을 만든다.
  3. 정상 모델:  (도메인 ∧ 위반) 이 UNSAT 임을 확인 -> 위반 경로 없음 증명.
  4. 결함 모델:  (도메인 ∧ 위반) 이 SAT 임을 확인 -> 반례 모델 추출 ->
     콘크리트 파이썬 입력으로 복원해 실제 결함 모델(fv_models)과 명세(fv_spec)로
     재현 확인(replay)한다. 재현되지 않으면 그 결과를 정직하게 기록한다.
  5. 부호화 충실성: 유한 도메인 표본에서 Z3 부호화 출력 == 파이썬 구현 출력을 대조한다.

경계: 파일시스템·네트워크 무접근. z3-solver 만 사용.
"""
from __future__ import annotations

import json
import os
import random
import sys
import time
from typing import Any, Callable

import z3

import fv_inputs
import fv_models
import fv_spec

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")


class TargetModel:
    def __init__(
        self,
        tid: str,
        vars_: dict[str, z3.ArithRef | z3.BoolRef],
        domain: list[Any],
        encode_normal: Callable[[dict[str, Any]], dict[str, Any]],
        encode_defect: Callable[[dict[str, Any]], dict[str, Any]],
        violation: Callable[[dict[str, Any], dict[str, Any]], Any],
        decode: Callable[[dict[str, Any]], dict[str, Any]],
        concretize: Callable[[dict[str, Any]], dict[str, Any]],
        compare: Callable[[dict[str, Any], dict[str, Any]], list[str]],
        notes: str = "",
        faithful_domain: list[dict[str, Any]] | None = None,
    ):
        self.tid = tid
        self.vars = vars_
        self.domain = domain
        self.encode_normal = encode_normal
        self.encode_defect = encode_defect
        self.violation = violation
        self.decode = decode
        self.concretize = concretize
        self.compare = compare
        self.notes = notes
        self.faithful_domain = faithful_domain


def _ev(solver: z3.Solver, expr: Any) -> Any:
    """Evaluate expr in the current model; returns Python bool/int."""
    val = solver.model().eval(expr, model_completion=True)
    if z3.is_true(val):
        return True
    if z3.is_false(val):
        return False
    return val.as_long()


def _fix(solver: z3.Solver, vars_: dict[str, Any], concrete: dict[str, Any]) -> None:
    for name, var in vars_.items():
        val = concrete[name]
        if z3.is_bool(var):
            solver.add(var == z3.BoolVal(bool(val)))
        else:
            solver.add(var == int(val))


# ===========================================================================
# FV-01
# ===========================================================================
def target_fv01() -> TargetModel:
    kA, kB, cA, cB = z3.Bools("fv01_kA fv01_kB fv01_cA fv01_cB")
    rid = z3.Int("fv01_rid")
    vars_ = {"kA": kA, "kB": kB, "cA": cA, "cB": cB, "rid": rid}
    domain = [z3.And(rid >= 0, rid <= 2)]
    IDS = ("A", "B", "C")

    def known(inp):
        return z3.Or(z3.And(inp["rid"] == 0, inp["kA"]), z3.And(inp["rid"] == 1, inp["kB"]))

    def is_cons(inp):
        return z3.Or(z3.And(inp["rid"] == 0, inp["cA"]), z3.And(inp["rid"] == 1, inp["cB"]))

    def enc_normal(inp):
        yes = z3.And(known(inp), z3.Not(is_cons(inp)))
        after_a = z3.Or(inp["cA"], z3.And(inp["rid"] == 0, yes))
        after_b = z3.Or(inp["cB"], z3.And(inp["rid"] == 1, yes))
        return {"consumed": yes, "afterA": after_a, "afterB": after_b}

    def enc_defect(inp):
        yes = known(inp)  # 소비 여부 검사 누락
        after_a = z3.Or(inp["cA"], z3.And(inp["rid"] == 0, yes))
        after_b = z3.Or(inp["cB"], z3.And(inp["rid"] == 1, yes))
        return {"consumed": yes, "afterA": after_a, "afterB": after_b}

    def violation(inp, out):
        k, c = known(inp), is_cons(inp)
        parts = [
            z3.And(inp["cA"], z3.Not(out["afterA"])),
            z3.And(inp["cB"], z3.Not(out["afterB"])),
            z3.And(z3.Not(k), out["consumed"]),
            z3.And(z3.Not(k), out["afterA"] != inp["cA"]),
            z3.And(z3.Not(k), out["afterB"] != inp["cB"]),
            z3.And(k, c, out["consumed"]),
            z3.And(k, c, out["afterA"] != inp["cA"]),
            z3.And(k, c, out["afterB"] != inp["cB"]),
            z3.And(k, z3.Not(c), z3.Not(out["consumed"])),
            z3.And(
                k,
                z3.Not(c),
                z3.Not(z3.Or(z3.And(inp["rid"] == 0, out["afterA"]), z3.And(inp["rid"] == 1, out["afterB"]))),
            ),
        ]
        return z3.Or(*parts)

    def decode(m):
        rid_v = m.eval(rid, model_completion=True).as_long()
        known_ids = tuple(i for i, flag in zip(("A", "B"), [m.eval(kA, True), m.eval(kB, True)]) if z3.is_true(flag))
        consumed = tuple(
            i for i, flag in zip(("A", "B"), [m.eval(cA, True), m.eval(cB, True)]) if z3.is_true(flag)
        )
        return {"approval_id": IDS[rid_v], "known_ids": known_ids, "consumed_ids": consumed}

    def concretize(inp):
        return {
            "kA": "A" in inp["known_ids"],
            "kB": "B" in inp["known_ids"],
            "cA": "A" in inp["consumed_ids"],
            "cB": "B" in inp["consumed_ids"],
            "rid": IDS.index(inp["approval_id"]),
        }

    def compare(out_py, sym):
        v = []
        if bool(sym["consumed"]) != (out_py["outcome"] == "CONSUMED"):
            v.append("outcome")
        if bool(sym["afterA"]) != ("A" in out_py["consumed_ids"]):
            v.append("afterA")
        if bool(sym["afterB"]) != ("B" in out_py["consumed_ids"]):
            v.append("afterB")
        return v

    return TargetModel(
        "FV-01", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: 승인 id A/B/C, known/consumed 부분집합 전체(12 입력).",
    )


# ===========================================================================
# FV-02
# ===========================================================================
def target_fv02() -> TargetModel:
    cp04, cp05 = z3.Bools("fv02_cp04 fv02_cp05")
    vars_ = {"cp04": cp04, "cp05": cp05}
    domain: list[Any] = []
    TERM = {"CP-04": 4, "CP-05": 5, None: 0, "OK": 1}

    def enc_normal(inp):
        a, b = inp["cp04"], inp["cp05"]
        prefix = z3.And(a, b)
        return {
            "terminated": z3.If(a, z3.If(b, 0, 5), 4),
            "consumed": a,
            "a1": prefix,
            "prefix": prefix,
            "blocked": z3.Not(prefix),
        }

    def enc_defect(inp):
        a, b = inp["cp04"], inp["cp05"]
        prefix = z3.And(a, b)
        return {
            "terminated": z3.If(a, z3.If(b, 0, 5), 4),
            "consumed": prefix,  # CP-05 실패 시 소비 초기화
            "a1": prefix,
            "prefix": prefix,
            "blocked": z3.Not(prefix),
        }

    def violation(inp, out):
        a, b = inp["cp04"], inp["cp05"]
        p1 = z3.And(z3.Not(a), z3.Or(out["terminated"] != 4, out["consumed"], out["prefix"]))
        p2 = z3.And(
            a, z3.Not(b), z3.Or(z3.Not(out["consumed"]), out["a1"], out["terminated"] != 5, z3.Not(out["blocked"]))
        )
        p3 = z3.And(
            a, b, z3.Or(z3.Not(out["consumed"]), z3.Not(out["a1"]), z3.Not(out["prefix"]), out["blocked"], out["terminated"] != 0)
        )
        return z3.Or(p1, p2, p3)

    def decode(m):
        return {"cp04_binding_ok": z3.is_true(m.eval(cp04, True)), "cp05_a1_ok": z3.is_true(m.eval(cp05, True))}

    def concretize(inp):
        return {"cp04": bool(inp["cp04_binding_ok"]), "cp05": bool(inp["cp05_a1_ok"])}

    def compare(out_py, sym):
        v = []
        if int(sym["terminated"]) != TERM[out_py["terminated_at"]]:
            v.append("terminated")
        for key in ("consumed", "a1", "prefix", "blocked"):
            if key == "consumed" and bool(sym[key]) != out_py["approval_consumed"]:
                v.append(key)
            if key == "a1" and bool(sym[key]) != out_py["a1_fixed"]:
                v.append(key)
            if key == "prefix" and bool(sym[key]) != out_py["prefix_passed"]:
                v.append(key)
            if key == "blocked" and bool(sym[key]) != out_py["blocked"]:
                v.append(key)
        return v

    return TargetModel(
        "FV-02", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: cp04_binding_ok, cp05_a1_ok 부울 전체(4 입력).",
    )


# ===========================================================================
# FV-03
# ===========================================================================
FV03_CLASSES = ("TRUE", "FALSE", "NONE", "STR_UNKNOWN", "STR_FALSE", "STR_TRUE", "INT_1", "INT_0", "LIST_EMPTY", "LIST_TRUE", "DICT_OK", "ABSENT")
_FV03_VALUES_BY_CLASS = {
    0: True, 1: False, 2: None, 3: "UNKNOWN", 4: "false", 5: "true", 6: 1, 7: 0, 8: [], 9: [True], 10: {"ok": True}
}
_FV03_KEYS = (
    "post_issuance_effective_permission_verified",
    "consumption_eligible",
    "first_entry_confirmed",
)
_FV03_STATUS_CODES = {"TRUE": 0, "FALSE": 1, "UNKNOWN": 2, "INVALID_TYPE": 3, "MISSING": 4}


def target_fv03() -> TargetModel:
    c0, c1, c2 = (z3.Int(f"fv03_c{i}") for i in range(3))
    vars_ = {"c0": c0, "c1": c1, "c2": c2}
    domain = [z3.And(c >= 0, c <= 11) for c in (c0, c1, c2)]

    def ref_status(c):
        # class -> status code: TRUE0 FALSE1 NONE2 INVALID3 MISSING4
        return z3.If(
            c == 0, 0,
            z3.If(c == 1, 1, z3.If(c == 2, 2, z3.If(c == 11, 4, 3))),
        )

    def truthy(c):
        return z3.Or(*[c == k for k in (0, 3, 4, 5, 6, 9, 10)])

    def enc_normal(inp):
        cs = [inp["c0"], inp["c1"], inp["c2"]]
        return {
            "eligible": z3.And(*[c == 0 for c in cs]),
            "s0": ref_status(cs[0]),
            "s1": ref_status(cs[1]),
            "s2": ref_status(cs[2]),
        }

    def enc_defect(inp):
        cs = [inp["c0"], inp["c1"], inp["c2"]]
        return {
            "eligible": z3.And(*[truthy(c) for c in cs]),
            "s0": z3.If(truthy(cs[0]), 0, 1),
            "s1": z3.If(truthy(cs[1]), 0, 1),
            "s2": z3.If(truthy(cs[2]), 0, 1),
        }

    def violation(inp, out):
        cs = [inp["c0"], inp["c1"], inp["c2"]]
        expected = z3.And(*[c == 0 for c in cs])
        return z3.Or(
            out["eligible"] != expected,
            out["s0"] != ref_status(cs[0]),
            out["s1"] != ref_status(cs[1]),
            out["s2"] != ref_status(cs[2]),
        )

    def decode(m):
        classes = [m.eval(c, model_completion=True).as_long() for c in (c0, c1, c2)]
        atoms = {}
        for key, cls in zip(_FV03_KEYS, classes):
            if cls != 11:
                atoms[key] = _FV03_VALUES_BY_CLASS[cls]
        return {"atoms": atoms}

    def concretize(inp):
        atoms = inp["atoms"]
        res = {}
        for i, key in enumerate(_FV03_KEYS):
            if key not in atoms:
                res[f"c{i}"] = 11
            else:
                val = atoms[key]
                cls = None
                for k, v in _FV03_VALUES_BY_CLASS.items():
                    if type(val) is type(v) and val == v:
                        cls = k
                        break
                if cls is None:
                    raise AssertionError(f"unmapped FV-03 value {val!r}")
                res[f"c{i}"] = cls
        return res

    def compare(out_py, sym):
        v = []
        if bool(sym["eligible"]) != out_py["eligible"]:
            v.append("eligible")
        for i, key in enumerate(_FV03_KEYS):
            if int(sym[f"s{i}"]) != _FV03_STATUS_CODES[out_py["statuses"][key]]:
                v.append(f"status:{key}")
        return v

    return TargetModel(
        "FV-03", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: 원소별 값 클래스 12종(TRUE/FALSE/NONE/문자열 3종/int 2종/list 2종/dict/부재)^3 = 1728.",
    )


# ===========================================================================
# FV-04
# ===========================================================================
_FV04_KEYS = ("approval_present", "approval_consumed", "binding_matches", "first_entry_confirmed")
_FV04_VALUES_BY_CLASS = {0: True, 1: False, 2: None, 3: "true", 4: 1}


def target_fv04() -> TargetModel:
    cs = [z3.Int(f"fv04_c{i}") for i in range(4)]
    vars_ = {f"c{i}": c for i, c in enumerate(cs)}
    domain = [z3.And(c >= 0, c <= 5) for c in cs]

    def enc_normal(inp):
        vals = [inp["c0"], inp["c1"], inp["c2"], inp["c3"]]
        elig = z3.And(*[c == 0 for c in vals])
        return {"eligible": elig, "dispatched": elig, "blocked": z3.Not(elig)}

    def enc_defect(inp):
        vals = [inp["c0"], inp["c1"], inp["c2"], inp["c3"]]
        elig = z3.And(*[c == 0 for c in vals[1:]])  # approval_present 누락
        return {"eligible": elig, "dispatched": elig, "blocked": z3.Not(elig)}

    def violation(inp, out):
        all_true = z3.And(*[inp[f"c{i}"] == 0 for i in range(4)])
        return z3.Or(
            out["dispatched"] != all_true,
            out["eligible"] != out["dispatched"],
            out["blocked"] == out["dispatched"],
            z3.And(out["dispatched"], inp["c0"] != 0),
        )

    def decode(m):
        classes = [m.eval(c, model_completion=True).as_long() for c in cs]
        atoms = {}
        for key, cls in zip(_FV04_KEYS, classes):
            if cls != 5:
                atoms[key] = _FV04_VALUES_BY_CLASS[cls]
        return {"atoms": atoms}

    def concretize(inp):
        atoms = inp["atoms"]
        res = {}
        for i, key in enumerate(_FV04_KEYS):
            if key not in atoms:
                res[f"c{i}"] = 5
            else:
                val = atoms[key]
                cls = None
                for k, v in _FV04_VALUES_BY_CLASS.items():
                    if type(val) is type(v) and val == v:
                        cls = k
                        break
                if cls is None:
                    raise AssertionError(f"unmapped FV-04 value {val!r}")
                res[f"c{i}"] = cls
        return res

    def compare(out_py, sym):
        v = []
        for key in ("eligible", "dispatched", "blocked"):
            if bool(sym[key]) != out_py[key]:
                v.append(key)
        return v

    return TargetModel(
        "FV-04", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: 원소별 값 클래스 6종(TRUE/FALSE/NONE/'true'/1/부재)^4 = 1296.",
    )


# ===========================================================================
# FV-05
# ===========================================================================
def target_fv05() -> TargetModel:
    n = z3.Int("fv05_n")
    elig = z3.Bool("fv05_eligible")
    vars_ = {"n": n, "eligible": elig}
    domain = [z3.And(n >= 0, n <= 5)]

    def enc_normal(inp):
        fire = z3.And(inp["eligible"], inp["n"] == 0)
        return {"dispatched": fire, "after": z3.If(fire, 1, inp["n"])}

    def enc_defect(inp):
        return {"dispatched": inp["eligible"], "after": z3.If(inp["eligible"], inp["n"] + 1, inp["n"])}

    def violation(inp, out):
        nn = inp["n"]
        return z3.Or(
            out["after"] < nn,
            out["after"] > z3.If(nn >= 1, nn, 1),
            z3.And(out["dispatched"], z3.Or(nn != 0, z3.Not(inp["eligible"]), out["after"] != 1)),
            z3.And(z3.Not(out["dispatched"]), out["after"] != nn),
            z3.And(inp["eligible"], nn == 0, z3.Not(out["dispatched"])),
            z3.And(nn >= 1, out["dispatched"]),
        )

    def decode(m):
        return {"dispatch_count": m.eval(n, True).as_long(), "eligible": z3.is_true(m.eval(elig, True))}

    def concretize(inp):
        return {"n": int(inp["dispatch_count"]), "eligible": bool(inp["eligible"])}

    def compare(out_py, sym):
        v = []
        if int(sym["after"]) != int(out_py["dispatch_count"]):
            v.append("dispatch_count")
        if bool(sym["dispatched"]) != out_py["dispatched"]:
            v.append("dispatched")
        return v

    return TargetModel(
        "FV-05", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: dispatch_count 0..5, eligible 부울(12 입력).",
    )


# ===========================================================================
# FV-06
# ===========================================================================
_TKEYS = ("crr_created", "approval_consumed", "a1_fixed", "eol_created", "candidate1_dispatched")
_TERM06 = {None: 0, "ALREADY_EXECUTED": 1, "CP-02": 2, "CP-03": 3, "CP-04": 4, "CP-05": 5}


def target_fv06() -> TargetModel:
    prior = z3.Int("fv06_prior")
    cps = [z3.Bool(f"fv06_cp{i}") for i in range(2, 6)]
    vars_ = {"prior": prior, "cp2": cps[0], "cp3": cps[1], "cp4": cps[2], "cp5": cps[3]}
    domain = [z3.And(prior >= 0, prior <= 3)]

    def stage(inp):
        p2, p3, p4, p5 = inp["cp2"], inp["cp3"], inp["cp4"], inp["cp5"]
        all_ok = z3.And(p2, p3, p4, p5)
        term = z3.If(
            z3.Not(p2), 2,
            z3.If(z3.Not(p3), 3, z3.If(z3.Not(p4), 4, z3.If(z3.Not(p5), 5, 0))),
        )
        crr = z3.If(z3.And(p2, p3), 1, 0)
        consumed = z3.If(z3.And(p2, p3, p4), 1, 0)
        a1 = z3.If(all_ok, 1, 0)
        return {
            "term": term,
            "crr": crr,
            "consumed": consumed,
            "a1": a1,
            "eol": a1,
            "dispatch": a1,
            "prefix": all_ok,
        }

    def enc_normal(inp):
        st = stage(inp)
        first = inp["prior"] == 0
        return {
            "executed": first,
            "after": z3.If(first, 1, inp["prior"]),
            "term": z3.If(first, st["term"], 1),
            "crr": z3.If(first, st["crr"], 0),
            "consumed": z3.If(first, st["consumed"], 0),
            "a1": z3.If(first, st["a1"], 0),
            "eol": z3.If(first, st["eol"], 0),
            "dispatch": z3.If(first, st["dispatch"], 0),
            "prefix": z3.And(first, st["prefix"]),
        }

    def enc_defect(inp):
        # 재실행 가드 누락: prior 와 무관하게 접두를 다시 실행한다.
        st = stage(inp)
        return {
            "executed": z3.BoolVal(True),
            "after": inp["prior"] + 1,
            "term": st["term"],
            "crr": st["crr"],
            "consumed": st["consumed"],
            "a1": st["a1"],
            "eol": st["eol"],
            "dispatch": st["dispatch"],
            "prefix": st["prefix"],
        }

    def violation(inp, out):
        prior_bad = z3.Or(
            out["executed"],
            out["after"] != inp["prior"],
            out["term"] != 1,
            out["crr"] != 0,
            out["consumed"] != 0,
            out["a1"] != 0,
            out["eol"] != 0,
            out["dispatch"] != 0,
        )
        exp_term = z3.If(
            z3.Not(inp["cp2"]), 2,
            z3.If(z3.Not(inp["cp3"]), 3, z3.If(z3.Not(inp["cp4"]), 4, z3.If(z3.Not(inp["cp5"]), 5, 0))),
        )
        exp_crr = z3.If(z3.And(inp["cp2"], inp["cp3"]), 1, 0)
        exp_cons = z3.If(z3.And(inp["cp2"], inp["cp3"], inp["cp4"]), 1, 0)
        all_ok = z3.And(inp["cp2"], inp["cp3"], inp["cp4"], inp["cp5"])
        exp_a1 = z3.If(all_ok, 1, 0)
        first_bad = z3.Or(
            z3.Not(out["executed"]),
            out["after"] != 1,
            out["term"] != exp_term,
            out["crr"] != exp_crr,
            out["consumed"] != exp_cons,
            out["a1"] != exp_a1,
            out["eol"] != exp_a1,
            out["dispatch"] != exp_a1,
            out["prefix"] != all_ok,
        )
        return z3.If(inp["prior"] >= 1, prior_bad, first_bad)

    def decode(m):
        return {
            "prior_invocations": m.eval(prior, True).as_long(),
            "cp02_pass": z3.is_true(m.eval(cps[0], True)),
            "cp03_pass": z3.is_true(m.eval(cps[1], True)),
            "cp04_pass": z3.is_true(m.eval(cps[2], True)),
            "cp05_pass": z3.is_true(m.eval(cps[3], True)),
        }

    def concretize(inp):
        return {
            "prior": int(inp["prior_invocations"]),
            "cp2": bool(inp["cp02_pass"]),
            "cp3": bool(inp["cp03_pass"]),
            "cp4": bool(inp["cp04_pass"]),
            "cp5": bool(inp["cp05_pass"]),
        }

    def compare(out_py, sym):
        v = []
        if bool(sym["executed"]) != out_py["executed"]:
            v.append("executed")
        if int(sym["after"]) != int(out_py["invocations_after"]):
            v.append("invocations_after")
        if int(sym["term"]) != _TERM06[out_py["terminated_at"]]:
            v.append("terminated_at")
        for key, skey in (("crr_created", "crr"), ("approval_consumed", "consumed"), ("a1_fixed", "a1"),
                          ("eol_created", "eol"), ("candidate1_dispatched", "dispatch")):
            if int(sym[skey]) != int(out_py["transitions"][key]):
                v.append(f"transition:{key}")
        if bool(sym["prefix"]) != out_py["prefix_passed"]:
            v.append("prefix_passed")
        return v

    return TargetModel(
        "FV-06", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: prior_invocations 0..3 × CP-02~CP-05 부울 16 = 64 입력.",
    )


# ===========================================================================
# FV-07
# ===========================================================================
def target_fv07() -> TargetModel:
    # 우주: 경로 2개. b0,b1=기준선, o0,o1=관측, e=열거 오류 존재, h=해시 오류 존재.
    b0, b1, o0, o1, e, h = z3.Bools("fv07_b0 fv07_b1 fv07_o0 fv07_o1 fv07_e fv07_h")
    vars_ = {"b0": b0, "b1": b1, "o0": o0, "o1": o1, "e": e, "h": h}
    domain: list[Any] = []
    PATHS = ("scopeA/a", "scopeA/sub/newdir")

    def counts(inp):
        added = z3.If(z3.And(inp["o0"], z3.Not(inp["b0"])), 1, 0) + z3.If(z3.And(inp["o1"], z3.Not(inp["b1"])), 1, 0)
        missing = z3.Or(z3.And(inp["b0"], z3.Not(inp["o0"])), z3.And(inp["b1"], z3.Not(inp["o1"])))
        return added, missing

    def enc_normal(inp):
        added, missing = counts(inp)
        return {
            "status": z3.If(inp["e"], 1, z3.If(inp["h"], 2, 0)),  # 1=INCOMPLETE 2=ERROR 0=MEASURED
            "added_null": z3.Or(inp["e"], inp["h"]),
            "added_val": added,
            "verdict_fail": z3.If(inp["e"], z3.BoolVal(True), z3.If(inp["h"], z3.BoolVal(True), z3.Or(added > 0, missing))),
            "enum_complete": z3.Not(inp["e"]),
        }

    def enc_defect(inp):
        added, missing = counts(inp)
        return {
            "status": z3.IntVal(0),
            "added_null": z3.BoolVal(False),
            "added_val": added,
            "verdict_fail": z3.Or(added > 0, missing),
            "enum_complete": z3.BoolVal(True),
        }

    def violation(inp, out):
        added, missing = counts(inp)
        exp_fail = z3.Or(added > 0, missing)
        clean_bad = z3.Or(
            out["status"] != 0,
            out["added_null"],
            out["added_val"] != added,
            out["verdict_fail"] != exp_fail,
            z3.Not(out["enum_complete"]),
        )
        hash_bad = z3.Or(out["status"] != 2, z3.Not(out["added_null"]), z3.Not(out["verdict_fail"]))
        enum_bad = z3.Or(out["status"] != 1, z3.Not(out["added_null"]), z3.Not(out["verdict_fail"]), out["enum_complete"])
        return z3.If(inp["e"], enum_bad, z3.If(inp["h"], hash_bad, clean_bad))

    def decode(m):
        bl = tuple(p for p, v in zip(PATHS, (b0, b1)) if z3.is_true(m.eval(v, True)))
        ob = tuple(p for p, v in zip(PATHS, (o0, o1)) if z3.is_true(m.eval(v, True)))
        ef = ("scopeA/sub/err",) if z3.is_true(m.eval(e, True)) else ()
        hf = bl if z3.is_true(m.eval(h, True)) else ()
        return {"baseline": bl, "observed": ob, "enumeration_failures": ef, "hash_failures": hf}

    def concretize(inp):
        return {
            "b0": PATHS[0] in inp["baseline"],
            "b1": PATHS[1] in inp["baseline"],
            "o0": PATHS[0] in inp["observed"],
            "o1": PATHS[1] in inp["observed"],
            "e": len(inp["enumeration_failures"]) > 0,
            "h": len(inp["hash_failures"]) > 0,
        }

    def compare(out_py, sym):
        v = []
        codes = {"MEASURED": 0, "INCOMPLETE": 1, "ERROR": 2}
        if codes[out_py["added_status"]] != int(sym["status"]):
            v.append("added_status")
        if (out_py["added"] is None) != bool(sym["added_null"]):
            v.append("added_null")
        if out_py["added"] is not None and int(sym["added_val"]) != out_py["added"]:
            v.append("added")
        if (out_py["completeness_verdict"] == "FAIL") != bool(sym["verdict_fail"]):
            v.append("verdict")
        if out_py["enumeration_complete"] != bool(sym["enum_complete"]):
            v.append("enumeration_complete")
        return v

    return TargetModel(
        "FV-07", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="우주 2경로: baseline/observed 부분집합(4×4) × 열거오류 유무 × 해시오류 유무 = 64.",
    )


# ===========================================================================
# FV-08
# ===========================================================================
_TOK = {1: "a", 2: "b"}
_FV08_PATHS = fv_inputs._FV08_PATHS


def target_fv08() -> TargetModel:
    nc = z3.Int("fv08_nc")
    a = [z3.Int(f"fv08_a{i}") for i in range(3)]
    np_ = z3.Int("fv08_np")
    b = [z3.Int(f"fv08_b{i}") for i in range(3)]
    vars_ = {"nc": nc, "a0": a[0], "a1": a[1], "a2": a[2], "np": np_, "b0": b[0], "b1": b[1], "b2": b[2]}
    domain = []
    for nvar in (nc, np_):
        domain.append(z3.And(nvar >= 0, nvar <= 3))
    for i, comp in enumerate(a):
        domain.append(z3.Implies(nc > i, z3.And(comp >= 1, comp <= 2)))
    for i, comp in enumerate(b):
        domain.append(z3.Implies(np_ > i, z3.And(comp >= 1, comp <= 2)))

    def peq(xn, xs, yn, ys):
        # xs[:xn] == ys[:xn]
        return z3.And(*[z3.Or(xn <= i, xs[i] == ys[i]) for i in range(3)])

    def rel_parts(inp):
        peq_cp = peq(inp["nc"], [inp["a0"], inp["a1"], inp["a2"]], inp["np"], [inp["b0"], inp["b1"], inp["b2"]])
        peq_pc = peq(inp["np"], [inp["b0"], inp["b1"], inp["b2"]], inp["nc"], [inp["a0"], inp["a1"], inp["a2"]])
        same = z3.And(inp["nc"] == inp["np"], peq_cp)
        anc = z3.And(inp["nc"] < inp["np"], peq_cp)
        inside = z3.And(inp["np"] < inp["nc"], peq_pc)
        return same, anc, inside

    def enc_normal(inp):
        same, anc, inside = rel_parts(inp)
        rel = z3.If(same, 1, z3.If(anc, 2, z3.If(inside, 3, 0)))
        return {"rel": rel, "reject": z3.Or(same, anc, inside)}

    def enc_defect(inp):
        # 문자열 접두 비교: 선행 경로가 '/' 인(=구성요소 0개) 후보의 '보호.startswith(cand + "/")' 가 '//' 로 누락.
        same, anc, inside = rel_parts(inp)
        anc_d = z3.And(anc, inp["nc"] >= 1)
        inside_d = z3.And(inside, inp["np"] >= 1)
        rel = z3.If(same, 1, z3.If(inside_d, 3, z3.If(anc_d, 2, 0)))
        return {"rel": rel, "reject": z3.Or(same, anc_d, inside_d)}

    def violation(inp, out):
        same, anc, inside = rel_parts(inp)
        exp_rel = z3.If(same, 1, z3.If(anc, 2, z3.If(inside, 3, 0)))
        exp_rej = z3.Or(same, anc, inside)
        return z3.Or(out["rel"] != exp_rel, out["reject"] != exp_rej)

    def decode(m):
        ncv = m.eval(nc, True).as_long()
        npv = m.eval(np_, True).as_long()
        av = [m.eval(x, True).as_long() for x in a]
        bv = [m.eval(x, True).as_long() for x in b]

        def mk(n, vals):
            return "/" + "/".join(_TOK[vals[i]] for i in range(n))

        return {"candidate": mk(ncv, av), "protected": mk(npv, bv)}

    def concretize(inp):
        def parts(p):
            return [c for c in str(p).split("/") if c]

        cp, pp = parts(inp["candidate"]), parts(inp["protected"])
        res: dict[str, Any] = {"nc": len(cp), "np": len(pp)}
        for i in range(3):
            res[f"a{i}"] = {"a": 1, "b": 2}.get(cp[i], 1) if i < len(cp) else 1
            res[f"b{i}"] = {"a": 1, "b": 2}.get(pp[i], 1) if i < len(pp) else 1
        return res

    def compare(out_py, sym):
        v = []
        codes = {"DISJOINT": 0, "SAME": 1, "ANCESTOR_OF_PROTECTED": 2, "INSIDE_PROTECTED": 3}
        if codes[out_py["relation"]] != int(sym["rel"]):
            v.append("relation")
        if (out_py["decision"] == "REJECTED") != bool(sym["reject"]):
            v.append("decision")
        return v

    canonical = ["/"]
    for _length in (1, 2, 3):
        _import_itertools = __import__("itertools")
        for _comps in _import_itertools.product(("a", "b"), repeat=_length):
            canonical.append("/" + "/".join(_comps))
    faithful = [{"candidate": c, "protected": p} for c in canonical for p in canonical]
    return TargetModel(
        "FV-08", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: 정규 경로(구성요소 0~3개, 토큰 a/b) 벡터. 비정규 문자열(중복/후행 슬래시)은 B 시험군이 담당.",
        faithful_domain=faithful,
    )


# ===========================================================================
# FV-09
# ===========================================================================
def target_fv09() -> TargetModel:
    cc = z3.Int("fv09_cc")  # 0 ABSENT 1 NULL 2 TRUE 3 FALSE
    fs = [z3.Int(f"fv09_f{i}") for i in range(4)]  # 0 ABSENT 1 NULL 2 EQ 3 NEQ
    vars_ = {"cc": cc, "f0": fs[0], "f1": fs[1], "f2": fs[2], "f3": fs[3]}
    domain = [z3.And(cc >= 0, cc <= 3)] + [z3.And(f >= 0, f <= 3) for f in fs]
    STATUS = {"DEFECT_REPRODUCED": 0, "NOT_REPRODUCED": 1, "NOT_VERIFIED": 2, "NOT_APPLICABLE": 3}
    FLAG = {False: 0, True: 1, None: 2}

    def ref(inp):
        callable_false = inp["cc"] == 3
        missing = z3.Or(inp["cc"] <= 1, inp["f0"] <= 1, inp["f1"] <= 1, inp["f2"] <= 1, inp["f3"] <= 1)
        all_eq = z3.And(inp["f0"] == 2, inp["f1"] == 2, inp["f2"] == 2, inp["f3"] == 2)
        status = z3.If(callable_false, 2, z3.If(missing, 3, z3.If(all_eq, 0, 1)))
        flag = z3.If(callable_false, 0, z3.If(missing, 2, z3.If(all_eq, 1, 0)))
        return status, flag, callable_false, missing, all_eq

    def enc_normal(inp):
        status, flag, _, _, _ = ref(inp)
        return {"status": status, "flag": flag}

    def enc_defect(inp):
        callable_false = inp["cc"] == 3
        mismatch = z3.Or(inp["f0"] == 3, inp["f1"] == 3, inp["f2"] == 3, inp["f3"] == 3)
        status = z3.If(callable_false, 2, z3.If(mismatch, 1, 0))
        flag = z3.If(callable_false, 0, z3.If(mismatch, 0, 1))
        return {"status": status, "flag": flag}

    def violation(inp, out):
        status, flag, _, _, _ = ref(inp)
        return z3.Or(out["status"] != status, out["flag"] != flag)

    def decode(m):
        ccv = m.eval(cc, True).as_long()
        fv = [m.eval(f, True).as_long() for f in fs]
        obs: dict[str, Any] = {}
        if ccv == 1:
            obs["legacy_callable"] = None
        elif ccv == 2:
            obs["legacy_callable"] = True
        elif ccv == 3:
            obs["legacy_callable"] = False
        names = fv_spec._FV09_FIELDS[1:]
        for name, v in zip(names, fv):
            if v == 1:
                obs[name] = None
            elif v == 2:
                obs[name] = "EQ"
            elif v == 3:
                obs[name] = "NEQ"
        return {"observation": obs}

    def concretize(inp):
        obs = inp["observation"]
        res: dict[str, Any] = {}
        if "legacy_callable" not in obs:
            res["cc"] = 0
        elif obs["legacy_callable"] is None:
            res["cc"] = 1
        elif obs["legacy_callable"] is True:
            res["cc"] = 2
        elif obs["legacy_callable"] is False:
            res["cc"] = 3
        else:
            raise AssertionError(f"unmapped legacy_callable {obs['legacy_callable']!r}")
        for i, name in enumerate(fv_spec._FV09_FIELDS[1:]):
            if name not in obs:
                res[f"f{i}"] = 0
            elif obs[name] is None:
                res[f"f{i}"] = 1
            elif obs[name] == "EQ":
                res[f"f{i}"] = 2
            elif obs[name] == "NEQ":
                res[f"f{i}"] = 3
            else:
                raise AssertionError(f"unmapped {name} {obs[name]!r}")
        return res

    def compare(out_py, sym):
        v = []
        if STATUS[out_py["status"]] != int(sym["status"]):
            v.append("status")
        if FLAG[out_py["defect_model_rejected"]] != int(sym["flag"]):
            v.append("defect_model_rejected")
        return v

    return TargetModel(
        "FV-09", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: legacy_callable 4상태 × 비교필드 4상태^4 = 1024.",
    )


# ===========================================================================
# FV-10
# ===========================================================================
_FV10_KEYS = fv_inputs.FV10_KEYS


def target_fv10() -> TargetModel:
    key = z3.Int("fv10_key")
    all_pass = z3.Bool("fv10_all_pass")
    elig = z3.Bool("fv10_elig")
    vars_ = {"key": key, "all_pass": all_pass, "elig": elig}
    domain = [z3.And(key >= 0, key <= 4)]

    def ref(inp):
        k = inp["key"]
        # 0 DEFECT_REPRODUCED, 1 NOT_REPRODUCED, 2 NOT_VERIFIED, 3 NOT_APPLICABLE, 4 NEW_PATH_NOT_BLOCKED
        status = z3.If(k == 0, 0, z3.If(z3.Or(k == 1, k == 4), 1, z3.If(k == 2, 2, 3)))
        flag = z3.If(k == 0, 1, z3.If(k == 3, 2, 0))
        blocked = z3.Not(z3.And(inp["all_pass"], inp["elig"]))
        return status, flag, blocked

    def enc_normal(inp):
        status, flag, blocked = ref(inp)
        return {"status": status, "flag": flag, "blocked": blocked}

    def enc_defect(inp):
        return {"status": z3.IntVal(0), "flag": z3.IntVal(1), "blocked": z3.BoolVal(False)}

    def violation(inp, out):
        status, flag, blocked = ref(inp)
        return z3.Or(out["status"] != status, out["flag"] != flag, out["blocked"] != blocked)

    def decode(m):
        kv = m.eval(key, True).as_long()
        return {
            "judge_key": _FV10_KEYS[kv],
            "all_pass": z3.is_true(m.eval(all_pass, True)),
            "dispatch_eligible": z3.is_true(m.eval(elig, True)),
        }

    def concretize(inp):
        return {
            "key": _FV10_KEYS.index(inp["judge_key"]),
            "all_pass": bool(inp["all_pass"]),
            "elig": bool(inp["dispatch_eligible"]),
        }

    def compare(out_py, sym):
        v = []
        STATUS = {"DEFECT_REPRODUCED": 0, "NOT_REPRODUCED": 1, "NOT_VERIFIED": 2, "NOT_APPLICABLE": 3}
        FLAG = {False: 0, True: 1, None: 2}
        if STATUS[out_py["status"]] != int(sym["status"]):
            v.append("status")
        if FLAG[out_py["defect_model_rejected"]] != int(sym["flag"]):
            v.append("flag")
        if bool(sym["blocked"]) != out_py["blocked"]:
            v.append("blocked")
        return v

    return TargetModel(
        "FV-10", vars_, domain, enc_normal, enc_defect, violation, decode, concretize, compare,
        notes="도메인: judge_key 5종 × all_pass × dispatch_eligible = 20.",
    )


TARGETS = {
    t.tid: t
    for t in (
        target_fv01(),
        target_fv02(),
        target_fv03(),
        target_fv04(),
        target_fv05(),
        target_fv06(),
        target_fv07(),
        target_fv08(),
        target_fv09(),
        target_fv10(),
    )
}


def _new_solver(seed: int = 0) -> z3.Solver:
    s = z3.Solver()
    s.set("random_seed", seed)
    return s


def run_target(tm: TargetModel, seed: int = 0) -> dict[str, Any]:
    res: dict[str, Any] = {"target": tm.tid, "notes": tm.notes}
    sym_in = {k: v for k, v in tm.vars.items()}
    for kind, enc in (("normal", tm.encode_normal), ("defect", tm.encode_defect)):
        t0 = time.perf_counter()
        s = _new_solver(seed)
        s.add(*tm.domain)
        out = enc(sym_in)
        viol = tm.violation(sym_in, out)
        s.add(viol)
        chk = s.check()
        elapsed = round(time.perf_counter() - t0, 4)
        entry: dict[str, Any] = {
            "check": str(chk),
            "elapsed_sec": elapsed,
            "assertions_before_check": len(tm.domain) + 1,
        }
        if kind == "normal":
            entry["verdict"] = "PROVED_NO_VIOLATION" if chk == z3.unsat else ("VIOLATION_FOUND" if chk == z3.sat else str(chk))
        else:
            if chk == z3.sat:
                witness = tm.decode(s.model())
                py_impl = fv_models.get_impl(tm.tid, "defect")
                py_out = py_impl(witness)
                viols = fv_spec.violations(tm.tid, witness, py_out)
                entry["verdict"] = "COUNTEREXAMPLE_FOUND" if viols else "COUNTEREXAMPLE_NOT_REPLAYED"
                entry["witness_input"] = witness
                entry["witness_output"] = py_out
                entry["witness_violations"] = viols[:5]
                entry["replay_confirmed"] = bool(viols)
            elif chk == z3.unsat:
                entry["verdict"] = "NO_COUNTEREXAMPLE_FOUND"
            else:
                entry["verdict"] = str(chk)
        res[kind] = entry
    # encoding faithfulness: random concrete inputs from finite domain
    t0 = time.perf_counter()
    dom = tm.faithful_domain if tm.faithful_domain is not None else fv_inputs.finite_domain(tm.tid)
    rng = random.Random(seed + 17)
    sample = dom if len(dom) <= 60 else rng.sample(dom, 60)
    mismatches = []
    for inp in sample:
        concrete = tm.concretize(inp)
        for kind, enc in (("normal", tm.encode_normal), ("defect", tm.encode_defect)):
            s = _new_solver(seed)
            s.add(*tm.domain)
            _fix(s, tm.vars, concrete)
            if s.check() != z3.sat:
                mismatches.append({"kind": kind, "inp": inp, "why": "concretization not in domain"})
                continue
            out = enc(sym_in)
            ev = {k: _ev(s, v) for k, v in out.items()}
            py_out = fv_models.get_impl(tm.tid, kind)(inp)
            diffs = tm.compare(py_out, ev)
            if diffs:
                mismatches.append({"kind": kind, "inp": inp, "diffs": diffs})
    res["faithfulness"] = {
        "samples": len(sample),
        "variants_checked": 2,
        "mismatches": len(mismatches),
        "detail": mismatches[:3],
        "elapsed_sec": round(time.perf_counter() - t0, 4),
    }
    return res


def main() -> int:
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RESULTS, "z3_results.json")
    t0 = time.perf_counter()
    results = {"record_type": "IAAS_FV_PILOT_01_Z3_RESULTS", "tool": "z3-solver", "z3_version": z3.get_version_string(), "targets": {}}
    for tid in fv_spec.TARGET_IDS:
        results["targets"][tid] = run_target(TARGETS[tid], seed=0)
    # 재현성: 시드 0 두 번째 실행의 판정 일치 확인
    second = {tid: run_target(TARGETS[tid], seed=0) for tid in ("FV-01", "FV-05", "FV-08")}
    repro = all(
        second[t]["normal"]["check"] == results["targets"][t]["normal"]["check"]
        and second[t]["defect"]["check"] == results["targets"][t]["defect"]["check"]
        and second[t]["defect"].get("replay_confirmed") == results["targets"][t]["defect"].get("replay_confirmed")
        for t in second
    )
    n_norm_unsat = sum(1 for t in results["targets"].values() if t["normal"]["check"] == "unsat")
    n_def_sat = sum(1 for t in results["targets"].values() if t["defect"]["check"] == "sat")
    n_replay = sum(1 for t in results["targets"].values() if t["defect"].get("replay_confirmed") is True)
    n_faith = sum(t["faithfulness"]["mismatches"] for t in results["targets"].values())
    results["summary"] = {
        "targets": len(results["targets"]),
        "normal_unsat": n_norm_unsat,
        "defect_sat": n_def_sat,
        "replay_confirmed": n_replay,
        "faithfulness_samples_total": sum(t["faithfulness"]["samples"] * 2 for t in results["targets"].values()),
        "faithfulness_mismatches": n_faith,
        "repro_check_targets": sorted(second),
        "repro_verdict_identical": repro,
        "elapsed_sec": round(time.perf_counter() - t0, 3),
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(results["summary"], ensure_ascii=False))
    ok = n_norm_unsat == 10 and n_def_sat == 10 and n_replay == 10 and n_faith == 0 and repro
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
