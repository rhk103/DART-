#!/usr/bin/env python3
"""D-03 P2-R16-G — scoped allPass key absence check (EXT-R14-M03 carried forward).

Two scopes are reported separately:
  DECISION JSONs (final gate matrix, evaluator evaluation results, CG self-test, GT selftest bundles)
    -> must contain ZERO `allPass` keys (recursive key scan, not substring search).
  SUB-CHECK JSONs of the read-only candidate evidence (patch-verification.json summary.allPass,
    manifest-contract-check.json allPass, ...)
    -> check-scoped booleans that are enumerated here and are NOT consumed as an overall decision key.
"""
from __future__ import annotations
import argparse, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
DEFAULT_CANDIDATE = os.environ.get("D03_CANDIDATE_ROOT") or PACKAGE_ROOT

SUBSCOPE = {
    "results/patch-verification.json": "individual patch-verification sub-check completion boolean (not an overall gate/decision result)",
    "results/manifest-contract-check.json": "individual manifest-contract sub-check completion boolean (not an overall gate/decision result)",
}


def hits(o, path=""):
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{path}.{k}" if path else k
            if k == "allPass":
                out.append(p)
            out += hits(v, p)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out += hits(v, f"{path}[{i}]")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package-root", default=PACKAGE_ROOT)
    ap.add_argument("--candidate-root", default=DEFAULT_CANDIDATE)
    ap.add_argument("--out", default=os.path.join(PACKAGE_ROOT, "results", "allpass-absence-r15c.json"))
    a = ap.parse_args()
    pkg = os.path.abspath(a.package_root)
    cand = os.path.abspath(a.candidate_root)

    decision_files = [
        "results/r16g-full-evaluation.json", "results/r16-relocated-evaluation.json",
        "results/final-gate-matrix-r16g.json", "results/cg-selftest-r16g.json",
        "results/gt-01-16-selftest.json", "results/gt-17-32-selftest.json",
        "results/gt-33-46-selftest.json", "results/gt-47-53-selftest.json",
        "results/gt-54-60-selftest.json", "results/gt-61-66-selftest.json",
    ]
    decision_per = {}
    for rel in decision_files:
        p = os.path.join(pkg, rel)
        if not os.path.isfile(p):
            decision_per[rel] = {"exists": False, "allPassKeyPaths": [], "count": 0}
            continue
        o = json.load(open(p, encoding="utf-8"))
        h = hits(o)
        decision_per[rel] = {"exists": True, "allPassKeyPaths": h, "count": len(h)}
    cand_decision = "results/r16g-full-evaluation.json"
    p = os.path.join(cand, cand_decision)
    if os.path.isfile(p):
        h = hits(json.load(open(p, encoding="utf-8")))
        decision_per["candidate:" + cand_decision] = {"exists": True, "allPassKeyPaths": h, "count": len(h)}
    decision_total = sum(v["count"] for v in decision_per.values())

    subcheck = []
    sub_dir = os.path.join(cand, "results")
    for dp, _dn, fns in os.walk(sub_dir):
        if os.path.relpath(dp, cand).count(os.sep) > 2:
            continue
        for fn in sorted(fns):
            if not fn.endswith(".json"):
                continue
            rel = os.path.relpath(os.path.join(dp, fn), cand).replace(os.sep, "/")
            if rel in ("results/r16g-full-evaluation.json", "results/final-gate-matrix-r16g.json",
                       "results/cg-selftest-r16g.json", "results/allpass-absence-r16g.json",
                       "results/http-assertion-contract-delta-vs-r16c.json"):
                continue
            try:
                o = json.load(open(os.path.join(dp, fn), encoding="utf-8"))
            except Exception:
                continue
            h = hits(o)
            if h:
                subcheck.append({"file": "candidate:" + rel, "allPassKeyPaths": h,
                                 "scope": SUBSCOPE.get(rel, "sub-check scoped boolean, enumerated separately from decision JSONs")})
    out = {
        "schema": "d03-r16g-allpass-scope-check-v1",
        "packageRoot": pkg,
        "candidateRoot": cand,
        "scopeRule": ("DECISION JSONs (matrix, evaluator evaluation results, CG self-test, GT selftest bundles) must have ZERO allPass keys. "
                      "Sub-check JSONs of the candidate evidence may carry check-scoped allPass booleans; they are enumerated and never consumed as an overall decision key."),
        "decisionFilesScanned": decision_per,
        "decisionFileAllPassKeyCount": decision_total,
        "decisionScopeClean": decision_total == 0,
        "subcheckFilesWithAllPass": subcheck,
        "subcheckScopedAllPassKeyCount": sum(len(x["allPassKeyPaths"]) for x in subcheck),
        "generatedBy": "scripts/allpass_scope_check_r16g.py",
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"decisionFileAllPassKeyCount": decision_total, "decisionScopeClean": out["decisionScopeClean"],
                      "subcheckScopedAllPassKeyCount": out["subcheckScopedAllPassKeyCount"],
                      "subcheckFiles": [x["file"] for x in subcheck]}, ensure_ascii=False))
    return 0 if decision_total == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
