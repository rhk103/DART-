#!/usr/bin/env python3
"""
DART-FV-02.1 — Z3 수학적 제약 검증 (Python 자체 재도출 모델 + 단일 실행 신원 결박 — EXT-FV01-06 · EXT-FV02-04)

입력: make_z3_cases.mjs 가 만든 z3_cases.json (원시 extracted · 독립 완전열거 오라클 결과 · R16-G 실측 결과)
처리:
  1) 원시 extracted 에서 문서화된 소유권 규칙으로 모델을 파이썬에서 독립 재도출 → Node 오라클 모델과 일치 확인.
     ★ 계산(solve_case)은 Node 모델이 아니라 Python 이 재도출한 py_model 로 수행한다. Node↔Python 모델 불일치는 별도 필수 실패다.
  2) 업무 계약을 Z3 LIA 제약으로 직접 모델링:
       - 확정 단위: 금액 고정. 충돌 단위: 주장 금액 중 하나 선택(Int 선택 변수).
       - 미확정 행: 후보 키 중 하나가 행 금액과 같은 금액이어야 한다.
       - 각 키는 금액 하나만 갖는다(0=미사용, 양수=사용).
       - 자유 행(후보 키 없음): 최소에서는 선택 단위 금액 또는 새 단위 금액과 같으면 흡수, 아니면 서로 다른 금액마다 1회 합산.
                           최대에서는 자유 행 금액을 행마다 1회 합산.
  3) Solver 로 실행 가능성(sat/unsat), Optimize 로 최소·최대 합계를 구해 오라클·R16-G 와 3자 대조.
"""
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone

import z3

BASE = os.path.dirname(os.path.abspath(__file__))
LAB = os.environ.get("FV02_LAB", "/workspace/.tmp/dart_fv02_lab")


def strong_ref(obj):
    for key in ("ownershipRef", "groupId", "groupKey"):
        v = obj.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def cell_ref(obj):
    v = obj.get("sourceCellId")
    return v.strip() if isinstance(v, str) and v.strip() else None


def is_group_label(v):
    return isinstance(v, str) and any(t in v.strip().upper() for t in ("GROUP_TOTAL", "EVENT_TOTAL", "JOINT", "SHARED", "공동"))


def derive_model_py(extracted):
    """Node lib_fv01.deriveOwnershipModel 과 독립적으로 같은 문서화 규칙을 구현."""
    rows = extracted.get("recipientDetails") or []
    candidates = extracted.get("amountCandidates") or []
    by_row_key = defaultdict(list)
    for entry in candidates:
        if not isinstance(entry, dict) or not is_group_label(entry.get("ownership")):
            continue
        key = entry.get("allocationRowKey")
        key = key.strip() if isinstance(key, str) and key.strip() else None
        if key is None:
            continue
        by_row_key[key].append((strong_ref(entry), cell_ref(entry)))

    info = []
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        amount = row.get("investmentAmount")
        if not (isinstance(amount, (int, float)) and amount > 0):
            continue
        rk = row.get("allocationRowKey")
        rk = rk.strip() if isinstance(rk, str) and rk.strip() else None
        row_ref = f"key:{rk}" if rk else f"name:{row.get('name', idx)}"
        own_s = strong_ref(row)
        own_c = cell_ref(row)
        cands = by_row_key.get(rk, []) if rk else []
        strongs = set()
        cells = set()
        if own_s is not None:
            strongs.add(own_s)
        if own_c is not None:
            cells.add(own_c)
        for cs, cc in cands:
            if cs is not None:
                strongs.add(cs)
            if cc is not None:
                cells.add(cc)
        if len(strongs) > 1 or len(cells) > 1:
            keys = sorted({f"group:{s}" for s in strongs} | {f"cell:{c}" for c in cells})
            info.append(dict(rowRef=row_ref, amount=int(amount), status="CONFLICT", unitKey=None,
                             strongRef=None, cellRef=(next(iter(cells)) if len(cells) == 1 else None), keys=keys))
        elif len(strongs) == 1:
            s = next(iter(strongs))
            info.append(dict(rowRef=row_ref, amount=int(amount), status="UNIQUE", unitKey=f"group:{s}",
                             strongRef=s, cellRef=(next(iter(cells)) if len(cells) == 1 else None), keys=None))
        elif len(cells) == 1:
            c = next(iter(cells))
            info.append(dict(rowRef=row_ref, amount=int(amount), status="UNIQUE", unitKey=f"cell:{c}",
                             strongRef=None, cellRef=c, keys=None))
        else:
            info.append(dict(rowRef=row_ref, amount=int(amount), status="FREE", unitKey=None,
                             strongRef=None, cellRef=None, keys=None))

    strong_at_cell = defaultdict(set)
    for it in info:
        if it["status"] == "UNIQUE" and it["strongRef"] is not None and it["cellRef"] is not None:
            strong_at_cell[it["cellRef"]].add(it["strongRef"])
    for it in info:
        if it["status"] != "UNIQUE" or it["cellRef"] is None:
            continue
        strongs = sorted(strong_at_cell.get(it["cellRef"], set()))
        if len(strongs) > 1:
            it["status"] = "CONFLICT"
            it["unitKey"] = None
            it["keys"] = sorted(f"group:{s}" for s in strongs)
        elif it["strongRef"] is None and len(strongs) == 1:
            it["unitKey"] = f"group:{strongs[0]}"
            it["strongRef"] = strongs[0]

    unit_claims = defaultdict(set)
    for it in info:
        if it["status"] == "UNIQUE" and it["unitKey"]:
            unit_claims[it["unitKey"]].add(it["amount"])
    fixed_units, conflict_units = [], []
    for unit_key in sorted(unit_claims):
        choices = sorted(unit_claims[unit_key])
        if len(choices) == 1:
            fixed_units.append({"unitKey": unit_key, "amount": choices[0]})
        else:
            conflict_units.append({"unitKey": unit_key, "choices": choices})
    unresolved = [
        {"rowRef": it["rowRef"], "amount": it["amount"], "keys": None if it["status"] == "FREE" else it["keys"]}
        for it in info if it["status"] != "UNIQUE"
    ]
    unresolved.sort(key=lambda r: r["rowRef"])
    return {"fixedUnits": fixed_units, "conflictUnits": conflict_units, "unresolvedRows": unresolved}


