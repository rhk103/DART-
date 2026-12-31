#!/usr/bin/env python3
"""D-03 P2-R14-G — patch/integration verification record (R13-G → R14 3-unit integration)."""
import hashlib, json, os, shutil, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r15g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r14-g-final-integrated-20261231"
VER = f"{BASE}/verify"

EXPECTED_HEAD = "2d06f5234018261301610ca72474a69fda299223"
EXPECTED_TREE = "95eee996c889d0c798efe51148efaf2d13bf49b8"
EXPECTED_CAND_TREE = "617ef63cf2da6d909499b2fbf69972ede0333996"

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
    if not out:
        for l in open(p, encoding="utf-8", errors="replace").read().splitlines():
            if l.startswith("+++ b/"):
                out.append(l[6:].split("\t")[0].strip())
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
            run(["git", "commit", "-qm", "r13g"], cwd=d)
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
for t in ("p0", "r13g", "r14g"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}
prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
status = run(["git", "status", "--porcelain"], cwd="/workspace/dart").splitlines()
cand_commit = tags["r14g"]["commit"]; cand_tree = tags["r14g"]["tree"]

r13cum = "/workspace/downloads/d03-p2r13-g-final-integrated-20261231/cumulative-r13-from-head.patch"
r14a = "/workspace/downloads/d03-p2r14-a-product-financial-20261231/r14a-from-r13g.patch"
r14a_test = f"{TREE}/artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs"
r14b = "/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/r14b-from-r13b.patch"
guard = f"{BASE}/scripts/rollback_guard.mjs"
guard_src = "/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/scripts/rollback_guard.mjs"
guard_base = "/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/scripts/rollback_guard_r13b-1-baseline.mjs"
r14c_eval = "/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/gate_evaluator_r14.py"
r14c_gt = "/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/gt_self_test_r14.py"
r14c_matrix = "/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/make_final_gate_matrix_r14g.py"
r14c_cmp = "/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/scripts/cmp_full_tests_r14g.py"
v844 = "/workspace/downloads/d03-v844-audit-reply-20261231.txt"

