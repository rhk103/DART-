#!/usr/bin/env python3
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r10g"
def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
def run(cmd, cwd=None, timeout=1800):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return {"rc": r.returncode, "stdoutTail": r.stdout.strip()[-400:], "stderrTail": r.stderr.strip()[-200:]}
dart = "/workspace/dart"
head = run(["git", "rev-parse", "HEAD"], cwd=dart)["stdoutTail"]
tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd=dart)["stdoutTail"]
status = run(["git", "status", "--porcelain"], cwd=dart)["stdoutTail"].splitlines()
inputs = {
  "cumulative-r8-from-head.patch": ("/workspace/downloads/d03-p2r8-g-final-integrated-20261230/cumulative-r8-from-head.patch",
      "4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4"),
  "r9a-from-r8g.patch": ("/workspace/downloads/d03-p2r9-a-finance-scope-20261230/r9a-from-r8g.patch",
      "2ce8385a04b2cda9595b79ff586a36d039fe3e4269b4fd8d364fd561cd0910d1"),
  "r9b-from-r8g.patch": ("/workspace/downloads/d03-p2r9-b-powermap-restore-20261230/r9b-from-r8g.patch",
      "8a7922b73b3a33600ca48abc8726a561c7d3a7a44538ad4fa4529a733cc24d46"),
  "r9c-from-r8g.patch": ("/workspace/downloads/d03-p2r9-c-rollback-contract-20261230/r9c-from-r8g.patch",
      "c35f46120d0369c685b8595843659af8e56b9525822a4265ade54013f89163a5"),
  "rollback_guard_r8c-1-baseline.mjs": ("/workspace/downloads/d03-p2r9-c-rollback-contract-20261230/scripts/rollback_guard_r8c-1-baseline.mjs",
      "34db540ec593d2ce5b0a8a120f4d5a56bef6e4d187f091547d9f750aaa04e3a5"),
  "rollback_guard.mjs(r9c-1)": ("/workspace/downloads/d03-p2r9-c-rollback-contract-20261230/scripts/rollback_guard.mjs",
      "dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b"),
  "v8.39 audit reply": ("/workspace/downloads/d03-v839-audit-reply-20261230.txt",
      "9950a5cce668308762d814d076ec378288c24d3a5821e51f19a4a0cb31e70c8a"),
}
inp = {}
for k, (p, exp) in inputs.items():
    act = sha_file(p) if os.path.exists(p) else None
    inp[k] = {"path": p, "expectedSha256": exp, "actualSha256": act, "match": bool(act and exp == act)}
frozen = {}
for name, folder in [
    ("d03-p2r7-g-final-integrated-20261230", "/workspace/downloads/d03-p2r7-g-final-integrated-20261230"),
    ("d03-p2r8-a-overlap-auth-20261230", "/workspace/downloads/d03-p2r8-a-overlap-auth-20261230"),
    ("d03-p2r8-b-admin-warnings-20261230", "/workspace/downloads/d03-p2r8-b-admin-warnings-20261230"),
    ("d03-p2r8-c-restore-guard-20261230", "/workspace/downloads/d03-p2r8-c-restore-guard-20261230"),
    ("d03-p2r8-g-final-integrated-20261230", "/workspace/downloads/d03-p2r8-g-final-integrated-20261230"),
    ("d03-p2r9-a-finance-scope-20261230", "/workspace/downloads/d03-p2r9-a-finance-scope-20261230"),
    ("d03-p2r9-b-powermap-restore-20261230", "/workspace/downloads/d03-p2r9-b-powermap-restore-20261230"),
    ("d03-p2r9-c-rollback-contract-20261230", "/workspace/downloads/d03-p2r9-c-rollback-contract-20261230"),
]:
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
ports = {str(p): port_free(p) for p in (55464, 55458, 55459, 55460, 55501, 55502, 55601, 55602)}
pg = {"port55464Free": port_free(55464), "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}
tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}
out = {"schema": "d03-r9g-boundary-check-v1", "checkedAt": now(),
       "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status,
                       "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                       "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                       "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"},
       "inputPatches": inp, "frozenEvidence": frozen, "ports": ports, "pg": pg, "isolatedTree": tree_info}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"inputsAllMatch": all(v["match"] for v in inp.values()),
                  "frozen": {k: {"rc": v["rc"], "total": v["total"], "ok": v["okLines"], "failed": v["failed"]} for k, v in frozen.items()},
                  "frozenTotalLines": sum(v["total"] for v in frozen.values()),
                  "productUnchanged": out["productRepo"]["unchanged"], "ports": ports, "pg": pg}, ensure_ascii=False, indent=1))
