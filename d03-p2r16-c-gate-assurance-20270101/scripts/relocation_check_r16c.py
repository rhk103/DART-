#!/usr/bin/env python3
"""D-03 P2-R16-C — relocated-path reproduction check.

Copies the R16-C package and the three read-only evidence roots (frozen R10-G, golden baseline
R14-G, candidate R15-G) into a temporary relocated layout, re-runs the FULL gate evaluation and the
matrix judgment there, and compares every output with the in-place run (generatedAt excluded).
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
DOWNLOADS = os.path.dirname(PACKAGE_ROOT)


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def tree_digest(root):
    items = []
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            if os.path.isfile(p):
                items.append((os.path.relpath(p, root).replace(os.sep, "/"), sha_file(p)))
    h = hashlib.sha256()
    for rel, d in sorted(items):
        h.update(f"{d}  {rel}\n".encode())
    return h.hexdigest(), len(items)


def strip_generated(o):
    o = json.loads(json.dumps(o))
    for k in ("generatedAt",):
        o.pop(k, None)
    if isinstance(o.get("evidenceConfirmation"), dict):
        o["evidenceConfirmation"].pop("matrixGeneratedAt", None)
    if isinstance(o.get("gateEvaluation"), dict):
        o["gateEvaluation"].pop("generatedAt", None)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tmp-root", default="/workspace/tmp_r16c")
    ap.add_argument("--frozen", default=os.path.join(DOWNLOADS, "d03-p2r10-g-final-integrated-20261230"))
    ap.add_argument("--golden-baseline", default=os.path.join(DOWNLOADS, "d03-p2r14-g-final-integrated-20261231"))
    ap.add_argument("--candidate", default=os.path.join(DOWNLOADS, "d03-p2r15-g-final-integrated-20261231"))
    ap.add_argument("--r13-baseline", default=os.path.join(DOWNLOADS, "d03-p2r13-g-final-integrated-20261231"))
    ap.add_argument("--out", default=os.path.join(PACKAGE_ROOT, "results", "r16-reproduction-compare.json"))
    a = ap.parse_args()

    base = os.path.join(a.tmp_root, "relocated")
    if os.path.exists(base):
        shutil.rmtree(base)
    os.makedirs(base)
    pkg_cp = os.path.join(base, os.path.basename(PACKAGE_ROOT))
    root_cp = os.path.join(base, os.path.basename(a.frozen.rstrip("/")))
    gbase_cp = os.path.join(base, os.path.basename(a.golden_baseline.rstrip("/")))
    cand_cp = os.path.join(base, os.path.basename(a.candidate.rstrip("/")))
    r13_cp = os.path.join(base, os.path.basename(a.r13_baseline.rstrip("/")))
    shutil.copytree(PACKAGE_ROOT, pkg_cp, ignore=shutil.ignore_patterns("logs", "SHA256SUMS.txt", "__pycache__"))
    shutil.copytree(a.frozen, root_cp)
    shutil.copytree(a.golden_baseline, gbase_cp)
    shutil.copytree(a.candidate, cand_cp)
    shutil.copytree(a.r13_baseline, r13_cp)

    env = dict(os.environ); env["PYTHONDONTWRITEBYTECODE"] = "1"
    reloc_eval = os.path.join(pkg_cp, "results", "r16-relocated-evaluation.json")
    p1 = subprocess.run([sys.executable, "-B", os.path.join(pkg_cp, "scripts", "gate_evaluator_r16.py"),
                         "--root", root_cp, "--mode", "FULL", "--out", reloc_eval],
                        capture_output=True, text=True, env=env, cwd=pkg_cp)
    eval_stdout = p1.stdout + p1.stderr

    reloc_matrix = os.path.join(pkg_cp, "results", "final-gate-matrix-r16g-relocated.json")
    p2 = subprocess.run([sys.executable, "-B", os.path.join(pkg_cp, "scripts", "make_final_gate_matrix_r16g.py"),
                         "--candidate-root", cand_cp, "--frozen-root", root_cp,
                         "--golden-baseline-root", gbase_cp, "--r13-baseline-root", r13_cp,
                         "--out", reloc_matrix, "--candidate-stage", "R16"],
                        capture_output=True, text=True, env=env, cwd=pkg_cp)
    matrix_stdout = p2.stdout + p2.stderr

    orig_eval = json.load(open(os.path.join(PACKAGE_ROOT, "results", "r16-full-evaluation.json"), encoding="utf-8"))
    reloc_eval_j = json.load(open(reloc_eval, encoding="utf-8"))
    orig_m = json.load(open(os.path.join(PACKAGE_ROOT, "results", "final-gate-matrix-r16g.json"), encoding="utf-8"))
    reloc_m = json.load(open(reloc_matrix, encoding="utf-8"))

    # copy the relocated evaluator result into the package results for evidence
    shutil.copy2(reloc_eval, os.path.join(PACKAGE_ROOT, "results", "r16-relocated-evaluation.json"))

    def eval_diff(x, y):
        diff = {}
        for k in sorted(set(x) | set(y)):
            if k in ("generatedAt", "gates"):
                continue
            if k in ("evaluatedBaseline",):
                a1 = dict(x.get(k) or {}); b1 = dict(y.get(k) or {})
                a1.pop("evaluatedRoot", None); b1.pop("evaluatedRoot", None)
                if a1 != b1: diff[k] = {"full": a1, "relocated": b1}
            elif x.get(k) != y.get(k):
                diff[k] = {"full": x.get(k), "relocated": y.get(k)}
        return diff

    gate_diff = []
    gx = {g["id"]: g for g in orig_eval.get("gates", [])}
    gy = {g["id"]: g for g in reloc_eval_j.get("gates", [])}
    for gid in sorted(set(gx) | set(gy)):
        if gx.get(gid) != gy.get(gid):
            gate_diff.append(gid)

    def find_key(o, key):
        hits = []
        if isinstance(o, dict):
            for k, v in o.items():
                if k == key: hits.append(k)
                hits += find_key(v, key)
        elif isinstance(o, list):
            for v in o: hits += find_key(v, key)
        return hits

    om = strip_generated(orig_m)
    rm = strip_generated(reloc_m)
    matrix_diff = []
    for k in sorted(set(om) | set(rm)):
        if om.get(k) != rm.get(k):
            matrix_diff.append(k)

    out = {
        "schema": "d03-r16c-reproduction-compare-v1",
        "evaluatorRelocatedRc": p1.returncode,
        "matrixRelocatedRc": p2.returncode,
        "summaryDiff": eval_diff(orig_eval, reloc_eval_j),
        "gateDiff": gate_diff,
        "evaluatedRootFull": orig_eval.get("evaluatedBaseline", {}).get("evaluatedRoot"),
        "evaluatedRootRelocated": reloc_eval_j.get("evaluatedBaseline", {}).get("evaluatedRoot"),
        "rootTreeDigestFull": orig_eval.get("evaluatedBaseline", {}).get("evaluatedRootTreeDigest"),
        "rootTreeDigestRelocated": reloc_eval_j.get("evaluatedBaseline", {}).get("evaluatedRootTreeDigest"),
        "evaluationIdenticalExceptGeneratedAtAndRoot": (p1.returncode == 0 and not eval_diff(orig_eval, reloc_eval_j)
                                                        and gate_diff == [] and orig_eval.get("evaluationSucceeded") is True
                                                        and reloc_eval_j.get("evaluationSucceeded") is True),
        "matrixIdenticalExceptGeneratedAt": (p2.returncode == 0 and matrix_diff == []),
        "matrixTopLevelDiffKeys": matrix_diff,
        "matrixUnitsFull": {k: v["state"] for k, v in orig_m["unitStates"].items()},
        "matrixUnitsRelocated": {k: v["state"] for k, v in reloc_m["unitStates"].items()},
        "candidateStateFull": orig_m["currentCandidateVerification"]["verificationState"],
        "candidateStateRelocated": reloc_m["currentCandidateVerification"]["verificationState"],
        "failClosedFull": orig_m["failClosed"]["rejected"], "failClosedRelocated": reloc_m["failClosed"]["rejected"],
        "relocatedFailClosedErrors": reloc_m["failClosed"].get("errors", [])[:30],
        "relocatedFailClosedViolations": reloc_m["failClosed"].get("violations", [])[:30],
        "allPassKeysFull": find_key(orig_m, "allPass"), "allPassKeysRelocated": find_key(reloc_m, "allPass"),
        "golden63BindingFull": orig_m["golden63DirectCompare"]["bindingOk"],
        "golden63BindingRelocated": reloc_m["golden63DirectCompare"]["bindingOk"],
        "candidateRootInRelocatedMatrix": reloc_m.get("evidenceInputs", [])[0] if reloc_m.get("evidenceInputs") else None,
        "evaluatorStdoutTail": eval_stdout[-500:],
        "matrixStdoutTail": matrix_stdout[-800:],
    }
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.rmtree(base, ignore_errors=True)
    print(json.dumps({k: out[k] for k in ("evaluatorRelocatedRc", "matrixRelocatedRc", "gateDiff", "matrixTopLevelDiffKeys",
                                           "evaluationIdenticalExceptGeneratedAtAndRoot", "matrixIdenticalExceptGeneratedAt",
                                           "failClosedFull", "failClosedRelocated")}, ensure_ascii=False))
    return 0 if (out["evaluationIdenticalExceptGeneratedAtAndRoot"] and out["matrixIdenticalExceptGeneratedAt"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
