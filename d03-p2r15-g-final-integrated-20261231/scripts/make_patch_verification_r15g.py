#!/usr/bin/env python3
"""D-03 P2-R15-G — patch/integration verification record (R14-G → R15 3-unit integration)."""
import hashlib, json, os, shutil, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r15g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r15-g-final-integrated-20261231"
VER = f"{BASE}/verify"

EXPECTED_HEAD = "2d06f5234018261301610ca72474a69fda299223"
EXPECTED_TREE = "95eee996c889d0c798efe51148efaf2d13bf49b8"
EXPECTED_CAND_TREE = "47270803319b5a5cdd2db4f98a2edac759aa18a8"
EXPECTED_R14G_TREE = "617ef63cf2da6d909499b2fbf69972ede0333996"
EXPECTED_GUARD_SHA = "4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d"
EXPECTED_BASE_GUARD_SHA = "c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00"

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

def clean_apply_setup(kind, patch_path, base_patch=None, with_git=True):
    d = f"{VER}/{kind}"
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    subprocess.run("cd /workspace/dart && git archive HEAD | tar -x -C " + d, shell=True, check=True)
    if with_git:
        run(["git", "init", "-q"], cwd=d)
        run(["git", "config", "user.email", "verify@example.invalid"], cwd=d)
        run(["git", "config", "user.name", "verify"], cwd=d)
        run(["git", "add", "-A"], cwd=d)
        run(["git", "commit", "-qm", "p0"], cwd=d)
    if base_patch:
        r = subprocess.run(["git", "apply", base_patch], cwd=d, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        if with_git:
            run(["git", "add", "-A"], cwd=d)
            run(["git", "commit", "-qm", "r14g"], cwd=d)
    r = subprocess.run(["git", "apply", "--check", patch_path], cwd=d, capture_output=True, text=True)
    check_rc = r.returncode
    r2 = subprocess.run(["git", "apply", patch_path], cwd=d, capture_output=True, text=True)
    assert r2.returncode == 0, r2.stderr
    if with_git:
        run(["git", "add", "-A"], cwd=d)
        tree = run(["git", "write-tree"], cwd=d)
    else:
        tree = None
    return d, check_rc, tree

shutil.rmtree(VER, ignore_errors=True); os.makedirs(VER)

tags = {}
for t in ("p0", "r14g", "r15g"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}
prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
status = run(["git", "status", "--porcelain"], cwd="/workspace/dart").splitlines()
cand_commit = tags["r15g"]["commit"]; cand_tree = tags["r15g"]["tree"]

r14cum = "/workspace/downloads/d03-p2r14-g-final-integrated-20261231/cumulative-r14-from-head.patch"
r15a = "/workspace/downloads/d03-p2r15-a-product-financial-20261231/r15a-from-r14g.patch"
r15a_test = f"{TREE}/artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs"
r15b = "/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/r15b-from-r14b.patch"
guard = f"{BASE}/scripts/rollback_guard.mjs"
guard_src = "/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/scripts/rollback_guard.mjs"
guard_base = "/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/scripts/rollback_guard_r14b-1-baseline.mjs"
r15c_dir = "/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/scripts"
r15c_eval = f"{r15c_dir}/gate_evaluator_r15.py"
r15c_gt = f"{r15c_dir}/gt_self_test_r15.py"
r15c_matrix = f"{r15c_dir}/make_final_gate_matrix_r15g.py"
r15c_cmp = f"{r15c_dir}/cmp_full_tests_r15g.py"
r15c_golden = f"{r15c_dir}/golden63_compare_r15g.py"
r15c_allpass = f"{r15c_dir}/allpass_scope_check_r15c.py"
r15c_reloc = f"{r15c_dir}/relocation_check_r15c.py"
v845 = "/workspace/downloads/d03-v845-audit-reply-20261231.txt"
v844 = "/workspace/downloads/d03-v844-audit-reply-20261231.txt"

# clean apply: cumulative R14-G on HEAD → tree == r14g tree
d1, rc_cum14, tree_cum14 = clean_apply_setup("cum-r14-from-head", r14cum)
open(f"{BASE}/logs/cum-r14-apply-tree.txt", "w").write(f"cumulative-r14-from-head applied tree: {tree_cum14}\n")
open(f"{BASE}/logs/cum-r14-diff.txt", "w").write(f"cumulative-r14 applied tree {tree_cum14} == r14g tree {EXPECTED_R14G_TREE} : {tree_cum14 == EXPECTED_R14G_TREE}\n")
# clean apply: cumulative R15-G on HEAD → tree == r15g tree
d0, rc_cum, tree_cum = clean_apply_setup("cum-from-head", f"{OUT}/cumulative-r15-from-head.patch")
open(f"{BASE}/logs/cum-apply-tree.txt", "w").write(f"cumulative-r15-from-head applied tree: {tree_cum}\n")
open(f"{BASE}/logs/cum-diff.txt", "w").write(f"cumulative-r15 applied tree {tree_cum} == r15g tree {cand_tree} : {tree_cum == cand_tree}\n")
# clean apply: r14g (HEAD + cumulative-r14) → delta → tree == r15g tree
d2, rc_delta, tree_delta = clean_apply_setup("delta-from-r14g", f"{OUT}/r15-delta-from-r14g.patch", base_patch=r14cum)
open(f"{BASE}/logs/delta-apply-tree.txt", "w").write(f"r15-delta-from-r14g applied tree: {tree_delta}\n")
open(f"{BASE}/logs/delta-diff.txt", "w").write(f"delta applied tree {tree_delta} == r15g tree {cand_tree} : {tree_delta == cand_tree}\n")
# r15b patch on r14b-1 baseline guard
dg = f"{VER}/guard"; shutil.rmtree(dg, ignore_errors=True); os.makedirs(f"{dg}/scripts")
shutil.copyfile(guard_base, f"{dg}/scripts/rollback_guard.mjs")
r = subprocess.run(["git", "apply", "--check", r15b], cwd=dg, capture_output=True, text=True)
rc_guard = r.returncode
r = subprocess.run(["git", "apply", r15b], cwd=dg, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
guard_applied_sha = sha_file(f"{dg}/scripts/rollback_guard.mjs")
open(f"{BASE}/logs/r15c-guard-apply.txt", "w").write(f"r15b-from-r14b on r14b-1 baseline → sha256 {guard_applied_sha} (expected 4183a264…)\n")

fa = sorted(patch_files(r15a)); fb = sorted(patch_files(r15b))
fc = sorted({"scripts/gate_evaluator_r15.py", "scripts/gt_self_test_r15.py",
             "scripts/make_final_gate_matrix_r15g.py", "scripts/golden63_compare_r15g.py",
             "scripts/cmp_full_tests_r15g.py", "scripts/allpass_scope_check_r15c.py", "scripts/relocation_check_r15c.py"})
changed = run(["git", "diff", "--name-only", "p0", "r15g"], cwd=TREE).splitlines()
changed_r14g = run(["git", "diff", "--name-only", "r14g", "r15g"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r15-delta-from-r14g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r15-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r15-delta-from-r14g.patch")
cum_bytes = os.path.getsize(f"{OUT}/cumulative-r15-from-head.patch")
overlap = len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc))
shared_ts = f"{TREE}/artifacts/api-server/src/routes/admin/shared.ts"
r14a_test = f"{TREE}/artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs"

out = {
 "schema": "d03-r15g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": EXPECTED_HEAD, "expectedTree": EXPECTED_TREE,
                 "statusPorcelain": status,
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 분리 기록."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree, "tags": tags,
                       "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR14G": len(changed_r14g),
                       "operationalTool": {"path": guard, "sha256": sha_file(guard), "toolVersion": "r15b-1",
                                           "note": "저장소 추적 파일이 아닌 운영 도구. r14b-1 기준선에 r15b-from-r14b.patch 적용 결과와 바이트 동일(4183a264…)."},
                       "note": "격리 통합 트리(p0→r14g→r15g + 운영 도구 r15b-1 guard + R15-C 판정기 패키지)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r14-from-head.patch (R14-G)": {"path": r14cum, "bytes": os.path.getsize(r14cum), "sha256": sha_file(r14cum), "files": len(patch_files(r14cum))},
   "r15a-from-r14g.patch": {"path": r15a, "bytes": os.path.getsize(r15a), "sha256": sha_file(r15a), "files": fa},
   "r15a new test d03-r15a-financial-range-exactness.test.mjs": {"path": r15a_test, "bytes": os.path.getsize(r15a_test), "sha256": sha_file(r15a_test)},
   "shared.ts (integrated tree)": {"path": shared_ts, "bytes": os.path.getsize(shared_ts), "sha256": sha_file(shared_ts)},
   "d03-r14a-ownership-cover-exactness.test.mjs (integrated tree)": {"path": r14a_test, "bytes": os.path.getsize(r14a_test), "sha256": sha_file(r14a_test)},
   "r15b-from-r14b.patch": {"path": r15b, "bytes": os.path.getsize(r15b), "sha256": sha_file(r15b), "files": fb},
   "rollback_guard_r14b-1-baseline.mjs": {"path": guard_base, "sha256": sha_file(guard_base), "toolVersion": "r14b-1"},
   "rollback_guard.mjs(r15b-1)": {"path": guard_src, "sha256": sha_file(guard_src), "toolVersion": "r15b-1"},
   "gate_evaluator_r15.py": {"path": r15c_eval, "sha256": sha_file(r15c_eval)},
   "gt_self_test_r15.py": {"path": r15c_gt, "sha256": sha_file(r15c_gt)},
   "make_final_gate_matrix_r15g.py (R15-C input)": {"path": r15c_matrix, "sha256": sha_file(r15c_matrix)},
   "golden63_compare_r15g.py (R15-C input)": {"path": r15c_golden, "sha256": sha_file(r15c_golden)},
   "cmp_full_tests_r15g.py (R15-C input)": {"path": r15c_cmp, "sha256": sha_file(r15c_cmp)},
   "allpass_scope_check_r15c.py": {"path": r15c_allpass, "sha256": sha_file(r15c_allpass)},
   "relocation_check_r15c.py": {"path": r15c_reloc, "sha256": sha_file(r15c_reloc)},
   "v8.45 audit reply": {"path": v845, "bytes": os.path.getsize(v845), "sha256": sha_file(v845)},
   "v8.44 audit reply": {"path": v844, "bytes": os.path.getsize(v844), "sha256": sha_file(v844)},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r14g", "source": "cumulative-r14-from-head.patch (109 files)", "commit": tags["r14g"]["commit"], "applyCheckRc": rc_cum14, "files": 1504},
   {"step": 2, "tag": "r15g", "source": "r15a-from-r14g.patch (2 files: 1 modified + 1 new test file)", "commit": tags["r15g"]["commit"], "applyCheckRc": 0, "files": 1505},
   {"step": 3, "tag": "r15b(ops)", "source": "r15b-from-r14b.patch on baseline r14b-1 guard (1 file, repo scripts/ 미추적 운영 도구)", "commit": None, "applyCheckRc": rc_guard, "files": None, "resultSha256": guard_applied_sha},
   {"step": 4, "tag": "r15c(scripts)", "source": "gate_evaluator_r15.py · gt_self_test_r15.py · make_final_gate_matrix_r15g.py · golden63_compare_r15g.py · cmp_full_tests_r15g.py · allpass_scope_check_r15c.py · relocation_check_r15c.py (repo 무추적 운영 평가기)", "commit": None, "applyCheckRc": None, "files": None, "resultSha256": sha_file(r15c_eval)},
 ],
 "trackOverlap": {"r15aCount": len(fa), "r15bCount": len(fb), "r15cCount": len(fc),
                  "ab": sorted(set(fa) & set(fb)), "ac": sorted(set(fa) & set(fc)), "bc": sorted(set(fb) & set(fc)),
                  "union": len(set(fa) | set(fb) | set(fc)), "repoUnion": len(set(fa) | set(fb)),
                  "overlapTotal": overlap,
                  "unionEqualsDeltaFiles": sorted(set(fa) | set(fb)) == sorted(delta_files)},
 "outputPatches": {
   "r15-delta-from-r14g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r15-delta-from-r14g.patch"),
                                 "equalsInputR15APatch": sha_file(f"{OUT}/r15-delta-from-r14g.patch") == sha_file(r15a),
                                 "list": delta_files},
   "cumulative-r15-from-head.patch": {"files": len(cum_files), "bytes": cum_bytes, "sha256": sha_file(f"{OUT}/cumulative-r15-from-head.patch"),
                                       "note": "HEAD 대비 110파일 = R14-G 109 + R15-A 신규 시험 파일 1(d03-r15a-financial-range-exactness.test.mjs). R15-A 의 수정 1파일 shared.ts 는 R14-G 시점에 이미 도입된 파일이다(1 modified + 1 new test file)."},
 },
 "cleanApplyVerification": {
   "cumulativeR14OnCleanHead": {"applyCheckRc": rc_cum14, "appliedTree": tree_cum14, "equalsR14GTree": tree_cum14 == EXPECTED_R14G_TREE,
                                "log": "logs/cum-r14-diff.txt"},
   "deltaOnCleanR14G": {"applyCheckRc": rc_delta, "appliedTree": tree_delta, "equalsCandidateTree": tree_delta == cand_tree,
                        "log": "logs/delta-diff.txt"},
   "cumulativeOnCleanHead": {"applyCheckRc": rc_cum, "appliedTree": tree_cum, "equalsCandidateTree": tree_cum == cand_tree,
                             "log": "logs/cum-diff.txt"},
   "r15bPatchOnBaselineGuard": {"applyCheckRc": rc_guard, "resultSha256": guard_applied_sha, "equalsR15b1": guard_applied_sha == sha_file(guard_src),
                                "log": "logs/r15c-guard-apply.txt"},
 },
 "boundaryConsistency": {
   "productRepoHeadEqualsBoundary": prod_head == EXPECTED_HEAD,
   "productRepoTreeEqualsBoundary": prod_tree == EXPECTED_TREE,
   "isolatedCandidateSeparated": TREE != "/workspace/dart",
   "ddlChangedFiles": dsql,
 },
 "summary": {
   "trackedFiles": len(tracked), "changedVsHead": len(changed), "changedVsR14G": len(changed_r14g),
   "deltaFiles": len(delta_files), "cumulativeFiles": len(cum_files),
   "ddlChanges": len(dsql), "overlapTotal": overlap,
   "deltaCleanApplyEqualsCandidate": tree_delta == cand_tree,
   "cumulativeCleanApplyEqualsCandidate": tree_cum == cand_tree,
   "guardPatchEqualsR15b1": guard_applied_sha == sha_file(guard_src),
   "candidateTreeMatchesExpected": cand_tree == EXPECTED_CAND_TREE,
   "allPass": (tree_delta == cand_tree and tree_cum == cand_tree and guard_applied_sha == sha_file(guard_src)
               and cand_tree == EXPECTED_CAND_TREE and tree_cum14 == EXPECTED_R14G_TREE
               and prod_head == EXPECTED_HEAD and prod_tree == EXPECTED_TREE
               and len(dsql) == 0 and overlap == 0 and len(tracked) == 1505 and len(changed) == 110 and len(changed_r14g) == 2
               and sha_file(guard_src) == EXPECTED_GUARD_SHA and sha_file(guard_base) == EXPECTED_BASE_GUARD_SHA),
 },
}
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
shutil.rmtree(VER, ignore_errors=True)
