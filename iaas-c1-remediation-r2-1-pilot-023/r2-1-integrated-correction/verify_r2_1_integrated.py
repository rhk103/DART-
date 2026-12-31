#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IAAS-C1-REMEDIATION-DESIGN-01-R2.1 — 통합 교차 정합성 최종 검사기 (단일).

3개 트랙(R2-A/R2-B/R2-C 원본, 읽기 전용)과 R2.1 정정본 전체에 하나로 적용한다.
  · 양성 대조: R2.1 계약·패치 적용 뷰가 조건을 충족하는가
  · 음성 대조: 알려진 결함 모델(R2 원본 순환·구형 시점·고정 A2 순번·비균일 자격·순서 모순·중복 dispatch)을
               같은 검출 코드가 실제로 찾아내는가
  · 하드코딩 true 금지: 모든 판정은 파일을 읽어 계산한다.

사용: python3 verify_r2_1_integrated.py [--out evidence/verification-result.json]
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
KST = timezone(timedelta(hours=9))


def find_workspace():
    cand = os.path.abspath(os.path.join(HERE, "..", ".."))
    if os.path.isdir(os.path.join(cand, "downloads")):
        return cand
    return "/workspace"


WS = find_workspace()
R2A = os.path.join(WS, "downloads", "iaas-c1-r2-a-sequence-ledger-20261231")
R2B = os.path.join(WS, "downloads", "iaas-c1-r2-b-auth-binding-20261231")
R2C = os.path.join(WS, "downloads", "iaas-c1-r2-c-manifest-prea-20261231")

CONTRACTS = [
    "c1-r2-1-go-release-and-dispatch-contract.json",
    "c1-r2-1-ledger-common-rollback-boundary-contract.json",
    "c1-r2-1-anchor-seq-and-checkpoint-contract.json",
    "c1-r2-1-credential-scope-group-contract.json",
    "c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json",
    "c1-r2-1-s08-timing-unification-contract.json",
    "c1-r2-1-measurement-phase-mapping-contract.json",
]
PATCHES = ["PATCH-01", "PATCH-02", "PATCH-03", "PATCH-04", "PATCH-05", "PATCH-06", "PATCH-07"]


# ----------------------------------------------------------------- util
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=False)


def canonical_sha(obj):
    return sha256_bytes(canonical(obj).encode("utf-8"))


def pretty_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def pointer_get(obj, ptr):
    cur = obj
    for part in ptr.lstrip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def pointer_set(obj, ptr, value):
    parts = [p.replace("~1", "/").replace("~0", "~") for p in ptr.lstrip("/").split("/")]
    cur = obj
    for part in parts[:-1]:
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    else:
        cur[last] = value


def pointer_exists(obj, ptr):
    try:
        pointer_get(obj, ptr)
        return True
    except Exception:
        return False


def apply_ops(obj, ops):
    obj = copy.deepcopy(obj)
    for op in ops:
        kind = op["op"]
        if kind == "json_replace_pointer":
            old = pointer_get(obj, op["pointer"])
            if canonical_sha(old) != op["expected_old_canonical_sha256"]:
                raise ValueError("old digest mismatch " + op["pointer"])
            pointer_set(obj, op["pointer"], copy.deepcopy(op["value"]))
        elif kind == "json_add_pointer":
            if pointer_exists(obj, op["pointer"]):
                raise ValueError("pointer exists " + op["pointer"])
            pointer_set(obj, op["pointer"], copy.deepcopy(op["value"]))
        elif kind == "json_replace_all_field":
            lst = pointer_get(obj, op["pointer"])
            n = 0
            for el in lst:
                if el.get(op["field"]) == op["expected_old"]:
                    el[op["field"]] = op["new"]
                    n += 1
            if n != op["expected_count"]:
                raise ValueError("replace count %d != %d" % (n, op["expected_count"]))
        else:
            raise ValueError("unknown op " + kind)
    return obj


# ----------------------------------------------------------------- results
RESULTS = []


