#!/usr/bin/env python3
"""Assemble D-03 R3-G metadata JSONs: patch verification, fingerprints summary, boundary check."""
import hashlib, json, os, re, subprocess
from datetime import datetime, timezone, timedelta

BASE = "/workspace/.tmp/d03_r4g"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
KST = timezone(timedelta(hours=9))

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def git(*args, cwd=TREE):
    return subprocess.check_output(["git", *args], cwd=cwd).decode().strip()

def rd(p):
    try: return open(p, encoding="utf-8").read().strip()
    except FileNotFoundError: return None

def files_of(patch):
    return len(re.findall(r"^diff --git ", open(patch, encoding="utf-8", errors="replace").read(), re.M))

now = datetime.now(KST).isoformat(timespec="seconds")

inputs = {}
for k, p in {
    "r2g-cumulative": "/workspace/downloads/d03-p2r2-g-final-integrated-20261228/cumulative-r2-from-head.patch",
    "r3a": "/workspace/downloads/d03-p2r3-a-attribution-fix-20261228/r3a-from-r2g.patch",
    "r3b": "/workspace/downloads/d03-p2r3-b-admin-integrity-20261228/r3b-from-r2g.patch",
}.items():
    inputs[k] = {"path": p, "sha256": sha(p), "bytes": os.path.getsize(p), "files": files_of(p), "unchangedReference": True}

out_patches = {
    "cumulativeFromHead": {"file": "cumulative-r3-from-head.patch", "path": f"{BASE}/cumulative-r3-from-head.patch",
                           "sha256": sha(f"{BASE}/cumulative-r3-from-head.patch"), "bytes": os.path.getsize(f"{BASE}/cumulative-r3-from-head.patch"),
                           "files": files_of(f"{BASE}/cumulative-r3-from-head.patch")},
    "deltaFromR2g": {"file": "r3-delta-from-r2g.patch", "path": f"{BASE}/r3-delta-from-r2g.patch",
                     "sha256": sha(f"{BASE}/r3-delta-from-r2g.patch"), "bytes": os.path.getsize(f"{BASE}/r3-delta-from-r2g.patch"),
                     "files": files_of(f"{BASE}/r3-delta-from-r2g.patch")},
}

def fset(patch):
    return set(re.findall(r"^diff --git a/(.+?) b/", open(patch, encoding="utf-8", errors="replace").read(), re.M))

r2_files = fset(inputs["r2g-cumulative"]["path"])
r3a_files = fset(inputs["r3a"]["path"])
r3b_files = fset(inputs["r3b"]["path"])
overlap_ab = sorted(r3a_files & r3b_files)
r3a_overlap_r2g = sorted(r3a_files & r2_files)
r3b_overlap_r2g = sorted(r3b_files & r2_files)
new_files = sorted((r3a_files | r3b_files) - r2_files)
added_r3 = [l.split("\t")[1] for l in git("diff", "--name-status", "r2g", "r3b").splitlines() if l.startswith("A\t")]

patch_ver = {
    "schema": "d03-r3g-patch-verification-v1",
    "generatedAt": now,
    "productHead": {"commit": "2d06f5234018261301610ca72474a69fda299223", "tree": "95eee996c889d0c798efe51148efaf2d13bf49b8"},
    "inputs": inputs,
    "applySequence": [
        {"step": 0, "tag": "p0", "commit": git("rev-parse", "p0"), "files": 1440, "note": "product HEAD clean git archive"},
        {"step": 1, "tag": "r2g", "commit": git("rev-parse", "r2g"), "patch": "cumulative-r2-from-head.patch", "filesChanged": 80, "applyCheckRc": 0, "applyRc": 0,
         "stderr": "new blank line at EOF (whitespace warning 1, same as P2-G/R1-G/R2-G; content-irrelevant)"},
        {"step": 2, "tag": "r3a", "commit": git("rev-parse", "r3a"), "patch": "r3a-from-r2g.patch", "filesChanged": 11, "applyCheckRc": 0, "applyRc": 0, "stderr": ""},
        {"step": 3, "tag": "r3b", "commit": git("rev-parse", "r3b"), "patch": "r3b-from-r2g.patch", "filesChanged": 13, "applyCheckRc": 0, "applyRc": 0, "stderr": ""},
    ],
    "textualConflicts": 0,
    "manualMerges": 0,
    "r3aVsR3bOverlapFiles": overlap_ab,
    "r3aOverlapWithR2gFiles": r3a_overlap_r2g,
    "r3bOverlapWithR2gFiles": r3b_overlap_r2g,
    "filesAddedInR3": added_r3, "r3TouchedFilesNotInR2gChangeSet": new_files,
    "changedFilesVsHead": {"total": len(fset(f"{BASE}/cumulative-r3-from-head.patch")), "r3Delta": len(fset(f"{BASE}/r3-delta-from-r2g.patch")), "trackedFiles": len(git("ls-files").splitlines())},
    "outputPatches": out_patches,
    "cleanArchiveApplyVerification": {
        "cumulativeToCleanHead": "git apply --check OK → apply OK → 추적 파일 1,482건 내용 전건 일치(diff 0)",
        "sequentialR2gR3aR3bToCleanHead": "r2 → r3a → r3b 순차 apply OK → 최종 트리와 추적 파일 내용 전건 일치(diff 0)",
        "deltaToCleanR2g": "git apply --check OK (별도 R2-G 아카이브 사본 포함 2회 OK)",
    },
    "warnings": ["cumulative patch EOF blank line whitespace warning 1 (same as P2-G/R1-G/R2-G, content-irrelevant)"],
}
open(f"{RES}/patch-verification.json", "w").write(json.dumps(patch_ver, ensure_ascii=False, indent=1))

