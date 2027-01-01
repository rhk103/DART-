#!/usr/bin/env python3
"""D-03 P2-R17-G — absence of a single allPass key in every decision JSON (recursive key scan)."""
import json, os
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def scan(o, path=""):
    hits = []
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{path}.{k}" if path else k
            if k == "allPass":
                hits.append(p)
            hits += scan(v, p)
    elif isinstance(o, list):
        for i, x in enumerate(o):
            hits += scan(x, f"{path}[{i}]")
    return hits

DECISION = ["FINAL-GATE-MATRIX.json", "results/final-gate-matrix-r17g.json", "results/r17g-full-evaluation.json",
            "results/cg-selftest-r17c-rerun.json", "results/cg-matrix-r17c-rerun.json",
            "results/gt-01-16-selftest.json", "results/gt-17-32-selftest.json", "results/gt-33-46-selftest.json",
            "results/gt-47-53-selftest.json", "results/gt-54-60-selftest.json", "results/gt-61-66-selftest.json"]
SUB = ["results/boundary-check.json", "results/cleanup.json", "results/r17g-http-assertion-contract.json",
       "results/r17g-http-observation-contract.json", "results/r17g-http-contract-delta-vs-r17c.json",
       "results/db54-aggregate-r17g.json", "results/db54-failure-signatures-vs-r16g.json",
       "results/db54-signature-transient-confirmation.json", "results/patch-verification.json",
       "results/tsc-summary.json", "results/golden63-compare-r16g-to-r17g.json",
       "results/full-node-test-compare-vs-r16g.json", "results/force-exit-registry-check.json",
       "results/designated-regressions.json", "results/r17g-http-observation-remap.json",
       "results/sensitive-scan-r17g.json"]
dec = {}; sub = {}
for rel in DECISION:
    p = os.path.join(ROOT, rel)
    if os.path.isfile(p):
        h = scan(json.load(open(p, encoding="utf-8")))
        dec[rel] = {"allPassKeys": len(h), "hits": h}
for rel in SUB:
    p = os.path.join(ROOT, rel)
    if os.path.isfile(p):
        h = scan(json.load(open(p, encoding="utf-8")))
        sub[rel] = {"allPassKeys": len(h), "hits": h}
decision_count = sum(v["allPassKeys"] for v in dec.values())
sub_count = sum(v["allPassKeys"] for v in sub.values())
out = {"schema": "d03-r17g-allpass-absence-v1", "scannedAt": datetime.now(KST).isoformat(timespec="seconds"),
       "rule": "scope-specific keys only (checksAllPass / allVerified / allPassed); no single allPass key in decision or sub-check JSON",
       "decisionFilesScanned": sorted(dec), "decisionFileAllPassKeyCount": decision_count,
       "decisionHits": {k: v for k, v in dec.items() if v["allPassKeys"]},
       "subcheckFilesScanned": sorted(sub), "subcheckScopedAllPassKeyCount": sub_count,
       "subcheckHits": {k: v for k, v in sub.items() if v["allPassKeys"]},
       "verdict": "NO_ALLPASS_KEY" if decision_count == 0 and sub_count == 0 else "ALLPASS_KEY_PRESENT"}
json.dump(out, open(os.path.join(ROOT, "results/allpass-absence-r17g.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("decisionFilesScanned", "decisionFileAllPassKeyCount", "subcheckScopedAllPassKeyCount", "verdict")}, ensure_ascii=False))
