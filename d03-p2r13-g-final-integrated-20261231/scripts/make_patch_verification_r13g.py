#!/usr/bin/env python3
"""D-03 P2-R13-G — patch/integration verification record (R12-G → R13 3-unit integration)."""
import hashlib, json, os, shutil, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r13g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r13-g-final-integrated-20261231"
VER = f"{BASE}/verify"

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
            run(["git", "commit", "-qm", "r12g"], cwd=d)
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
for t in ("p0", "r12g", "r13a"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}
prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
status = run(["git", "status", "--porcelain"], cwd="/workspace/dart").splitlines()
cand_commit = tags["r13a"]["commit"]; cand_tree = tags["r13a"]["tree"]

r12cum = "/workspace/downloads/d03-p2r12-g-final-integrated-20261231/cumulative-r12-from-head.patch"
r13a = "/workspace/downloads/d03-p2r13-a-product-financial-20261231/r13a-from-r12g.patch"
r13a_test = "/workspace/downloads/d03-p2r13-a-product-financial-20261231/scripts/d03-r13a-physical-origin-feasible-min.test.mjs"
r13b = "/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/r13b-from-r12b.patch"
guard = "/workspace/.tmp/d03_r13g/scripts/rollback_guard.mjs"
guard_src = "/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/scripts/rollback_guard.mjs"
guard_base = "/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/scripts/rollback_guard_r12b-1-baseline.mjs"
r13c_eval = "/workspace/downloads/d03-p2r13-c-gate-assurance-20261231/scripts/gate_evaluator_r13.py"
r13c_gt = "/workspace/downloads/d03-p2r13-c-gate-assurance-20261231/scripts/gt_self_test_r13.py"
v843 = "/workspace/downloads/d03-v843-audit-reply-20261231.txt"

