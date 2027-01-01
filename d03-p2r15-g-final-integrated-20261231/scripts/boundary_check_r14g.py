#!/usr/bin/env python3
"""D-03 P2-R14-G — boundary / input / frozen-evidence check."""
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r15g"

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
  "cumulative-r13-from-head.patch": ("/workspace/downloads/d03-p2r13-g-final-integrated-20261231/cumulative-r13-from-head.patch", "d8b291d0b16579f644b2f639e1b9dc01ebf9dbbc243e17d9728ba334ab56783d"),
  "golden63-r13g.json": ("/workspace/downloads/d03-p2r13-g-final-integrated-20261231/results/golden63-r13g.json", "7de6baaccba01a532f664bfcdbca5f227cdb8959e13c16001e62e2538d6cbf4e"),
  "r14a-from-r13g.patch": ("/workspace/downloads/d03-p2r14-a-product-financial-20261231/r14a-from-r13g.patch", "b18c827f85c66936072ba25f2ec0418fe2c70cb199bdee06d3a8227aaef6df9c"),
  "r14a_verify.mjs": ("/workspace/downloads/d03-p2r14-a-product-financial-20261231/scripts/r14a_verify.mjs", "bcac0183de3d7fb9c6554b4dbe0abd5845ed302acd629e59a442b0ee83dec8b0"),
  "r14b-from-r13b.patch": ("/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/r14b-from-r13b.patch", "d27bc463222c9a2296d7763d2e45ed1d8381853a914521fd5bc088e2adaee90e"),
  "rollback_guard_r13b-1-baseline.mjs": ("/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/scripts/rollback_guard_r13b-1-baseline.mjs", "49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185"),
  "rollback_guard.mjs (r14b-1)": ("/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/scripts/rollback_guard.mjs", "c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00"),
  "r14b_rb_verify.mjs": ("/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/scripts/r14b_rb_verify.mjs", "b5b954ec2b9deeb1b8b69407788fb8aa2c8d7c67ef421a6ed0117de15ebad756"),
  "gate_evaluator_r14.py": ("/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/gate_evaluator_r14.py", "d91e167e85627e7231e81bcb9ba87e29fa18d0687f05b844d7b7ae14d3ba774c"),
  "gt_self_test_r14.py": ("/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/gt_self_test_r14.py", "27d6221d5559f527c6070ac45e7ba2226788bb624eed3e89aae0fb780cf0939e"),
  "make_final_gate_matrix_r14g.py (R14-C input)": ("/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/make_final_gate_matrix_r14g.py", "c9fb496b5932d84633e3ae0d110da81b60e34e8f01db9f3c5311ecec32c46744"),
  "cmp_full_tests_r14g.py": ("/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/cmp_full_tests_r14g.py", "158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443"),
  "v8.44 audit reply": ("/workspace/downloads/d03-v844-audit-reply-20261231.txt", "e9bb61902907def799a27d0aaeed7857a4438a873127a8f387d688d261e73abb"),
  "d03-r14a-ownership-cover-exactness.test.mjs (integrated tree)": (f"{BASE}/dart/artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs", "2d81551c4d43d7df6749e8be9ec3777c2d07718842291386cded26994193f04f"),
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
    "d03-p2r13-c-gate-assurance-20261231", "d03-p2r13-g-final-integrated-20261231",
    "d03-p2r14-a-product-financial-20261231", "d03-p2r14-b-guard-isolation-20261231",
    "d03-p2r14-c-gate-assurance-20261231",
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

ports = {str(p): port_free(p) for p in (55479, 55473, 55461, 55462, 55463, 55465, 55466, 55501, 55502, 55601, 55602)}
pg = {"port55479Free": ports["55479"], "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}
tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR14g": run(["git", "rev-parse", "r14g"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR13g": run(["git", "rev-parse", "r13g"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r14g-boundary-check-v1", "checkedAt": now(),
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
