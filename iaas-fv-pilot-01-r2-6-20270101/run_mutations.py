#!/usr/bin/env python3
"""IAAS-FV-PILOT-01 — D 시험군: 변이 테스트(Mutation Testing).

정상 모델(fv_models.py 의 *_normal 구현)에 독립 변이 연산자를 1개씩 주입한 변이 모듈을
만들고, 각 변이체를 다음 검출기로 평가한다.

  A      : 기존 사례 기반 단위 테스트 (test_baseline_unit.py)
  B      : Hypothesis 속성·상태 전이 시험 (test_hypothesis.py)
  ORACLE : 유한 도메인 전수 오라클 (Z3 모델과 같은 명세 fv_spec 을 유한 입력 전체에서 검사;
           C(Z3) 의 결정 절차를 유한 도메인에서 코드에 직접 적용한 것)

또한 변이체의 유한 도메인 전체 행동을 정상 모델과 대조해 "동등 변이(유한 도메인에서 행동 동일)"를
구분한다. Z3 자체는 별도 부호화 모델을 검증하므로 변이된 파이썬 소스에 직접 적용되지 않는다
(verify_z3.py 담당). 이 구분을 결과에 명시한다.

산출: results/mutations.json
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.environ.get("FV_RESULTS_DIR") or os.path.join(HERE, "results")
MODELS_PATH = os.path.join(HERE, "fv_models.py")

sys.path.insert(0, HERE)
import fv_inputs  # noqa: E402
import fv_models  # noqa: E402
import fv_spec  # noqa: E402

TARGET_FUNCS = {
    "FV-01": ["fv01_consume_normal"],
    "FV-02": ["fv02_prefix_normal"],
    "FV-03": ["fv03_eligibility_normal"],
    "FV-04": ["fv04_dispatch_normal"],
    "FV-05": ["fv05_dispatch_once_normal"],
    "FV-06": ["fv06_prefix_normal"],
    "FV-07": ["fv07_preservation_normal"],
    "FV-08": ["fv08_path_normal", "path_relation"],
    "FV-09": ["fv09_judge_normal"],
    "FV-10": ["fv10_record_normal"],
}

OPERATORS = [
    "ROR_EQ_NEQ",
    "ROR_NEQ_EQ",
    "ROR_LT_LE",
    "ROR_GT_GE",
    "ROR_GE_LT",
    "ROR_IN_NOTIN",
    "ROR_IS_TRUE_FALSE",
    "ROR_ISNOT_TRUE",
    "LCR_AND_OR",
    "LCR_NOT_REMOVE",
    "CONST_TRUE_FALSE",
    "CONST_FALSE_TRUE",
    "ASR_ADD_SUB",
    "RVR_RETURN_CONST",
    "SIR_DELETE_ASSIGN",
    "BCR_IF_TRUE",
    "BCR_IF_FALSE",
]

OP_DESCRIPTIONS = {
    "ROR_EQ_NEQ": "관계연산자: == -> !=",
    "ROR_NEQ_EQ": "관계연산자: != -> ==",
    "ROR_LT_LE": "관계연산자: < -> <=",
    "ROR_GT_GE": "관계연산자: > -> >=",
    "ROR_GE_LT": "관계연산자: >= -> <",
    "ROR_IN_NOTIN": "관계연산자: in <-> not in",
    "ROR_IS_TRUE_FALSE": "관계연산자: x is True -> x is False",
    "ROR_ISNOT_TRUE": "관계연산자: x is not True -> x is True",
    "LCR_AND_OR": "논리연산자: and -> or",
    "LCR_NOT_REMOVE": "논리연산자: not x -> x",
    "CONST_TRUE_FALSE": "상수: True -> False",
    "CONST_FALSE_TRUE": "상수: False -> True",
    "ASR_ADD_SUB": "산술연산자: + -> -",
    "RVR_RETURN_CONST": "반환 리터럴 치환: True<->False, 1<->0 (return 식 내부)",
    "SIR_DELETE_ASSIGN": "문장 삭제: 대입문 -> pass",
    "BCR_IF_TRUE": "분기 조건 치환: if cond -> if True",
    "BCR_IF_FALSE": "분기 조건 치환: if cond -> if False",
}


class Discovery(ast.NodeTransformer):
    def __init__(self, predicate: Callable[[ast.AST], bool]):
        self.predicate = predicate
        self.sites: list[ast.AST] = []

    def visit(self, node):
        if isinstance(node, ast.AST) and self.predicate(node):
            self.sites.append(node)
        return self.generic_visit(node)


class Apply(ast.NodeTransformer):
    def __init__(self, predicate: Callable[[ast.AST], bool], apply_fn: Callable[[ast.AST], ast.AST], target: int):
        self.predicate = predicate
        self.apply_fn = apply_fn
        self.target = target
        self.count = 0

    def visit(self, node):
        if isinstance(node, ast.AST) and self.predicate(node):
            if self.count == self.target:
                self.count += 1
                return self.apply_fn(node)
            self.count += 1
        return self.generic_visit(node)


def _is_bool_const(node: ast.AST, value: bool) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, bool) and node.value is value


def _is_int_const(node: ast.AST, value: int) -> bool:
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value == value


def _return_const_ids(func: ast.FunctionDef) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(func):
        if isinstance(node, ast.Return) and node.value is not None:
            for sub in ast.walk(node.value):
                if isinstance(sub, ast.Constant) and (
                    isinstance(sub.value, bool) or (type(sub.value) is int and sub.value in (0, 1))
                ):
                    ids.add(id(sub))
    return ids


def make_operator_specs(func: ast.FunctionDef) -> dict[str, tuple[Callable[[ast.AST], bool], Callable[[ast.AST], ast.AST]]]:
    ret_ids = _return_const_ids(func)

    def cmp1(n: ast.AST, op_type: type) -> bool:
        return isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], op_type)

    def set_cmp_op(n: ast.Compare, new_op: ast.cmpop) -> ast.AST:
        n.ops[0] = new_op
        return n

    def swap_bool(n: ast.Constant) -> ast.AST:
        n.value = not n.value
        return n

    def swap_int(n: ast.Constant) -> ast.AST:
        n.value = 1 if n.value == 0 else 0
        return n

    def rvr_apply(n: ast.Constant) -> ast.AST:
        if isinstance(n.value, bool):
            n.value = not n.value
        else:
            n.value = 1 if n.value == 0 else 0
        return n

    def not_remove(n: ast.UnaryOp) -> ast.AST:
        return n.operand

    def delete_assign(n: ast.Assign) -> ast.AST:
        p = ast.Pass()
        ast.copy_location(p, n)
        return p

    def if_true(n: ast.If) -> ast.AST:
        n.test = ast.Constant(value=True)
        return n

    def if_false(n: ast.If) -> ast.AST:
        n.test = ast.Constant(value=False)
        return n

    return {
        "ROR_EQ_NEQ": (lambda n: cmp1(n, ast.Eq), lambda n: set_cmp_op(n, ast.NotEq())),
        "ROR_NEQ_EQ": (lambda n: cmp1(n, ast.NotEq), lambda n: set_cmp_op(n, ast.Eq())),
        "ROR_LT_LE": (lambda n: cmp1(n, ast.Lt), lambda n: set_cmp_op(n, ast.LtE())),
        "ROR_GT_GE": (lambda n: cmp1(n, ast.Gt), lambda n: set_cmp_op(n, ast.GtE())),
        "ROR_GE_LT": (lambda n: cmp1(n, ast.GtE), lambda n: set_cmp_op(n, ast.Lt())),
        "ROR_IN_NOTIN": (
            lambda n: isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], (ast.In, ast.NotIn)),
            lambda n: set_cmp_op(n, ast.NotIn() if isinstance(n.ops[0], ast.In) else ast.In()),
        ),
        "ROR_IS_TRUE_FALSE": (
            lambda n: isinstance(n, ast.Compare)
            and len(n.ops) == 1
            and isinstance(n.ops[0], ast.Is)
            and _is_bool_const(n.comparators[0], True),
            lambda n: (setattr(n, "comparators", [ast.Constant(value=False)]), n)[1],
        ),
        "ROR_ISNOT_TRUE": (
            lambda n: isinstance(n, ast.Compare)
            and len(n.ops) == 1
            and isinstance(n.ops[0], ast.IsNot)
            and _is_bool_const(n.comparators[0], True),
            lambda n: set_cmp_op(n, ast.Is()),
        ),
        "LCR_AND_OR": (
            lambda n: isinstance(n, ast.BoolOp) and isinstance(n.op, ast.And),
            lambda n: (setattr(n, "op", ast.Or()), n)[1],
        ),
        "LCR_NOT_REMOVE": (lambda n: isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not), not_remove),
        "CONST_TRUE_FALSE": (lambda n: _is_bool_const(n, True), swap_bool),
        "CONST_FALSE_TRUE": (lambda n: _is_bool_const(n, False), swap_bool),
        "ASR_ADD_SUB": (
            lambda n: isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add),
            lambda n: (setattr(n, "op", ast.Sub()), n)[1],
        ),
        "RVR_RETURN_CONST": (lambda n: id(n) in ret_ids, rvr_apply),
        "SIR_DELETE_ASSIGN": (lambda n: isinstance(n, ast.Assign), delete_assign),
        "BCR_IF_TRUE": (lambda n: isinstance(n, ast.If), if_true),
        "BCR_IF_FALSE": (lambda n: isinstance(n, ast.If), if_false),
    }


def load_funcs(src: str) -> dict[str, ast.FunctionDef]:
    tree = ast.parse(src)
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def discover_candidates(src: str) -> list[dict[str, Any]]:
    funcs = load_funcs(src)
    out = []
    for tid in fv_spec.TARGET_IDS:
        for fname in TARGET_FUNCS[tid]:
            fn = funcs[fname]
            specs = make_operator_specs(fn)
            for op in OPERATORS:
                pred, _ = specs[op]
                d = Discovery(pred)
                d.visit(fn)
                for idx, node in enumerate(d.sites):
                    out.append(
                        {
                            "operator": op,
                            "target": tid,
                            "function": fname,
                            "site": idx,
                            "line": getattr(node, "lineno", None),
                        }
                    )
    return out


def build_mutant_src(src: str, cand: dict[str, Any]) -> tuple[str | None, str, str]:
    """Return (mutant_src or None if invalid, before_snippet, after_snippet)."""
    tree = ast.parse(src)
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    fn = funcs[cand["function"]]
    specs = make_operator_specs(fn)
    pred, apply_fn = specs[cand["operator"]]
    d = Discovery(pred)
    d.visit(fn)
    sites = d.sites
    if cand["site"] >= len(sites):
        raise AssertionError("site index out of range")
    node = sites[cand["site"]]
    before = ast.get_source_segment(src, node) or ""
    after = "(replacement)"
    if cand["operator"] == "LCR_NOT_REMOVE":
        after = ast.unparse(node.operand) if isinstance(node, ast.UnaryOp) else after
    elif cand["operator"] == "SIR_DELETE_ASSIGN":
        after = "pass"
    Apply(pred, apply_fn, cand["site"]).visit(fn)
    ast.fix_missing_locations(tree)
    try:
        mutated = ast.unparse(tree)
        compile(mutated, "<mutant>", "exec")
    except SyntaxError:
        return None, before, after
    if after == "(replacement)":
        try:
            after = ast.unparse(node)
        except Exception:
            after = "(mutated)"
    return mutated, before, after


def select_mutants(src: str, per_operator: int = 3) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cands = discover_candidates(src)
    by_op: dict[str, list[dict[str, Any]]] = {op: [] for op in OPERATORS}
    for c in cands:
        by_op[c["operator"]].append(c)
    selected: list[dict[str, Any]] = []
    seen_src: set[str] = set()
    build_errors = 0
    for op in OPERATORS:
        picked: list[dict[str, Any]] = []
        targets_used: set[str] = set()
        # 1차: 서로 다른 대상에서 하나씩
        for c in by_op[op]:
            if len(picked) >= per_operator:
                break
            if c["target"] in targets_used:
                continue
            mutated, before, after = build_mutant_src(src, c)
            if mutated is None:
                build_errors += 1
                continue
            h = hashlib.sha256(mutated.encode()).hexdigest()[:12]
            if h in seen_src:
                continue
            seen_src.add(h)
            targets_used.add(c["target"])
            picked.append({**c, "mutant_src": mutated, "before": before, "after": after})
        # 2차: 부족하면 같은 대상 추가 허용
        if len(picked) < per_operator:
            for c in by_op[op]:
                if len(picked) >= per_operator:
                    break
                if any(p["target"] == c["target"] and p["function"] == c["function"] and p["site"] == c["site"] for p in picked):
                    continue
                mutated, before, after = build_mutant_src(src, c)
                if mutated is None:
                    build_errors += 1
                    continue
                h = hashlib.sha256(mutated.encode()).hexdigest()[:12]
                if h in seen_src:
                    continue
                seen_src.add(h)
                picked.append({**c, "mutant_src": mutated, "before": before, "after": after})
        for p in picked:
            p["id"] = f"M{len(selected) + 1:03d}"
            selected.append(p)
    stats = {
        "candidate_total": len(cands),
        "candidates_by_operator": {op: len(by_op[op]) for op in OPERATORS},
        "build_errors": build_errors,
        "selected_total": len(selected),
        "operators_injected": sorted({m["operator"] for m in selected}),
    }
    return selected, stats


def oracle_evaluate(mutant_module, normal_module) -> dict[str, Any]:
    """Compare mutant vs normal over all finite-domain inputs of all 10 targets."""
    behavior_diff = None
    violation = None
    crash = None
    checked = 0
    for tid in fv_spec.TARGET_IDS:
        dom = fv_inputs.finite_domain(tid)
        mfn = fv_models.get_impl(tid, "normal", mutant_module)
        nfn = fv_models.get_impl(tid, "normal", normal_module)
        for inp in dom:
            checked += 1
            try:
                mout = mfn(inp)
            except Exception as exc:  # noqa: BLE001
                crash = {"target": tid, "inp": repr(inp)[:200], "error": f"{type(exc).__name__}: {exc}"}
                violation = f"runtime error: {type(exc).__name__}"
                break
            nout = nfn(inp)
            if mout != nout and behavior_diff is None:
                behavior_diff = {"target": tid, "inp": repr(inp)[:200], "normal": repr(nout)[:200], "mutant": repr(mout)[:200]}
            try:
                viol = fv_spec.violations(tid, inp, mout)
            except Exception as exc:  # noqa: BLE001
                viol = [f"spec-check error {type(exc).__name__}: {exc}"]
            if viol and violation is None:
                violation = f"{tid}: {viol[0]}"[:300]
        if crash is not None:
            break
    return {
        "inputs_checked": checked,
        "behavior_diff": behavior_diff,
        "violation": violation,
        "crash": crash,
        "killed": violation is not None,
        "equivalent_bounded": (violation is None and behavior_diff is None and crash is None),
    }


def run_pytest(script: str, mutant_path: str, extra_env: dict[str, str] | None = None, timeout: int = 120) -> dict[str, Any]:
    env = dict(os.environ)
    env["FV_MODULE"] = mutant_path
    env["FV_IMPL"] = "normal"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra_env:
        env.update(extra_env)
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no", script],
        cwd=HERE,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return {
        "returncode": proc.returncode,
        "killed": proc.returncode != 0,
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "tail": (proc.stdout or "").strip().splitlines()[-3:],
    }


def main() -> int:
    t0 = time.perf_counter()
    src = open(MODELS_PATH, encoding="utf-8").read()
    selected, stats = select_mutants(src, per_operator=3)
    tmp_root = os.environ.get("FV_TMP_DIR") or os.path.join(RESULTS, "_tmp_mutants")
    os.makedirs(tmp_root, exist_ok=True)
    mutant_dir = tempfile.mkdtemp(prefix="mutants_", dir=tmp_root)
    normal_module = fv_models

    results = []
    for m in selected:
        mid = m["id"]
        mpath = os.path.join(mutant_dir, f"fv_models_{mid}.py")
        with open(mpath, "w", encoding="utf-8") as f:
            f.write(m["mutant_src"])
        # ORACLE (in-process fresh module)
        mm = fv_models.load_model_module(mpath)
        orc = oracle_evaluate(mm, normal_module)
        # A, B (subprocess)
        a = run_pytest("test_baseline_unit.py", mpath)
        b = run_pytest("test_hypothesis.py", mpath)
        killed_any = a["killed"] or b["killed"] or orc["killed"]
        if killed_any:
            status = "KILLED"
        elif orc["equivalent_bounded"]:
            status = "EQUIVALENT_BOUNDED"
        elif orc["behavior_diff"] is not None:
            status = "BEHAVIOR_DIFF_NON_VIOLATING"
        else:
            status = "SURVIVED"
        rec = {
            "id": mid,
            "operator": m["operator"],
            "operator_desc": OP_DESCRIPTIONS[m["operator"]],
            "target": m["target"],
            "function": m["function"],
            "site": m["site"],
            "line": m["line"],
            "before": m["before"],
            "after": m["after"],
            "detectors": {
                "A_unit": {"killed": a["killed"], "returncode": a["returncode"], "elapsed_sec": a["elapsed_sec"]},
                "B_hypothesis": {"killed": b["killed"], "returncode": b["returncode"], "elapsed_sec": b["elapsed_sec"]},
                "C_oracle_bounded": {
                    "killed": orc["killed"],
                    "violation": orc["violation"],
                    "inputs_checked": orc["inputs_checked"],
                },
                "B_plus_C": {"killed": b["killed"] or orc["killed"]},
            },
            "behavior_diff": orc["behavior_diff"],
            "equivalent_bounded": orc["equivalent_bounded"],
            "status": status,
        }
        results.append(rec)
        print(
            f"{mid} {m['operator']:20s} {m['target']} {m['function']}#{m['site']} "
            f"A={int(a['killed'])} B={int(b['killed'])} ORC={int(orc['killed'])} eq={int(orc['equivalent_bounded'])} -> {status}",
            flush=True,
        )

    # cleanup mutant files
    try:
        shutil.rmtree(mutant_dir)
    except OSError:
        pass

    non_eq = [r for r in results if not r["equivalent_bounded"]]
    killed_a = sum(1 for r in non_eq if r["detectors"]["A_unit"]["killed"])
    killed_b = sum(1 for r in non_eq if r["detectors"]["B_hypothesis"]["killed"])
    killed_bc = sum(1 for r in non_eq if r["detectors"]["B_plus_C"]["killed"])
    survived_a = len(non_eq) - killed_a
    survived_bc = len(non_eq) - killed_bc
    eq = [r for r in results if r["equivalent_bounded"]]

    # per-target kill counts
    per_target = {}
    for tid in fv_spec.TARGET_IDS:
        rs = [r for r in non_eq if r["target"] == tid]
        per_target[tid] = {
            "non_equivalent": len(rs),
            "A_killed": sum(1 for r in rs if r["detectors"]["A_unit"]["killed"]),
            "B_killed": sum(1 for r in rs if r["detectors"]["B_hypothesis"]["killed"]),
            "B_plus_C_killed": sum(1 for r in rs if r["detectors"]["B_plus_C"]["killed"]),
        }

    out = {
        "record_type": "IAAS_FV_PILOT_01_MUTATION_RESULTS",
        "config": {
            "model_source": "fv_models.py (normal implementations only)",
            "operators": OPERATORS,
            "operator_descriptions": OP_DESCRIPTIONS,
            "selection_rule": "per operator up to 3 mutants, distinct targets first, deduplicated by mutant source hash",
            "pytest_B_env": "default settings (max_examples=200, stateful_step_count=30, derandomize=True)",
            "oracle_note": "C_oracle_bounded = fv_spec over fv_inputs.finite_domain for all 10 targets (same spec as Z3, applied directly to mutated code)",
            "z3_note": "Z3 itself checks separate symbolic encodings (verify_z3.py); it is not applied to mutated Python source",
        },
        "discovery": stats,
        "mutants": results,
        "summary": {
            "selected_mutants": len(results),
            "equivalent_bounded": len(eq),
            "non_equivalent": len(non_eq),
            "A_killed": killed_a,
            "A_survived": survived_a,
            "A_kill_rate_pct": round(100.0 * killed_a / len(non_eq), 1) if non_eq else None,
            "B_killed": killed_b,
            "B_kill_rate_pct": round(100.0 * killed_b / len(non_eq), 1) if non_eq else None,
            "B_plus_C_killed": killed_bc,
            "B_plus_C_kill_rate_pct": round(100.0 * killed_bc / len(non_eq), 1) if non_eq else None,
            "survived_B_plus_C": survived_bc,
            "survivors": [
                {"id": r["id"], "operator": r["operator"], "target": r["target"], "status": r["status"]}
                for r in non_eq
                if not r["detectors"]["B_plus_C"]["killed"]
            ],
            "survivors_A": [
                {"id": r["id"], "operator": r["operator"], "target": r["target"], "killed_by_B_or_C": r["detectors"]["B_plus_C"]["killed"]}
                for r in non_eq
                if not r["detectors"]["A_unit"]["killed"]
            ],
            "per_target": per_target,
            "operators_injected": stats["operators_injected"],
            "operators_injected_count": len(stats["operators_injected"]),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
        },
    }
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, "mutations.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out["summary"].items() if k not in ("survivors", "survivors_A", "per_target")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
