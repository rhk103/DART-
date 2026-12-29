#!/usr/bin/env python3
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r7g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r7-g-final-integrated-20261230"

def run(args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def patch_files(p):
    return [l.split(" b/")[0].split("diff --git a/")[1] for l in open(p, encoding="utf-8", errors="replace").read().splitlines() if l.startswith("diff --git ")]

tags = {}
for t in ("p0", "r6g", "r7a", "r7b", "r7c"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}

prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
cand_commit = run(["git", "rev-parse", "r7c"], cwd=TREE)
cand_tree = run(["git", "rev-parse", "r7c^{tree}"], cwd=TREE)

r6g_delta = "/workspace/downloads/d03-p2r6-g-final-integrated-20261229/cumulative-r6-from-head.patch"
r7a = "/workspace/downloads/d03-p2r7-a-finance-identity-20261230/r7a-from-r6g.patch"
r7b = "/workspace/downloads/d03-p2r7-b-admin-consistency-20261230/r7b-from-r6g.patch"
r7c = "/workspace/downloads/d03-p2r7-c-rollback-history-20261230/r7c-from-r6g.patch"
fa = set(patch_files(r7a)); fb = set(patch_files(r7b)); fc = set(patch_files(r7c))
changed = run(["git", "diff", "--name-only", "p0", "r7c"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r7-delta-from-r6g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r7-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()

dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
out = {
 "schema": "d03-r7g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                 "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 명확히 분리 기록(EXT-R6-02)."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree,
                       "tags": tags, "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "note": "격리 통합 트리(p0→r6g→r7a→r7b→r7c)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r6-from-head.patch": {"path": r6g_delta, "bytes": os.path.getsize(r6g_delta), "sha256": sha_file(r6g_delta), "files": len(patch_files(r6g_delta))},
   "r7a-from-r6g.patch": {"path": r7a, "bytes": os.path.getsize(r7a), "sha256": sha_file(r7a), "files": sorted(fa)},
   "r7b-from-r6g.patch": {"path": r7b, "bytes": os.path.getsize(r7b), "sha256": sha_file(r7b), "files": sorted(fb)},
   "r7c-from-r6g.patch": {"path": r7c, "bytes": os.path.getsize(r7c), "sha256": sha_file(r7c), "files": sorted(fc)},
   "rollback_guard.mjs": {"path": "/workspace/downloads/d03-p2r7-c-rollback-history-20261230/scripts/rollback_guard.mjs",
       "sha256": sha_file("/workspace/downloads/d03-p2r7-c-rollback-history-20261230/scripts/rollback_guard.mjs"), "toolVersion": "r7c-2"},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r6g", "source": "cumulative-r6-from-head.patch", "commit": tags["r6g"]["commit"], "applyCheckRc": 0, "files": 1489},
   {"step": 2, "tag": "r7a", "source": "r7a-from-r6g.patch (5 files)", "commit": tags["r7a"]["commit"], "applyCheckRc": 0, "files": 1490},
   {"step": 3, "tag": "r7b", "source": "r7b-from-r6g.patch (3 files)", "commit": tags["r7b"]["commit"], "applyCheckRc": 0, "files": 1490},
   {"step": 4, "tag": "r7c", "source": "r7c-from-r6g.patch (2 files)", "commit": tags["r7c"]["commit"], "applyCheckRc": 0, "files": 1491},
 ],
 "trackOverlap": {"r7aCount": len(fa), "r7bCount": len(fb), "r7cCount": len(fc),
                  "ab": sorted(fa & fb), "ac": sorted(fa & fc), "bc": sorted(fb & fc),
                  "union": len(fa | fb | fc), "overlapTotal": len(fa & fb) + len(fa & fc) + len(fb & fc)},
 "outputPatches": {
   "r7-delta-from-r6g.patch": {"files": len(delta_files), "bytes": os.path.getsize(f"{OUT}/r7-delta-from-r6g.patch"), "sha256": sha_file(f"{OUT}/r7-delta-from-r6g.patch"),
       "cleanApplyToR6G": {"applyCheckRc": 0, "diffRqLines": 0, "evidence": "logs/delta-diff.txt"}},
   "cumulative-r7-from-head.patch": {"files": len(cum_files), "bytes": os.path.getsize(f"{OUT}/cumulative-r7-from-head.patch"), "sha256": sha_file(f"{OUT}/cumulative-r7-from-head.patch"),
       "cleanApplyToHead": {"applyCheckRc": 0, "diffRqLines": 0, "evidence": "logs/cum-diff.txt"}},
 },
 "changedFiles": changed, "changedFileCount": len(changed), "ddlSqlChanges": dsql,
 "deltaEqualsTrackByteSum": os.path.getsize(f"{OUT}/r7-delta-from-r6g.patch") == (os.path.getsize(r7a) + os.path.getsize(r7b) + os.path.getsize(r7c)),
 "boundaryConsistency": {"productRepoHeadEqualsBoundary": prod_head == "2d06f5234018261301610ca72474a69fda299223",
                         "productRepoTreeEqualsBoundary": prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8",
                         "isolatedCandidateSeparated": cand_commit != prod_head},
}
json.dump(out, open(f"{OUT}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
# also to BASE/results for Resource accounting? copy at end already done; write both
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"productRepo": out["productRepo"]["head"], "isolatedCandidate": [cand_commit, cand_tree], "overlap": out["trackOverlap"]["overlapTotal"],
                  "deltaFiles": len(delta_files), "cumFiles": len(cum_files), "changed": len(changed), "ddl": len(dsql), "byteSumEq": out["deltaEqualsTrackByteSum"]}, ensure_ascii=False))