def normalize_model(m):
    return {
        "fixedUnits": sorted([{"unitKey": u["unitKey"], "amount": u["amount"]} for u in m["fixedUnits"]], key=lambda u: u["unitKey"]),
        "conflictUnits": sorted([{"unitKey": u["unitKey"], "choices": sorted(u["choices"])} for u in m["conflictUnits"]], key=lambda u: u["unitKey"]),
        "unresolvedRows": sorted(
            [{"rowRef": r["rowRef"], "amount": r["amount"], "keys": (None if r["keys"] is None else sorted(r["keys"]))} for r in m["unresolvedRows"]],
            key=lambda r: r["rowRef"],
        ),
    }


def solve_case(model, timeout_ms=15000):
    fixed = model["fixedUnits"]
    conflicts = model["conflictUnits"]
    rows = model["unresolvedRows"]
    constrained = [r for r in rows if r["keys"] is not None]
    free_amounts = [r["amount"] for r in rows if r["keys"] is None]

    selected_keys = {u["unitKey"] for u in fixed} | {u["unitKey"] for u in conflicts}
    all_keys = sorted(selected_keys | {k for r in constrained for k in r["keys"]})
    amt = {k: z3.Int(f"amt_{i}") for i, k in enumerate(all_keys)}
    constraints = []

    sel_vars = {}
    for i, u in enumerate(conflicts):
        s = z3.Int(f"sel_{i}")
        sel_vars[u["unitKey"]] = s
        constraints.append(z3.Or([s == c for c in u["choices"]]))
        constraints.append(amt[u["unitKey"]] == s)
    for u in fixed:
        constraints.append(amt[u["unitKey"]] == u["amount"])

    # 키 금액 도메인: 선택 단위는 위에서 고정, 나머지 키는 0(미사용) 또는 관여 행의 금액
    key_possible = defaultdict(set)
    for r in constrained:
        for k in r["keys"]:
            key_possible[k].add(r["amount"])
    for k in all_keys:
        if k in selected_keys:
            continue
        domain = [0] + sorted(key_possible.get(k, set()))
        constraints.append(z3.Or([amt[k] == v for v in domain]))

    # 행 배정 변수 x[r,k]: 각 미확정 행은 후보 키 정확히 하나에 배정된다.
    # 새 키(비선택 키)는 어떤 행이 실제로 배정한 경우에만 사용(금액 > 0)된다.
    x_vars = {}
    for ri, r in enumerate(constrained):
        row_x = []
        for k in r["keys"]:
            b = z3.Bool(f"x_{ri}_{all_keys.index(k)}")
            x_vars[(ri, k)] = b
            row_x.append(b)
            constraints.append(z3.Implies(b, amt[k] == r["amount"]))
        constraints.append(z3.Sum([z3.If(b, 1, 0) for b in row_x]) == 1)
    for k in all_keys:
        if k in selected_keys:
            continue
        assigned_to_k = [x_vars[(ri, k)] for ri, r in enumerate(constrained) if k in r["keys"]]
        used = z3.Or(assigned_to_k) if assigned_to_k else z3.BoolVal(False)
        constraints.append(z3.Implies(z3.Not(used), amt[k] == 0))
        constraints.append(z3.Implies(used, amt[k] > 0))

    # 자유 행 처리
    distinct_free = sorted(set(free_amounts))
    fixed_amounts = {u["amount"] for u in fixed}

    def absorbed(a):
        """선택 단위(확정 또는 충돌 선택) 금액이 a 와 같은가."""
        if a in fixed_amounts:
            return z3.BoolVal(True)
        terms = [sel_vars[u["unitKey"]] == a for u in conflicts]
        return z3.Or(terms) if terms else z3.BoolVal(False)

    new_keys = [k for k in all_keys if k not in selected_keys]
    min_terms = [amt[k] for k in all_keys]
    for a in distinct_free:
        new_key_covers = z3.Or([amt[k] == a for k in new_keys]) if new_keys else z3.BoolVal(False)
        covered = z3.Or(absorbed(a), new_key_covers)
        min_terms.append(z3.If(covered, z3.IntVal(0), z3.IntVal(a)))
    min_expr = z3.Sum(min_terms) if len(min_terms) > 0 else z3.IntVal(0)
    if len(min_terms) == 1:
        min_expr = min_terms[0]

    max_terms = [amt[k] for k in all_keys]
    max_base = (z3.Sum(max_terms) if len(max_terms) > 1 else max_terms[0]) if max_terms else z3.IntVal(0)
    max_expr = max_base + sum(free_amounts)

    solver = z3.Solver()
    solver.set("timeout", timeout_ms)
    solver.add(constraints)
    sat = solver.check()
    if sat == z3.unsat:
        return {"status": "unsat", "feasible": False, "min": None, "max": None}
    if sat != z3.sat:
        return {"status": str(sat), "feasible": None, "min": None, "max": None}

    opt_min = z3.Optimize()
    opt_min.set("timeout", timeout_ms)
    opt_min.add(constraints)
    h_min = opt_min.minimize(min_expr)
    r1 = opt_min.check()
    if r1 != z3.sat:
        return {"status": f"min_{r1}", "feasible": None, "min": None, "max": None}
    m1 = opt_min.model()
    min_val = m1.eval(min_expr, model_completion=True).as_long()

    opt_max = z3.Optimize()
    opt_max.set("timeout", timeout_ms)
    opt_max.add(constraints)
    h_max = opt_max.maximize(max_expr)
    r2 = opt_max.check()
    if r2 != z3.sat:
        return {"status": f"max_{r2}", "feasible": None, "min": min_val, "max": None}
    m2 = opt_max.model()
    max_val = m2.eval(max_expr, model_completion=True).as_long()

    return {"status": "sat", "feasible": True, "min": min_val, "max": max_val}


