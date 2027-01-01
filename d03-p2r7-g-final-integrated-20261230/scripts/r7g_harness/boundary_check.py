#!/usr/bin/env python3
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r7g"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600)
    return {"rc": r.returncode, "stdoutTail": r.stdout.strip()[-400:], "stderrTail": r.stderr.strip()[-200:]}

dart = "/workspace/dart"
head = run(["git", "rev-parse", "HEAD"], cwd=dart)["stdoutTail"]
tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd=dart)["stdoutTail"]
status = run(["git", "status", "--porcelain"], cwd=dart)["stdoutTail"].splitlines()

inputs = {
  "cumulative-r6-from-head.patch": ("/workspace/downloads/d03-p2r6-g-final-integrated-20261229/cumulative-r6-from-head.patch",
      "0d0e2f056e7f463b4e5e62de429b9fa9d80c2d8302e1ec5ee39d718fd81118eb"),
  "r7a-from-r6g.patch": ("/workspace/downloads/d03-p2r7-a-finance-identity-20261230/r7a-from-r6g.patch",
      "7ddaf7e7be894ec199b7c6e55aed3404a6023c448f88b6bb3a8a522e13888d4d"),
  "r7b-from-r6g.patch": ("/workspace/downloads/d03-p2r7-b-admin-consistency-20261230/r7b-from-r6g.patch",
      "df950974f64d396cb0e709fdabda8e2fccb8e84739c9bc71fd879c3e395600e9"),
  "r7c-from-r6g.patch": ("/workspace/downloads/d03-p2r7-c-rollback-history-20261230/r7c-from-r6g.patch",
      "efb1345c386e7716a383576f75bdd2a6e14e0b997f7822c446de8a01e70b1dbd"),
  "rollback_guard.mjs": ("/workspace/downloads/d03-p2r7-c-rollback-history-20261230/scripts/rollback_guard.mjs",
      "fba2fbd83f2ee2a4482dc504b051f07b5c242182740183117e8bac55a8c63ea5"),
  "cumulative-r4-from-head.patch": ("/workspace/downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch", None),
}
inp = {}
for k, (p, exp) in inputs.items():
    act = sha_file(p) if os.path.exists(p) else None
    inp[k] = {"path": p, "expectedSha256": exp, "actualSha256": act, "match": (exp is None or exp == act) if act else False}

# frozen evidence sha256sum -c
frozen = {}
for name, folder in [
    ("d03-p2r6-g-final-integrated-20261229", "/workspace/downloads/d03-p2r6-g-final-integrated-20261229"),
    ("d03-p2r7-a-finance-identity-20261230", "/workspace/downloads/d03-p2r7-a-finance-identity-20261230"),
    ("d03-p2r7-b-admin-consistency-20261230", "/workspace/downloads/d03-p2r7-b-admin-consistency-20261230"),
    ("d03-p2r7-c-rollback-history-20261230", "/workspace/downloads/d03-p2r7-c-rollback-history-20261230"),
]:
    r = subprocess.run(["sha256sum", "-c", "SHA256SUMS.txt"], cwd=folder, capture_output=True, text=True, timeout=600)
    ok = sum(1 for l in r.stdout.splitlines() if l.endswith(": OK"))
    failed = [l for l in r.stdout.splitlines() if not l.endswith(": OK")]
    frozen[name] = {"rc": r.returncode, "okLines": ok, "failed": len(failed), "sampleFail": failed[:3]}

# ports / pg state
def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()

ports = {str(p): port_free(p) for p in (55455, 55501, 55502, 55601, 55602)}
pg = {"port55455Free": port_free(55455), "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}

# tree state
tstat = run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()
tstats = run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")
tree_info = {"isolatedTreeStatusPorcelain": tstats["stdoutTail"].splitlines(), "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r7g-boundary-check-v1", "checkedAt": now(),
       "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status,
                       "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                       "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                       "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"},
       "inputPatches": inp, "frozenEvidence": frozen, "ports": ports, "pg": pg, "isolatedTree": tree_info}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("productRepo", "ports", "pg")}, ensure_ascii=False))
print(json.dumps({k: v for k, v in inp.items()}, ensure_ascii=False)[:500])
print(json.dumps(frozen, ensure_ascii=False))
