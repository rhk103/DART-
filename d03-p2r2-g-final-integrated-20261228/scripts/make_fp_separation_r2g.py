#!/usr/bin/env python3
"""D-03 R2-G — raw vs normalized (stamp 2 tokens) fingerprint separation evidence."""
import hashlib, json, os, re, subprocess
from datetime import datetime, timezone, timedelta

BASE = "/workspace/.tmp/d03_r2g"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
OUT = f"{RES}/fingerprint-separation.json"
KST = timezone(timedelta(hours=9))

def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def sha_file(p): return sha_bytes(open(p, "rb").read())

def parse_manifest(p):
    d = {}
    for line in open(p, "r", encoding="utf-8").read().splitlines():
        if not line: continue
        h, rel = line.split("  ", 1)
        d[rel] = h
    return d

first_api = parse_manifest(f"{RES}/api-dist-files-first.sha256")
final_api = parse_manifest(f"{RES}/api-dist-files-final.sha256")
first_adm = parse_manifest(f"{RES}/admin-dist-files-first.sha256")
final_adm = parse_manifest(f"{RES}/admin-dist-files-final.sha256")
first_src = parse_manifest(f"{RES}/source-files-first.sha256")
final_src = parse_manifest(f"{RES}/source-files-final.sha256")

def diff_map(a, b):
    return [k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]

def stamp_of(logpath):
    lines = open(logpath, encoding="utf-8").read().strip().splitlines()
    m = re.search(r"version=(\S+) commit=(\S+) buildTime=(\S+)", lines[-1])
    return m.groups()

first_ver, first_commit, first_bt = stamp_of(f"{BASE}/logs/build-api.log")
final_ver, final_commit, final_bt = stamp_of(f"{BASE}/logs/build-api-final.log")

dist_api = f"{TREE}/artifacts/api-server/dist"
diff_files = diff_map(first_api, final_api)
diff_details = []
for rel in diff_files:
    b_final = open(os.path.join(dist_api, rel), "rb").read()
    reconstructed = b_final
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        reconstructed = reconstructed.replace(a.encode(), c.encode())
    if final_commit != first_commit:
        reconstructed = reconstructed.replace(final_commit.encode(), first_commit.encode())
    rec = {
        "path": f"api-dist/{rel}", "firstSha256": first_api[rel], "finalSha256": final_api[rel],
        "bytesFinal": len(b_final),
        "reconstructedFirstMatchesRecordedFirst": sha_bytes(reconstructed) == first_api[rel],
        "byteDiff": [],
    }
    a, b = reconstructed, b_final
    if len(a) == len(b):
        idx = 0; spans = []
        while idx < len(a):
            if a[idx] != b[idx]:
                s = idx
                while idx < len(a) and a[idx] != b[idx]: idx += 1
                spans.append((s, idx - s, a[s:idx].decode("utf-8", "replace"), b[s:idx].decode("utf-8", "replace")))
            else:
                idx += 1
        rec["byteDiff"] = [{"offset": s, "length": ln, "firstValue": va, "finalValue": vb} for s, ln, va, vb in spans]
    diff_details.append(rec)

# Same-session normalization (2 tokens: version + buildTime)
norm_ok = 0; norm_diff = []
for rel, h in final_api.items():
    b = open(os.path.join(dist_api, rel), "rb").read()
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        b = b.replace(a.encode(), c.encode())
    if sha_bytes(b) == first_api.get(rel): norm_ok += 1
    else: norm_diff.append(rel)

# Normalized combined manifest (final files with 2 stamp tokens normalized back to first values)
lines = []
src_lines = open(f"{RES}/source-files-final.sha256").read().splitlines()
for l in src_lines:
    lines.append(l + "\n")
for rel, h in final_adm.items():
    lines.append(f"{h}  admin-dist/{rel}\n")
for rel in final_api:
    b = open(os.path.join(dist_api, rel), "rb").read()
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        b = b.replace(a.encode(), c.encode())
    lines.append(f"{sha_bytes(b)}  api-dist/{rel}\n")
lines.sort(key=lambda s: s.encode())
norm_combined = sha_bytes("".join(lines).encode())
open(f"{RES}/final-single-fingerprint-normalized.manifest.sha256", "w").write("".join(lines))

# changed source file hashes (80 files vs product HEAD) + all 1479 source list
changed = [l.strip() for l in open(f"{BASE}/logs/r2g-changed-files.txt") if l.strip()]
changed_hashes = {}
for rel in changed:
    p = os.path.join(TREE, rel)
    changed_hashes[rel] = {"sha256": sha_file(p), "bytes": os.path.getsize(p)}

