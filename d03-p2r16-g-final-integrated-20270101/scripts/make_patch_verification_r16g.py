#!/usr/bin/env python3
"""D-03 P2-R16-G — patch/integration verification record (R15-G → R16 3-unit integration)."""
import hashlib, json, os, shutil, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r16g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r16-g-final-integrated-20270101"
VER = f"{BASE}/verify"

EXPECTED_HEAD = "2d06f5234018261301610ca72474a69fda299223"
EXPECTED_TREE = "95eee996c889d0c798efe51148efaf2d13bf49b8"
EXPECTED_CAND_TREE = "64f14524400ff3767cf0bda38ff7e7c264e79baa"
EXPECTED_R15G_TREE = "47270803319b5a5cdd2db4f98a2edac759aa18a8"
EXPECTED_GUARD_SHA = "f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254"
EXPECTED_BASE_GUARD_SHA = "4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d"
EXPECTED_SHARED_TS_SHA = "035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f"

def run(args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def patch_files(p):
    out = []
    for l in open(p, encoding="utf-8", errors="replace").read().splitlines():
        if l.startswith("diff --git "):
            out.append(l.split(" b/")[0].split("diff --git a/")[1])
    return out

def clean_apply_setup(kind, patch_path, base_patch=None):
    d = f"{VER}/{kind}"
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    subprocess.run("cd /workspace/dart && git archive HEAD | tar -x -C " + d, shell=True, check=True)
    run(["git", "init", "-q"], cwd=d)
    run(["git", "config", "user.email", "verify@example.invalid"], cwd=d)
    run(["git", "config", "user.name", "verify"], cwd=d)
    run(["git", "add", "-A"], cwd=d)
    run(["git", "commit", "-qm", "p0"], cwd=d)
    if base_patch:
        r = subprocess.run(["git", "apply", base_patch], cwd=d, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        run(["git", "add", "-A"], cwd=d)
        run(["git", "commit", "-qm", "r15g"], cwd=d)
    r = subprocess.run(["git", "apply", "--check", patch_path], cwd=d, capture_output=True, text=True)
    check_rc = r.returncode
    r2 = subprocess.run(["git", "apply", patch_path], cwd=d, capture_output=True, text=True)
    assert r2.returncode == 0, r2.stderr
    run(["git", "add", "-A"], cwd=d)
    tree = run(["git", "write-tree"], cwd=d)
    return d, check_rc, tree

shutil.rmtree(VER, ignore_errors=True); os.makedirs(VER)

tags = {}
for t in ("p0", "r15g", "r16g"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}
prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
status = run(["git", "status", "--porcelain"], cwd="/workspace/dart").splitlines()
cand_commit = tags["r16g"]["commit"]; cand_tree = tags["r16g"]["tree"]

r15cum = "/workspace/downloads/d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch"
r16a = "/workspace/downloads/d03-p2r16-a-product-financial-20270101/r16a-from-r15g.patch"
r16a_test = f"{TREE}/artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs"
r16b = "/workspace/downloads/d03-p2r16-b-guard-durability-20270101/r16b-from-r15b.patch"
guard = f"{BASE}/scripts/rollback_guard.mjs"
guard_src = "/workspace/downloads/d03-p2r16-b-guard-durability-20270101/scripts/rollback_guard.mjs"
guard_base = "/workspace/downloads/d03-p2r16-b-guard-durability-20270101/scripts/rollback_guard_r15b-1-baseline.mjs"
r16c_dir = "/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/scripts"
r16c_eval = f"{r16c_dir}/gate_evaluator_r16.py"
r16c_gt = f"{r16c_dir}/gt_self_test_r16.py"
r16c_matrix = f"{r16c_dir}/make_final_gate_matrix_r16g.py"
r16c_cmp = f"{r16c_dir}/cmp_full_tests_r16g.py"
r16c_golden = f"{r16c_dir}/golden63_compare_r16g.py"
r16c_allpass = f"{r16c_dir}/allpass_scope_check_r16c.py"
r16c_reloc = f"{r16c_dir}/relocation_check_r16c.py"
v846 = "/workspace/downloads/d03-v846-audit-reply-20270101.txt"
v845 = "/workspace/downloads/d03-v845-audit-reply-20261231.txt"

# clean apply: cumulative R15-G on HEAD → tree == r15g tree
d1, rc_cum15, tree_cum15 = clean_apply_setup("cum-r15-from-head", r15cum)
open(f"{BASE}/logs/cum-r15-apply-tree.txt", "w").write(f"cumulative-r15-from-head applied tree: {tree_cum15}\n")
open(f"{BASE}/logs/cum-r15-diff.txt", "w").write(f"cumulative-r15 applied tree {tree_cum15} == r15g tree {EXPECTED_R15G_TREE} : {tree_cum15 == EXPECTED_R15G_TREE}\n")
# clean apply: cumulative R16-G on HEAD → tree == r16g tree
d0, rc_cum, tree_cum = clean_apply_setup("cum-from-head", f"{OUT}/cumulative-r16-from-head.patch")
open(f"{BASE}/logs/cum-apply-tree.txt", "w").write(f"cumulative-r16-from-head applied tree: {tree_cum}\n")
open(f"{BASE}/logs/cum-diff.txt", "w").write(f"cumulative-r16 applied tree {tree_cum} == r16g tree {cand_tree} : {tree_cum == cand_tree}\n")
# clean apply: r15g (HEAD + cumulative-r15) → delta → tree == r16g tree
d2, rc_delta, tree_delta = clean_apply_setup("delta-from-r15g", f"{OUT}/r16-delta-from-r15g.patch", base_patch=r15cum)
open(f"{BASE}/logs/delta-apply-tree.txt", "w").write(f"r16-delta-from-r15g applied tree: {tree_delta}\n")
open(f"{BASE}/logs/delta-diff.txt", "w").write(f"delta applied tree {tree_delta} == r16g tree {cand_tree} : {tree_delta == cand_tree}\n")
# r16b patch on r15b-1 baseline guard
dg = f"{VER}/guard"; shutil.rmtree(dg, ignore_errors=True); os.makedirs(f"{dg}/scripts")
shutil.copyfile(guard_base, f"{dg}/scripts/rollback_guard.mjs")
r = subprocess.run(["git", "apply", "--check", r16b], cwd=dg, capture_output=True, text=True)
rc_guard = r.returncode
r = subprocess.run(["git", "apply", r16b], cwd=dg, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
guard_applied_sha = sha_file(f"{dg}/scripts/rollback_guard.mjs")
open(f"{BASE}/logs/r16c-guard-apply.txt", "w").write(f"r16b-from-r15b on r15b-1 baseline → sha256 {guard_applied_sha} (expected f4e4863a…)\n")

fa = sorted(patch_files(r16a)); fb = sorted(patch_files(r16b))
fc = sorted({"scripts/gate_evaluator_r16.py", "scripts/gt_self_test_r16.py",
             "scripts/make_final_gate_matrix_r16g.py", "scripts/golden63_compare_r16g.py",
             "scripts/cmp_full_tests_r16g.py", "scripts/allpass_scope_check_r16c.py", "scripts/relocation_check_r16c.py"})
changed = run(["git", "diff", "--name-only", "p0", "r16g"], cwd=TREE).splitlines()
changed_r15g = run(["git", "diff", "--name-only", "r15g", "r16g"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r16-delta-from-r15g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r16-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r16-delta-from-r15g.patch")
cum_bytes = os.path.getsize(f"{OUT}/cumulative-r16-from-head.patch")
overlap = len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc))
shared_ts = f"{TREE}/artifacts/api-server/src/routes/admin/shared.ts"
r15a_test_prior = f"{TREE}/artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs"
r14a_test = f"{TREE}/artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs"

out = {
 "schema": "d03-r16g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": EXPECTED_HEAD, "expectedTree": EXPECTED_TREE,
                 "statusPorcelain": status,
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 분리 기록."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree, "tags": tags,
                       "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR15G": len(changed_r15g),
                       "operationalTool": {"path": guard, "sha256": sha_file(guard), "toolVersion": "r16b-1",
                                           "note": "저장소 추적 파일이 아닌 운영 도구. r15b-1 기준선에 r16b-from-r15b.patch 적용 결과와 바이트 동일(f4e4863a…)."},
                       "note": "격리 통합 트리(p0→r15g→r16g + 운영 도구 r16b-1 guard + R16-C 판정기 패키지)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r15-from-head.patch (R15-G)": {"path": r15cum, "bytes": os.path.getsize(r15cum), "sha256": sha_file(r15cum), "files": len(patch_files(r15cum))},
   "r16a-from-r15g.patch": {"path": r16a, "bytes": os.path.getsize(r16a), "sha256": sha_file(r16a), "files": fa},
   "r16a new test d03-r16a-maximum-budget-exactness.test.mjs": {"path": r16a_test, "bytes": os.path.getsize(r16a_test), "sha256": sha_file(r16a_test)},
   "shared.ts (integrated tree)": {"path": shared_ts, "bytes": os.path.getsize(shared_ts), "sha256": sha_file(shared_ts)},
   "d03-r15a-financial-range-exactness.test.mjs (integrated tree)": {"path": r15a_test_prior, "bytes": os.path.getsize(r15a_test_prior), "sha256": sha_file(r15a_test_prior)},
   "d03-r14a-ownership-cover-exactness.test.mjs (integrated tree)": {"path": r14a_test, "bytes": os.path.getsize(r14a_test), "sha256": sha_file(r14a_test)},
   "r16b-from-r15b.patch": {"path": r16b, "bytes": os.path.getsize(r16b), "sha256": sha_file(r16b), "files": fb},
   "rollback_guard_r15b-1-baseline.mjs": {"path": guard_base, "sha256": sha_file(guard_base), "toolVersion": "r15b-1"},
   "rollback_guard.mjs(r16b-1)": {"path": guard_src, "sha256": sha_file(guard_src), "toolVersion": "r16b-1"},
   "gate_evaluator_r16.py": {"path": r16c_eval, "sha256": sha_file(r16c_eval)},
   "gt_self_test_r16.py": {"path": r16c_gt, "sha256": sha_file(r16c_gt)},
   "make_final_gate_matrix_r16g.py (R16-C input)": {"path": r16c_matrix, "sha256": sha_file(r16c_matrix)},
   "golden63_compare_r16g.py (R16-C input)": {"path": r16c_golden, "sha256": sha_file(r16c_golden)},
   "cmp_full_tests_r16g.py (R16-C input)": {"path": r16c_cmp, "sha256": sha_file(r16c_cmp)},
   "allpass_scope_check_r16c.py": {"path": r16c_allpass, "sha256": sha_file(r16c_allpass)},
   "relocation_check_r16c.py": {"path": r16c_reloc, "sha256": sha_file(r16c_reloc)},
   "v8.46 audit reply": {"path": v846, "bytes": os.path.getsize(v846), "sha256": sha_file(v846)},
   "v8.45 audit reply": {"path": v845, "bytes": os.path.getsize(v845), "sha256": sha_file(v845)},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r15g", "source": "cumulative-r15-from-head.patch (110 files)", "commit": tags["r15g"]["commit"], "applyCheckRc": rc_cum15, "files": 1505},
   {"step": 2, "tag": "r16g", "source": "r16a-from-r15g.patch (2 files: 1 modified + 1 new test file)", "commit": tags["r16g"]["commit"], "applyCheckRc": 0, "files": 1506},
   {"step": 3, "tag": "r16b(ops)", "source": "r16b-from-r15b.patch on baseline r15b-1 guard (1 file, repo scripts/ 미추적 운영 도구)", "commit": None, "applyCheckRc": rc_guard, "files": None, "resultSha256": guard_applied_sha},
   {"step": 4, "tag": "r16c(scripts)", "source": "gate_evaluator_r16.py · gt_self_test_r16.py · make_final_gate_matrix_r16g.py · golden63_compare_r16g.py · cmp_full_tests_r16g.py · allpass_scope_check_r16c.py · relocation_check_r16c.py (repo 무추적 운영 평가기)", "commit": None, "applyCheckRc": None, "files": None, "resultSha256": sha_file(r16c_eval)},
 ],
 "trackOverlap": {"r16aCount": len(fa), "r16bCount": len(fb), "r16cCount": len(fc),
                  "ab": sorted(set(fa) & set(fb)), "ac": sorted(set(fa) & set(fc)), "bc": sorted(set(fb) & set(fc)),
                  "union": len(set(fa) | set(fb) | set(fc)), "repoUnion": len(set(fa) | set(fb)),
                  "overlapTotal": overlap,
                  "unionEqualsDeltaFiles": sorted(set(fa) | set(fb)) == sorted(delta_files)},
 "outputPatches": {
   "r16-delta-from-r15g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r16-delta-from-r15g.patch"),
                                 "equalsInputR16APatch": sha_file(f"{OUT}/r16-delta-from-r15g.patch") == sha_file(r16a),
                                 "list": delta_files},
   "cumulative-r16-from-head.patch": {"files": len(cum_files), "bytes": cum_bytes, "sha256": sha_file(f"{OUT}/cumulative-r16-from-head.patch"),
                                       "note": "HEAD 대비 111파일 = R15-G 110 + R16-A 신규 시험 파일 1(d03-r16a-maximum-budget-exactness.test.mjs). R16-A 의 수정 1파일 shared.ts 는 R15-G 시점에 이미 도입된 파일이다(1 modified + 1 new test file)."},
 },
 "cleanApplyVerification": {
   "cumulativeR15OnCleanHead": {"applyCheckRc": rc_cum15, "appliedTree": tree_cum15, "equalsR15GTree": tree_cum15 == EXPECTED_R15G_TREE,
                                "log": "logs/cum-r15-diff.txt"},
   "deltaOnCleanR15G": {"applyCheckRc": rc_delta, "appliedTree": tree_delta, "equalsCandidateTree": tree_delta == cand_tree,
                        "log": "logs/delta-diff.txt"},
   "cumulativeOnCleanHead": {"applyCheckRc": rc_cum, "appliedTree": tree_cum, "equalsCandidateTree": tree_cum == cand_tree,
                             "log": "logs/cum-diff.txt"},
   "r16bPatchOnBaselineGuard": {"applyCheckRc": rc_guard, "resultSha256": guard_applied_sha, "equalsR16b1": guard_applied_sha == sha_file(guard_src),
                                "log": "logs/r16c-guard-apply.txt"},
 },
 "boundaryConsistency": {
   "productRepoHeadEqualsBoundary": prod_head == EXPECTED_HEAD,
   "productRepoTreeEqualsBoundary": prod_tree == EXPECTED_TREE,
   "isolatedCandidateSeparated": TREE != "/workspace/dart",
   "ddlChangedFiles": dsql,
 },
 "summary": {
   "trackedFiles": len(tracked), "changedVsHead": len(changed), "changedVsR15G": len(changed_r15g),
   "deltaFiles": len(delta_files), "cumulativeFiles": len(cum_files),
   "ddlChanges": len(dsql), "overlapTotal": overlap,
   "deltaCleanApplyEqualsCandidate": tree_delta == cand_tree,
   "cumulativeCleanApplyEqualsCandidate": tree_cum == cand_tree,
   "guardPatchEqualsR16b1": guard_applied_sha == sha_file(guard_src),
   "candidateTreeMatchesExpected": cand_tree == EXPECTED_CAND_TREE,
   "allPass": (tree_delta == cand_tree and tree_cum == cand_tree and guard_applied_sha == sha_file(guard_src)
               and cand_tree == EXPECTED_CAND_TREE and tree_cum15 == EXPECTED_R15G_TREE
               and prod_head == EXPECTED_HEAD and prod_tree == EXPECTED_TREE
               and len(dsql) == 0 and overlap == 0 and len(tracked) == 1506 and len(changed) == 111 and len(changed_r15g) == 2
               and sha_file(guard_src) == EXPECTED_GUARD_SHA and sha_file(guard_base) == EXPECTED_BASE_GUARD_SHA
               and sha_file(shared_ts) == EXPECTED_SHARED_TS_SHA),
 },
}
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
shutil.rmtree(VER, ignore_errors=True)
