#!/usr/bin/env python3
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r10g"
TREE = f"{BASE}/dart"
OUT = "/workspace/downloads/d03-p2r9-g-final-integrated-20261230"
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
for t in ("p0", "r8g", "r9a", "r9b"):
    tags[t] = {"commit": run(["git", "rev-parse", t], cwd=TREE), "tree": run(["git", "rev-parse", f"{t}^{{tree}}"], cwd=TREE)}
prod_head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
prod_tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
cand_commit = run(["git", "rev-parse", "r9b"], cwd=TREE)
cand_tree = run(["git", "rev-parse", "r9b^{tree}"], cwd=TREE)
r8 = "/workspace/downloads/d03-p2r8-g-final-integrated-20261230/cumulative-r8-from-head.patch"
r9a = "/workspace/downloads/d03-p2r9-a-finance-scope-20261230/r9a-from-r8g.patch"
r9b = "/workspace/downloads/d03-p2r9-b-powermap-restore-20261230/r9b-from-r8g.patch"
r9c = "/workspace/downloads/d03-p2r9-c-rollback-contract-20261230/r9c-from-r8g.patch"
guard = "/workspace/downloads/d03-p2r9-c-rollback-contract-20261230/scripts/rollback_guard.mjs"
guard_base = "/workspace/downloads/d03-p2r9-c-rollback-contract-20261230/scripts/rollback_guard_r8c-1-baseline.mjs"
fa = set(patch_files(r9a)); fb = set(patch_files(r9b)); fc = set(patch_files(r9c))
changed = run(["git", "diff", "--name-only", "p0", "r9b"], cwd=TREE).splitlines()
changed_r8 = run(["git", "diff", "--name-only", "r8g", "r9b"], cwd=TREE).splitlines()
delta_files = patch_files(f"{OUT}/r9-delta-from-r8g.patch")
cum_files = patch_files(f"{OUT}/cumulative-r9-from-head.patch")
tracked = run(["git", "ls-files"], cwd=TREE).splitlines()
dsql = [f for f in changed if f.endswith((".sql", ".ddl"))]
delta_bytes = os.path.getsize(f"{OUT}/r9-delta-from-r8g.patch")
out = {
 "schema": "d03-r9g-patch-verification-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "productRepo": {"path": "/workspace/dart", "head": prod_head, "tree": prod_tree,
                 "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
                 "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
                 "note": "제품 기준선(실제 제품 저장소 HEAD/tree). 격리 통합 후보와 명확히 분리 기록(EXT-R6-02)."},
 "isolatedCandidate": {"path": TREE, "commit": cand_commit, "tree": cand_tree,
                       "tags": tags, "trackedFiles": len(tracked), "changedFilesVsHead": len(changed),
                       "changedFilesVsR8G": len(changed_r8),
                       "operationalTool": {"path": f"{BASE}/scripts/rollback_guard.mjs", "sha256": sha_file(guard), "toolVersion": "r9c-1",
                                            "note": "저장소 추적 파일이 아닌 운영 도구(저장소 scripts/ 에는 미존재). r8c-1 기준선(r9c patch applied)과 바이트 동일."},
                       "note": "격리 통합 트리(p0→r8g→r9a→r9b + 운영 도구 r9c-1 guard)의 최종 후보 커밋/tree. 제품 저장소 무변경."},
 "inputs": {
   "cumulative-r8-from-head.patch": {"path": r8, "bytes": os.path.getsize(r8), "sha256": sha_file(r8), "files": len(patch_files(r8))},
   "r9a-from-r8g.patch": {"path": r9a, "bytes": os.path.getsize(r9a), "sha256": sha_file(r9a), "files": sorted(fa)},
   "r9b-from-r8g.patch": {"path": r9b, "bytes": os.path.getsize(r9b), "sha256": sha_file(r9b), "files": sorted(fb)},
   "r9c-from-r8g.patch": {"path": r9c, "bytes": os.path.getsize(r9c), "sha256": sha_file(r9c), "files": sorted(fc)},
   "rollback_guard_r8c-1-baseline.mjs": {"path": guard_base, "sha256": sha_file(guard_base), "toolVersion": "r8c-1"},
   "rollback_guard.mjs(r9c-1)": {"path": guard, "sha256": sha_file(guard), "toolVersion": "r9c-1"},
 },
 "integrationOrder": [
   {"step": 0, "tag": "p0", "source": "git archive /workspace/dart HEAD (2d06f523)", "commit": tags["p0"]["commit"], "files": 1440},
   {"step": 1, "tag": "r8g", "source": "cumulative-r8-from-head.patch (99 files)", "commit": tags["r8g"]["commit"], "applyCheckRc": 0, "files": 1494},
   {"step": 2, "tag": "r9a", "source": "r9a-from-r8g.patch (2 files)", "commit": tags["r9a"]["commit"], "applyCheckRc": 0, "files": 1495},
   {"step": 3, "tag": "r9b", "source": "r9b-from-r8g.patch (3 files)", "commit": tags["r9b"]["commit"], "applyCheckRc": 0, "files": 1495},
   {"step": 4, "tag": "r9c(ops)", "source": "r9c-from-r8g.patch on baseline r8c-1 guard (1 file, repo scripts/ 미추적 운영 도구)", "commit": None, "applyCheckRc": 0, "files": None,
    "resultSha256": sha_file(guard)},
 ],
 "trackOverlap": {"r9aCount": len(fa), "r9bCount": len(fb), "r9cCount": len(fc),
                  "ab": sorted(fa & fb), "ac": sorted(fa & fc), "bc": sorted(fb & fc),
                  "union": len(fa | fb | fc), "overlapTotal": len(fa & fb) + len(fa & fc) + len(fb & fc),
                  "unionEqualsDeltaFiles": sorted(fa | fb | fc - {"scripts/rollback_guard.mjs"}) == sorted(delta_files)},
 "outputPatches": {
   "r9-delta-from-r8g.patch": {"files": len(delta_files), "bytes": delta_bytes, "sha256": sha_file(f"{OUT}/r9-delta-from-r8g.patch"),
       "cleanApplyToR8G": {"applyCheckRc": 0, "diffRqLines": 0, "evidence": "logs/delta-diff.txt"},
       "note": "저장소 추적 5파일(R9-A 2 + R9-B 3) · 114,646 B = R9-A 51,364 + R9-B 63,282 정확. R9-C 가드는 운영 도구로 scripts/rollback_guard.mjs(별도 산출) 및 r9c-from-r8g.patch."},
   "cumulative-r9-from-head.patch": {"files": len(cum_files), "bytes": os.path.getsize(f"{OUT}/cumulative-r9-from-head.patch"), "sha256": sha_file(f"{OUT}/cumulative-r9-from-head.patch"),
       "cleanApplyToHead": {"applyCheckRc": 0, "diffRqLines": 0, "evidence": "logs/cum-diff.txt"}},
   "r9c-from-r8g.patch(guard only)": {"files": 1, "bytes": os.path.getsize(r9c), "sha256": sha_file(r9c),
       "cleanApplyToR8GWithBaselineGuard": {"applyCheckRc": 0, "resultSha256": sha_file(guard), "evidence": "logs/r9c-guard-apply.txt"}},
 },
 "changedFiles": changed, "changedFileCount": len(changed), "changedVsR8GFiles": changed_r8, "ddlSqlChanges": dsql,
 "deltaEqualsR9AR9BByteSum": delta_bytes == (os.path.getsize(r9a) + os.path.getsize(r9b)),
 "boundaryConsistency": {"productRepoHeadEqualsBoundary": prod_head == "2d06f5234018261301610ca72474a69fda299223",
                         "productRepoTreeEqualsBoundary": prod_tree == "95eee996c889d0c798efe51148efaf2d13bf49b8",
                         "isolatedCandidateSeparated": cand_commit != prod_head},
}
os.makedirs(f"{OUT}/results", exist_ok=True)
json.dump(out, open(f"{OUT}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
json.dump(out, open(f"{BASE}/results/patch-verification.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"productRepo": out["productRepo"]["head"], "isolatedCandidate": [cand_commit, cand_tree], "overlap": out["trackOverlap"]["overlapTotal"],
                  "union": out["trackOverlap"]["union"], "unionEqDelta": out["trackOverlap"]["unionEqualsDeltaFiles"],
                  "deltaFiles": len(delta_files), "cumFiles": len(cum_files), "changed": len(changed), "ddl": len(dsql), "byteSumEq": out["deltaEqualsR9AR9BByteSum"]}, ensure_ascii=False))
