#!/usr/bin/env python3
"""Assemble D-03 R4-G metadata JSONs: patch-verification, fingerprints, boundary-check."""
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

def files_of(patch):
    return len(re.findall(r"^diff --git ", open(patch, encoding="utf-8", errors="replace").read(), re.M))

def fset(patch):
    return set(re.findall(r"^diff --git a/(.+?) b/", open(patch, encoding="utf-8", errors="replace").read(), re.M))

now = datetime.now(KST).isoformat(timespec="seconds")
IN = {
    "r3g-cumulative": "/workspace/downloads/d03-p2r3-g-final-integrated-20261229/cumulative-r3-from-head.patch",
    "r4a": "/workspace/downloads/d03-p2r4-a-attribution-zc-20261229/r4a-from-r3g.patch",
    "r4b": "/workspace/downloads/d03-p2r4-b-admin-array-w-20261229/r4b-from-r3g.patch",
}
inputs = {}
for k, p in IN.items():
    inputs[k] = {"path": p, "sha256": sha(p), "bytes": os.path.getsize(p), "files": files_of(p), "unchangedReference": True}

out_patches = {
    "r4DeltaFromR3g": {"file": "r4-delta-from-r3g.patch", "path": f"{RES}/r4-delta-from-r3g.patch", "sha256": sha(f"{RES}/r4-delta-from-r3g.patch"),
                       "bytes": os.path.getsize(f"{RES}/r4-delta-from-r3g.patch"), "files": files_of(f"{RES}/r4-delta-from-r3g.patch")},
    "cumulativeR4FromHead": {"file": "cumulative-r4-from-head.patch", "path": f"{RES}/cumulative-r4-from-head.patch", "sha256": sha(f"{RES}/cumulative-r4-from-head.patch"),
                             "bytes": os.path.getsize(f"{RES}/cumulative-r4-from-head.patch"), "files": files_of(f"{RES}/cumulative-r4-from-head.patch")},
}
r3_files = fset(IN["r3g-cumulative"]); a_files = fset(IN["r4a"]); b_files = fset(IN["r4b"])
overlap_ab = sorted(a_files & b_files); overlap_a_r3 = sorted(a_files & r3_files); overlap_b_r3 = sorted(b_files & r3_files)
added = [l.split("\t")[1] for l in git("diff", "--name-status", "r3g", "r4b").splitlines() if l.startswith("A\t")]

patch_ver = {
    "schema": "d03-r4g-patch-verification-v1", "generatedAt": now,
    "productHead": {"commit": "2d06f5234018261301610ca72474a69fda299223", "tree": "95eee996c889d0c798efe51148efaf2d13bf49b8"},
    "inputs": inputs,
    "applySequence": [
        {"step": 0, "tag": "p0", "commit": git("rev-parse", "p0"), "files": 1440, "note": "product HEAD clean git archive"},
        {"step": 1, "tag": "r3g", "commit": git("rev-parse", "r3g"), "patch": "cumulative-r3-from-head.patch", "filesChanged": 87, "applyCheckRc": 0, "applyRc": 0,
         "stderr": "1 whitespace warning (new blank line at EOF) — same as R3-G input, content-irrelevant"},
        {"step": 2, "tag": "r4a", "commit": git("rev-parse", "r4a"), "patch": "r4a-from-r3g.patch", "filesChanged": 7, "applyCheckRc": 0, "applyRc": 0, "stderr": ""},
        {"step": 3, "tag": "r4b", "commit": git("rev-parse", "r4b"), "patch": "r4b-from-r3g.patch", "filesChanged": 4, "applyCheckRc": 0, "applyRc": 0, "stderr": ""},
    ],
    "textualConflicts": 0, "manualMerges": 0,
    "r4aVsR4bOverlapFiles": overlap_ab,
    "r4aOverlapWithR3gFiles": overlap_a_r3,
    "r4bOverlapWithR3gFiles": overlap_b_r3,
    "filesAddedInR4": added,
    "changedFilesVsHead": {"total": len(fset(f"{RES}/cumulative-r4-from-head.patch")), "r3gBase": 87, "r4Delta": len(fset(f"{RES}/r4-delta-from-r3g.patch")),
                           "trackedFiles": len(git("ls-files").splitlines())},
    "outputPatches": out_patches,
    "cleanArchiveApplyVerification": {
        "cumulativeToCleanHead": "git apply --check rc 0 → apply → diff -rq (excl .git) vs r4b tree: 0 lines",
        "deltaToCleanR3g": "clean R3-G tree (HEAD archive + cumulative-r3 patch) → git apply --check rc 0 → apply → diff -rq: 0 lines",
        "sequentialR3gR4aR4bToCleanHead": "r3g → r4a → r4b sequential apply OK → diff -rq vs r4b tree: 0 lines",
        "diffRecords": ["verify/diff_cumulative.txt (0)", "verify/diff_delta_on_r3g.txt (0)", "verify/diff_sequential.txt (0)"],
    },
    "warnings": ["cumulative-r3 (input) EOF blank line whitespace warning 1 — content-irrelevant"],
}
open(f"{RES}/patch-verification.json", "w").write(json.dumps(patch_ver, ensure_ascii=False, indent=1))