git_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=TREE).decode().strip()

out = {
    "schema": "d03-r2g-final-integrated-fingerprints-v1",
    "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
    "tree": {
        "root": TREE,
        "gitHeadCommit": git_commit,
        "tags": ["p0 (2d06f523)", "r1g", "r2a", "r2g"],
        "changedFilesVsHead": len(changed),
        "trackedFiles": len(final_src),
    },
    "sourceTree": {
        "fileCount": len(final_src),
        "firstBuildManifestSha256": sha_file(f"{RES}/source-files-first.sha256"),
        "finalBuildManifestSha256": sha_file(f"{RES}/source-files-final.sha256"),
        "diffFilesFirstVsFinal": diff_map(first_src, final_src),
        "fingerprintSha256": sha_file(f"{RES}/source-files-final.sha256"),
        "manifest": "source-files-final.sha256",
    },
    "apiDist": {
        "fileCount": len(final_api),
        "firstRaw": {"manifestSha256": sha_file(f"{RES}/api-dist-files-first.sha256"),
                     "buildStamp": f"version={first_ver} commit={first_commit} buildTime={first_bt}",
                     "buildLog": "logs/build-api.log"},
        "finalCleanRebuildRaw": {"manifestSha256": sha_file(f"{RES}/api-dist-files-final.sha256"),
                                 "buildStamp": f"version={final_ver} commit={final_commit} buildTime={final_bt}",
                                 "buildLog": "logs/build-api-final.log"},
        "rawDiffFilesFirstVsFinal": diff_files,
        "rawDiffDetails": diff_details,
        "normalized": {
            "rules": [
                {"id": "N1-buildVersion", "what": "빌드 스탬프 version=YYYYMMDD-HHMM 토큰", "reason": "빌드 시각 메타데이터 — /api/healthz 표시용, 업무 값·가격·권한·분기 아님"},
                {"id": "N2-buildTime", "what": "빌드 스탬프 buildTime=ISO8601(+09:00) 토큰", "reason": "빌드 시각 메타데이터 — /api/healthz 표시용"},
            ],
            "sameSessionNormalizedFileMatches": norm_ok,
            "sameSessionNormalizedFileMismatches": norm_diff,
            "normalizedCombinedManifestSha256": norm_combined,
            "matchesFirstRawCombined": norm_combined == sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
        },
    },
    "adminDist": {
        "fileCount": len(final_adm),
        "firstRawManifestSha256": sha_file(f"{RES}/admin-dist-files-first.sha256"),
        "finalRawManifestSha256": sha_file(f"{RES}/admin-dist-files-final.sha256"),
        "diffFilesFirstVsFinal": diff_map(first_adm, final_adm),
        "matchesR2BAdminDistFingerprint": sha_file(f"{RES}/admin-dist-files-final.sha256") == "2b34c59741a7e9d96f4f79e5da8b0f8851d51ea501b687d8f6008588b55871b4",
    },
    "combinedSingleFingerprint": {
        "firstBuildRaw": sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
        "finalCleanRebuildRaw": sha_file(f"{RES}/final-single-fingerprint-final.manifest.sha256"),
        "differingFiles": [f"api-dist/{r}" for r in diff_files],
        "normalizedSha256": norm_combined,
        "normalizedEqualsFirstRaw": norm_combined == sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
        "definition": "sha256 over sorted combined manifest of source tree (git tracked 1479) + api dist (184) + admin dist/public (104) = 1767 lines",
    },
    "changedSourceHashes": changed_hashes,
    "notNormalized": ["가격·금액·수량 등 업무 값", "권한·게이트·분기 조건", "입력 fixture·정렬·병합 로직", "테스트 단언"],
}
open(OUT, "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({
    "firstRawCombined": out["combinedSingleFingerprint"]["firstBuildRaw"],
    "finalRawCombined": out["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
    "rawDiffFiles": diff_files,
    "normOk": norm_ok, "normDiff": norm_diff,
    "normalizedCombined": norm_combined,
    "normalizedEqualsFirstRaw": out["combinedSingleFingerprint"]["normalizedEqualsFirstRaw"],
    "sourceFirstEqFinal": out["sourceTree"]["diffFilesFirstVsFinal"] == [],
    "adminDiff": out["adminDist"]["diffFilesFirstVsFinal"],
}, ensure_ascii=False, indent=1))
