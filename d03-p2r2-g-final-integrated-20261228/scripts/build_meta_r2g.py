#!/usr/bin/env python3
"""Assemble D-03 R2-G metadata JSONs (patch verification, fingerprints, followup)."""
import hashlib, json, os, subprocess, re
from datetime import datetime, timezone, timedelta

BASE = "/workspace/.tmp/d03_r2g"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
PURE = f"{BASE}/results-pure-r2g"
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

now = datetime.now(KST).isoformat(timespec="seconds")

# ── patch verification ──
inp = {}
for k, p in {
    "r1g": "/workspace/downloads/d03-p2r1-g-final-integrated-20261228/cumulative-final-from-head.patch",
    "r2a": "/workspace/downloads/d03-p2r2-a-event-attribution-20261228/r2a-from-r1g.patch",
    "r2b": "/workspace/downloads/d03-p2r2-b-admin-legacy-caption-20261228/r2b-from-r1g.patch",
    "r2b-followup-ext-r1-06": "/workspace/downloads/d03-p2r2-b-admin-legacy-caption-20261228/r2b-followup-ext-r1-06.patch",
}.items():
    txt = open(p, encoding="utf-8", errors="replace").read()
    inp[k] = {"path": p, "sha256": sha(p), "bytes": os.path.getsize(p),
              "files": len(re.findall(r"^diff --git ", txt, re.M)), "unchangedReference": True}

pure_cum = f"{BASE}/patches-pure-r2g/cumulative-r2-from-head.patch"
pure_delta = f"{BASE}/patches-pure-r2g/r2-delta-from-r1g.patch"
fix_cum = f"{BASE}/patches/cumulative-r2-from-head.patch"
fix_delta = f"{BASE}/patches/r2-delta-from-r1g.patch"
fix_patch = f"{BASE}/patches/r2g-fix-dart-template-role.patch"

def pdesc(p):
    txt = open(p, encoding="utf-8", errors="replace").read()
    return {"path": os.path.basename(p), "sha256": sha(p), "bytes": os.path.getsize(p),
            "files": len(re.findall(r"^diff --git ", txt, re.M))}

patch_ver = {
    "schema": "d03-r2g-patch-verification-v1",
    "generatedAt": now,
    "productHead": {"commit": "2d06f5234018261301610ca72474a69fda299223", "tree": "95eee996c889d0c798efe51148efaf2d13bf49b8"},
    "inputs": inp,
    "inputFrozenFoldersUntouched": True,
    "applySequence": [
        {"step": 0, "tag": "p0", "commit": git("rev-parse", "p0"), "files": 1440, "note": "product HEAD clean git archive"},
        {"step": 1, "tag": "r1g", "commit": git("rev-parse", "r1g"), "patch": "cumulative-final-from-head.patch", "filesChanged": 70, "applyCheckRc": 0, "applyRc": 0, "stderr": rd(f"{BASE}/logs/apply-check-r1g.stderr") or ""},
        {"step": 2, "tag": "r2a", "commit": git("rev-parse", "r2a"), "patch": "r2a-from-r1g.patch", "filesChanged": 7, "applyCheckRc": 0, "applyRc": 0, "stderr": rd(f"{BASE}/logs/apply-check-r2a.stderr") or ""},
        {"step": 3, "tag": "r2g", "commit": git("rev-parse", "r2g"), "patch": "r2b-from-r1g.patch", "filesChanged": 13, "applyCheckRc": 0, "applyRc": 0, "stderr": rd(f"{BASE}/logs/apply-check-r2b.stderr") or ""},
        {"step": 4, "tag": "r2g-fix", "commit": git("rev-parse", "r2g-fix"), "patch": "r2g-fix-dart-template-role.patch", "filesChanged": 1, "applyCheckRc": 0, "applyRc": 0, "note": "1토큰 교정: SHARE_STRONG_ROLE 신주\\s*발행가액 → 신주의?\\s*발행가액"},
    ],
    "textualConflicts": 0,
    "manualMerges": 0,
    "r2aVsR2bOverlapFiles": 0,
    "r2bOverlapWithR1gFiles": ["artifacts/api-server/src/routes/admin/power-map.ts", "artifacts/api-server/src/routes/admin/reports.ts", "artifacts/api-server/src/routes/admin/shared.ts", "artifacts/dart-admin/src/components/disclosure-inspector.tsx", "artifacts/dart-admin/src/lib/inspector-model.ts", "artifacts/dart-admin/src/pages/reports/detail.tsx"],
    "r2aOverlapWithR1gFiles": ["artifacts/api-server/src/dart-bot/parse/correction-table.ts", "artifacts/api-server/src/dart-bot/parse/document-attribution.ts", "artifacts/api-server/src/dart-bot/parse/structured-context.ts", "artifacts/api-server/src/dart-bot/parse/structured-fields/treasury-bond.ts"],
    "changedFilesVsHead": {"pureR2G": 80, "finalWithFix": len([l for l in git("diff", "--name-only", "p0", "r2g-fix").splitlines() if l]), "trackedFiles": len(git("ls-files").splitlines())},
    "patches": {
        "pureR2G": {"cumulativeFromHead": pdesc(pure_cum), "deltaFromR1G": pdesc(pure_delta)},
        "finalWithFix": {"cumulativeFromHead": pdesc(fix_cum), "deltaFromR1G": pdesc(fix_delta), "fixPatch": pdesc(fix_patch)},
    },
    "cleanArchiveApplyVerification": {
        "cumulativeToCleanHead": "git apply --check OK → apply OK → tracked-content diff 0 (only build outputs dist/tsbuildinfo extra)",
        "deltaToCleanR1G": "git apply --check OK → apply OK → tracked-content diff 0",
        "fixPatchToPureR2G": "git diff r2g..r2g-fix = 1 file 1 line (r2g-fix-dart-template-role.patch)",
        "followupPatchCheckOnPureR2G": "OK (0)",
        "followupPatchCheckOnFinalFixedR2G": "OK (0)",
    },
    "warnings": ["cumulative patch EOF blank line whitespace warning 1 (same as P2-G/R1-G, content-irrelevant)"],
}
open(f"{RES}/patch-verification.json", "w").write(json.dumps(patch_ver, ensure_ascii=False, indent=1))

