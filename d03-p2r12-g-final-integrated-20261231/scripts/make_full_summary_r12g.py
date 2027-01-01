#!/usr/bin/env python3
import hashlib, json, re
BASE = "/workspace/.tmp/d03_r12g"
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
    counts = {"tests": h("tests"), "pass": h("pass"), "fail": h("fail"), "skipped": h("skipped"), "cancelled": h("cancelled") or 0}
    for k in ("tests", "pass", "fail", "skipped"):
        tot[k] += counts[k] or 0
    meta = open(f"{BASE}/logs/full-node-test-group_0{g}.meta.txt").read().strip()
    groups.append({"group": g, "log": f"logs/full-node-test-group_0{g}.log", "meta": meta, "counts": counts,
                   "durationSec": round(dur, 1), "sha256": hashlib.sha256(txt.encode()).hexdigest()})
summary = {
    "schema": "d03-r12g-full-node-test-summary-v1",
    "suite": "node --experimental-strip-types --test --test-reporter=tap --test-timeout=300000 test/*.test.mjs — 4 contiguous groups of 226 sorted files, DATABASE_URL unset, egress guard preload; groups 0+1 concurrent; groups 2 and 3 run sequentially",
    "flagsNote": "--test-force-exit NOT used (brief absolute prohibition).",
    "groups": groups,
    "totals": tot,
    "baselineR11G": {"tests": 1635, "pass": 1549, "fail": 75, "skipped": 11, "addedTests": 19,
                     "comment": "R11-G 1,635/1,549/75/11 + R12-A new test file d03-r12a-amount-binding-zk (ZK 8 + HB-U 11 = 19) = 1,654/1,568/75/11"},
    "fingerprintFirstCombined": json.loads(open(f"{BASE}/results/fingerprint-timeline.jsonl").read().splitlines()[0])["manifests"]["combined"],
}
json.dump(summary, open(f"{BASE}/results/full-node-test-summary.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"totals": tot, "groups": [g["counts"] for g in groups]}, ensure_ascii=False))
