#!/usr/bin/env python3
"""D-03 P2-R10-G — boundary / input / frozen-evidence / cleanup check."""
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
  "cumulative-r9-from-head.patch": ("/workspace/downloads/d03-p2r9-g-final-integrated-20261230/cumulative-r9-from-head.patch",
      "9135b494155884db17b3944b91e39fb00965e5782b79948eb555e87845199714"),
  "r10a-from-r9g.patch": ("/workspace/downloads/d03-p2r10-a-finance-overlap-20261230/r10a-from-r9g.patch",
      "7463d35e17862c0c9070dbb7c2d47593095a22d16e98086ea5c15a9d4d99f1e7"),
  "r10b-from-r9g.patch": ("/workspace/downloads/d03-p2r10-b-ownership-envelope-20261230/r10b-from-r9g.patch",
      "ba18b1223190bc0f5553ef226d5b00e66a1e27f6703efd75a9da2ac0eb713c8c"),
  "r10c-from-r9c.patch": ("/workspace/downloads/d03-p2r10-c-guard-env-snapshot-20261230/r10c-from-r9c.patch",
      "4e2361397164ee5ac2d59a0b8bbcead4faaa93d7c7be4347d61bed5a15dc0b9e"),
  "rollback_guard_r9c-1-baseline.mjs": ("/workspace/downloads/d03-p2r9-g-final-integrated-20261230/scripts/rollback_guard.mjs",
      "dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b"),
  "rollback_guard.mjs(r10c-1)": ("/workspace/downloads/d03-p2r10-c-guard-env-snapshot-20261230/scripts/rollback_guard.mjs",
      "5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf"),
  "v8.40 audit reply": ("/workspace/downloads/d03-v840-audit-reply-20261230.txt",
      "7ae6ea5b6e62a5c665ebb8d334e74bf6467354c17260dc48c02e95ca30d90556"),
}
inp = {}
for k, (p, exp) in inputs.items():
    act = sha_file(p) if os.path.exists(p) else None
    inp[k] = {"path": p, "expectedSha256": exp, "actualSha256": act, "match": bool(act and exp == act)}

frozen_dirs = [
    "d03-p2r7-g-final-integrated-20261230",
    "d03-p2r8-a-overlap-auth-20261230",
    "d03-p2r8-b-admin-warnings-20261230",
    "d03-p2r8-c-restore-guard-20261230",
    "d03-p2r8-g-final-integrated-20261230",
    "d03-p2r9-a-finance-scope-20261230",
    "d03-p2r9-b-powermap-restore-20261230",
    "d03-p2r9-c-rollback-contract-20261230",
    "d03-p2r9-g-final-integrated-20261230",
    "d03-p2r10-a-finance-overlap-20261230",
    "d03-p2r10-b-ownership-envelope-20261230",
    "d03-p2r10-c-guard-env-snapshot-20261230",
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

ports = {str(p): port_free(p) for p in (55467, 55461, 55462, 55463, 55501, 55502, 55601, 55602)}
pg = {"port55467Free": ports["55467"], "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}
tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR10b": run(["git", "rev-parse", "r10b"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r10g-boundary-check-v1", "checkedAt": now(),
       "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status,
                       "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                       "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                       "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"},
       "inputPatches": inp, "frozenEvidence": frozen, "ports": ports, "pg": pg, "isolatedTree": tree_info}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"inputsAllMatch": all(v["match"] for v in inp.values()),
                  "frozen": {k: {"rc": v["rc"], "total": v["total"], "ok": v["okLines"], "failed": v["failed"]} for k, v in frozen.items()},
                  "frozenTotalLines": sum(v["total"] for v in frozen.values()),
                  "frozenFailed": sum(v["failed"] for v in frozen.values()),
                  "productUnchanged": out["productRepo"]["unchanged"], "ports": ports, "pg": pg,
                  "isolatedTree": tree_info}, ensure_ascii=False, indent=1))
