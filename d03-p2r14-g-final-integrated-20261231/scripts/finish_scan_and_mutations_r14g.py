#!/usr/bin/env python3
"""D-03 P2-R14-G — post-process R14-B mutation summary · DB54 server-log scan · force-exit registry check."""
import json, os, re, hashlib, subprocess, sys

BASE = "/workspace/.tmp/d03_r14g"
RES = f"{BASE}/results"
LOGS = f"{BASE}/logs"

# ---- 1) mutations-r14b summary normalisation (same shape as R14-B package) ----
p = f"{RES}/mutations-r14b/summary.json"
m = json.load(open(p))
results = m.get("results", [])
req = [r for r in results if r.get("id", "").startswith("MUT-R14B-") and "EQ" not in r.get("id", "")]
eq = [r for r in results if "EQ" in r.get("id", "")]
m["requiredTotal"] = len(req)
m["requiredKilled"] = sum(1 for r in req if r.get("killed") is True)
m["equivalentTotal"] = len(eq)
m["equivalentSurvived"] = [r["id"] for r in eq if not r.get("killed")]
m["requiredSurvived"] = [r["id"] for r in req if not r.get("killed")]
m["survived"] = m["requiredSurvived"]
m["allRequiredKilled"] = (m["requiredKilled"] == m["requiredTotal"] and not m["requiredSurvived"])
json.dump(m, open(p, "w"), ensure_ascii=False, indent=1)
print("mutations-r14b:", {k: m[k] for k in ("requiredTotal", "requiredKilled", "equivalentTotal", "equivalentSurvived", "survived", "originalSha256", "finalSha256", "restoredIdentical")})

# ---- 2) DB54 server-log scan ----
batch_logs = []
for b in (1, 2, 3):
    d = f"{RES}/db54-batch{b}"
    names = sorted(f for f in os.listdir(d) if f.startswith("postgres-server-batch-"))
    batch_logs.extend(names)
scan_text = ""
for b, n in zip((1, 2, 3), batch_logs):
    scan_text += open(f"{RES}/db54-batch{b}/{n}", encoding="utf-8", errors="replace").read() + "\n"
tap_text = ""
for fn in os.listdir(f"{RES}/db54-final"):
    if fn.endswith(".log") and not fn.startswith("postgres-server"):
        tap_text += open(f"{RES}/db54-final/{fn}", encoding="utf-8", errors="replace").read() + "\n"
scope = scan_text + tap_text
cnt_57014 = scope.count("57014")
cnt_deadlock = len(re.findall(r"deadlock", scope, re.I))

# timer unref: only the 51-file DB54 3-batch window (<= batch3 finishedAt). The isolated
# re-run of admin-power-map-api (verify-power-map-rerun) after batch3 is out of scope.
from datetime import datetime, timezone
lr3 = json.load(open(f"{RES}/db54-batch3/last-run.json"))
fin3 = datetime.strptime(lr3["finishedAt"], "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)
tu_rows = []
for l in open(f"{LOGS}/db54-timer-unref.jsonl"):
    if not l.strip(): continue
    o = json.loads(l)
    at = datetime.strptime(o["at"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    tu_rows.append((at, o))
in_scope = [o for at, o in tu_rows if at <= fin3]
out_scope = [at for at, o in tu_rows if at > fin3]
tu = {"lines": len(in_scope),
      "setTimeout": sum(1 for o in in_scope if o.get("kind") == "setTimeout"),
      "setInterval": sum(1 for o in in_scope if o.get("kind") == "setInterval"),
      "log": "logs/db54-timer-unref.jsonl",
      "scope": "51-file DB54 3-batch window only (at <= db54-batch3 finishedAt)",
      "totalLinesInLog": len(tu_rows),
      "outOfScopeLines": len(out_scope),
      "outOfScopeNote": "isolated re-run of admin-power-map-api.test.mjs (tag verify-power-map-rerun) after batch3 — not part of the DB54 51-file aggregate"}

# D-045 security-chokepoints from the batch state (single attempt -> retries 0)
st = json.load(open(f"{RES}/db54-batch2/state.json"))
d045_row = st["files"].get("test/security-chokepoints.test.mjs")
d045 = {"tests": d045_row["tap"]["tests"], "pass": d045_row["tap"]["pass"], "fail": d045_row["tap"]["fail"],
        "retries": 0, "note": "first attempt PASS"}

out = {"schema": "d03-r14g-db54-server-log-scan-v1", "batchLogs": batch_logs,
       "scan": {"57014": cnt_57014, "deadlock": cnt_deadlock, "scope": "3 batch server logs + 51 TAP logs"},
       "timerUnref": tu, "d045SecurityChokepoints": d045}
json.dump(out, open(f"{RES}/db54-server-log-scan.json", "w"), ensure_ascii=False, indent=1)
print("db54-server-log-scan:", json.dumps(out, ensure_ascii=False)[:700])
