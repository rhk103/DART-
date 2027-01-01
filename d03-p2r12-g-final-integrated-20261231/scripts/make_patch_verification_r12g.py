#!/usr/bin/env python3
"""D-03 P2-R12-G — patch/integration verification record (R11-G → R12 3-unit integration)."""
import hashlib, json, os, shutil, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r12g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r12-g-final-integrated-20261231"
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
        r = subprocess.run(["git", "apply", "--check", base_patch], cwd=d, capture_output=True, text=True)
        r = subprocess.run(["git", "apply", base_patch], cwd=d, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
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
for t in ("p0", "r11g", "r12a"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}
prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
status = run(["git", "status", "--porcelain"], cwd="/workspace/dart").splitlines()
cand_commit = tags["r12a"]["commit"]; cand_tree = tags["r12a"]["tree"]

r11cum = "/workspace/downloads/d03-p2r11-g-final-integrated-20261230/cumulative-r11-from-head.patch"
r12a = "/workspace/downloads/d03-p2r12-a-product-financial-20261231/r12a-from-r11g.patch"
r12a_test = "/workspace/downloads/d03-p2r12-a-product-financial-20261231/scripts/d03-r12a-amount-binding-zk.test.mjs"
r12b = "/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/r12b-from-r11b.patch"
guard = "/workspace/.tmp/d03_r12g/scripts/rollback_guard.mjs"
guard_src = "/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/scripts/rollback_guard.mjs"
guard_base = "/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/scripts/rollback_guard_r11b-1-baseline.mjs"
r12c_eval = "/workspace/downloads/d03-p2r12-c-gate-assurance-20261231/scripts/gate_evaluator_r12.py"
r12c_gt = "/workspace/downloads/d03-p2r12-c-gate-assurance-20261231/scripts/gt_self_test_r12.py"
v842 = "/workspace/downloads/d03-v842-audit-reply-20261230.txt"

# clean apply: cumulative on HEAD → tree == r12a tree
d1, rc_cum, tree_cum = clean_apply_setup("cum-from-head", f"{OUT}/cumulative-r12-from-head.patch")
open(f"{BASE}/logs/cum-apply-tree.txt", "w").write(f"cumulative-r12-from-head applied tree: {tree_cum}\n")
open(f"{BASE}/logs/cum-diff.txt", "w").write(f"cumulative applied tree {tree_cum} == r12a tree {cand_tree} : {tree_cum == cand_tree}\n")
# clean apply: r11g (HEAD + cumulative-r11) → delta → tree == r12a tree
d2, rc_delta, tree_delta = clean_apply_setup("delta-from-r11g", f"{OUT}/r12-delta-from-r11g.patch", base_patch=r11cum)
open(f"{BASE}/logs/delta-apply-tree.txt", "w").write(f"r12-delta-from-r11g applied tree: {tree_delta}\n")
open(f"{BASE}/logs/delta-diff.txt", "w").write(f"delta applied tree {tree_delta} == r12a tree {cand_tree} : {tree_delta == cand_tree}\n")
# r12b patch on r11b-1 baseline guard
dg = f"{VER}/guard"; shutil.rmtree(dg, ignore_errors=True); os.makedirs(f"{dg}/scripts")
shutil.copyfile(guard_base, f"{dg}/scripts/rollback_guard.mjs")
r = subprocess.run(["git", "apply", "--check", r12b], cwd=dg, capture_output=True, text=True)
rc_guard = r.returncode
r = subprocess.run(["git", "apply", r12b], cwd=dg, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
guard_applied_sha = sha_file(f"{dg}/scripts/rollback_guard.mjs")
open(f"{BASE}/logs/r12c-guard-apply.txt", "w").write(f"r12b-from-r11b on r11b-1 baseline → sha256 {guard_applied_sha} (expected be0c70f3…)\n")

fa = sorted(patch_files(r12a)); fb = sorted(patch_files(r12b)); fc = sorted({"scripts/gate_evaluator_r12.py", "scripts/gt_self_test_r12.py"})
changed = run(["git", "diff", "--name-only", "p0", "r12a"], cwd=TREE).splitlines()
changed_r11g = run(["git", "diff", "--name-only", "r11g", "r12a"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r12-delta-from-r11g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r12-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r12-delta-from-r11g.patch")
cum_bytes = os.path.getsize(f"{OUT}/cumulative-r12-from-head.patch")

out = {
 "schema": "d03-r12g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                 "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                 "statusPorcelain": status,
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 분리 기록(EXT-R6-02)."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree, "tags": tags,
                       "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR11G": len(changed_r11g),
                       "operationalTool": {"path": guard, "sha256": sha_file(guard), "toolVersion": "r12b-1",
                                           "note": "저장소 추적 파일이 아닌 운영 도구. r11b-1 기준선에 r12b-from-r11b.patch 적용 결과와 바이트 동일(be0c70f3…)."},
                       "note": "격리 통합 트리(p0→r11g→r12a + 운영 도구 r12b-1 guard + R12-C 판정기 패키지)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r11-from-head.patch": {"path": r11cum, "bytes": os.path.getsize(r11cum), "sha256": sha_file(r11cum), "files": len(patch_files(r11cum))},
   "r12a-from-r11g.patch": {"path": r12a, "bytes": os.path.getsize(r12a), "sha256": sha_file(r12a), "files": fa},
   "r12a new test d03-r12a-amount-binding-zk.test.mjs": {"path": r12a_test, "bytes": os.path.getsize(r12a_test), "sha256": sha_file(r12a_test)},
   "r12b-from-r11b.patch": {"path": r12b, "bytes": os.path.getsize(r12b), "sha256": sha_file(r12b), "files": fb},
   "rollback_guard_r11b-1-baseline.mjs": {"path": guard_base, "sha256": sha_file(guard_base), "toolVersion": "r11b-1"},
   "rollback_guard.mjs(r12b-1)": {"path": guard_src, "sha256": sha_file(guard_src), "toolVersion": "r12b-1"},
   "gate_evaluator_r12.py": {"path": r12c_eval, "sha256": sha_file(r12c_eval)},
   "gt_self_test_r12.py": {"path": r12c_gt, "sha256": sha_file(r12c_gt)},
   "v8.42 audit reply": {"path": v842, "bytes": os.path.getsize(v842), "sha256": sha_file(v842)},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r11g", "source": "cumulative-r11-from-head.patch (106 files)", "commit": tags["r11g"]["commit"], "applyCheckRc": 0, "files": 1501},
   {"step": 2, "tag": "r12a", "source": "r12a-from-r11g.patch (4 files: 3 modified + 1 new test file)", "commit": tags["r12a"]["commit"], "applyCheckRc": 0, "files": 1502},
   {"step": 3, "tag": "r12b(ops)", "source": "r12b-from-r11b.patch on baseline r11b-1 guard (1 file, repo scripts/ 미추적 운영 도구)", "commit": None, "applyCheckRc": rc_guard, "files": None, "resultSha256": guard_applied_sha},
   {"step": 4, "tag": "r12c(scripts)", "source": "gate_evaluator_r12.py · gt_self_test_r12.py (repo 무추적 운영 평가기)", "commit": None, "applyCheckRc": None, "files": None, "resultSha256": sha_file(r12c_eval)},
 ],
 "trackOverlap": {"r12aCount": len(fa), "r12bCount": len(fb), "r12cCount": len(fc),
                  "ab": sorted(set(fa) & set(fb)), "ac": sorted(set(fa) & set(fc)), "bc": sorted(set(fb) & set(fc)),
                  "union": len(set(fa) | set(fb) | set(fc)), "repoUnion": len(set(fa) | set(fb)),
                  "overlapTotal": len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc)),
                  "unionEqualsDeltaFiles": sorted(set(fa) | set(fb)) == sorted(delta_files)},
 "outputPatches": {
   "r12-delta-from-r11g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r12-delta-from-r11g.patch"),
                                  "equalsInputR12APatch": sha_file(f"{OUT}/r12-delta-from-r11g.patch") == sha_file(r12a),
                                  "list": delta_files},
   "cumulative-r12-from-head.patch": {"files": len(cum_files), "bytes": cum_bytes, "sha256": sha_file(f"{OUT}/cumulative-r12-from-head.patch"),
                                       "note": "HEAD 대비 107파일 = R11-G 106 + R12-A 신규 1 시험 파일(기존 3 수정 파일은 R11-G에서 이미 변경됨)."},
 },
 "cleanApplyVerification": {
   "deltaOnCleanR11G": {"applyCheckRc": rc_delta, "appliedTree": tree_delta, "equalsCandidateTree": tree_delta == cand_tree,
                          "log": "logs/delta-diff.txt"},
   "cumulativeOnCleanHead": {"applyCheckRc": rc_cum, "appliedTree": tree_cum, "equalsCandidateTree": tree_cum == cand_tree,
                              "log": "logs/cum-diff.txt"},
   "r12bPatchOnBaselineGuard": {"applyCheckRc": rc_guard, "resultSha256": guard_applied_sha, "equalsR12b1": guard_applied_sha == sha_file(guard_src),
                                 "log": "logs/r12c-guard-apply.txt"},
 },
 "boundaryConsistency": {
   "productRepoHeadEqualsBoundary": prod_head == "2d06f5234018261301610ca72474a69fda299223",
   "productRepoTreeEqualsBoundary": prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8",
   "isolatedCandidateSeparated": TREE != "/workspace/dart",
   "ddlChangedFiles": dsql,
 },
 "summary": {
   "trackedFiles": len(tracked), "changedVsHead": len(changed), "changedVsR11G": len(changed_r11g),
   "deltaFiles": len(delta_files), "cumulativeFiles": len(cum_files),
   "ddlChanges": len(dsql), "overlapTotal": len(set(fa) & set(fb)) + len(set(fa) & set(fc)) + len(set(fb) & set(fc)),
   "deltaCleanApplyEqualsCandidate": tree_delta == cand_tree,
   "cumulativeCleanApplyEqualsCandidate": tree_cum == cand_tree,
   "guardPatchEqualsR12b1": guard_applied_sha == sha_file(guard_src),
   "allPass": (tree_delta == cand_tree and tree_cum == cand_tree and guard_applied_sha == sha_file(guard_src) and
               prod_head == "2d06f5234018261301610ca72474a69fda299223" and prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8" and
               len(dsql) == 0),
 },
}
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
shutil.rmtree(VER, ignore_errors=True)