# ── fingerprints.json (final fixed + pure summary) ──
fix_sep = json.load(open(f"{RES}/fingerprint-separation.json"))
pure_sep = json.load(open(f"{PURE}/fingerprint-separation.json"))
def fp_summary(d):
    return {
        "sourceTree": {"fileCount": d["sourceTree"]["fileCount"], "fingerprintSha256": d["sourceTree"]["fingerprintSha256"]},
        "apiDist": {"fileCount": d["apiDist"]["fileCount"], "firstBuildRawSha256": d["apiDist"]["firstRaw"]["manifestSha256"], "finalCleanRebuildRawSha256": d["apiDist"]["finalCleanRebuildRaw"]["manifestSha256"], "normalizedRule2Tokens": d["apiDist"]["normalized"]["rules"]},
        "adminDist": {"fileCount": d["adminDist"]["fileCount"], "fingerprintSha256": d["adminDist"]["finalRawManifestSha256"]},
        "combinedSingle": {"fileCount": 1767, "firstBuildRaw": d["combinedSingleFingerprint"]["firstBuildRaw"], "finalCleanRebuildRaw": d["combinedSingleFingerprint"]["finalCleanRebuildRaw"], "normalizedSha256": d["combinedSingleFingerprint"]["normalizedSha256"], "rawDiffFiles": d["combinedSingleFingerprint"]["differingFiles"]},
    }
fp = {
    "schema": "d03-r2g-final-fingerprints-v1",
    "generatedAt": now,
    "tree": {"root": TREE, "gitHeadCommit": git("rev-parse", "HEAD"), "tags": ["p0 (2d06f523)", "r1g", "r2a", "r2g", "r2g-fix"], "changedFilesVsHead": 80, "trackedFiles": 1479},
    "finalWithFix": fp_summary(fix_sep),
    "pureR2G": fp_summary(pure_sep),
    "finalSingleFingerprint": {
        "rawSha256": fix_sep["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
        "normalizedSha256": fix_sep["combinedSingleFingerprint"]["normalizedSha256"],
        "normalizedEqualFirstBuildRaw": fix_sep["combinedSingleFingerprint"]["normalizedEqualsFirstRaw"],
        "definition": "sha256 over sorted combined manifest of source tree (git tracked 1479) + api dist (184) + admin dist/public (104) = 1767 lines",
    },
    "changedSourceHashes": fix_sep["changedSourceHashes"],
    "buildStamps": {"finalWithFixFirst": fix_sep["apiDist"]["firstRaw"]["buildStamp"], "finalWithFixRebuild": fix_sep["apiDist"]["finalCleanRebuildRaw"]["buildStamp"], "pureR2GFirst": pure_sep["apiDist"]["firstRaw"]["buildStamp"], "pureR2GFinal": pure_sep["apiDist"]["finalCleanRebuildRaw"]["buildStamp"]},
    "notNormalized": fix_sep["notNormalized"],
}
open(f"{RES}/fingerprints.json", "w").write(json.dumps(fp, ensure_ascii=False, indent=1))

# ── followup verification ──
before = json.load(open(f"{RES}/r2b-ext106/r2b-ext106.json"))
after = json.load(open(f"{RES}/r2b-ext106-after/r2b-ext106-after.json"))
pure_before = json.load(open(f"{PURE}/r2b-ext106/r2b-ext106.json"))
fup = {
    "schema": "d03-r2g-followup-ext-r1-06-verification-v1",
    "generatedAt": now,
    "patch": inp["r2b-followup-ext-r1-06"],
    "applyCheck": {"onPureR2G": "OK", "onFinalFixedR2G": "OK", "textualConflicts": 0, "files": 7},
    "followupTree": {"copyOf": "pure R2G tree", "gitCommit": git("rev-parse", "HEAD", cwd=f"{BASE}/followup/dart"), "filesChanged": 7, "sourceManifestSha256": sha(f"{PURE}/followup-source-files.sha256")},
    "beforeOnR2G": {"tag": "r2b-ext106", "pass": before.get("pass"), "checksPass": before.get("checksPass"), "checksTotal": before.get("checksTotal"), "pureTree": {"pass": pure_before.get("pass"), "checksPass": pure_before.get("checksPass"), "checksTotal": pure_before.get("checksTotal")}},
    "afterOnFollowupTree": {"tag": "r2b-ext106-after", "pass": after.get("pass"), "checksPass": after.get("checksPass"), "checksTotal": after.get("checksTotal")},
    "decision": "분리 유지 — 본선 cumulative-r2-from-head.patch(R1-G+R2-A+R2-B+1토큰 fix)에 섞지 않음. 후속 패치는 R2-G(순수·fix 모두) 위에 무충돌 적용되며 별도 승인 단위로 둠.",
    "notes": ["프로세스 내 동시 DDL(single-flight)은 해소. 다중 프로세스 동시 최초 기동은 스키마 선행 조건 문서화 필요(R2-B §5.3 승계)."],
}
open(f"{RES}/followup-verification.json", "w").write(json.dumps(fup, ensure_ascii=False, indent=1))
print("metadata written:", [os.path.basename(x) for x in (f"{RES}/patch-verification.json", f"{RES}/fingerprints.json", f"{RES}/followup-verification.json")])