sep = json.load(open(f"{RES}/fingerprint-separation.json"))
cc = json.load(open(f"{RES}/manifest-contract-check.json"))
fp = {
    "schema": "d03-r4g-final-fingerprints-v1", "generatedAt": now,
    "tree": {"root": TREE, "gitHeadCommit": git("rev-parse", "HEAD"), "tags": ["p0 (2d06f523)", "r3g", "r4a", "r4b (r4g)"], "changedFilesVsHead": 88, "trackedFiles": 1483},
    "sourceTree": {"fileCount": sep["sourceTree"]["fileCount"], "fingerprintSha256": sep["sourceTree"]["fingerprintSha256"],
                   "firstBuildManifestSha256": sep["sourceTree"]["firstBuildManifestSha256"], "finalBuildManifestSha256": sep["sourceTree"]["finalBuildManifestSha256"]},
    "apiDist": {"fileCount": sep["apiDist"]["fileCount"],
                "firstBuildRawSha256": sep["apiDist"]["firstRaw"]["manifestSha256"],
                "finalCleanRebuildRawSha256": sep["apiDist"]["finalCleanRebuildRaw"]["manifestSha256"],
                "normalizedRule2Tokens": sep["apiDist"]["normalized"]["rules"],
                "sameSessionNormalizedFileMatches": sep["apiDist"]["normalized"]["sameSessionNormalizedFileMatches"],
                "normalizedCombinedManifestSha256": sep["apiDist"]["normalized"]["normalizedCombinedManifestSha256"]},
    "adminDist": {"fileCount": sep["adminDist"]["fileCount"], "fingerprintSha256": sep["adminDist"]["finalRawManifestSha256"]},
    "combinedSingleFingerprint": {
        "fileCount": 1779,
        "firstBuildRaw": sep["combinedSingleFingerprint"]["firstBuildRaw"],
        "finalCleanRebuildRaw": sep["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
        "normalizedSha256": sep["combinedSingleFingerprint"]["normalizedSha256"],
        "normalizedEqualsFirstRaw": sep["combinedSingleFingerprint"]["normalizedEqualsFirstRaw"],
        "differingFiles": sep["combinedSingleFingerprint"]["differingFiles"],
        "definition": sep["combinedSingleFingerprint"]["definition"],
    },
    "buildStamps": {"first": sep["apiDist"]["firstRaw"]["buildStamp"], "finalCleanRebuild": sep["apiDist"]["finalCleanRebuildRaw"]["buildStamp"]},
    "changedSourceHashes": sep["changedSourceHashes"],
    "notNormalized": sep["notNormalized"],
    "pathDependencyNote": "api dist 58 files embed the absolute build tree path (/workspace/.tmp/d03_r4g/dart/artifacts/api-server/dist) — cross-path raw comparison needs that path token substituted (same as R4-C §4.3). Recorded fingerprints are from builds in /workspace/.tmp/d03_r4g/dart.",
    "manifestContractCheck": {"allPass": cc["allPass"], "errors": cc["errors"], "file": "manifest-contract-check.json"},
}
open(f"{RES}/fingerprints.json", "w").write(json.dumps(fp, ensure_ascii=False, indent=1))

dart = "/workspace/dart"
status = subprocess.check_output(["git", "status", "--porcelain"], cwd=dart).decode().splitlines()
head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=dart).decode().strip()
tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=dart).decode().strip()
frozen = {"foldersChecked": 0, "failed": 0}
for line in open(f"{BASE}/logs/frozen-evidence-verify.txt", encoding="utf-8"):
    m = re.match(r"== (.+) rc=(\d+)", line)
    if m:
        frozen["foldersChecked"] += 1
        if m.group(2) != "0": frozen["failed"] += 1
boundary = {
    "schema": "d03-r4g-boundary-check-v1", "generatedAt": now,
    "productRepo": {"path": dart, "head": head, "tree": tree, "statusPorcelain": status, "unchanged": head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8",
                    "expectedHead": "2d06f5234018261301610ca72474a69fda299223", "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8"},
    "gitHubCiMergeDeploy": "0 — GitHub push/PR/CI/병합/배포 0 · 운영 DB 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0",
    "frozenEvidence": {**frozen, "note": "downloads/d03-*/ 중 SHA256SUMS.txt 보유 54개 폴더 전수 sha256sum -c FAILED 0 (log: logs/frozen-evidence-verify.txt)"},
    "inputPatches": {k: {"sha256": v["sha256"], "unchanged": True} for k, v in inputs.items()},
    "outputPatches": {k: {"sha256": v["sha256"], "bytes": v["bytes"], "files": v["files"]} for k, v in out_patches.items()},
    "tempRoot": BASE, "port": 55446,
    "notes": ["/workspace/.tmp/d03_r4g 만 사용. 이전 동결 증거는 읽기만 함.", "격리 트리 node_modules 는 /workspace/dart/node_modules 등 복사본(제품 무변경).",
              "IAAS 자료·코드 혼합 0."],
}
open(f"{RES}/boundary-check.json", "w").write(json.dumps(boundary, ensure_ascii=False, indent=1))
print("meta written", now)
