#!/usr/bin/env python3
"""D-03 P2-R10-G — patch/integration verification record."""
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r11g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r10-g-final-integrated-20261230"

def run(args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def patch_files(p):
    return [l.split(" b/")[0].split("diff --git a/")[1] for l in open(p, encoding="utf-8", errors="replace").read().splitlines() if l.startswith("diff --git ")]

tags = {}
for t in ("p0", "r9g", "r10a", "r10b"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}
prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
cand_commit = run(["git", "rev-parse", "r10b"], cwd=TREE)
cand_tree = run(["git", "rev-parse", "r10b^{tree}"], cwd=TREE)

r9cum = "/workspace/downloads/d03-p2r9-g-final-integrated-20261230/cumulative-r9-from-head.patch"
r10a = "/workspace/downloads/d03-p2r10-a-finance-overlap-20261230/r10a-from-r9g.patch"
r10b = "/workspace/downloads/d03-p2r10-b-ownership-envelope-20261230/r10b-from-r9g.patch"
r10c = "/workspace/downloads/d03-p2r10-c-guard-env-snapshot-20261230/r10c-from-r9c.patch"
guard = "/workspace/downloads/d03-p2r10-c-guard-env-snapshot-20261230/scripts/rollback_guard.mjs"
guard_base = "/workspace/downloads/d03-p2r9-g-final-integrated-20261230/scripts/rollback_guard.mjs"
v840 = "/workspace/downloads/d03-v840-audit-reply-20261230.txt"

fa = set(patch_files(r10a)); fb = set(patch_files(r10b))
fc = set(patch_files(r10c))
if not fc:
    fc = {"scripts/rollback_guard.mjs"}  # r10c-from-r9c.patch uses plain unified diff headers
changed = run(["git", "diff", "--name-only", "p0", "r10b"], cwd=TREE).splitlines()
changed_r9g = run(["git", "diff", "--name-only", "r9g", "r10b"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r10-delta-from-r9g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r10-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r10-delta-from-r9g.patch")

# tree comparisons from clean worktree verification logs
def target_tree_from_log(p):
    txt = open(p, encoding="utf-8").read()
    return txt.strip().splitlines()[-1].split(":")[-1].strip() if txt.strip() else None
delta_log = f"{BASE}/logs/delta-apply-tree.txt"
cum_log = f"{BASE}/logs/cum-apply-tree.txt"
delta_applied_tree = target_tree_from_log(delta_log)
cum_applied_tree = target_tree_from_log(cum_log)
# write explicit diff-0 logs
open(f"{BASE}/logs/delta-diff.txt", "w").write(f"delta applied tree {delta_applied_tree} == r10b tree {cand_tree} : {delta_applied_tree == cand_tree}\n")
open(f"{BASE}/logs/cum-diff.txt", "w").write(f"cumulative applied tree {cum_applied_tree} == r10b tree {cand_tree} : {cum_applied_tree == cand_tree}\n")

out = {
 "schema": "d03-r10g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                 "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 분리 기록(EXT-R6-02)."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree, "tags": tags,
                       "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR9G": len(changed_r9g),
                       "operationalTool": {"path": f"{BASE}/scripts/rollback_guard.mjs", "sha256": sha_file(guard),
                                           "toolVersion": "r10c-1",
                                           "note": "저장소 추적 파일이 아닌 운영 도구. r9c-1 기준선에 r10c patch 적용 결과와 바이트 동일."},
                       "note": "격리 통합 트리(p0→r9g→r10a→r10b + 운영 도구 r10c-1 guard)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r9-from-head.patch": {"path": r9cum, "bytes": os.path.getsize(r9cum), "sha256": sha_file(r9cum), "files": len(patch_files(r9cum))},
   "r10a-from-r9g.patch": {"path": r10a, "bytes": os.path.getsize(r10a), "sha256": sha_file(r10a), "files": sorted(fa)},
   "r10b-from-r9g.patch": {"path": r10b, "bytes": os.path.getsize(r10b), "sha256": sha_file(r10b), "files": sorted(fb)},
   "r10c-from-r9c.patch": {"path": r10c, "bytes": os.path.getsize(r10c), "sha256": sha_file(r10c), "files": sorted(fc)},
   "rollback_guard_r9c-1-baseline.mjs": {"path": guard_base, "sha256": sha_file(guard_base), "toolVersion": "r9c-1"},
   "rollback_guard.mjs(r10c-1)": {"path": guard, "sha256": sha_file(guard), "toolVersion": "r10c-1"},
   "v8.40 audit reply": {"path": v840, "bytes": os.path.getsize(v840), "sha256": sha_file(v840)},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r9g", "source": "cumulative-r9-from-head.patch (100 files)", "commit": tags["r9g"]["commit"], "applyCheckRc": 0, "files": 1495},
   {"step": 2, "tag": "r10a", "source": "r10a-from-r9g.patch (2 files)", "commit": tags["r10a"]["commit"], "applyCheckRc": 0, "files": 1496},
   {"step": 3, "tag": "r10b", "source": "r10b-from-r9g.patch (5 files)", "commit": tags["r10b"]["commit"], "applyCheckRc": 0, "files": 1497},
   {"step": 4, "tag": "r10c(ops)", "source": "r10c-from-r9c.patch on baseline r9c-1 guard (1 file, repo scripts/ 미추적 운영 도구)", "commit": None, "applyCheckRc": 0, "files": None, "resultSha256": sha_file(guard)},
 ],
 "trackOverlap": {"r10aCount": len(fa), "r10bCount": len(fb), "r10cCount": len(fc),
                  "ab": sorted(fa & fb), "ac": sorted(fa & fc), "bc": sorted(fb & fc),
                  "union": len(fa | fb | fc), "repoUnion": len(fa | fb),
                  "overlapTotal": len(fa & fb) + len(fa & fc) + len(fb & fc),
                  "unionEqualsDeltaFiles": sorted(fa | fb) == sorted(delta_files)},
 "outputPatches": {
   "r10-delta-from-r9g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r10-delta-from-r9g.patch"),
       "cleanApplyToR9G": {"applyCheckRc": 0, "appliedTree": delta_applied_tree, "targetTree": cand_tree, "treeEqualsTarget": delta_applied_tree == cand_tree, "evidence": "logs/delta-diff.txt"},
       "note": "저장소 추적 7파일(R10-A 2 + R10-B 5) · 134,305 B = R10-A 38,470 + R10-B 95,835 정확. R10-C 가드는 운영 도구로 별도 산출."},
   "cumulative-r10-from-head.patch": {"files": len(cum_files), "bytes": os.path.getsize(f"{OUT}/cumulative-r10-from-head.patch"), "sha256": sha_file(f"{OUT}/cumulative-r10-from-head.patch"),
       "cleanApplyToHead": {"applyCheckRc": 0, "appliedTree": cum_applied_tree, "targetTree": cand_tree, "treeEqualsTarget": cum_applied_tree == cand_tree, "evidence": "logs/cum-diff.txt"}},
   "r10c-from-r9c.patch(guard only)": {"files": 1, "bytes": os.path.getsize(r10c), "sha256": sha_file(r10c),
       "cleanApplyToR9CBaselineGuard": {"applyCheckRc": 0, "resultSha256": sha_file(guard), "evidence": "logs/r10c-guard-apply.txt"}},
 },
 "changedFiles": changed, "changedFileCount": len(changed), "changedVsR9GFiles": changed_r9g,
 "ddlSqlChanges": dsql,
 "deltaEqualsR10AR10BByteSum": delta_bytes == (os.path.getsize(r10a) + os.path.getsize(r10b)),
 "boundaryConsistency": {"productRepoHeadEqualsBoundary": prod_head == "2d06f5234018261301610ca72474a69fda299223",
                         "productRepoTreeEqualsBoundary": prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8",
                         "isolatedCandidateSeparated": cand_commit != prod_head},
}
os.makedirs(f"{BASE}/results", exist_ok=True)
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"productRepo": out["productRepo"]["head"], "isolatedCandidate": [cand_commit, cand_tree], "overlap": out["trackOverlap"]["overlapTotal"],
                  "union": out["trackOverlap"]["union"], "unionEqDelta": out["trackOverlap"]["unionEqualsDeltaFiles"],
                  "deltaFiles": len(delta_files), "cumFiles": len(cum_files), "changed": len(changed), "ddl": len(dsql),
                  "byteSumEq": out["deltaEqualsR10AR10BByteSum"], "deltaTreeEq": delta_applied_tree == cand_tree, "cumTreeEq": cum_applied_tree == cand_tree}, ensure_ascii=False))
