#!/usr/bin/env python3
"""D-03 P2-R13-G — boundary / input / frozen-evidence check."""
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r13g"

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
  "cumulative-r12-from-head.patch": ("/workspace/downloads/d03-p2r12-g-final-integrated-20261231/cumulative-r12-from-head.patch", "29c75c033a26a59ca244650b34db14c7b99eec42b0663e3627bfb08e34d98d02"),
  "golden63-r12g.json": ("/workspace/downloads/d03-p2r12-g-final-integrated-20261231/results/golden63-r12g.json", "f72b572a995d01dc95985dbfd02e63933d6c3cd182e42e881ff5e964b18bf4c4"),
  "r13a-from-r12g.patch": ("/workspace/downloads/d03-p2r13-a-product-financial-20261231/r13a-from-r12g.patch", "7955fc39f3e55ed2e5aac7c5b727fb65937562609549c60967fc776c07373602"),
  "d03-r13a-physical-origin-feasible-min.test.mjs": ("/workspace/downloads/d03-p2r13-a-product-financial-20261231/scripts/d03-r13a-physical-origin-feasible-min.test.mjs", "cf6ffbe19757aaf1879075b61f680aaf371e010dc99a8a9b49132e3d8c8a78d7"),
  "r13a_verify.mjs": ("/workspace/downloads/d03-p2r13-a-product-financial-20261231/scripts/r13a_verify.mjs", "c00dfd4d71dd50ee482f2bf6933fea721d1a85362247ea565a6ff22e374a2fde"),
  "r13b-from-r12b.patch": ("/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/r13b-from-r12b.patch", "5024e0b876a31fc887a6aa8441534512eb0d83436ff7aa5a051a6b1dedc433a0"),
  "rollback_guard_r12b-1-baseline.mjs": ("/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/scripts/rollback_guard_r12b-1-baseline.mjs", "be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78"),
  "rollback_guard.mjs (r13b-1)": ("/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/scripts/rollback_guard.mjs", "49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185"),
  "r13b_rb_verify.mjs": ("/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/scripts/r13b_rb_verify.mjs", "919d002dd7d658bc3e9bff6708f7b6583c8dc9d68712148b1214cce5779e79bd"),
  "gate_evaluator_r13.py": ("/workspace/downloads/d03-p2r13-c-gate-assurance-20261231/scripts/gate_evaluator_r13.py", "6db27f5765802c7adac551f73733e42ee3df274d87181ef335d587276884bd73"),
  "gt_self_test_r13.py": ("/workspace/downloads/d03-p2r13-c-gate-assurance-20261231/scripts/gt_self_test_r13.py", "6a72bb2b0a5a0c8dd2e3e9820fd6f2f246b0a699a612f9ada61352c3c6a8e958"),
  "v8.43 audit reply": ("/workspace/downloads/d03-v843-audit-reply-20261231.txt", "d418ab1f17f1fcc690c11d03510471d088824c27f0a49c0f3461c87ae346a090"),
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
    "d03-p2r11-g-final-integrated-20261230", "d03-p2r12-a-product-financial-20261231",
    "d03-p2r12-b-guard-v3-compat-20261231", "d03-p2r12-c-gate-assurance-20261231",
    "d03-p2r12-g-final-integrated-20261231",
    "d03-p2r13-a-product-financial-20261231", "d03-p2r13-b-guard-blockers-20261231",
    "d03-p2r13-c-gate-assurance-20261231",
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

ports = {str(p): port_free(p) for p in (55473, 55461, 55462, 55463, 55465, 55466, 55501, 55502, 55601, 55602)}
pg = {"port55473Free": ports["55473"], "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}
tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR13a": run(["git", "rev-parse", "r13a"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR12g": run(["git", "rev-parse", "r12g"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r13g-boundary-check-v1", "checkedAt": now(),
       "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status,
                       "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                       "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                       "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"},
       "inputPatches": inp, "frozenEvidence": frozen, "ports": ports, "pg": pg, "isolatedTree": tree_info}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"inputsAllMatch": all(v["match"] for v in inp.values()),
                  "frozenTotalLines": sum(v["total"] for v in frozen.values()),
                  "frozenFailed": sum(v["failed"] for v in frozen.values()),
                  "frozenDirsFailed": [k for k, v in frozen.items() if v["failed"]],
                  "productUnchanged": out["productRepo"]["unchanged"], "ports": ports, "pg": pg},
                 ensure_ascii=False, indent=1))