# clean apply: cumulative on HEAD → tree == r13a tree
d1, rc_cum, tree_cum = clean_apply_setup("cum-from-head", f"{OUT}/cumulative-r13-from-head.patch")
open(f"{BASE}/logs/cum-apply-tree.txt", "w").write(f"cumulative-r13-from-head applied tree: {tree_cum}\n")
open(f"{BASE}/logs/cum-diff.txt", "w").write(f"cumulative applied tree {tree_cum} == r13a tree {cand_tree} : {tree_cum == cand_tree}\n")
# clean apply: r12g (HEAD + cumulative-r12) → delta → tree == r13a tree
d2, rc_delta, tree_delta = clean_apply_setup("delta-from-r12g", f"{OUT}/r13-delta-from-r12g.patch", base_patch=r12cum)
open(f"{BASE}/logs/delta-apply-tree.txt", "w").write(f"r13-delta-from-r12g applied tree: {tree_delta}\n")
open(f"{BASE}/logs/delta-diff.txt", "w").write(f"delta applied tree {tree_delta} == r13a tree {cand_tree} : {tree_delta == cand_tree}\n")
# r13b patch on r12b-1 baseline guard
dg = f"{VER}/guard"; shutil.rmtree(dg, ignore_errors=True); os.makedirs(f"{dg}/scripts")
shutil.copyfile(guard_base, f"{dg}/scripts/rollback_guard.mjs")
r = subprocess.run(["git", "apply", "--check", r13b], cwd=dg, capture_output=True, text=True)
rc_guard = r.returncode
r = subprocess.run(["git", "apply", r13b], cwd=dg, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
guard_applied_sha = sha_file(f"{dg}/scripts/rollback_guard.mjs")
open(f"{BASE}/logs/r13c-guard-apply.txt", "w").write(f"r13b-from-r12b on r12b-1 baseline → sha256 {guard_applied_sha} (expected 49eeea79…)\n")

fa = sorted(patch_files(r13a)); fb = sorted(patch_files(r13b)); fc = sorted({"scripts/gate_evaluator_r13.py", "scripts/gt_self_test_r13.py"})
changed = run(["git", "diff", "--name-only", "p0", "r13a"], cwd=TREE).splitlines()
changed_r12g = run(["git", "diff", "--name-only", "r12g", "r13a"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r13-delta-from-r12g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r13-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r13-delta-from-r12g.patch")
cum_bytes = os.path.getsize(f"{OUT}/cumulative-r13-from-head.patch")

out = {
 "schema": "d03-r13g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                 "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                 "statusPorcelain": status,
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 분리 기록(EXT-R6-02)."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree, "tags": tags,
                       "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR12G": len(changed_r12g),
                       "operationalTool": {"path": guard, "sha256": sha_file(guard), "toolVersion": "r13b-1",
                                           "note": "저장소 추적 파일이 아닌 운영 도구. r12b-1 기준선에 r13b-from-r12b.patch 적용 결과와 바이트 동일(49eeea79…)."},
                       "note": "격리 통합 트리(p0→r12g→r13a + 운영 도구 r13b-1 guard + R13-C 판정기 패키지)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r12-from-head.patch": {"path": r12cum, "bytes": os.path.getsize(r12cum), "sha256": sha_file(r12cum), "files": len(patch_files(r12cum))},
   "r13a-from-r12g.patch": {"path": r13a, "bytes": os.path.getsize(r13a), "sha256": sha_file(r13a), "files": fa},
   "r13a new test d03-r13a-physical-origin-feasible-min.test.mjs": {"path": r13a_test, "bytes": os.path.getsize(r13a_test), "sha256": sha_file(r13a_test)},
   "r13b-from-r12b.patch": {"path": r13b, "bytes": os.path.getsize(r13b), "sha256": sha_file(r13b), "files": fb},
   "rollback_guard_r12b-1-baseline.mjs": {"path": guard_base, "sha256": sha_file(guard_base), "toolVersion": "r12b-1"},
   "rollback_guard.mjs(r13b-1)": {"path": guard_src, "sha256": sha_file(guard_src), "toolVersion": "r13b-1"},
   "gate_evaluator_r13.py": {"path": r13c_eval, "sha256": sha_file(r13c_eval)},
   "gt_self_test_r13.py": {"path": r13c_gt, "sha256": sha_file(r13c_gt)},
   "v8.43 audit reply": {"path": v843, "bytes": os.path.getsize(v843), "sha256": sha_file(v843)},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r12g", "source": "cumulative-r12-from-head.patch (107 files)", "commit": tags["r12g"]["commit"], "applyCheckRc": 0, "files": 1502},
   {"step": 2, "tag": "r13a", "source": "r13a-from-r12g.patch (3 files: 2 modified + 1 new test file)", "commit": tags["r13a"]["commit"], "applyCheckRc": 0, "files": 1503},
   {"step": 3, "tag": "r13b(ops)", "source": "r13b-from-r12b.patch on baseline r12b-1 guard (1 file, repo scripts/ 미추적 운영 도구)", "commit": None, "applyCheckRc": rc_guard, "files": None, "resultSha256": guard_applied_sha},
   {"step": 4, "tag": "r13c(scripts)", "source": "gate_evaluator_r13.py · gt_self_test_r13.py (repo 무추적 운영 평가기)", "commit": None, "applyCheckRc": None, "files": None, "resultSha256": sha_file(r13c_eval)},
 ],
 "trackOverlap": {"r13aCount": len(fa), "r13bCount": len(fb), "r13cCount": len(fc),
                  "ab": sorted(set(fa) & set(fb)), "ac": sorted(set(fa) & set(fc)), "bc": sorted(set(fb) & set(fc)),
                  "union": len(set(fa) | set(fb) | set(fc)), "repoUnion": len(set(fa) | set(fb)),
                  "overlapTotal": len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc)),
                  "unionEqualsDeltaFiles": sorted(set(fa) | set(fb)) == sorted(delta_files)},
 "outputPatches": {
   "r13-delta-from-r12g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r13-delta-from-r12g.patch"),
                                 "equalsInputR13APatch": sha_file(f"{OUT}/r13-delta-from-r12g.patch") == sha_file(r13a),
                                 "list": delta_files},
   "cumulative-r13-from-head.patch": {"files": len(cum_files), "bytes": cum_bytes, "sha256": sha_file(f"{OUT}/cumulative-r13-from-head.patch"),
                                       "note": "HEAD 대비 108파일 = R12-G 107 + R13-A 신규 1 시험 파일(기존 2 수정 파일은 R12-G에서 이미 변경됨)."},
 },
 "cleanApplyVerification": {
   "deltaOnCleanR12G": {"applyCheckRc": rc_delta, "appliedTree": tree_delta, "equalsCandidateTree": tree_delta == cand_tree,
                         "log": "logs/delta-diff.txt"},
   "cumulativeOnCleanHead": {"applyCheckRc": rc_cum, "appliedTree": tree_cum, "equalsCandidateTree": tree_cum == cand_tree,
                             "log": "logs/cum-diff.txt"},
   "r13bPatchOnBaselineGuard": {"applyCheckRc": rc_guard, "resultSha256": guard_applied_sha, "equalsR13b1": guard_applied_sha == sha_file(guard_src),
                                "log": "logs/r13c-guard-apply.txt"},
 },
 "boundaryConsistency": {
   "productRepoHeadEqualsBoundary": prod_head == "2d06f5234018261301610ca72474a69fda299223",
   "productRepoTreeEqualsBoundary": prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8",
   "isolatedCandidateSeparated": TREE != "/workspace/dart",
   "ddlChangedFiles": dsql,
 },
 "summary": {
   "trackedFiles": len(tracked), "changedVsHead": len(changed), "changedVsR12G": len(changed_r12g),
   "deltaFiles": len(delta_files), "cumulativeFiles": len(cum_files),
   "ddlChanges": len(dsql), "overlapTotal": len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc)),
   "deltaCleanApplyEqualsCandidate": tree_delta == cand_tree,
   "cumulativeCleanApplyEqualsCandidate": tree_cum == cand_tree,
   "guardPatchEqualsR13b1": guard_applied_sha == sha_file(guard_src),
   "allPass": (tree_delta == cand_tree and tree_cum == cand_tree and guard_applied_sha == sha_file(guard_src) and
               prod_head == "2d06f5234018261301610ca72474a69fda299223" and prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8" and
               len(dsql) == 0 and len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc)) == 0),
 },
}
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
shutil.rmtree(VER, ignore_errors=True)
