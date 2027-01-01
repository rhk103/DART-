#!/usr/bin/env python3
import hashlib, json, re
BASE = "/workspace/.tmp/d03_r10g"
groups = []
tot = {"tests": 0, "pass": 0, "fail": 0, "skipped": 0}
for g in range(4):
    p = f"{BASE}/logs/full-node-test-group_0{g}.log"
    txt = open(p, encoding="utf-8", errors="replace").read()
    def h(key):
        m = re.search(rf"^# {key} (\d+)", txt, re.M)
        return int(m.group(1)) if m else None
    dm = re.search(r"^# duration_ms ([0-9.]+)", txt, re.M)
    dur = float(dm.group(1)) / 1000.0 if dm else 0.0
    counts = {"tests": h("tests"), "pass": h("pass"), "fail": h("fail"), "skipped": h("skipped"), "cancelled": 0}
    for k in ("tests", "pass", "fail", "skipped"):
        tot[k] += counts[k] or 0
    meta = open(f"{BASE}/logs/full-node-test-group_0{g}.meta.txt").read().strip()
    groups.append({"group": g, "log": f"logs/full-node-test-group_0{g}.log", "meta": meta, "counts": counts,
                   "durationSec": round(dur, 1), "sha256": hashlib.sha256(txt.encode()).hexdigest()})
summary = {
    "suite": "node --experimental-strip-types --test --test-reporter=tap --test-timeout=300000 test/*.test.mjs — 4 contiguous groups of sorted files (219 files), DATABASE_URL unset, egress guard preload; groups 0+1 concurrent; groups 2 and 3 run sequentially",
    "flagsNote": "--test-force-exit NOT used (brief absolute prohibition).",
    "groups": groups,
    "totals": tot,
    "baselineR8G": {"tests": 1551, "pass": 1481, "fail": 59, "skipped": 11, "newTests": 18,
                    "comment": "1,551 (R8-G) + ZH-01~18 (R9-A new test file) = 1,569; R9-B/R9-C add no new test files in test/*.test.mjs (updated R8B test count unchanged 9, DB unset → skip)"},
    "fingerprintFirstCombined": "0b5a00b90c7c383f46cb706ae1ada0dbba49d54bec4cb87b99b8bca1d630d1e9",
}
json.dump(summary, open(f"{BASE}/results/full-node-test-summary.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"totals": tot, "groups": [g["counts"] for g in groups]}, ensure_ascii=False))
