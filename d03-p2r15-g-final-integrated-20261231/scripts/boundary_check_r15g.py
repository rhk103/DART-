#!/usr/bin/env python3
"""D-03 P2-R15-G — boundary / input / frozen-evidence check."""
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
  "cumulative-r14-from-head.patch": ("/workspace/downloads/d03-p2r14-g-final-integrated-20261231/cumulative-r14-from-head.patch", "22a83d450d3a5e19be7547a7df6295eaf2c928935c5edb34d214d76f9b1520c9"),
  "golden63-r14g.json": ("/workspace/downloads/d03-p2r14-g-final-integrated-20261231/results/golden63-r14g.json", "0fc4e14db4027bdeaccc351437f6651c1bb9f34bf8a142abad7b4931aebf8458"),
  "r15a-from-r14g.patch": ("/workspace/downloads/d03-p2r15-a-product-financial-20261231/r15a-from-r14g.patch", "52f2f1064bbfccfcc9c088b7b28c7c391db6ff6c59c8f31d4f798a39e6e930ff"),
  "r15a_verify.mjs": ("/workspace/downloads/d03-p2r15-a-product-financial-20261231/scripts/r15a_verify.mjs", "1c450c965bb222e2f950593156b40301dbf51337708f340ba3d0ebd0c448b5da"),
  "mutations-r15a.json": ("/workspace/downloads/d03-p2r15-a-product-financial-20261231/results/mutations-r15a.json", "4341e77d918774fd3a190bf47c866f752475f0ed9081a883b046712cc9e29442"),
  "r15b-from-r14b.patch": ("/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/r15b-from-r14b.patch", "84ca2db58552423254d54aeaff4fe2bf263595c8ac800511f2c1e952a9f116c0"),
  "rollback_guard_r14b-1-baseline.mjs": ("/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/scripts/rollback_guard_r14b-1-baseline.mjs", "c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00"),
  "rollback_guard.mjs (r15b-1)": ("/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/scripts/rollback_guard.mjs", "4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d"),
  "r15b_rb_verify.mjs": ("/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/scripts/r15b_rb_verify.mjs", "14c46030531bb9529f1e7ebd3da13bf34236a8109a6797a66db26d70489a71ca"),
  "mutations-r15b summary": ("/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/results/mutations-r15b/summary.json", "694257901c2bdf217695a3558484f2ac1f3d266bd2854b0dc3f30607f4f390f3"),
  "gate_evaluator_r15.py": ("/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts/gate_evaluator_r15.py", "7ea9ebcd7b2868c5b40acab6992fce40534facd63df22b8da56e9dff8f04c76b"),
  "gt_self_test_r15.py": ("/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts/gt_self_test_r15.py", "145872da633bd4b75648b87e48ce473b4c3f5c5847574f4353a5545d8c057c0b"),
  "make_final_gate_matrix_r15g.py (R15-C input)": ("/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts/make_final_gate_matrix_r15g.py", "b1626f9dc4a04742f74f8e584ba3b236f28d571b9f62d623a96fe49c050c6a7f"),
  "golden63_compare_r15g.py (R15-C input)": ("/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts/golden63_compare_r15g.py", "64b68b240f14e5ddd028d0511786620af857d1a406d0bb090bf254ca99473ff7"),
  "cmp_full_tests_r15g.py (R15-C input)": ("/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts/cmp_full_tests_r15g.py", "158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443"),
  "allpass_scope_check_r15c.py (R15-C input)": ("/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts/allpass_scope_check_r15c.py", "48559b2ad99525a01ec485d13a5a12b50e054b983030889cbb370604363a934a"),
  "relocation_check_r15c.py (R15-C input)": ("/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts/relocation_check_r15c.py", "1d34db6b319888c35f5ec89b2ec0a764a5b78b4d057b7646863d0d33ed3d84e5"),
  "v8.45 audit reply": ("/workspace/downloads/d03-v845-audit-reply-20261231.txt", "c4ec21ff350eb9f9ea6c02588e2f203c1d71c5feb8cb650128bc6e534bd4a32c"),
  "d03-r15a-financial-range-exactness.test.mjs (integrated tree)": (f"{BASE}/dart/artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs", "634cee27c15508c8ab90e88a899c415dfb2e5df5ab4d1d1a88d5e34fe5c8f176"),
  "d03-r14a-ownership-cover-exactness.test.mjs (integrated tree)": (f"{BASE}/dart/artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs", "2d81551c4d43d7df6749e8be9ec3777c2d07718842291386cded26994193f04f"),
  "shared.ts (integrated tree)": (f"{BASE}/dart/artifacts/api-server/src/routes/admin/shared.ts", "df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c"),
}
inp = {}
for k, (p, exp) in inputs.items():
    act = sha_file(p) if os.path.exists(p) else None
    if exp is None:
        exp = act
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
    "d03-p2r14-c-gate-assurance-20261231", "d03-p2r14-g-final-integrated-20261231",
    "d03-p2r15-a-product-financial-20261231", "d03-p2r15-b-guard-contracts-20261231",
    "d03-p2r15-c-gate-assurance-20261231",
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
             "isolatedTreeTagR15g": run(["git", "rev-parse", "r15g"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR14g": run(["git", "rev-parse", "r14g"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r15g-boundary-check-v1", "checkedAt": now(),
       "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status,
                       "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                       "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                       "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"},
       "inputPatches": inp, "frozenEvidence": frozen, "ports": ports, "pg": pg, "isolatedTree": tree_info}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"inputsCount": len(inp), "inputsAllMatch": all(v["match"] for v in inp.values()),
                  "frozenDirs": len(frozen),
                  "frozenTotalLines": sum(v["total"] for v in frozen.values()),
                  "frozenFailed": sum(v["failed"] for v in frozen.values()),
                  "frozenDirsFailed": [k for k, v in frozen.items() if v["failed"]],
                  "productUnchanged": out["productRepo"]["unchanged"], "pg": pg},
                 ensure_ascii=False, indent=1))