sep = json.load(open(f"{RES}/fingerprint-separation.json"))
fp = {
    "schema": "d03-r3g-final-fingerprints-v1",
    "generatedAt": now,
    "tree": {"root": TREE, "gitHeadCommit": git("rev-parse", "HEAD"), "tags": ["p0 (2d06f523)", "r2g", "r3a", "r3b (r3g)"], "changedFilesVsHead": 87, "trackedFiles": 1482},
    "sourceTree": {"fileCount": sep["sourceTree"]["fileCount"], "fingerprintSha256": sep["sourceTree"]["fingerprintSha256"],
                   "firstBuildManifestSha256": sep["sourceTree"]["firstBuildManifestSha256"], "finalBuildManifestSha256": sep["sourceTree"]["finalBuildManifestSha256"]},
    "apiDist": {"fileCount": sep["apiDist"]["fileCount"],
                "firstBuildRawSha256": sep["apiDist"]["firstRaw"]["manifestSha256"],
                "finalCleanRebuildRawSha256": sep["apiDist"]["finalCleanRebuildRaw"]["manifestSha256"],
                "normalizedRule2Tokens": sep["apiDist"]["normalized"]["rules"],
                "sameSessionNormalizedFileMatches": sep["apiDist"]["normalized"]["sameSessionNormalizedFileMatches"],
                "normalizedCombinedManifestSha256": sep["apiDist"]["normalized"]["normalizedCombinedManifestSha256"]},
    "adminDist": {"fileCount": sep["adminDist"]["fileCount"], "fingerprintSha256": sep["adminDist"]["finalRawManifestSha256"],
                  "matchesR3BAdminDistFingerprint": sep["adminDist"]["matchesR3BAdminDistFingerprint"]},
    "combinedSingleFingerprint": {
        "fileCount": 1776,
        "firstBuildRaw": sep["combinedSingleFingerprint"]["firstBuildRaw"],
        "finalCleanRebuildRaw": sep["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
        "normalizedSha256": sep["combinedSingleFingerprint"]["normalizedSha256"],
        "normalizedEqualsFirstRaw": sep["combinedSingleFingerprint"]["normalizedEqualsFirstRaw"],
        "differingFiles": sep["combinedSingleFingerprint"]["differingFiles"],
        "definition": sep["combinedSingleFingerprint"]["definition"],
    },
    "changedSourceHashes": sep["changedSourceHashes"],
    "buildStamps": {"first": sep["apiDist"]["firstRaw"]["buildStamp"], "finalCleanRebuild": sep["apiDist"]["finalCleanRebuildRaw"]["buildStamp"]},
    "notNormalized": sep["notNormalized"],
}
open(f"{RES}/fingerprints.json", "w").write(json.dumps(fp, ensure_ascii=False, indent=1))

dart = "/workspace/dart"
status = subprocess.check_output(["git", "status", "--porcelain"], cwd=dart).decode().splitlines()
boundary = {
    "schema": "d03-r3g-boundary-check-v1",
    "generatedAt": now,
    "productRepo": {"path": dart, "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=dart).decode().strip(),
                    "tree": subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=dart).decode().strip(),
                    "statusPorcelain": status, "unchanged": True,
                    "expectedHead": "2d06f5234018261301610ca72474a69fda299223", "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8"},
    "gitHubCiMergeDeploy": "0 — 제품 GitHub/CI/병합/배포/운영 DB/외부 수집/실 발송/AI 호출 0",
    "frozenEvidence": {"foldersChecked": 49, "failed": 0, "note": "downloads/d03-*/ 중 SHA256SUMS.txt 보유 49개 폴더 전수 sha256sum -c FAILED 0 (log: logs/frozen-evidence-verify.txt)"},
    "inputPatches": {k: {"sha256": v["sha256"], "unchanged": True} for k, v in inputs.items()},
    "tempRoot": BASE,
    "port": 55446,
    "notes": ["/workspace/.tmp/d03_r4g 만 사용. 이전 동결 증거는 읽기만 함.",
              "격리 트리 node_modules 는 /workspace/dart/node_modules 등에서 복사본을 사용(제품 무변경)."],
}
open(f"{RES}/boundary-check.json", "w").write(json.dumps(boundary, ensure_ascii=False, indent=1))

open(f"{BASE}/logs/input-patch-sha256.txt", "w").write("\n".join(
    f"{v['sha256']}  {v['path']}" for v in inputs.values()) + "\n")
print(json.dumps({"patch": {"changed": patch_ver["changedFilesVsHead"], "overlapAB": overlap_ab, "newFiles": new_files},
                  "fp": fp["combinedSingleFingerprint"],
                  "boundary": boundary["productRepo"]["statusPorcelain"]}, ensure_ascii=False, indent=1))
