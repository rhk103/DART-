#!/usr/bin/env python3
"""D-03 P2-R11-G — boundary / input / frozen-evidence check."""
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r11g"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def run(cmd, cwd=None, timeout=1800):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return {"rc": r.returncode, "stdoutTail": r.stdout.strip()[-600:], "stderrTail": r.stderr.strip()[-300:]}

dart = "/workspace/dart"
head = run(["git", "rev-parse", "HEAD"], cwd=dart)["stdoutTail"]
tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd=dart)["stdoutTail"]
status = run(["git", "status", "--porcelain"], cwd=dart)["stdoutTail"].splitlines()

inputs = {
  "cumulative-r10-from-head.patch": ("/workspace/downloads/d03-p2r10-g-final-integrated-20261230/cumulative-r10-from-head.patch", "f8427b1846bad0c7095b9c7bf6428235fe95e0ee0b86eee18ebc8118e9e43586"),
  "r11a-from-r10g.patch": ("/workspace/downloads/d03-p2r11-a-product-financial-20261230/r11a-from-r10g.patch", "1da80fb9de8d1d505f8830085438938b897d2e50a981f0f8af18c53581f27bbd"),
  "v2-v3-permission-mapping-16.json": ("/workspace/downloads/d03-p2r11-a-product-financial-20261230/v2-v3-permission-mapping-16.json", "fd96da18c0bf45b7dde9c880b2c6d87c931eb29370f074d7aa93d893c6fa397f"),
  "r11b-from-r10c.patch": ("/workspace/downloads/d03-p2r11-b-guard-public-durability-20261230/r11b-from-r10c.patch", "c3b693ad25443ca96f7daf0acc442bf94426a5661e359de83d4770fa10de7c65"),
  "rollback_guard_r10c-1-baseline.mjs": ("/workspace/downloads/d03-p2r11-b-guard-public-durability-20261230/scripts/rollback_guard_r10c-1-baseline.mjs", "5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf"),
  "rollback_guard.mjs (r11b-1)": ("/workspace/downloads/d03-p2r11-b-guard-public-durability-20261230/scripts/rollback_guard.mjs", "ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c"),
  "gate_evaluator_r11.py": ("/workspace/downloads/d03-p2r11-c-gate-assurance-20261230/scripts/gate_evaluator_r11.py", "1d6fec5bc6e42a277027546e9316ee35c68926a0b6c292128d7e7f847f29aff1"),
  "gt_self_test_r11.py": ("/workspace/downloads/d03-p2r11-c-gate-assurance-20261230/scripts/gt_self_test_r11.py", "6dc8caba93248b8c04c26e1830c5dd017c2a8b9729d4924ea0b44d6b2c1c98b6"),
  "v8.41 audit reply": ("/workspace/downloads/d03-v841-audit-reply-20261230.txt", "c9ab5dc392ba1a8ba0506cb2d6633e6bb5b1d1a11c71e30562f3be034aeff1a3"),
}
inp = {}
for k, (p, exp) in inputs.items():
    act = sha_file(p) if os.path.exists(p) else None
    inp[k] = {"path": p, "expectedSha256": exp, "actualSha256": act, "match": bool(act and exp == act)}

frozen_dirs = [
    "d03-p2r7-g-final-integrated-20261230", "d03-p2r8-a-overlap-auth-20261230",
    "d03-p2r8-b-admin-warnings-20261230", "d03-p2r8-c-restore-guard-20261230",
    "d03-p2r8-g-final-integrated-20261230", "d03-p2r9-a-finance-scope-20261230",
    "d03-p2r9-b-powermap-restore-20261230", "d03-p2r9-c-rollback-contract-20261230",
    "d03-p2r9-g-final-integrated-20261230", "d03-p2r10-a-finance-overlap-20261230",
    "d03-p2r10-b-ownership-envelope-20261230", "d03-p2r10-c-guard-env-snapshot-20261230",
    "d03-p2r10-g-final-integrated-20261230", "d03-p2r11-a-product-financial-20261230",
    "d03-p2r11-b-guard-public-durability-20261230", "d03-p2r11-c-gate-assurance-20261230",
]
frozen = {}
for name in frozen_dirs:
    folder = f"/workspace/downloads/{name}"
    if not os.path.exists(f"{folder}/SHA256SUMS.txt"):
        frozen[name] = {"rc": None, "total": 0, "okLines": 0, "failed": 1, "missing": True, "sampleFail": ["missing SHA256SUMS.txt"]}
        continue
    r = subprocess.run(["sha256sum", "-c", "SHA256SUMS.txt"], cwd=folder, capture_output=True, text=True, timeout=1800)
    lines = r.stdout.splitlines()
    ok = sum(1 for l in lines if l.endswith(": OK"))
    failed = [l for l in lines if not l.endswith(": OK")]
    total = sum(1 for l in open(f"{folder}/SHA256SUMS.txt", encoding="utf-8", errors="replace") if l.strip())
    frozen[name] = {"rc": r.returncode, "total": total, "okLines": ok, "failed": len(failed), "sampleFail": failed[:3]}

def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()

ports = {str(p): port_free(p) for p in (55467, 55461, 55462, 55463, 55465, 55466, 55501, 55502, 55601, 55602)}
pg = {"port55467Free": ports["55467"], "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}
tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR11a": run(["git", "rev-parse", "r11a"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r11g-boundary-check-v1", "checkedAt": now(),
       "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status,
                       "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                       "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                       "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"},
       "inputPatches": inp, "frozenEvidence": frozen, "ports": ports, "pg": pg, "isolatedTree": tree_info}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"inputsAllMatch": all(v["match"] for v in inp.values()),
                  "frozen": {k: [v["rc"], v["total"], v["okLines"], v["failed"]] for k, v in frozen.items()},
                  "frozenTotalLines": sum(v["total"] for v in frozen.values()),
                  "frozenFailed": sum(v["failed"] for v in frozen.values()),
                  "productUnchanged": out["productRepo"]["unchanged"], "ports": ports, "pg": pg},
                 ensure_ascii=False, indent=1))
