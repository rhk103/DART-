#!/usr/bin/env python3
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r8g"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def run(cmd, cwd=None, timeout=600):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return {"rc": r.returncode, "stdoutTail": r.stdout.strip()[-400:], "stderrTail": r.stderr.strip()[-200:]}

dart = "/workspace/dart"
head = run(["git", "rev-parse", "HEAD"], cwd=dart)["stdoutTail"]
tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd=dart)["stdoutTail"]
status = run(["git", "status", "--porcelain"], cwd=dart)["stdoutTail"].splitlines()

inputs = {
  "cumulative-r7-from-head.patch": ("/workspace/downloads/d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch",
      "3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681"),
  "r8a-from-r7g.patch": ("/workspace/downloads/d03-p2r8-a-overlap-auth-20261230/r8a-from-r7g.patch",
      "4d447eda913c3707939a2b2970c7be6719545245b38e5698f5533fbbc4bb356d"),
  "r8b-from-r7g.patch": ("/workspace/downloads/d03-p2r8-b-admin-warnings-20261230/r8b-from-r7g.patch",
      "ca4cd6a05ee5c177e432a02fbd9aef80c494f6eadc9081a4f0ee830c5f92f123"),
  "r8c-from-r7g.patch": ("/workspace/downloads/d03-p2r8-c-restore-guard-20261230/r8c-from-r7g.patch",
      "5ddc4d15dce6776a8cd802c93c2388968faf9ea2cedc96233ded94dc57a08fc3"),
  "rollback_guard.mjs": ("/workspace/downloads/d03-p2r8-c-restore-guard-20261230/scripts/rollback_guard.mjs",
      "34db540ec593d2ce5b0a8a120f4d5a56bef6e4d187f091547d9f750aaa04e3a5"),
  "cumulative-r4-from-head.patch": ("/workspace/downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch", None),
  "v8.38 audit reply": ("/workspace/downloads/d03-v838-audit-reply-20261230.txt",
      "4ebaec14133962b85adf3e98b5ac3eab94a12bc825f31d4a3db1909259e66877"),
}
inp = {}
for k, (p, exp) in inputs.items():
    act = sha_file(p) if os.path.exists(p) else None
    inp[k] = {"path": p, "expectedSha256": exp, "actualSha256": act, "match": (exp is None or exp == act) if act else False}

frozen = {}
for name, folder in [
    ("d03-p2r6-g-final-integrated-20261229", "/workspace/downloads/d03-p2r6-g-final-integrated-20261229"),
    ("d03-p2r7-a-finance-identity-20261230", "/workspace/downloads/d03-p2r7-a-finance-identity-20261230"),
    ("d03-p2r7-b-admin-consistency-20261230", "/workspace/downloads/d03-p2r7-b-admin-consistency-20261230"),
    ("d03-p2r7-c-rollback-history-20261230", "/workspace/downloads/d03-p2r7-c-rollback-history-20261230"),
    ("d03-p2r7-g-final-integrated-20261230", "/workspace/downloads/d03-p2r7-g-final-integrated-20261230"),
    ("d03-p2r8-a-overlap-auth-20261230", "/workspace/downloads/d03-p2r8-a-overlap-auth-20261230"),
    ("d03-p2r8-b-admin-warnings-20261230", "/workspace/downloads/d03-p2r8-b-admin-warnings-20261230"),
    ("d03-p2r8-c-restore-guard-20261230", "/workspace/downloads/d03-p2r8-c-restore-guard-20261230"),
]:
    r = subprocess.run(["sha256sum", "-c", "SHA256SUMS.txt"], cwd=folder, capture_output=True, text=True, timeout=1200)
    ok = sum(1 for l in r.stdout.splitlines() if l.endswith(": OK"))
    failed = [l for l in r.stdout.splitlines() if not l.endswith(": OK")]
    frozen[name] = {"rc": r.returncode, "okLines": ok, "failed": len(failed), "sampleFail": failed[:3]}

def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()

ports = {str(p): port_free(p) for p in (55458, 55501, 55502, 55601, 55602)}
pg = {"port55458Free": port_free(55458), "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}

tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r8g-boundary-check-v1", "checkedAt": now(),
       "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status,
                       "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                       "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                       "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"},
       "inputPatches": inp, "frozenEvidence": frozen, "ports": ports, "pg": pg, "isolatedTree": tree_info}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"productRepo": out["productRepo"], "ports": ports, "pg": pg}, ensure_ascii=False)[:800])
print(json.dumps({k: v["match"] for k, v in inp.items()}, ensure_ascii=False))
print(json.dumps(frozen, ensure_ascii=False)[:1200])
print(json.dumps(tree_info, ensure_ascii=False)[:400])