# clean apply: cumulative on HEAD → tree == r14g tree
d1, rc_cum, tree_cum = clean_apply_setup("cum-from-head", f"{OUT}/cumulative-r14-from-head.patch")
open(f"{BASE}/logs/cum-apply-tree.txt", "w").write(f"cumulative-r14-from-head applied tree: {tree_cum}\n")
open(f"{BASE}/logs/cum-diff.txt", "w").write(f"cumulative applied tree {tree_cum} == r14g tree {cand_tree} : {tree_cum == cand_tree}\n")
# clean apply: r13g (HEAD + cumulative-r13) → delta → tree == r14g tree
d2, rc_delta, tree_delta = clean_apply_setup("delta-from-r13g", f"{OUT}/r14-delta-from-r13g.patch", base_patch=r13cum)
open(f"{BASE}/logs/delta-apply-tree.txt", "w").write(f"r14-delta-from-r13g applied tree: {tree_delta}\n")
open(f"{BASE}/logs/delta-diff.txt", "w").write(f"delta applied tree {tree_delta} == r14g tree {cand_tree} : {tree_delta == cand_tree}\n")
# r14b patch on r13b-1 baseline guard
dg = f"{VER}/guard"; shutil.rmtree(dg, ignore_errors=True); os.makedirs(f"{dg}/scripts")
shutil.copyfile(guard_base, f"{dg}/scripts/rollback_guard.mjs")
r = subprocess.run(["git", "apply", "--check", r14b], cwd=dg, capture_output=True, text=True)
rc_guard = r.returncode
r = subprocess.run(["git", "apply", r14b], cwd=dg, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
guard_applied_sha = sha_file(f"{dg}/scripts/rollback_guard.mjs")
open(f"{BASE}/logs/r14c-guard-apply.txt", "w").write(f"r14b-from-r13b on r13b-1 baseline → sha256 {guard_applied_sha} (expected c2a71b79…)\n")

fa = sorted(patch_files(r14a)); fb = sorted(patch_files(r14b))
fc = sorted({"scripts/gate_evaluator_r14.py", "scripts/gt_self_test_r14.py",
             "scripts/make_final_gate_matrix_r14g.py", "scripts/cmp_full_tests_r14g.py"})
changed = run(["git", "diff", "--name-only", "p0", "r14g"], cwd=TREE).splitlines()
changed_r13g = run(["git", "diff", "--name-only", "r13g", "r14g"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r14-delta-from-r13g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r14-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r14-delta-from-r13g.patch")
cum_bytes = os.path.getsize(f"{OUT}/cumulative-r14-from-head.patch")
overlap = len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc))

out = {
 "schema": "d03-r14g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": EXPECTED_HEAD, "expectedTree": EXPECTED_TREE,
                 "statusPorcelain": status,
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 분리 기록."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree, "tags": tags,
                       "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR13G": len(changed_r13g),
                       "operationalTool": {"path": guard, "sha256": sha_file(guard), "toolVersion": "r14b-1",
                                           "note": "저장소 추적 파일이 아닌 운영 도구. r13b-1 기준선에 r14b-from-r13b.patch 적용 결과와 바이트 동일(c2a71b79…)."},
                       "note": "격리 통합 트리(p0→r13g→r14g + 운영 도구 r14b-1 guard + R14-C 판정기 패키지)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r13-from-head.patch": {"path": r13cum, "bytes": os.path.getsize(r13cum), "sha256": sha_file(r13cum), "files": len(patch_files(r13cum))},
   "r14a-from-r13g.patch": {"path": r14a, "bytes": os.path.getsize(r14a), "sha256": sha_file(r14a), "files": fa},
   "r14a new test d03-r14a-ownership-cover-exactness.test.mjs": {"path": r14a_test, "bytes": os.path.getsize(r14a_test), "sha256": sha_file(r14a_test)},
   "r14b-from-r13b.patch": {"path": r14b, "bytes": os.path.getsize(r14b), "sha256": sha_file(r14b), "files": fb},
   "rollback_guard_r13b-1-baseline.mjs": {"path": guard_base, "sha256": sha_file(guard_base), "toolVersion": "r13b-1"},
   "rollback_guard.mjs(r14b-1)": {"path": guard_src, "sha256": sha_file(guard_src), "toolVersion": "r14b-1"},
   "gate_evaluator_r14.py": {"path": r14c_eval, "sha256": sha_file(r14c_eval)},
   "gt_self_test_r14.py": {"path": r14c_gt, "sha256": sha_file(r14c_gt)},
   "make_final_gate_matrix_r14g.py(R14-C input)": {"path": r14c_matrix, "sha256": sha_file(r14c_matrix)},
   "cmp_full_tests_r14g.py": {"path": r14c_cmp, "sha256": sha_file(r14c_cmp)},
   "v8.44 audit reply": {"path": v844, "bytes": os.path.getsize(v844), "sha256": sha_file(v844)},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r13g", "source": "cumulative-r13-from-head.patch (108 files)", "commit": tags["r13g"]["commit"], "applyCheckRc": 0, "files": 1503},
   {"step": 2, "tag": "r14g", "source": "r14a-from-r13g.patch (2 files: 1 modified + 1 new test file)", "commit": tags["r14g"]["commit"], "applyCheckRc": 0, "files": 1504},
   {"step": 3, "tag": "r14b(ops)", "source": "r14b-from-r13b.patch on baseline r13b-1 guard (1 file, repo scripts/ 미추적 운영 도구)", "commit": None, "applyCheckRc": rc_guard, "files": None, "resultSha256": guard_applied_sha},
   {"step": 4, "tag": "r14c(scripts)", "source": "gate_evaluator_r14.py · gt_self_test_r14.py · make_final_gate_matrix_r14g.py · cmp_full_tests_r14g.py (repo 무추적 운영 평가기)", "commit": None, "applyCheckRc": None, "files": None, "resultSha256": sha_file(r14c_eval)},
 ],
 "trackOverlap": {"r14aCount": len(fa), "r14bCount": len(fb), "r14cCount": len(fc),
                  "ab": sorted(set(fa) & set(fb)), "ac": sorted(set(fa) & set(fc)), "bc": sorted(set(fb) & set(fc)),
                  "union": len(set(fa) | set(fb) | set(fc)), "repoUnion": len(set(fa) | set(fb)),
                  "overlapTotal": overlap,
                  "unionEqualsDeltaFiles": sorted(set(fa) | set(fb)) == sorted(delta_files)},
 "outputPatches": {
   "r14-delta-from-r13g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r14-delta-from-r13g.patch"),
                                 "equalsInputR14APatch": sha_file(f"{OUT}/r14-delta-from-r13g.patch") == sha_file(r14a),
                                 "list": delta_files},
   "cumulative-r14-from-head.patch": {"files": len(cum_files), "bytes": cum_bytes, "sha256": sha_file(f"{OUT}/cumulative-r14-from-head.patch"),
                                       "note": "HEAD 대비 109파일 = R13-G 108 + R14-A 신규 1 시험 파일(기존 2 수정 파일은 R13-G에서 이미 변경됨)."},
 },
 "cleanApplyVerification": {
   "deltaOnCleanR13G": {"applyCheckRc": rc_delta, "appliedTree": tree_delta, "equalsCandidateTree": tree_delta == cand_tree,
                        "log": "logs/delta-diff.txt"},
   "cumulativeOnCleanHead": {"applyCheckRc": rc_cum, "appliedTree": tree_cum, "equalsCandidateTree": tree_cum == cand_tree,
                             "log": "logs/cum-diff.txt"},
   "r14bPatchOnBaselineGuard": {"applyCheckRc": rc_guard, "resultSha256": guard_applied_sha, "equalsR14b1": guard_applied_sha == sha_file(guard_src),
                                "log": "logs/r14c-guard-apply.txt"},
 },
 "boundaryConsistency": {
   "productRepoHeadEqualsBoundary": prod_head == EXPECTED_HEAD,
   "productRepoTreeEqualsBoundary": prod_tree == EXPECTED_TREE,
   "isolatedCandidateSeparated": TREE != "/workspace/dart",
   "ddlChangedFiles": dsql,
 },
 "summary": {
   "trackedFiles": len(tracked), "changedVsHead": len(changed), "changedVsR13G": len(changed_r13g),
   "deltaFiles": len(delta_files), "cumulativeFiles": len(cum_files),
   "ddlChanges": len(dsql), "overlapTotal": overlap,
   "deltaCleanApplyEqualsCandidate": tree_delta == cand_tree,
   "cumulativeCleanApplyEqualsCandidate": tree_cum == cand_tree,
   "guardPatchEqualsR14b1": guard_applied_sha == sha_file(guard_src),
   "candidateTreeMatchesExpected": cand_tree == EXPECTED_CAND_TREE,
   "allPass": (tree_delta == cand_tree and tree_cum == cand_tree and guard_applied_sha == sha_file(guard_src)
               and cand_tree == EXPECTED_CAND_TREE
               and prod_head == EXPECTED_HEAD and prod_tree == EXPECTED_TREE
               and len(dsql) == 0 and overlap == 0 and len(tracked) == 1504 and len(changed) == 109 and len(changed_r13g) == 2),
 },
}
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
shutil.rmtree(VER, ignore_errors=True)
