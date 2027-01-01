#!/usr/bin/env python3
"""D-03 P2-R17-G — boundary / input-integrity check (runs BEFORE candidate temp-tree cleanup)."""
import hashlib, json, os, socket, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r17g"
RES = f"{BASE}/results"
DL = "/workspace/downloads"
R16G = f"{DL}/d03-p2r16-g-final-integrated-20270101"
R17A = f"{DL}/d03-p2r17-a-product-financial-20270101"
R17B = f"{DL}/d03-p2r17-b-guard-receipt-identity-20270101"
R17C = f"{DL}/d03-p2r17-c-gate-assurance-20270101"
R10G = f"{DL}/d03-p2r10-g-final-integrated-20261230"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def tree_digest(root, exclude=None):
    items = []
    excl = set(exclude or ())
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            if not os.path.isfile(p):
                continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if rel in excl:
                continue
            items.append((rel, sha_file(p)))
    h = hashlib.sha256()
    for rel, d in sorted(items):
        h.update(f"{d}  {rel}\n".encode())
    return h.hexdigest(), len(items)

def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port)); return True
    except OSError:
        return False
    finally:
        s.close()

errors = []
inputs = {
    "r16g_cumulative_patch": (f"{R16G}/cumulative-r16-from-head.patch", "2bdcb5d51d49cca461617186887d6a313e94865dc468cf3e9c1c3c25dbcb6c43"),
    "r17a_patch": (f"{R17A}/r17a-from-r16g.patch", "925283e6f14ddc818954d3b2fae5e4e848086413a0a7a40175f067ff774bea69"),
    "r17a_mutations": (f"{R17A}/results/mutations-r17a.json", None),
    "r17b_patch": (f"{R17B}/r17b-from-r16b.patch", None),
    "r17b_guard": (f"{R17B}/scripts/rollback_guard.mjs", "92a1ee18cd1e3b1436aecfb14017746249c279cd06ecd1ca3a107155be4e8015"),
    "r17b_mutations": (f"{R17B}/results/mutations-r17b/summary.json", None),
    "r17c_evaluator": (f"{R17C}/scripts/gate_evaluator_r17.py", "df4b97929edc8aa7f2be6ad8827ade77e7064fba111f742810572ea639611700"),
    "r17c_gt": (f"{R17C}/scripts/gt_self_test_r17.py", "d6fbb49b5a41189353e40aea09dc7c8271f9cd2aa7268b98fcf9b0a8e956aee7"),
    "r17c_matrix": (f"{R17C}/scripts/make_final_gate_matrix_r17g.py", "1d18754ee8086859f4d7a457a8a82550b5c9e07f2b22c1afdd90f3daf3ebf50c"),
    "r17c_obs_contract": (f"{R17C}/scripts/r17_http_observation_contract.json", "77a217e3dfb9b7a146ff2893332a5bbc27d6ccf8a16bb2fd386cefb91dc1e1ee"),
    "r17c_mapping": (f"{R17C}/assertion_field_mapping_r17.json", "3a358e84cc03e9ef00b6f5a4241fb69417b63bfa0622ef6d8dbfabb7420f05ed"),
    "r16g_golden63": (f"{R16G}/results/golden63-r16g.json", "7696863f491ad30da5d47814af8fb43e6f0991211ffc2d4e88d0feaf0f9f3c14"),
    "r16g_db54_final_state": (f"{R16G}/results/db54-final/state.json", None),
}
input_rec = {}
for k, (p, exp) in inputs.items():
    got = sha_file(p) if os.path.isfile(p) else None
    ok = got is not None and (exp is None or got == exp)
    if not ok:
        errors.append(f"input {k} sha mismatch")
    input_rec[k] = {"path": p, "sha256": got, "expected": exp, "ok": ok}

# product repo unchanged
head = subprocess.check_output(["git", "-C", "/workspace/dart", "rev-parse", "HEAD"], text=True).strip()
tree = subprocess.check_output(["git", "-C", "/workspace/dart", "rev-parse", "HEAD^{tree}"], text=True).strip()
status = subprocess.check_output(["git", "-C", "/workspace/dart", "status", "--porcelain"], text=True).splitlines()
repo_ok = head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8" and sorted(status) == sorted(["?? BLOCKED.md", "?? reports/"])
if not repo_ok:
    errors.append("product repo changed")

# frozen R10-G untouched
frozen_digest, frozen_files = tree_digest(R10G)
frozen_ok = frozen_digest == "bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393" and frozen_files == 1676
if not frozen_ok:
    errors.append(f"frozen R10-G digest changed {frozen_digest} files={frozen_files}")

# R17-A/B/C packages untouched (digest)
pk_digests = {k: {"digest": tree_digest(v)[0], "files": tree_digest(v)[1]} for k, v in (("R17-A", R17A), ("R17-B", R17B), ("R17-C", R17C), ("R16-G", R16G))}

# temp tree digest (candidate exists at boundary-check time)
tree_head = subprocess.check_output(["git", "-C", f"{BASE}/dart", "rev-parse", "HEAD"], text=True).strip()
tree_tree = subprocess.check_output(["git", "-C", f"{BASE}/dart", "rev-parse", "HEAD^{tree}"], text=True).strip()
tmp_exists = os.path.isdir(f"{BASE}/dart")
pg_free = port_free(55485)
postmaster_pid = os.path.exists(f"{BASE}/pgdata/postmaster.pid")
if not pg_free or postmaster_pid:
    errors.append("PG 55485 not free at boundary check")
if not (tree_tree == "d98fa61f623b9381c7f5689dc76ec7eb84b0a403" and tmp_exists):
    errors.append("candidate tree missing/mismatch at boundary check")

report = {
    "schema": "d03-r17g-boundary-check-v1",
    "checkedAt": datetime.now(KST).isoformat(timespec="seconds"),
    "checkedBeforeCleanup": True,
    "inputs": input_rec,
    "inputFilesChecked": len(input_rec),
    "productRepo": {"path": "/workspace/dart", "head": head, "tree": tree, "status": status, "unchanged": repo_ok},
    "frozenR10G": {"path": R10G, "treeDigest": frozen_digest, "files": frozen_files, "unchanged": frozen_ok},
    "inputPackages": pk_digests,
    "candidateTempTree": {"path": f"{BASE}/dart", "exists": tmp_exists, "head": tree_head, "tree": tree_tree},
    "postgres": {"port": 55485, "portFree": pg_free, "postmasterPidExists": postmaster_pid},
    "errors": errors,
    "checksAllPass": len(errors) == 0,
}
json.dump(report, open(f"{RES}/boundary-check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"checksAllPass": report["checksAllPass"], "errors": errors, "inputFilesChecked": len(input_rec), "frozenDigest": frozen_digest[:16],
                  "productRepoUnchanged": repo_ok, "pgFree": pg_free, "tmpExists": tmp_exists}, ensure_ascii=False))
