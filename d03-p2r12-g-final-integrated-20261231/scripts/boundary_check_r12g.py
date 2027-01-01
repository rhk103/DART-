#!/usr/bin/env python3
"""D-03 P2-R12-G — boundary / input / frozen-evidence check."""
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r12g"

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
  "cumulative-r11-from-head.patch": ("/workspace/downloads/d03-p2r11-g-final-integrated-20261230/cumulative-r11-from-head.patch", "d10abc9be829d73d90511f51691c845804b7898f51597e91f2f0f7dcf138387e"),
  "golden63-r11g.json": ("/workspace/downloads/d03-p2r11-g-final-integrated-20261230/results/golden63-r11g.json", "4211c870b6404966d571ff2194c04fe6166e6a9dc03632e71e448051bcb7a49e"),
  "r12a-from-r11g.patch": ("/workspace/downloads/d03-p2r12-a-product-financial-20261231/r12a-from-r11g.patch", "2bda69e46fd5e892d4fc2cc65c59adb812b9bd58bebdb812d1fd9f8bfd74228c"),
  "d03-r12a-amount-binding-zk.test.mjs": ("/workspace/downloads/d03-p2r12-a-product-financial-20261231/scripts/d03-r12a-amount-binding-zk.test.mjs", "7105fcfbc8447936ee1ed1e3c01fa85bad656c6524af62d87cdbd9cc3b0cb354"),
  "r12a_verify.mjs": ("/workspace/downloads/d03-p2r12-a-product-financial-20261231/scripts/r12a_verify.mjs", "63eb96ccc925ac00792e088f280ea2794fb8da6d22b76feedd802c90c98c2de2"),
  "r12b-from-r11b.patch": ("/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/r12b-from-r11b.patch", "553c67f50e8e5753fc51bdb973a9a03b587706c362c35180098c382d7aeef033"),
  "rollback_guard_r11b-1-baseline.mjs": ("/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/scripts/rollback_guard_r11b-1-baseline.mjs", "ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c"),
  "rollback_guard.mjs (r12b-1)": ("/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/scripts/rollback_guard.mjs", "be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78"),
  "r12b_rb_verify.mjs": ("/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/scripts/r12b_rb_verify.mjs", "f198f1e94bd9eb50d22bc89ce1287c1653265397e1173e33119bbe879952c45e"),
  "gate_evaluator_r12.py": ("/workspace/downloads/d03-p2r12-c-gate-assurance-20261231/scripts/gate_evaluator_r12.py", "fce30c6a50c5df962da352ff04245fd9767d07cc19d8104abefea083689f843b"),
  "gt_self_test_r12.py": ("/workspace/downloads/d03-p2r12-c-gate-assurance-20261231/scripts/gt_self_test_r12.py", "a9556f8137c916385b39e5f0f638945f9ed9c6550ac93f3eea108be4e78c433e"),
  "v8.42 audit reply": ("/workspace/downloads/d03-v842-audit-reply-20261230.txt", "77fd15d031ac6b593e45b0ad003cf67a1d50d4087b17aa61f77f99e96a08b2c6"),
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

ports = {str(p): port_free(p) for p in (55470, 55461, 55462, 55463, 55465, 55466, 55501, 55502, 55601, 55602)}
pg = {"port55470Free": ports["55470"], "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}
tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR12a": run(["git", "rev-parse", "r12a"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r12g-boundary-check-v1", "checkedAt": now(),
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
