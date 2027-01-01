#!/usr/bin/env python3
"""Compare full node --test run (R11-G) against R10-G baseline logs."""
import re, json, collections
BASE = "/workspace/.tmp/d03_r11g"
OLD = "/workspace/downloads/d03-p2r10-g-final-integrated-20261230"
def top(paths):
    out = []
    for p in paths:
        for line in open(p, encoding="utf-8", errors="replace"):
            m = re.match(r"^(ok|not ok) \d+ - (.*)$", line)
            if m: out.append((m.group(1), m.group(2).strip()))
    return out
n = top([f"{BASE}/logs/full-node-test-group_0{g}.log" for g in range(4)])
o = top([f"{OLD}/logs/full-node-test-group_0{g}.log" for g in range(4)])
nf = collections.Counter(x[1] for x in n if x[0] == "not ok")
of = collections.Counter(x[1] for x in o if x[0] == "not ok")
na = collections.Counter(x[1] for x in n); oa = collections.Counter(x[1] for x in o)
diff = na - oa; missing = oa - na
new_fail = sorted((nf - of).elements())
resolved = sorted((of - nf).elements())
out = {"baseline": "downloads/d03-p2r10-g-final-integrated-20261230 (full-node-test-group_0..3.log)",
       "newTotal": len(n), "oldTotal": len(o), "newFail": sum(nf.values()), "oldFail": sum(of.values()),
       "failNewNotOld": sum((nf - of).values()), "failOldNotNew": sum((of - nf).values()),
       "newFailNames": new_fail, "resolvedFailNames": resolved,
       "added": sum(diff.values()), "addedNames": [k for k, _ in diff.items()],
       "missing": sum(missing.values()), "missingNames": [k for k, _ in missing.items()]}
json.dump(out, open(f"{BASE}/results/full-node-test-compare-vs-r10g.json", "w"), ensure_ascii=False, indent=1)
open(f"{BASE}/results/full-node-test-fail-names.txt", "w", encoding="utf-8").write("\n".join(sorted(nf.elements())) + "\n")
print(json.dumps({k: out[k] for k in ("newTotal","oldTotal","newFail","oldFail","failNewNotOld","failOldNotNew","added","missing")}, ensure_ascii=False))
print("newFailNames:", new_fail)
print("resolved:", resolved)
print("addedNames:", out["addedNames"])
print("missingNames:", out["missingNames"])
