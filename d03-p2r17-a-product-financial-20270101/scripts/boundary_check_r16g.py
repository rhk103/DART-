#!/usr/bin/env python3
"""D-03 P2-R16-G — boundary / input / frozen-evidence check."""
import hashlib, json, os, subprocess, socket
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")
BASE = "/workspace/.tmp/d03_r16g"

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
  "cumulative-r15-from-head.patch": ("/workspace/downloads/d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch", "06d7e806f19b24255574464a77ec599444c1529539e3b54bd215cfffa250ccc4"),
  "golden63-r15g.json": ("/workspace/downloads/d03-p2r15-g-final-integrated-20261231/results/golden63-r15g.json", "08ac5c3cc0bf0b717aad8ab138406a2bc380a7b20d3fbdbcaf329ca1ec23d234"),
  "r16a-from-r15g.patch": ("/workspace/downloads/d03-p2r16-a-product-financial-20270101/r16a-from-r15g.patch", "9b558366e6d424558a3bbfac6878452c9497fc71a351a76d7a95dea7f7860d33"),
  "r16a_verify.mjs": ("/workspace/downloads/d03-p2r16-a-product-financial-20270101/scripts/r16a_verify.mjs", "205f6f09e0df22479fafbf557f585d7307e069d5cdb887e37b85808c2f12efed"),
  "r16a_budget_verify.mjs": ("/workspace/downloads/d03-p2r16-a-product-financial-20270101/scripts/r16a_budget_verify.mjs", "bd2ba092369b65543ef533d0672c3661334980a91ee5618a2bbb3950e5e44214"),
  "mutations-r16a.json": ("/workspace/downloads/d03-p2r16-a-product-financial-20270101/results/mutations-r16a.json", "120fae66d0a441201e393c56445ff83bd6ceb14300128e038e166979b9f69288"),
  "r16b-from-r15b.patch": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/r16b-from-r15b.patch", "ef8d65244e846625ed9d4fe5728727d6f255c538d0d440b88aa26e99fe2606dd"),
  "rollback_guard_r15b-1-baseline.mjs": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/scripts/rollback_guard_r15b-1-baseline.mjs", "4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d"),
  "rollback_guard.mjs (r16b-1)": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/scripts/rollback_guard.mjs", "f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254"),
  "r16b_rb_verify.mjs": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/scripts/r16b_rb_verify.mjs", "edd1757a08ed0b19677229a6bf09088a73c84534ec476c149379745f4659e11d"),
  "r15b_rb_verify_r16b_adapt.mjs": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/scripts/r15b_rb_verify_r16b_adapt.mjs", "9fd841b63a2d2cebd620568579e5b04db096bbc68a633974948607099f809063"),
  "mutations-r16b summary": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/results/mutations-r16b/summary.json", "fdf6d4b835218b9c1535dfc6950f0daa0bea4e49d60d3d3ec02a693e4afa4622"),
  "probe-r16b-1.json": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/results/probe-r16b-1.json", "61077740ca9e8d7182024305c2602be977366a2ab00275964ab67d82138a5610"),
  "probe-r15b-1.json": ("/workspace/downloads/d03-p2r16-b-guard-durability-20270101/results/probe-r15b-1.json", "8ae704a506c200b9bd7b8898b6919f398e30be72f047b23ece0c50427c7d8ec7"),
  "gate_evaluator_r16.py": ("/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts/gate_evaluator_r16.py", "5f7a6e230bf90de39f72148476fa7488d7875eea84dc7920a9b099b0176c243a"),
  "gt_self_test_r16.py": ("/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts/gt_self_test_r16.py", "50ceaaa2b3e8b5999a6682e1fa2aa0292208edcdbcd1980f265b7666aaef05c5"),
  "make_final_gate_matrix_r16g.py (R16-C input)": ("/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts/make_final_gate_matrix_r16g.py", "d70d3f4c3faecd3c821bfcee61f817b328a35d0f23f7b5223c5e49b1d1bd0c2a"),
  "golden63_compare_r16g.py (R16-C input)": ("/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts/golden63_compare_r16g.py", "ed5a73033c26384f309532e2fe15090abcdf89de7cc77be2d041c7632ff189ad"),
  "cmp_full_tests_r16g.py (R16-C input)": ("/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts/cmp_full_tests_r16g.py", "158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443"),
  "allpass_scope_check_r16c.py (R16-C input)": ("/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts/allpass_scope_check_r16c.py", "31fc79220df147ab18db7b1a45f207b8c1b74f1ae4c4e70a7a4d07410eb2add1"),
  "relocation_check_r16c.py (R16-C input)": ("/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts/relocation_check_r16c.py", "6d813e9fdabc66737482f925a7ad5c763597f03fb55e3d6369f946620440e4d5"),
  "v8.46 audit reply": ("/workspace/downloads/d03-v846-audit-reply-20270101.txt", "0a79624e88a3d4ad555f5e22ebc679a7dc5b9a14def11d9ce4791b0d220f3507"),
  "d03-r16a-maximum-budget-exactness.test.mjs (integrated tree)": (f"{BASE}/dart/artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs", "adb080ffb3e0b2520869edc446beca45beb7a5a974b3cb7bdaf60e04037dd7de"),
  "d03-r15a-financial-range-exactness.test.mjs (integrated tree)": (f"{BASE}/dart/artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs", "634cee27c15508c8ab90e88a899c415dfb2e5df5ab4d1d1a88d5e34fe5c8f176"),
  "d03-r14a-ownership-cover-exactness.test.mjs (integrated tree)": (f"{BASE}/dart/artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs", "2d81551c4d43d7df6749e8be9ec3777c2d07718842291386cded26994193f04f"),
  "shared.ts (integrated tree)": (f"{BASE}/dart/artifacts/api-server/src/routes/admin/shared.ts", "035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f"),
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
    "d03-p2r14-c-gate-assurance-20261231", "d03-p2r14-g-final-integrated-20261231",
    "d03-p2r15-a-product-financial-20261231", "d03-p2r15-b-guard-contracts-20261231",
    "d03-p2r15-c-gate-assurance-20261231", "d03-p2r15-g-final-integrated-20261231",
    "d03-p2r16-a-product-financial-20270101", "d03-p2r16-b-guard-durability-20270101",
    "d03-p2r16-c-gate-assurance-20270101",
]
frozen = {}
for name in frozen_dirs:
    folder = f"/workspace/downloads/{name}"
    if not os.path.exists(f"{folder}/SHA256SUMS.txt"):
        frozen[name] = {"rc": None, "total": 0, "okLines": 0, "failed": 1, "missing": True, "sampleFail": ["missing SHA256SUMS.txt"]}
        continue
    r = subprocess.run(["sha256sum", "-c", "SHA256SUMS.txt"], cwd=folder, capture_output=True, text=True, timeout=2400)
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

ports = {str(p): port_free(p) for p in (55482, 55479, 55473, 55461, 55462, 55463, 55465, 55466, 55501, 55502, 55601, 55602)}
pg = {"port55482Free": ports["55482"], "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid")}
tree_info = {"isolatedTreeStatusPorcelain": run(["git", "status", "--porcelain"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines(),
             "isolatedTreeHead": run(["git", "rev-parse", "HEAD"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR16g": run(["git", "rev-parse", "r16g"], cwd=f"{BASE}/dart")["stdoutTail"],
             "isolatedTreeTagR15g": run(["git", "rev-parse", "r15g"], cwd=f"{BASE}/dart")["stdoutTail"],
             "tags": run(["git", "tag", "-l"], cwd=f"{BASE}/dart")["stdoutTail"].splitlines()}

out = {"schema": "d03-r16g-boundary-check-v1", "checkedAt": now(),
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
