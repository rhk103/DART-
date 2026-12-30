#!/usr/bin/env python3
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r8g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r8-g-final-integrated-20261230"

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
for t in ("p0", "r7g", "r8a", "r8b", "r8c"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}

prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
cand_commit = run(["git", "rev-parse", "r8c"], cwd=TREE)
cand_tree = run(["git", "rev-parse", "r8c^{tree}"], cwd=TREE)

r7 = "/workspace/downloads/d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch"
r8a = "/workspace/downloads/d03-p2r8-a-overlap-auth-20261230/r8a-from-r7g.patch"
r8b = "/workspace/downloads/d03-p2r8-b-admin-warnings-20261230/r8b-from-r7g.patch"
r8c = "/workspace/downloads/d03-p2r8-c-restore-guard-20261230/r8c-from-r7g.patch"
fa = set(patch_files(r8a)); fb = set(patch_files(r8b)); fc = set(patch_files(r8c))
changed = run(["git", "diff", "--name-only", "p0", "r8c"], cwd=TREE).splitlines()
changed_r7 = run(["git", "diff", "--name-only", "r7g", "r8c"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r8-delta-from-r7g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r8-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r8-delta-from-r7g.patch")
out = {
 "schema": "d03-r8g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                 "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 명확히 분리 기록(EXT-R6-02)."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree,
                       "tags": tags, "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR7G": len(changed_r7),
                       "note": "격리 통합 트리(p0→r7g→r8a→r8b→r8c)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r7-from-head.patch": {"path": r7, "bytes": os.path.getsize(r7), "sha256": sha_file(r7), "files": len(patch_files(r7))},
   "r8a-from-r7g.patch": {"path": r8a, "bytes": os.path.getsize(r8a), "sha256": sha_file(r8a), "files": sorted(fa)},
   "r8b-from-r7g.patch": {"path": r8b, "bytes": os.path.getsize(r8b), "sha256": sha_file(r8b), "files": sorted(fb)},
   "r8c-from-r7g.patch": {"path": r8c, "bytes": os.path.getsize(r8c), "sha256": sha_file(r8c), "files": sorted(fc)},
   "rollback_guard.mjs": {"path": "/workspace/downloads/d03-p2r8-c-restore-guard-20261230/scripts/rollback_guard.mjs",
       "sha256": sha_file("/workspace/downloads/d03-p2r8-c-restore-guard-20261230/scripts/rollback_guard.mjs"), "toolVersion": "r8c-1"},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r7g", "source": "cumulative-r7-from-head.patch (96 files)", "commit": tags["r7g"]["commit"], "applyCheckRc": 0, "files": 1491},
   {"step": 2, "tag": "r8a", "source": "r8a-from-r7g.patch (4 files)", "commit": tags["r8a"]["commit"], "applyCheckRc": 0, "files": 1492},
   {"step": 3, "tag": "r8b", "source": "r8b-from-r7g.patch (2 files)", "commit": tags["r8b"]["commit"], "applyCheckRc": 0, "files": 1493},
   {"step": 4, "tag": "r8c", "source": "r8c-from-r7g.patch (4 files)", "commit": tags["r8c"]["commit"], "applyCheckRc": 0, "files": 1494},
 ],
 "trackOverlap": {"r8aCount": len(fa), "r8bCount": len(fb), "r8cCount": len(fc),
                  "ab": sorted(fa & fb), "ac": sorted(fa & fc), "bc": sorted(fb & fc),
                  "union": len(fa | fb | fc), "overlapTotal": len(fa & fb) + len(fa & fc) + len(fb & fc),
                  "unionEqualsDeltaFiles": sorted(fa | fb | fc) == sorted(delta_files)},
 "outputPatches": {
   "r8-delta-from-r7g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r8-delta-from-r7g.patch"),
       "cleanApplyToR7G": {"applyCheckRc": 0, "diffRqLines": 0, "evidence": "logs/delta-diff.txt"}},
   "cumulative-r8-from-head.patch": {"files": len(cum_files), "bytes": os.path.getsize(f"{OUT}/cumulative-r8-from-head.patch"), "sha256": sha_file(f"{OUT}/cumulative-r8-from-head.patch"),
       "cleanApplyToHead": {"applyCheckRc": 0, "diffRqLines": 0, "evidence": "logs/cum-diff.txt"}},
 },
 "changedFiles": changed, "changedFileCount": len(changed), "changedVsR7GFiles": changed_r7, "ddlSqlChanges": dsql,
 "deltaEqualsTrackByteSum": delta_bytes == (os.path.getsize(r8a) + os.path.getsize(r8b) + os.path.getsize(r8c)),
 "boundaryConsistency": {"productRepoHeadEqualsBoundary": prod_head == "2d06f5234018261301610ca72474a69fda299223",
                         "productRepoTreeEqualsBoundary": prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8",
                         "isolatedCandidateSeparated": cand_commit != prod_head},
}
json.dump(out, open(f"{OUT}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"productRepo": out["productRepo"]["head"], "isolatedCandidate": [cand_commit, cand_tree], "overlap": out["trackOverlap"]["overlapTotal"],
                  "union": out["trackOverlap"]["union"], "unionEqDelta": out["trackOverlap"]["unionEqualsDeltaFiles"],
                  "deltaFiles": len(delta_files), "cumFiles": len(cum_files), "changed": len(changed), "ddl": len(dsql), "byteSumEq": out["deltaEqualsTrackByteSum"]}, ensure_ascii=False))