def add(cid, group, finding, desc, expected, actual, passed):
    RESULTS.append({
        "id": cid, "group": group, "finding": finding, "description": desc,
        "expected": expected, "actual": actual, "passed": bool(passed),
        "kind": "NEGATIVE_CONTROL" if cid.split("-")[1].startswith("N") and "-NEG" in cid or cid.endswith("-DETECT") else "POSITIVE",
    })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "evidence", "verification-result.json"))
    args = ap.parse_args()

    run_at = datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    patched = {}
    errs = []

    # ------------------------------------------------ load R2 originals + patches (applied views)
    pdoc = {}
    views = {}
    for pid in PATCHES:
        pp = os.path.join(HERE, "patches", pid + ".json")
        doc = load(pp)
        pdoc[pid] = doc
        tgt = os.path.join(WS, doc["target_original"]["path"])
        actual_sha = sha256_file(tgt)
        if actual_sha != doc["target_original"]["sha256"]:
            errs.append("PATCH %s target sha mismatch" % pid)
        orig = load(tgt)
        try:
            view = apply_ops(orig, doc["operations"])
        except Exception as e:  # noqa
            errs.append("PATCH %s apply error: %s" % (pid, e))
            view = None
        vb = pretty_bytes(view) if view is not None else b""
        vsha = sha256_bytes(vb)
        patched[pid] = {
            "target": doc["target_original"]["path"],
            "recorded_applied_view_sha256": doc["applied_view"]["sha256"],
            "computed_applied_view_sha256": vsha,
            "recorded_bytes": doc["applied_view"]["bytes"],
            "computed_bytes": len(vb),
            "apply_ok": vsha == doc["applied_view"]["sha256"] and len(vb) == doc["applied_view"]["bytes"],
        }
        views[pid] = view

    C = {name: load(os.path.join(HERE, "contracts", name)) for name in CONTRACTS}

    def run_guard(cid, group, finding, desc, fn, expected="PASS"):
        try:
            actual, passed = fn()
        except Exception as e:  # noqa
            actual, passed = {"exception": repr(e)}, False
        add(cid, group, finding, desc, expected, actual, passed)

    # ================================================ GROUP A: 입력 무결성·경계
    def a01():
        base = load(os.path.join(HERE, "evidence", "r2-originals-baseline.json"))
        bad = []
        for f in base["files"]:
            p = os.path.join(WS, f["path"])
            if not os.path.isfile(p) or sha256_file(p) != f["sha256"] or os.path.getsize(p) != f["bytes"]:
                bad.append(f["path"])
        # no new files inside the 3 original folders
        cur = set()
        for r in (R2A, R2B, R2C):
            for dp, dn, fn in os.walk(r):
                for x in fn:
                    cur.add(os.path.relpath(os.path.join(dp, x), WS))
        extra = sorted(cur - set(f["path"] for f in base["files"]))
        ok = len(base["files"]) == 78 and not bad and not extra
        return {"baseline_files": len(base["files"]), "mismatched": bad[:5], "mismatch_count": len(bad),
                "extra_files_in_originals": extra[:5], "extra_count": len(extra)}, ok
    run_guard("A-01", "A_INPUT_INTEGRITY", "BASELINE", "R2 원본 3폴더 78파일 무변경(작업 후 재해시 대조)", a01)

    def a02():
        out = {}
        allok = True
        for r in (R2A, R2B, R2C):
            sp = os.path.join(r, "SHA256SUMS.txt")
            n = okc = 0
            if os.path.isfile(sp):
                for line in open(sp, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    h, name = line.split(None, 1)
                    name = name.lstrip("*").strip()
                    p = os.path.join(r, name)
                    n += 1
                    if os.path.isfile(p) and sha256_file(p) == h:
                        okc += 1
            out[os.path.basename(r)] = {"entries": n, "ok": okc}
            if n == 0 or okc != n:
                allok = False
        return out, allok
    run_guard("A-02", "A_INPUT_INTEGRITY", "BASELINE", "R2 원본 자체 SHA256SUMS 3종 전수 OK", a02)

    def a03():
        ref = load(os.path.join(R2C, "evidence", "preservation-905-r2c-after.json"))
        entries = ref["entries"]
        okc = bad = miss = 0
        tot = 0
        for e in entries:
            p = os.path.join(WS, e["path"])
            if not os.path.isfile(p):
                miss += 1
                continue
            b = os.path.getsize(p)
            tot += b
            if sha256_file(p) == e["sha256"] and b == e["bytes"]:
                okc += 1
            else:
                bad += 1
        ok = (len(entries) == 905 and tot == 44750230 and okc == 905 and bad == 0 and miss == 0)
        res = {"entries": len(entries), "ok": okc, "changed": bad, "missing": miss, "bytes": tot,
               "baseline_entries": 905, "baseline_bytes": 44750230, "changed_missing_added": "%d/%d/%d" % (bad, miss, 0)}
        dump_path = os.path.join(HERE, "evidence", "preservation-905-recheck.json")
        with open(dump_path, "w", encoding="utf-8") as f:
            json.dump({"record_type": "IAAS_C1_R2_1_PRESERVATION_905_RECHECK", "captured_at_kst": run_at, **res}, f, ensure_ascii=False, indent=1)
            f.write("\n")
        return res, ok
    run_guard("A-03", "A_INPUT_INTEGRITY", "BASELINE", "보존 905엔트리/44,750,230B 독립 재해시 0/0/0", a03)

    def a04():
        want = {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True}
        bad = []
        for name, c in C.items():
            b = c.get("boundary", {})
            for k, v in want.items():
                if b.get(k) != v:
                    bad.append("%s:%s" % (name, k))
        return {"contracts_checked": len(C), "violations": bad}, not bad
    run_guard("A-04", "A_INPUT_INTEGRITY", "BOUNDARY", "R2.1 계약 7종 경계 플래그 유지(승인 0·PRE-A NOT_RUN·실행 BLOCKED·D-03 분리)", a04)

    def a05():
        pats = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"gho_[A-Za-z0-9]{20,}", r"ghs_[A-Za-z0-9]{20,}",
                r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"xox[bp]-[A-Za-z0-9-]{10,}",
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"d03_mixed\"?\s*[:=]\s*true", r"D03_MIXED\"?\s*[:=]\s*true"]
        hits = []
        for dp, dn, fn in os.walk(HERE):
            for x in fn:
                p = os.path.join(dp, x)
                if x == "verify_r2_1_integrated.py":
                    continue  # 패턴 목록 자체
                try:
                    t = open(p, encoding="utf-8").read()
                except Exception:
                    continue
                for pat in pats:
                    for m in re.finditer(pat, t):
                        if pat.startswith(r"\b(?:\d"):  # version-like numbers are not IPs if >255
                            parts = m.group(0).split(".")
                            if any(int(q) > 255 for q in parts):
                                continue
                        hits.append({"file": os.path.relpath(p, HERE), "pattern": pat[:24], "match": m.group(0)[:24]})
        return {"hits": hits[:10], "hit_count": len(hits), "scan": "PASS_0_HITS" if not hits else "HITS"}, not hits
    run_guard("A-05", "A_INPUT_INTEGRITY", "SENSITIVE", "민감정보·비밀값·VM IP·D-03 혼합 스캔 0건", a05)

    def a06():
        idx = load(os.path.join(HERE, "contracts", "c1-r2-1-contract-index.json"))
        bad = []
        for ent in idx["contracts"] + idx["patches"]:
            p = os.path.join(HERE, ent["path"])
            if not os.path.isfile(p) or sha256_file(p) != ent["sha256"] or os.path.getsize(p) != ent["bytes"]:
                bad.append(ent["path"])
        return {"index_entries": len(idx["contracts"]) + len(idx["patches"]), "mismatched": bad}, not bad
    run_guard("A-06", "A_INPUT_INTEGRITY", "INDEX", "계약·패치 색인(c1-r2-1-contract-index.json)의 sha256·bytes 일치", a06)

    def a07():
        bad = [pid for pid, v in patched.items() if not v["apply_ok"]]
        return patched, not bad
    run_guard("A-07", "A_INPUT_INTEGRITY", "PATCHES", "PATCH-01~07 원본 해시 일치 + op 적용 뷰 해시 일치", a07)

    # ================================================ GROUP B: N02
    go = C["c1-r2-1-go-release-and-dispatch-contract.json"]
    elig_v = views["PATCH-04"]
    cgo_v = views["PATCH-05"]
    seq_v = views["PATCH-06"]

    def build_graph(gates, atoms_map, precedence, live_tokens=("LIVE_READ_AT_GATE", "LIVE_READ")):
        nodes, edges = set(), defaultdict(set)
        for g, gd in gates.items():
            action = gd.get("evaluated_before_action", g + "_EVAL")
            gnode = "GATE:" + g
            nodes.add(gnode); nodes.add(action)
            edges[gnode].add(action)
            for a in gd["all_of"]:
                prod = atoms_map[a]
                if prod in live_tokens:
                    continue
                nodes.add(prod); edges[prod].add(gnode)
        for u, v in precedence:
            nodes.add(u); nodes.add(v); edges[u].add(v)
        return nodes, edges

    def find_cycle(nodes, edges):
        color = {n: 0 for n in nodes}
        stack = []

        def dfs(n):
            color[n] = 1
            stack.append(n)
            for m in sorted(edges.get(n, ())):
                if color.get(m, 0) == 0:
                    c = dfs(m)
                    if c:
                        return c
                elif color.get(m) == 1:
                    return stack[stack.index(m):] + [m]
            stack.pop()
            color[n] = 2
            return None

        for n in sorted(nodes):
            if color[n] == 0:
                c = dfs(n)
                if c:
                    return c
        return None

    def b01():
        atoms_map = {a: d["produced_by_event"] for a, d in go["atoms"].items()}
        prec = []
        steps = go["normal_path_steps"]
        for i in range(len(steps) - 1):
            prec.append((steps[i]["event"], steps[i + 1]["event"]))
        nodes, edges = build_graph(go["gates"], atoms_map, prec)
        cyc = find_cycle(nodes, edges)
        return {"nodes": len(nodes), "edges": sum(len(v) for v in edges.values()), "cycle": cyc}, cyc is None
    run_guard("B-01", "B_N02_GO_RELEASE", "C1R2-N02", "R2.1 사전/GO/사후 자격 그래프 순환 0 (CANDIDATE_PRESTART_ALLOWED→GO_RELEASE_ALLOWED→GO_RECORD_ACCEPTED)", b01)

    def b02():
        model = load(os.path.join(HERE, "evidence", "r2-original-go-cycle-model.json"))
        gates = model["gates"]
        atoms_map = model["atom_produced_by_event"]
        prec = [tuple(x) for x in model["event_precedence"]]
        nodes, edges = build_graph(gates, atoms_map, prec)
        cyc = find_cycle(nodes, edges)
        return {"cycle": cyc, "expected_outcome": model["expected_detector_outcome"]}, cyc is not None
    run_guard("B-NEG-01", "B_N02_GO_RELEASE", "C1R2-N02", "[음성 대조] R2 원본 모델에서 순환 검출기 작동 확인", b02, expected="CYCLE_DETECTED")

    def b03():
        ordmap = {s["event"]: s["ordinal"] for s in go["normal_path_steps"]}
        rows, viol = [], []
        for ge in go["gate_evaluations_normal_path"]:
            g = go["gates"][ge["gate"]]
            k = ge["candidate_order"]; ev = ge["evaluated_at_ordinal"]
            prods = {}
            for a in g["all_of"]:
                raw = go["atoms"][a]["produced_by_event"]
                if raw == "LIVE_READ_AT_GATE":
                    p = ev - 1
                elif a in ("PRIOR_CANDIDATES_TERMINAL_SUCCESS", "PRIOR_CANDIDATES_SUCCESS_IF_REQUIRED") and k == 1:
                    p = ev - 1
                else:
                    evname = raw.replace("{k-1}", str(k - 1)).replace("{k}", str(k))
                    if evname not in ordmap:
                        viol.append({"gate": ge["gate"], "candidate": k, "atom": a, "problem": "producer event missing: " + evname})
                        continue
                    p = ordmap[evname]
                prods[a] = p
                if p >= ev:
                    viol.append({"gate": ge["gate"], "candidate": k, "atom": a, "produced_ordinal": p, "eval_ordinal": ev})
            rows.append({"gate": ge["gate"], "candidate_order": k, "eval_ordinal": ev, "atoms": len(g["all_of"]),
                         "max_produced_ordinal": max(prods.values()) if prods else None, "ok": not any(v.get("gate") == ge["gate"] and v.get("candidate") == k for v in viol)})
        return {"gate_evaluations": len(rows), "violations": viol, "rows": rows}, not viol
    run_guard("B-02", "B_N02_GO_RELEASE", "C1R2-N02", "4후보 정상 경로 단계별 근거 존재 시점: 모든 gate 원소의 생산 ordinal < 평가 ordinal", b03)

    def b04():
        viol = []
        for gname, g in go["gates"].items():
            for a in g["all_of"]:
                if a not in go["atoms"]:
                    viol.append("atom undefined: %s in %s" % (a, gname))
                else:
                    raw = go["atoms"][a]["produced_by_event"]
                    probe = raw.replace("{k-1}", "3").replace("{k}", "4")
                    if raw != "LIVE_READ_AT_GATE" and probe not in {s["event"] for s in go["normal_path_steps"]}:
                        viol.append("producer missing: %s (%s)" % (raw, a))
        return {"violations": viol}, not viol
    run_guard("B-03", "B_N02_GO_RELEASE", "C1R2-N02", "모든 gate 원소가 atoms에 정의되고 생산 사건이 정상 경로에 존재", b04)

    def b05():
        bad = []
        for gname, g in go["gates"].items():
            inter = set(g["all_of"]) & set(g.get("forbidden_atoms", []))
            if inter:
                bad.append({"gate": gname, "intersection": sorted(inter)})
        # GO_INVARIANTS_VERIFIED postcondition only
        postok = (go["naming"]["GO_INVARIANTS_VERIFIED"]["is_postcondition"] is True
                  and go["naming"]["GO_INVARIANTS_VERIFIED"]["is_precondition_of_anything"] is False
                  and "GO_INVARIANTS_VERIFIED" in go["gates"]["GO_RECORD_ACCEPTED"]["all_of"]
                  and "GO_INVARIANTS_VERIFIED" not in go["gates"]["CANDIDATE_PRESTART_ALLOWED"]["all_of"]
                  and "GO_INVARIANTS_VERIFIED" not in go["gates"]["GO_RELEASE_ALLOWED"]["all_of"])
        return {"forbidden_violations": bad, "go_invariants_postcondition_only": postok}, (not bad and postok)
    run_guard("B-04", "B_N02_GO_RELEASE", "C1R2-N02", "GO_INVARIANTS_VERIFIED는 어떤 사전 자격의 원소도 아니고 GO_RECORD_ACCEPTED(사후)에만 있다", b05)

    def expand_dispatch(transitions):
        out = defaultdict(list)
        for t in transitions:
            sel = t["candidate_selector"]
            ks = [1] if sel == "1" else ([2, 3, 4] if sel == "2..4" else [int(sel)])
            for k in ks:
                out[k].append(t)
        return out

    def b06():
        tr = go["s09_s10_dispatch_uniqueness"]["dispatch_transitions"]
        exp = expand_dispatch(tr)
        counts = {k: sum(1 for t in exp[k] if t.get("dispatch_record_created")) for k in (1, 2, 3, 4)}
        stages_c1 = sorted({t["stage"] for t in exp[1] if t.get("dispatch_record_created")})
        ok = all(v == 1 for v in counts.values()) and stages_c1 == ["S09"]
        return {"per_candidate_dispatch_count": counts, "candidate_1_dispatch_stages": stages_c1}, ok
    run_guard("B-05", "B_N02_GO_RELEASE", "C1R2-N02", "S09∪S10 후보별 dispatch 전이 정확히 1회, 후보 1은 S09 단일 지점", b06)

    def b07():
        bad = copy.deepcopy(go)
        bad["s09_s10_dispatch_uniqueness"]["dispatch_transitions"].append({
            "candidate_selector": "1", "stage": "S10", "action": "CANDIDATE_DISPATCH", "from_substate": "PENDING",
            "to_substate": "GO_ALLOWED", "plan_from": "AUTHORIZED", "plan_to": "DISPATCH_MARKED", "dispatch_record_created": True})
        exp = expand_dispatch(bad["s09_s10_dispatch_uniqueness"]["dispatch_transitions"])
        counts = {k: sum(1 for t in exp[k] if t.get("dispatch_record_created")) for k in (1, 2, 3, 4)}
        return {"duplicate_model_counts": counts, "detected": counts[1] != 1}, counts[1] != 1
    run_guard("B-NEG-02", "B_N02_GO_RELEASE", "C1R2-N02", "[음성 대조] 첫 후보 dispatch 중복 모델(S09+S10)에서 중복 검출", b07, expected="DUPLICATE_DETECTED")

    def b08():
        e = elig_v["PRODUCT_START_ALLOWED"]
        no_goinv = "GO_INVARIANTS_VERIFIED" not in e["all_of"]
        same = set(e["all_of"]) == set(go["gates"]["CANDIDATE_PRESTART_ALLOWED"]["all_of"])
        forbidden_missing = set(e.get("forbidden_atoms", [])) & set(e["all_of"])
        go_rel = elig_v.get("GO_RELEASE_ALLOWED", {})
        same_go = set(go_rel.get("all_of", [])) == set(go["gates"]["GO_RELEASE_ALLOWED"]["all_of"])
        post = elig_v.get("GO_RECORD_ACCEPTED", {})
        post_ok = set(post.get("all_of", [])) == set(go["gates"]["GO_RECORD_ACCEPTED"]["all_of"])
        atom_post = elig_v["atoms"]["GO_INVARIANTS_VERIFIED"].get("postcondition") is True
        ok = no_goinv and same and not forbidden_missing and same_go and post_ok and atom_post
        return {"elig_view_has_GO_INVARIANTS_VERIFIED": not no_goinv, "prestart_equals_contract": same,
                "go_release_equals_contract": same_go, "go_record_equals_contract": post_ok, "atom_marked_postcondition": atom_post}, ok
    run_guard("B-06", "B_N02_GO_RELEASE", "C1R2-N02", "PATCH-04 적용 eligibility 뷰의 PRODUCT_START_ALLOWED가 R2.1 계약과 동일(순환 원소 제거)", b08)

    def b09():
        gs = cgo_v["candidate_stages"]["CANDIDATE_RUNNING"]["gate_sequence"]
        want = ["CANDIDATE_PRESTART_ALLOWED", "CHILD_FORK", "RUNNING_RECORD_PERSISTED", "GO_RELEASE_ALLOWED", "GO_SIGNAL_WRITTEN",
                "GO_SENT_PERSISTED", "GO_INVARIANTS_VERIFIED", "GO_RECORD_ACCEPTED"]
        cg_ids = [x["id"] for x in cgo_v["common_go_conditions"]]
        el = cgo_v["candidate_stages"]["CANDIDATE_ELIGIBILITY"]
        dp = cgo_v["candidate_stages"]["CANDIDATE_DISPATCH"]
        ok = (gs == want and "CG-11" in cg_ids and "CG-12" in cg_ids
              and el.get("evaluated_at_stages", {}).get("candidate_1", "").startswith("S09")
              and dp.get("dispatch_point", {}).get("candidate_1", "").startswith("S09")
              and "CHK-CG-09" in cgo_v["verification_checks"] and "CHK-CG-10" in cgo_v["verification_checks"] and "CHK-CG-11" in cgo_v["verification_checks"])
        return {"gate_sequence": gs, "cg_ids_tail": cg_ids[-2:], "candidate_1_eligibility_stage": el.get("evaluated_at_stages"), "dispatch_point": dp.get("dispatch_point")}, ok
    run_guard("B-07", "B_N02_GO_RELEASE", "C1R2-N02", "PATCH-05 적용 후보 계약: 사전→fork→RUNNING→GO_RELEASE→GO→GO_SENT→사후 검증 순서와 후보 1 S09 단일 지점", b09)

    def b10():
        st = {s["stage_id"]: s for s in seq_v["stages"]}
        s09 = st["S09"]; s10 = st["S10"]
        s09_txt = " ".join(s09["actions"])
        s10_gate = " ".join(s10["entry_gate"]); s10_act = " ".join(s10["actions"])
        s09_evaluates = any(a.strip().startswith("PRODUCT_START_ALLOWED") for a in s09["actions"])
        ok = ("후보 1 CANDIDATE_DISPATCH" in s09_txt and "CANDIDATE_ELIGIBILITY" in s09_txt
              and not s09_evaluates and "평가하지 않는다" in s09_txt
              and "후보 1 CANDIDATE_ELIGIBILITY" not in s10_act and "후보 1 CANDIDATE_DISPATCH" not in s10_act
              and "재평가·재영속하지 않는다" in s10_gate and "CANDIDATE_PRESTART_ALLOWED" in s10_act
              and "GO_RELEASE_ALLOWED" in s10_act and "GO_RECORD_ACCEPTED" in s10_act)
        return {"s09_actions_has_c1_dispatch": "후보 1 CANDIDATE_DISPATCH" in s09_txt, "s09_evaluates_PRODUCT_START_ALLOWED": s09_evaluates,
                "s10_reevaluates_c1": ("후보 1 CANDIDATE_ELIGIBILITY" in s10_act or "후보 1 CANDIDATE_DISPATCH" in s10_act)}, ok
    run_guard("B-08", "B_N02_GO_RELEASE", "C1R2-N02", "PATCH-06 적용 시퀀스 뷰: S09 후보 1 dispatch 단일, S10은 후보 1 Running부터", b10)

    # ================================================ GROUP C: N01
    n01 = C["c1-r2-1-ledger-common-rollback-boundary-contract.json"]

    def validate_n01(c):
        v = []
        for rid, rec in c["independent_records"].items():
            if rec.get("machine_write") is not False:
                v.append(rid + ":machine_write_not_false")
            if rec.get("storage_repo") == "iaas-evidence":
                v.append(rid + ":stored_in_common_repo")
            if rec.get("storage_domain") not in ("HK_APPROVALS", "HK_ANCHORS"):
                v.append(rid + ":not_hk_domain")
        for d in c["derivation_rules"]:
            if "BLOCKED" not in d["effect"]:
                v.append(d["rule_id"] + ":effect_not_blocked")
        for lvl in ("L-A1", "L-A2"):
            if lvl not in c["protection_levels"]:
                v.append("missing_" + lvl)
        # storage duplicity: independent records must not share storage repo with protected assets
        prot_repos = {x["repo"] for x in c["trust_boundaries"]["protected_assets"].values()}
        for rid, rec in c["independent_records"].items():
            if rec.get("storage_repo") in prot_repos:
                v.append(rid + ":same_repo_as_protected_asset")
        return v

    def c01():
        return {"violations": validate_n01(n01)}, not validate_n01(n01)
    run_guard("C-01", "C_N01_ROLLBACK_BOUNDARY", "C1R2-N01", "독립 기록(HK_RSC·HSA-P1·HSA-P2)이 HK 통제 저장소에 있고 기계 쓰기 불가, 공통 저장소 회귀 차단 상태 존재", c01)

    def c02():
        bad = copy.deepcopy(n01)
        bad["independent_records"]["HSA_P1"]["storage_repo"] = "iaas-evidence"
        bad["independent_records"]["HSA_P1"]["machine_write"] = True
        bad["independent_records"]["HSA_P1"]["storage_domain"] = "COMMON"
        v = validate_n01(bad)
        return {"mutated_violations": v}, len(v) > 0
    run_guard("C-NEG-01", "C_N01_ROLLBACK_BOUNDARY", "C1R2-N01", "[음성 대조] 독립 근거를 공통 저장소에 두는 모델에서 독립성 위반 검출", c02, expected="VIOLATION_DETECTED")

    def c03():
        rec = n01["independent_records"]
        rsc = rec["HK_RSC"]["verification_rule"]
        h1 = rec["HSA_P1"]["verification_rule"]; h2 = rec["HSA_P2"]["verification_rule"]
        ok = ("조상" in rsc and "동일" in rsc and "COMMON_REPO_REGRESSION_DETECTED" in rsc
              and "pre_assigned_consumption_request_id" in h1 and "CRR.request_id" in h1
              and "phase2_run_id" in h2 and "SECOND_PHASE2_START_AUTHORIZATION_CONFLICT" in h2)
        return {"rsc_ancestry_rule": "조상" in rsc, "hsa_p1_binds_crr_id": "pre_assigned_consumption_request_id" in h1, "hsa_p2_run_conflict": "SECOND_PHASE2_START_AUTHORIZATION_CONFLICT" in h2}, ok
    run_guard("C-02", "C_N01_ROLLBACK_BOUNDARY", "C1R2-N01", "RSC-V1(ref별 조상·동일 판정)·HSA1-V1(CRR.request_id 결합)·HSA2-V1(run 일치·충돌 차단) 규칙 존재", c03)

    def c04():
        ids = [d["rule_id"] for d in n01["derivation_rules"]]
        need = {"DER-01", "DER-02", "DER-03", "DER-04", "DER-05", "DER-06", "DER-07"}
        nr = n01["no_resume_evidence"]["rules"]
        ok = need.issubset(set(ids)) and len(nr) >= 5 and any("재개" in x for x in nr)
        return {"rule_ids": ids, "no_resume_rule_count": len(nr)}, ok
    run_guard("C-03", "C_N01_ROLLBACK_BOUNDARY", "C1R2-N01", "반례 A/B 파생 규칙 DER-01·DER-03과 미확인 재개 금지 근거 NR-01~05 존재", c04)

    def c05():
        ce = {x["id"]: x for x in n01["counterexample_coverage"]}
        ok = all(k in ce for k in ("CE-01b", "CE-02b")) and "BLOCKED" in ce["CE-01b"]["result"] and "BLOCKED" in ce["CE-02b"]["result"]
        return {"ce_ids": sorted(ce.keys())}, ok
    run_guard("C-04", "C_N01_ROLLBACK_BOUNDARY", "C1R2-N01", "직접 반례 A(CE-01b)·B(CE-02b)가 BLOCKED로 매핑", c05)

    def c06():
        cons = elig_v["CONSUMPTION_ELIGIBLE"]["all_of"]; disp = elig_v["DISPATCH_ELIGIBLE"]["all_of"]
        st = {s["stage_id"]: s for s in seq_v["stages"]}
        ok = ("HK_PHASE1_START_AUTHORIZATION_MATCHES" in cons and "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED" in cons
              and "HK_PHASE2_START_AUTHORIZATION_MATCHES" in disp and "COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED" in disp
              and any("HSA-P1" in x for x in st["S04"]["entry_gate"])
              and any("HSA-P2" in x for x in st["S09"]["entry_gate"])
              and any("HSA-P1.pre_assigned_consumption_request_id" in x for x in st["S05"]["actions"]))
        return {"consumption_added": cons[-3:], "dispatch_added": disp[-2:], "s04_gate_has_hsa_p1": any("HSA-P1" in x for x in st["S04"]["entry_gate"]),
                "s09_gate_has_hsa_p2": any("HSA-P2" in x for x in st["S09"]["entry_gate"])}, ok
    run_guard("C-05", "C_N01_ROLLBACK_BOUNDARY", "C1R2-N01", "PATCH-04·06 적용 뷰: S04·S08·S09 진입 조건과 S05 CRR 결합에 독립 기록 원소 편입", c06)

    # ================================================ GROUP D: N03
    n03 = C["c1-r2-1-anchor-seq-and-checkpoint-contract.json"]
    anc_v = views["PATCH-03"]

    def validate_anchor_seq(seq, contract):
        errs = []
        K2R = contract["kind_to_allowed_reasons"]
        if not seq:
            return ["empty"]
        if seq[0]["anchor_seq"] != 0 or seq[0]["anchor_kind"] != "A0_GENESIS" or seq[0]["checkpoint_reason"] != "GENESIS":
            errs.append("VR-01")
        for i, s in enumerate(seq):
            if s["anchor_seq"] != i:
                errs.append("VR-02:seq_gap_or_dup_at_index_%d" % i)
        byseq = defaultdict(set)
        for s in seq:
            byseq[s["anchor_seq"]].add(s.get("payload_sha256"))
        for sq, ps in byseq.items():
            if len(ps) > 1:
                errs.append("ANCHOR_CONFLICT:seq_%s" % sq)
        for s in seq:
            if s["anchor_kind"] not in contract["anchor_kind_enum"]:
                errs.append("VR-03:kind")
            elif s["checkpoint_reason"] not in K2R[s["anchor_kind"]]:
                errs.append("VR-03:reason")
        kinds = [s["anchor_kind"] for s in seq]
        if (kinds.count("A0_GENESIS") != 1 or kinds.count("A1_CONSUMPTION_OWNERSHIP") != 1
                or kinds.count("A2_EXECUTION_PROGRESS") < 1 or kinds.count("A3_FINAL") != 1):
            errs.append("VR-04:kind_quota")
        if kinds[-1] != "A3_FINAL":
            errs.append("VR-04:a3_not_last")
        a1_idx = [i for i, s in enumerate(seq) if s["anchor_kind"] == "A1_CONSUMPTION_OWNERSHIP"]
        pre_final = [i for i, s in enumerate(seq) if s["checkpoint_reason"] == "PRE_FINAL_ACCEPTANCE"]
        a3_idx = [i for i, s in enumerate(seq) if s["anchor_kind"] == "A3_FINAL"]
        if not pre_final or (a3_idx and min(pre_final) > min(a3_idx)):
            errs.append("VR-05:pre_final_missing_before_a3")
        if a1_idx:
            for i, s in enumerate(seq):
                if s["checkpoint_reason"] in ("FIRST_DISPATCH_FIXED", "CANDIDATE_PROGRESS", "PRE_FINAL_ACCEPTANCE") and i < a1_idx[0]:
                    errs.append("VR-06:a1_after_%s" % s["checkpoint_reason"])
        subj, fdf = set(), 0
        for s in seq:
            if s["checkpoint_reason"] == "CANDIDATE_PROGRESS":
                x = s.get("subject_candidate_order")
                if x in subj:
                    errs.append("VR-08:dup_candidate_progress")
                subj.add(x)
            if s["checkpoint_reason"] == "FIRST_DISPATCH_FIXED":
                fdf += 1
        if fdf > 1:
            errs.append("VR-08:dup_first_dispatch")
        return errs

    def d01():
        n = validate_anchor_seq(n03["normal_example_sequence"], n03)
        r = validate_anchor_seq(n03["recovery_example_sequence"], n03)
        return {"normal_errors": n, "recovery_errors": r,
                "normal_seqs": [(x["anchor_seq"], x["anchor_kind"], x["checkpoint_reason"]) for x in n03["normal_example_sequence"]]}, (not n and not r)
    run_guard("D-01", "D_N03_ANCHOR_SEQ", "C1R2-N03", "정상 6앵커(A0,A1,A2×3,A3 = seq 0..5)와 복구 선행 시퀀스 수락", d01)

    def d02():
        base = n03["normal_example_sequence"]
        cases = {}
        conflict = copy.deepcopy(base[:3]) + [{"anchor_seq": 2, "anchor_kind": "A2_EXECUTION_PROGRESS", "checkpoint_reason": "CANDIDATE_PROGRESS", "subject_candidate_order": 1, "payload_sha256": "px"}] + copy.deepcopy(base[4:])
        cases["fixed_seq_two_A2"] = validate_anchor_seq(conflict, n03)
        gap = [base[0], dict(base[1], anchor_seq=2), dict(base[4], anchor_seq=3), dict(base[5], anchor_seq=4)]
        cases["gap"] = validate_anchor_seq(gap, n03)
        a3early = [base[0], base[1], {"anchor_seq": 2, "anchor_kind": "A3_FINAL", "checkpoint_reason": "FINAL_FIXED", "payload_sha256": "pz"}]
        cases["a3_before_pre_final"] = validate_anchor_seq(a3early, n03)
        dua1 = [base[0], base[1], dict(base[1], anchor_seq=2, payload_sha256="p1b")] + [dict(x, anchor_seq=x["anchor_seq"] + 1) for x in base[4:]]
        cases["two_A1"] = validate_anchor_seq(dua1, n03)
        badreason = [base[0], {"anchor_seq": 1, "anchor_kind": "A1_CONSUMPTION_OWNERSHIP", "checkpoint_reason": "GENESIS", "payload_sha256": "p1"}]
        cases["wrong_reason"] = validate_anchor_seq(badreason, n03)
        allrej = all(len(v) > 0 for v in cases.values())
        return {"case_errors": {k: v[:2] for k, v in cases.items()}, "all_rejected": allrej}, allrej
    run_guard("D-NEG-01", "D_N03_ANCHOR_SEQ", "C1R2-N03", "[음성 대조] 고정 seq A2 충돌·간격·A3 선행·A1 중복·사유 불일치 각각 무효 판정", d02, expected="ALL_REJECTED")

    def d03():
        orig = load(os.path.join(R2A, "contracts", "c1-r2a-anchor-cadence-contract.json"))
        a2 = orig["anchors"]["A2"]
        fixed = a2.get("anchor_seq")
        points = len(a2.get("mandatory_timing", [])) + len(a2.get("optional_timing", []))
        defect = (fixed == 2 and points > 1)
        return {"original_A2_anchor_seq": fixed, "original_A2_issuance_points": points,
                "a2_optional_points_count": len(orig.get("a2_optional_points", [])), "defect_reproduced": defect}, defect
    run_guard("D-NEG-02", "D_N03_ANCHOR_SEQ", "C1R2-N03", "[음성 대조] R2 원본 anchor 계약의 'A2 seq=2 고정 + A2 다중 발급' 동시 성립(충돌 필연) 검출", d03, expected="DEFECT_REPRODUCED")

    def d04():
        a2 = anc_v["anchors"]["A2"]
        rules = " ".join(anc_v["anchor_chain_rules"])
        ok = ("anchor_seq" not in a2 and a2.get("anchor_seq_assignment", {}).get("mode") == "DYNAMIC_GLOBAL_UNIQUE"
              and "전역" in anc_v["anchor_seq_rule_r2_1"]["scope"]
              and "종류별 고정 순번 없음" in anc_v["anchor_seq_rule_r2_1"]["assignment"]
              and "FIRST_DISPATCH_FIXED" in anc_v["selective_checkpoints_r2_1"]
              and "candidate receipt" in anc_v["selective_checkpoints_r2_1"]["FIRST_DISPATCH_FIXED"].get("not_required", [])
              and "AC-08 (R2.1)" in rules and "AC-09 (R2.1)" in rules)
        return {"A2_has_fixed_anchor_seq": "anchor_seq" in a2, "A2_assignment": a2.get("anchor_seq_assignment"),
                "first_dispatch_fixed_defined": "FIRST_DISPATCH_FIXED" in anc_v["selective_checkpoints_r2_1"]}, ok
    run_guard("D-02", "D_N03_ANCHOR_SEQ", "C1R2-N03", "PATCH-03 적용 앵커 뷰: A2 고정 seq 제거·동적 전역 순번·선택 고정점 정의", d04)

    # ================================================ GROUP E: N04
    n04 = C["c1-r2-1-credential-scope-group-contract.json"]
    auth_v = views["PATCH-07"]

    def e01():
        orig = load(os.path.join(R2B, "contracts", "c1-approval-and-authority-boundary.json"))
        rows = orig["credential_permission_matrix"]["rows"]; cols = orig["credential_permission_matrix"]["columns"]
        summary = {}
        ok = True
        for r in rows:
            if "HK_OPERATOR_INTERACTIVE" in r["credential_id"]:
                continue  # 인간 대화형 세션 — 기계 자격 아님
            perms = sorted({r.get(col) for col in cols if r.get(col) not in ("no access", "none", None)})
            summary[r["credential_id"]] = perms
            if len(perms) > 1:
                ok = False
        return {"per_credential_distinct_permission_sets": summary}, ok
    run_guard("E-01", "E_N04_SCOPE_GROUP", "C1R2-N04", "R2-B 원본 권한 행렬에서 자격별 권한 집합 균일성 실측(집합 크기 ≤1)", e01)

    def e02():
        orig = load(os.path.join(R2B, "contracts", "c1-approval-and-authority-boundary.json"))
        hk = [r for r in orig["credential_permission_matrix"]["rows"] if r["credential_id"] == "CRED-HK-READER"][0]
        cd = [d for d in orig["credential_definitions"] if d["credential_id"] == "CRED-HK-READER"][0]
        ok = (hk["iaas-approvals"] == "contents: read" and hk["iaas-anchors"] == "contents: read"
              and hk["iaas-evidence"] == "no access" and hk["iaas-sim"] == "no access"
              and set(cd["repository_scope"].keys()) == {"iaas-approvals", "iaas-anchors"}
              and all("contents: read" in v for v in cd["repository_scope"].values()))
        return {"matrix_row": hk, "definition_scope": cd["repository_scope"]}, ok
    run_guard("E-02", "E_N04_SCOPE_GROUP", "C1R2-N04", "CRED-HK-READER가 정확히 두 저장소에 동일 contents: read, 나머지 no access", e02)

    def validate_groups(groups):
        v = []
        seen = set()
        for g in groups:
            cid = g["credential_id"]
            if cid in seen:
                v.append(cid + ":duplicate_credential_entry")
            seen.add(cid)
            if g.get("repository_count") != len(g.get("repositories", [])):
                v.append(cid + ":count_mismatch")
            if g.get("repositories") and not g.get("uniform_permission_set"):
                v.append(cid + ":empty_uniform_permission_set")
            over = g.get("per_repository_overrides")
            if over and len(set(json.dumps(x, sort_keys=True) for x in over.values())) > 1:
                v.append(cid + ":non_uniform_permissions")
        return v

    def e03():
        v = validate_groups(n04["credential_scope_groups"])
        hk = [g for g in n04["credential_scope_groups"] if g["credential_id"] == "CRED-HK-READER"][0]
        ok = (not v and hk["repositories"] == ["iaas-approvals", "iaas-anchors"] and hk["uniform_permission_set"] == {"contents": "read"}
              and hk["repository_count"] == 2 and "phase_1_reads" in n04["hk_reader_two_repo_reading_structure"]
              and "phase_2_reads" in n04["hk_reader_two_repo_reading_structure"])
        return {"group_violations": v, "hk_reader_group": {"repositories": hk["repositories"], "uniform_permission_set": hk["uniform_permission_set"]}}, ok
    run_guard("E-03", "E_N04_SCOPE_GROUP", "C1R2-N04", "R2.1 범위 그룹 계약: 자격당 1그룹·균일 권한, HK Reader 2저장소 읽기 구조 명시", e03)

    def e04():
        bad = copy.deepcopy(n04["credential_scope_groups"])
        for g in bad:
            if g["credential_id"] == "CRED-HK-READER":
                g["per_repository_overrides"] = {"iaas-approvals": {"contents": "read"}, "iaas-anchors": {"contents": "write"}}
        v = validate_groups(bad)
        return {"mutated_violations": v}, len(v) > 0
    run_guard("E-NEG-01", "E_N04_SCOPE_GROUP", "C1R2-N04", "[음성 대조] 한 자격에 저장소별 상이 권한 모델 → 균일성 위반 검출", e04, expected="VIOLATION_DETECTED")

    def e05():
        phrases = n04["forbidden_phrasings"]
        hits = []

        def walk(o, path, key):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("forbidden_phrasings", "r2_defect"):
                        continue
                    walk(v, path + "." + k if path else k, k)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, "%s[%d]" % (path, i), key)
            elif isinstance(o, str):
                for p in phrases:
                    if p in o:
                        hits.append({"path": path, "phrase": p})
        for name, c in C.items():
            walk(c, name, None)
        # active-design text (design principle) must use the canonical group phrasing
        ok = not hits and "명시적 저장소 범위 그룹" in n04["canonical_principle_ko"]
        return {"forbidden_phrase_hits": hits[:5], "hit_count": len(hits)}, ok
    run_guard("E-04", "E_N04_SCOPE_GROUP", "C1R2-N04", "R2.1 활성 계약 문구에 금지 표현('토큰 1개당 저장소 1개' 등) 0건, 정본 문구 사용", e05)

    def e06():
        pds = auth_v.get("design_principle_ko", "")
        groups = auth_v.get("repository_scope_groups", [])
        hk = [g for g in groups if g["credential_id"] == "CRED-HK-READER"]
        ok = ("명시적 저장소 범위 그룹" in pds and len(groups) == 4 and hk and hk[0]["repositories"] == ["iaas-approvals", "iaas-anchors"]
              and hk[0]["uniform_permission_set"] == {"contents": "read"}
              and auth_v["credential_definitions"][2].get("scope_group_id") == "HK_APPROVAL_ANCHOR_READ_GROUP")
        return {"design_principle_ko_present": bool(pds), "repository_scope_groups": len(groups)}, ok
    run_guard("E-05", "E_N04_SCOPE_GROUP", "C1R2-N04", "PATCH-07 적용 권한 계약 뷰: 범위 그룹·균일 권한·HK Reader 그룹 일치", e06)

    # ================================================ GROUP F: N05
    n05 = C["c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json"]

    def f01():
        st = {s["stage_id"]: s for s in n05["stages"]}
        l1 = st["L1_PRE_ISSUANCE_POLICY"]; l2 = st["L2_POST_ISSUANCE_EFFECTIVE_PERMISSION"]
        ok = (l1["requires_actual_issued_credential"] is False and l2["requires_actual_issued_credential"] is True
              and l2["gate_id"] == "S04-G1" and any("실제 발급된 토큰의 실효 권한" in x or "실제 발급" in x for x in l1["explicitly_excludes"])
              and len(l1["evidence_required"]) == 5 and len(l2["evidence_required"]) == 5
              and "L3_EXECUTION_TIME" in st and "L4_POST_END" in st)
        return {"stages": list(st.keys()), "L1_requires_issued_credential": l1["requires_actual_issued_credential"],
                "L2_requires_issued_credential": l2["requires_actual_issued_credential"], "evidence_counts": [len(l1["evidence_required"]), len(l2["evidence_required"])]}, ok
    run_guard("F-01", "F_N05_CREDENTIAL_LIFECYCLE", "C1R2-N05", "발급 전(#27, 실발급 자격 불요)·발급 후(S04-G1, 실발급 자격 요구)·실행 직전·종료 후 4단계 분리", f01)

    def f02():
        order = n05["lifecycle_order"]
        def pos(sub):
            for i, x in enumerate(order):
                if sub in x:
                    return i
            return -1
        idx = {"L1": pos("L1_PRE_ISSUANCE_POLICY"), "d7": pos("S03 HK-D7"), "issue": pos("HK 실제 자격 발급"),
               "L2": pos("L2_POST_ISSUANCE_EFFECTIVE_PERMISSION"), "s04": pos("S04..S06"), "L3": pos("L3_EXECUTION_TIME"),
               "s10": pos("S10 제품 실행"), "L4": pos("L4_POST_END")}
        ok = all(v >= 0 for v in idx.values()) and idx["L1"] < idx["d7"] < idx["issue"] < idx["L2"] < idx["s04"] < idx["L3"] < idx["s10"] < idx["L4"]
        return {"positions": idx}, ok
    run_guard("F-02", "F_N05_CREDENTIAL_LIFECYCLE", "C1R2-N05", "수명주기 순서: #27 < HK-D7 < 자격 발급 < S04-G1 < S04 < S08/GO < S10 < 종료 후", f02)

    def validate_ordering(contract):
        order = contract["lifecycle_order"]
        def pos(sub):
            for i, x in enumerate(order):
                if sub in x:
                    return i
            return -1
        issue = pos("HK 실제 자격 발급")
        v = []
        for s in contract["stages"]:
            if s.get("requires_actual_issued_credential") is True:
                key = s["stage_id"]
                p = pos(key)
                if p < 0 or p <= issue:
                    v.append(key + ":before_or_at_issuance")
        return v

    def f03():
        good = validate_ordering(n05)
        bad = copy.deepcopy(n05)
        bad["stages"][0]["requires_actual_issued_credential"] = True
        v = validate_ordering(bad)
        return {"contract_violations": good, "mutated_violations": v}, (not good and len(v) > 0)
    run_guard("F-NEG-01", "F_N05_CREDENTIAL_LIFECYCLE", "C1R2-N05", "[음성 대조] #27이 실제 발급 자격을 요구하는 모델 → 순서 모순 검출(본 계약은 0)", f03, expected="CONTRADICTION_DETECTED_IN_MUTANT_NONE_IN_CONTRACT")

    def f04():
        d = n05["pre_a_item_27_exact_evidence_definition"]
        ok = (len(d["satisfied_when"]) == 5 and d["all_required"] is True
              and any("실효 권한" in x for x in d["not_satisfied_by"]) and "NOT_RUN" in d["current_status"])
        return {"satisfied_when_count": len(d["satisfied_when"]), "not_satisfied_by": d["not_satisfied_by"], "current_status": d["current_status"]}, ok
    run_guard("F-03", "F_N05_CREDENTIAL_LIFECYCLE", "C1R2-N05", "PRE-A #27 충족 증거 정의(E27-01~05)와 비충족 사유(실효 권한 등) 명시, 상태 NOT_RUN 유지", f04)

    def f05():
        l2 = [s for s in n05["stages"] if s["stage_id"] == "L2_POST_ISSUANCE_EFFECTIVE_PERMISSION"][0]
        blob = json.dumps(l2, ensure_ascii=False)
        need = ["저장소 범위", "권한 집합", "수명주기", "접근 결과", "발급 주체", "후보"]
        miss = [x for x in need if x not in blob]
        return {"missing_topics": miss}, not miss
    run_guard("F-04", "F_N05_CREDENTIAL_LIFECYCLE", "C1R2-N05", "S04-G1 증거 6요소(선택 저장소 범위·권한 집합·수명주기·대상별 접근 결과·발급 주체 분리·후보 분리) 포함", f05)

    def f06():
        lc = auth_v.get("credential_lifecycle_r2_1", {})
        cons = elig_v["CONSUMPTION_ELIGIBLE"]["all_of"]
        ok = (any(s.get("gate_id") == "S04-G1" for s in lc.get("stages", []))
              and lc.get("added_consumption_eligible_atom") == "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED"
              and "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" in cons)
        return {"authority_view_stage_gates": [s.get("gate_id") for s in lc.get("stages", [])],
                "consumption_eligible_has_post_issuance_atom": "POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED" in cons}, ok
    run_guard("F-05", "F_N05_CREDENTIAL_LIFECYCLE", "C1R2-N05", "PATCH-04·07 적용 뷰: CONSUMPTION_ELIGIBLE에 S04-G1 원소 편입·수명주기 단계 연결", f06)

    # ================================================ GROUP G: N06
    n06 = C["c1-r2-1-s08-timing-unification-contract.json"]
    mapc = C["c1-r2-1-measurement-phase-mapping-contract.json"]
    prea_v = views["PATCH-01"]
    man_v = views["PATCH-02"]

    SIGS = ["실제 실행 VM 생성 → [이 계층] → PRE-B → 원장 승인 소비 → DURABLE GO → 제품 후보", "원장 소비 전 차단(exit 78)"]
    OLD_MP = "PRE-A + EXECUTION_PRE_CONSUME + POST"
    EXCLUDED_KEYS = {"old_active_value", "rejected_legacy_value", "rejected_legacy_values", "expected_old",
                     "active_stale_tokens", "stale_detection_rule", "r2_original_detection_baseline",
                     "verifier_checks", "patched_view_expected"}

    def stale_hits(obj):
        hits = []

        def walk(o, path, key):
            if isinstance(o, dict):
                if o.get("historical") is True:
                    return
                for k, v in o.items():
                    if k in EXCLUDED_KEYS:
                        continue
                    walk(v, path + "." + k if path else k, k)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, "%s[%d]" % (path, i), key)
            elif isinstance(o, str):
                for s in SIGS:
                    if s in o:
                        hits.append({"path": path, "signature": s[:20]})
                if o == OLD_MP:
                    hits.append({"path": path, "signature": "OLD_MEASUREMENT_PHASE_VALUE"})
        walk(obj, "", None)
        return hits

    def g01():
        orig = load(os.path.join(R2C, "01-PRE-A-28-CHECKLIST-R2.json"))
        hits = stale_hits(orig)
        s08 = open(os.path.join(R2C, "01-PRE-A-28-CHECKLIST-R2.json"), encoding="utf-8").read().count("S08")
        rv = orig["c1_execution_environment_revalidation"]
        ok = len(hits) >= 2 and s08 == 0 and "원장 소비 전" in rv["on_mismatch"][0]
        return {"original_stale_hits": hits, "original_S08_exact_match_count": s08, "original_position": rv["position"]}, ok
    run_guard("G-NEG-01", "G_N06_S08_UNIFICATION", "C1R2-N06", "[음성 대조] R2-C 원본 PRE-A JSON에서 구형 소비 전 재검증 객체·지시 검출(S08 0건)", g01, expected="STALE_DETECTED_IN_ORIGINAL")

    def g02():
        orig = load(os.path.join(R2C, "execution-input-manifest.json"))
        n = sum(1 for e in orig["entries"] if e.get("measurement_phase") == OLD_MP)
        return {"original_entries_with_pre_consume": n, "entries": len(orig["entries"])}, (n == 445 and len(orig["entries"]) == 445)
    run_guard("G-NEG-02", "G_N06_S08_UNIFICATION", "C1R2-N06", "[음성 대조] R2-C 원본 manifest 445건 measurement_phase 구형 값 검출", g02, expected="445_STALE_DETECTED")

    def g03():
        hits = stale_hits(prea_v)
        rv = prea_v["c1_execution_environment_revalidation"]
        om = " ".join(rv["on_mismatch"])
        ok = (not hits and "S08" in rv["position"] and rv.get("revalidation_stage") == "S08"
              and rv.get("pre_consumption_revalidation_required") is False and rv.get("vm1_product_input_access_required") is False
              and "approval_consumed=true" in om and "approval_reuse_allowed=false" in om and "automatic_retry=false" in om
              and "product_started=false" in om and "execution=BLOCKED" in om
              and rv == n06["pre_a_json_replacement_object"])
        return {"patched_stale_hits": hits, "position": rv["position"], "revalidation_stage": rv.get("revalidation_stage"),
                "equals_contract_object": rv == n06["pre_a_json_replacement_object"]}, ok
    run_guard("G-01", "G_N06_S08_UNIFICATION", "C1R2-N06", "PATCH-01 적용 PRE-A JSON 뷰: 구형 활성 잔존 0, S08 시점·S08 실패 보존 필드 일치", g03)

    def g04():
        orig = load(os.path.join(R2C, "execution-input-manifest.json"))
        hits = stale_hits(man_v)
        vals = {e.get("measurement_phase") for e in man_v["entries"]}
        changed = 0
        other_diff = 0
        for a, b in zip(orig["entries"], man_v["entries"]):
            if a.get("measurement_phase") != b.get("measurement_phase"):
                changed += 1
            aa = copy.deepcopy(a); bb = copy.deepcopy(b)
            aa.pop("measurement_phase", None); bb.pop("measurement_phase", None)
            if aa != bb:
                other_diff += 1
        top_new = sorted(set(man_v.keys()) - set(orig.keys()))
        top_changed = [k for k in orig if k in man_v and orig[k] != man_v[k] and k != "entries"]
        ok = (not hits and vals == {"PRE-A + S08_EXECUTION_VM_REVALIDATION + POST"} and changed == 445 and other_diff == 0
              and top_new == ["measurement_phase_contract_r2_1"] and not top_changed)
        return {"patched_stale_hits": hits, "distinct_measurement_phase_values": sorted(vals), "entries_changed": changed,
                "other_entry_field_diffs": other_diff, "top_level_added": top_new, "top_level_changed": top_changed}, ok
    run_guard("G-02", "G_N06_S08_UNIFICATION", "C1R2-N06", "PATCH-02 적용 manifest 뷰: 445/445 새 시점 값, 다른 필드 변경 0, 구형 활성 0", g04)

    def g05():
        hits = {}
        for name, c in C.items():
            h = stale_hits(c)
            if h:
                hits[name] = h[:3]
        return {"contracts_with_stale_hits": hits}, not hits
    run_guard("G-03", "G_N06_S08_UNIFICATION", "C1R2-N06", "R2.1 계약 7종 활성 문구에 구형 소비 전 지시 0건", g05)

    def g06():
        fpc = load(os.path.join(R2A, "contracts", "c1-r2a-failure-preservation-contract.json"))
        f01 = [x for x in fpc["failure_cases"] if x["id"] == "F-01"][0]
        at = n06["active_timing"]; sf = at["s08_failure_fields"]
        inv = fpc["mandatory_invariants_after_vm2_failure"]
        ok = (f01["approval_consumed_after"] is True and f01["product_started_after"] is False and f01["approval_reuse_allowed"] is False
              and f01["automatic_retry"] is False and at["S08_FAILURE_PRESERVES_CONSUMPTION"] is True
              and sf["approval_consumed"] == f01["approval_consumed_after"] and sf["product_started"] == f01["product_started_after"]
              and sf["approval_reuse_allowed"] == f01["approval_reuse_allowed"] and sf["automatic_retry"] == f01["automatic_retry"]
              and inv["approval_consumed"] is True and inv["approval_reuse_allowed"] is False and inv["automatic_retry"] is False)
        return {"R2A_F01": {"approval_consumed_after": f01["approval_consumed_after"], "product_started_after": f01["product_started_after"],
                            "approval_reuse_allowed": f01["approval_reuse_allowed"], "automatic_retry": f01["automatic_retry"]},
                "R2_1_s08_failure_fields": sf}, ok
    run_guard("G-04", "G_N06_S08_UNIFICATION", "C1R2-N06", "S08 실패 보존 필드가 R2-A failure-preservation 계약(F-01·불변식)과 일치", g06)

    def g07():
        md = open(os.path.join(HERE, "patches", "PATCH-09-prea-md-addendum.md"), encoding="utf-8").read()
        pos = n06["pre_a_json_replacement_object"]["position"]
        invs = n06["semantic_regression_invariants"]
        ok = (pos in md and "VM2_REVALIDATION_STAGE=S08" in md and "S08_FAILURE_PRESERVES_CONSUMPTION=true" in md
              and "ACTIVE_EXECUTION_PRE_CONSUME_INPUT_MEASUREMENT=0" in md
              and all(k in invs for k in ("ACTIVE_EXECUTION_PRE_CONSUME_INPUT_MEASUREMENT", "VM2_REVALIDATION_STAGE", "S08_FAILURE_PRESERVES_CONSUMPTION", "ACTIVE_SEQUENCE_ID")))
        return {"position_in_md": pos in md, "invariants_in_contract": sorted(invs.keys())}, ok
    run_guard("G-05", "G_N06_S08_UNIFICATION", "C1R2-N06", "PATCH-09 PRE-A MD 부록 활성 시점 문구가 JSON·R2.1 계약과 일치", g07)

    def g08():
        si = prea_v.get("semantic_invariants", {})
        want = {"ACTIVE_EXECUTION_PRE_CONSUME_INPUT_MEASUREMENT": 0, "ACTIVE_VM2_REVALIDATION_BEFORE_CONSUMPTION": 0,
                "VM1_PRODUCT_INPUT_ACCESS_REQUIRED": False, "VM2_REVALIDATION_STAGE": "S08",
                "S08_FAILURE_PRESERVES_CONSUMPTION": True, "ACTIVE_SEQUENCE_ID": "C1-R2A-SEQ-1"}
        bad = {k: si.get(k) for k, v in want.items() if si.get(k) != v}
        keep = all(k in si for k in ("PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER", "FINAL_RESULT_CREATOR_IS_C1_GUARD"))
        return {"mismatch": bad, "original_n09_invariants_kept": keep}, (not bad and keep)
    run_guard("G-06", "G_N06_S08_UNIFICATION", "C1R2-N06", "PATCH-01 적용 뷰 semantic_invariants 6종이 Astra §13.3 C 값과 일치(기존 N09 4종 유지)", g08)

    def g09():
        mp = mapc["mapping_rule"]
        ok = (mp["rejected_legacy_value"] == OLD_MP and mp["active_value"] == "PRE-A + S08_EXECUTION_VM_REVALIDATION + POST"
              and mapc["counts"] == {"entries_total": 445, "entries_changed": 445, "entries_unchanged": 0}
              and mapc["target_sha256"] == sha256_file(os.path.join(R2C, "execution-input-manifest.json")))
        return {"mapping_rule": mp, "counts": mapc["counts"], "target_sha_matches_original": mapc["target_sha256"] == sha256_file(os.path.join(R2C, "execution-input-manifest.json"))}, ok
    run_guard("G-07", "G_N06_S08_UNIFICATION", "C1R2-N06", "측정 시점 매핑 계약의 구형→신형 매핑·445건·원본 해시 일치", g09)

    # ================================================ output
    for e in errs:
        add("X-ERR", "X_RUNTIME", "RUNTIME", "실행 중 오류", "none", e, False)

    passed = sum(1 for r in RESULTS if r["passed"])
    failed = [r["id"] for r in RESULTS if not r["passed"]]
    neg = [r for r in RESULTS if r["kind"] == "NEGATIVE_CONTROL"]
    neg_ok = sum(1 for r in neg if r["passed"])
    by_group = defaultdict(lambda: {"total": 0, "passed": 0})
    for r in RESULTS:
        by_group[r["group"]]["total"] += 1
        if r["passed"]:
            by_group[r["group"]]["passed"] += 1

    findings_covered = {k: [r["id"] for r in RESULTS if k in r["finding"]] for k in
                        ("C1R2-N01", "C1R2-N02", "C1R2-N03", "C1R2-N04", "C1R2-N05", "C1R2-N06")}

    result = {
        "record_type": "IAAS_C1_R2_1_INTEGRATED_VERIFICATION_RESULT",
        "schema": "iaas-c1-r2-1.verification-result.1",
        "work_unit": "IAAS-C1-REMEDIATION-DESIGN-01-R2.1",
        "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-022",
        "source_round": 3,
        "run_at_kst": run_at,
        "verifier": {"file": "verify_r2_1_integrated.py", "sha256": sha256_file(os.path.abspath(__file__)), "bytes": os.path.getsize(os.path.abspath(__file__))},
        "workspace_root": WS,
        "r2_originals_roots": {"R2A": os.path.relpath(R2A, WS), "R2B": os.path.relpath(R2B, WS), "R2C": os.path.relpath(R2C, WS)},
        "summary": {
            "total_checks": len(RESULTS), "passed": passed, "failed": len(failed), "failed_ids": failed,
            "positive_controls": len(RESULTS) - len(neg), "negative_controls": len(neg), "negative_controls_detected": neg_ok,
            "groups": dict(by_group),
            "gate_result": "PASS" if not failed else "FAIL",
            "findings_checks": findings_covered,
        },
        "patched_views": patched,
        "truth_table": [r for r in RESULTS if r["id"] == "B-02"][0]["actual"].get("rows", []),
        "checks": RESULTS,
        "boundary": {"approval_issued": False, "real_execution_layer_ready": False, "pre_a": "NOT_RUN", "hk_d7": "NOT_ISSUED",
                      "real_product_663": "NOT_RUN", "execution": "BLOCKED", "d03_isolated": True, "d03_mixed": False, "iaas_only": True},
        "notes": [
            "모든 판정은 R2 원본 3폴더(읽기 전용)·R2.1 계약·패치 파일을 읽어 계산했다. 결과값을 소스에 하드코딩하지 않는다.",
            "음성 대조(그룹 *-NEG-*)는 알려진 결함 모델에서 검출기가 실제로 결함을 찾아내는지 확인한다.",
            "이 검사기는 설계·정적 검사다. 실제 조직·자격·PRE-A·제품 실행은 수행하지 않는다.",
        ],
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("SUMMARY total=%d passed=%d failed=%d negative_controls=%d/%d gate=%s" % (
        len(RESULTS), passed, len(failed), neg_ok, len(neg), result["summary"]["gate_result"]))
    for r in RESULTS:
        print("%-14s %-4s %s | %s" % (r["id"], "OK" if r["passed"] else "FAIL", r["group"], r["description"]))
        if not r["passed"]:
            print("    actual:", json.dumps(r["actual"], ensure_ascii=False)[:600])
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
