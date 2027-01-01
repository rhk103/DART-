#!/usr/bin/env python3
"""Compare full node --test run (R8-G) against R7-G baseline logs."""
import re, json, collections

BASE = "/workspace/.tmp/d03_r8g"
OLD = "/workspace/downloads/d03-p2r7-g-final-integrated-20261230"

def top(paths):
    out = []
    for p in paths:
        for line in open(p, encoding="utf-8", errors="replace"):
            m = re.match(r"^(ok|not ok) \d+ - (.*)$", line)
            if m: out.append((m.group(1), m.group(2).strip()))
    return out

n = top([f"{BASE}/logs/full-node-test-group_0{g}.log" for g in range(4)])
o = top([f"{OLD}/logs/full-node-test-group_0{g}.log" for g in range(4)])
print("new total:", len(n), "old total:", len(o))
nf = collections.Counter(x[1] for x in n if x[0] == "not ok")
of = collections.Counter(x[1] for x in o if x[0] == "not ok")
print("new fail:", sum(nf.values()), "old fail:", sum(of.values()))
print("fail multiset diff new-old:", sum((nf - of).values()), "old-new:", sum((of - nf).values()))
print("new-only fail names:", list((nf - of).items())[:10])
print("old-only fail names:", list((of - nf).items())[:10])
na = collections.Counter(x[1] for x in n)
oa = collections.Counter(x[1] for x in o)
diff = na - oa
print("test names added:", sum(diff.values()))
print("addedNames:", [k for k, _ in diff.items()])
missing = oa - na
print("test names missing vs old:", sum(missing.values()), list(missing.items())[:20])
json.dump({"baseline": "downloads/d03-p2r7-g-final-integrated-20261230 (full-node-test-group_0..3.log)",
           "newTotal": len(n), "oldTotal": len(o), "newFail": sum(nf.values()), "oldFail": sum(of.values()),
           "failNewNotOld": sum((nf - of).values()), "failOldNotNew": sum((of - nf).values()),
           "added": sum(diff.values()), "addedNames": [k for k, _ in diff.items()],
           "missing": sum(missing.values()), "missingNames": [k for k, _ in missing.items()]},
          open(f"{BASE}/results/full-node-test-compare-vs-r7g.json", "w"), ensure_ascii=False, indent=1)
open(f"{BASE}/results/full-node-test-fail-names.txt", "w", encoding="utf-8").write("\n".join(sorted(nf.elements())) + "\n")