def resource_peak_rss_bytes():
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def main():
    cases_path = os.path.join(BASE, "z3_cases.json")
    out_path = os.path.join(BASE, "z3_results.json")
    identity_path = os.path.join(BASE, "..", "results", "run_identity.json")
    for i, arg in enumerate(sys.argv):
        if arg == "--cases" and i + 1 < len(sys.argv):
            cases_path = sys.argv[i + 1]
        if arg == "--out" and i + 1 < len(sys.argv):
            out_path = sys.argv[i + 1]
        if arg == "--identity" and i + 1 < len(sys.argv):
            identity_path = sys.argv[i + 1]
    run_identity = None
    if os.path.exists(identity_path):
        with open(identity_path, encoding="utf-8") as f:
            rr = json.load(f)
        run_identity = {
            "runId": rr["runId"], "candidateTree": rr["candidateTree"], "sourceSha256": rr["sourceSha256"],
            "bundleSha256": rr["bundleSha256"], "verifierRevision": rr["verifierRevision"],
            "contractSha256": rr["contractSha256"], "inputCorpusSha256": rr["inputCorpusSha256"],
            "startedAt": rr["startedAt"],
            "finishedAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        }
    with open(cases_path, encoding="utf-8") as f:
        payload = json.load(f)

    t0 = time.time()
    results = []
    mismatches = []
    model_derivation_mismatches = []
    unknown_count = 0
    for case in payload["cases"]:
        node_model = normalize_model(case["model"])
        py_model = normalize_model(derive_model_py(case["extracted"]))
        model_mismatch = node_model != py_model
        if model_mismatch:
            model_derivation_mismatches.append({"id": case["id"], "node": node_model, "python": py_model})
        # EXT-FV01-06: 계산은 Python 재도출 모델로만 한다(Node 모델 복사 금지)
        z3r = solve_case(py_model)
        oracle = case["oracle"]
        shared = case.get("shared") or {}
        problems = []
        if model_mismatch:
            problems.append("modelDerivationMismatch")
        if z3r["feasible"] is None:
            unknown_count += 1
            problems.append(f"z3 unknown/incomplete status={z3r.get('status')}")
        elif z3r["feasible"] != oracle["feasible"]:
            problems.append(f"feasible z3={z3r['feasible']} oracle={oracle['feasible']}")
        elif z3r["feasible"]:
            if z3r["min"] != oracle["min"]:
                problems.append(f"min z3={z3r['min']} oracle={oracle['min']}")
            if z3r["max"] != oracle["max"]:
                problems.append(f"max z3={z3r['max']} oracle={oracle['max']}")
            if shared.get("possibleTotalMin") != z3r["min"]:
                problems.append(f"min shared={shared.get('possibleTotalMin')} z3={z3r['min']}")
            if shared.get("feasibleMaximum") != z3r["max"]:
                problems.append(f"max shared={shared.get('feasibleMaximum')} z3={z3r['max']}")
        else:
            if shared.get("feasibilityState") != "PROVEN_INFEASIBLE":
                problems.append(f"shared feasibilityState={shared.get('feasibilityState')} expected PROVEN_INFEASIBLE")
        rec = {"id": case["id"], "family": case["family"], "z3": z3r, "oracle": oracle,
               "shared": {"possibleTotalMin": shared.get("possibleTotalMin"), "feasibleMaximum": shared.get("feasibleMaximum"),
                          "feasibilityState": shared.get("feasibilityState"), "feasibleMinStatus": shared.get("feasibleMinStatus"),
                          "feasibleMaximumStatus": shared.get("feasibleMaximumStatus")},
               "problems": problems}
        results.append(rec)
        if problems:
            mismatches.append(rec)
            print(f"[MISMATCH] {case['id']}: {problems}")

    summary = {
        "runIdentity": run_identity,
        "processResources": {"stageProcessPeakRssBytes": int(resource_peak_rss_bytes()), "stageProcessPeakRssMeasurement": "resource.getrusage(RUSAGE_SELF).ru_maxrss of this z3 verify process only (Linux KiB×1024)", "stageProcessRssAtCompletionMeasurement": "not separately sampled (peak above is the measured value for this process)"},
        "tool": "z3-solver (python z3py)",
        "z3Version": z3.get_version_string(),
        "solvedWith": "PYTHON_DERIVED_MODEL",
        "unknownCountTracked": unknown_count,
        "casesPath": os.path.abspath(cases_path),
        "totalCases": len(results),
        "feasibleCases": sum(1 for r in results if r["z3"]["feasible"] is True),
        "infeasibleCases": sum(1 for r in results if r["z3"]["feasible"] is False),
        "unknownCases": sum(1 for r in results if r["z3"]["feasible"] is None),
        "exitCodeNonZeroOnFailure": True,
        "oracleVsSharedMismatches": sum(1 for r in results if any(p.startswith(("min shared", "max shared", "shared ")) for p in r["problems"])),
        "threeWayMismatchCount": len(mismatches),
        "modelDerivationMismatchCount": len(model_derivation_mismatches),
        "modelDerivationMismatches": model_derivation_mismatches,
        "mismatches": mismatches[:10],
        "elapsedSec": round(time.time() - t0, 2),
        "results": results,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    brief = {k: v for k, v in summary.items() if k not in ("results", "modelDerivationMismatches", "mismatches")}
    print(json.dumps(brief, ensure_ascii=False, indent=1))
    # 게이트: 불일치·UNKNOWN·모델 재도출 불일치 중 하나라도 있으면 비정상 종료(합격 처리 금지)
    failed = (len(mismatches) > 0 or len(model_derivation_mismatches) > 0 or unknown_count > 0
              or summary["unknownCases"] > 0 or summary["totalCases"] == 0)
    print("Z3_GATE=" + ("FAIL" if failed else "PASS"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
