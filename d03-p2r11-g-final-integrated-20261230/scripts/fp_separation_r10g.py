#!/usr/bin/env python3
"""D-03 P2-R9-G — 3단계 결합 지문: raw(first/final) · 스탬프 정규화 · 경로+스탬프 정규화 + 분리 증거."""
import hashlib, json, os, re, subprocess
from datetime import datetime, timezone, timedelta

BASE = "/workspace/.tmp/d03_r11g"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
OUT = f"{RES}/fingerprint-separation.json"
KST = timezone(timedelta(hours=9))
ROOT_TOKEN = TREE.encode()  # /workspace/.tmp/d03_r11g/dart (참조 빌드 루트)
PATH_PLACEHOLDER = b"<BUILD_ROOT>"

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
dist_adm = f"{TREE}/artifacts/dart-admin/dist/public"

def api_bytes(rel): return open(os.path.join(dist_api, rel), "rb").read()
def adm_bytes(rel): return open(os.path.join(dist_adm, rel), "rb").read()

# --- raw diff first vs final ---
diff_files = diff_map(first_api, final_api)
diff_details = []
for rel in diff_files:
    b_final = api_bytes(rel)
    reconstructed = b_final
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        reconstructed = reconstructed.replace(a.encode(), c.encode())
    rec = {"path": f"api-dist/{rel}", "firstSha256": first_api[rel], "finalSha256": final_api[rel],
           "bytesFinal": len(b_final), "reconstructedFirstMatchesRecordedFirst": sha_bytes(reconstructed) == first_api[rel],
           "byteDiff": []}
    a, b = reconstructed, b_final
    if len(a) == len(b):
        idx = 0; spans = []
        while idx < len(a):
            if a[idx] != b[idx]:
                s = idx
                while idx < len(a) and a[idx] != b[idx]: idx += 1
                spans.append((s, idx - s, a[s:idx].decode("utf-8", "replace"), b[s:idx].decode("utf-8", "replace")))
            else: idx += 1
        rec["byteDiff"] = [{"offset": s, "length": ln, "firstValue": va, "finalValue": vb} for s, ln, va, vb in spans]
    diff_details.append(rec)

# --- level 2: STAMP_NORMALIZED (final -> first stamp tokens) ---
norm_ok = 0; norm_diff = []
for rel, h in final_api.items():
    b = api_bytes(rel)
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        b = b.replace(a.encode(), c.encode())
    if sha_bytes(b) == first_api.get(rel): norm_ok += 1
    else: norm_diff.append(rel)
stamp_affected = [rel for rel in final_api if api_bytes(rel) != api_bytes(rel).replace(final_ver.encode(), first_ver.encode()).replace(final_bt.encode(), first_bt.encode())]

lines_stamp = []
for l in open(f"{RES}/source-files-final.sha256").read().splitlines(): lines_stamp.append(l + "\n")
for rel, h in final_adm.items(): lines_stamp.append(f"{h}  admin-dist/{rel}\n")
for rel in final_api:
    b = api_bytes(rel)
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        b = b.replace(a.encode(), c.encode())
    lines_stamp.append(f"{sha_bytes(b)}  api-dist/{rel}\n")
lines_stamp.sort(key=lambda s: s.encode())
stamp_combined = sha_bytes("".join(lines_stamp).encode())
open(f"{RES}/final-single-fingerprint-normalized.manifest.sha256", "w").write("".join(lines_stamp))

# --- level 3: PATH_AND_STAMP_NORMALIZED (build root token -> <BUILD_ROOT> + stamp tokens) ---
path_dep_api = sorted(rel for rel in final_api if ROOT_TOKEN in api_bytes(rel))
path_dep_adm = sorted(rel for rel in final_adm if ROOT_TOKEN in adm_bytes(rel))
lines_ps = []
for l in open(f"{RES}/source-files-final.sha256").read().splitlines(): lines_ps.append(l + "\n")
for rel, h in final_adm.items():
    b = adm_bytes(rel).replace(ROOT_TOKEN, PATH_PLACEHOLDER)
    lines_ps.append(f"{sha_bytes(b)}  admin-dist/{rel}\n")
ps_api_hashes = {}
for rel in final_api:
    b = api_bytes(rel)
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        b = b.replace(a.encode(), c.encode())
    b = b.replace(ROOT_TOKEN, PATH_PLACEHOLDER)
    ps_api_hashes[rel] = sha_bytes(b)
    lines_ps.append(f"{ps_api_hashes[rel]}  api-dist/{rel}\n")
lines_ps.sort(key=lambda s: s.encode())
ps_combined = sha_bytes("".join(lines_ps).encode())
open(f"{RES}/final-single-fingerprint-pathstamp-normalized.manifest.sha256", "w").write("".join(lines_ps))

# level 3 defined over first build too, for equality check (first raw -> path normalized)
lines_ps_first = []
for l in open(f"{RES}/source-files-first.sha256").read().splitlines(): lines_ps_first.append(l + "\n")
for rel, h in first_adm.items():
    lines_ps_first.append(f"{sha_bytes(adm_bytes(rel).replace(ROOT_TOKEN, PATH_PLACEHOLDER))}  admin-dist/{rel}\n")
for rel in first_api:
    lines_ps_first.append(f"{sha_bytes(api_bytes(rel).replace(ROOT_TOKEN, PATH_PLACEHOLDER))}  api-dist/{rel}\n")
lines_ps_first.sort(key=lambda s: s.encode())
ps_first_combined = sha_bytes("".join(lines_ps_first).encode())
ps_same_roots_session = (ps_first_combined == ps_combined)

# changed files vs HEAD
changed = subprocess.check_output(["git", "-C", TREE, "diff", "--name-only", "p0", "r10b"]).decode().splitlines()
open(f"{BASE}/logs/final-changed-files.txt", "w").write("\n".join(changed) + "\n")
changed_hashes = {}
for rel in changed:
    p = os.path.join(TREE, rel)
    changed_hashes[rel] = {"sha256": sha_file(p), "bytes": os.path.getsize(p)}

git_commit = subprocess.check_output(["git", "-C", TREE, "rev-parse", "HEAD"]).decode().strip()

out = {
  "schema": "d03-r10g-final-integrated-fingerprints-v1",
  "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
  "tree": {"root": TREE, "gitHeadCommit": git_commit,
           "tags": {"p0": "2d06f523 archive", "r9g": "cumulative-r9-from-head(100)", "r10a": "r10a-from-r9g(2)", "r10b": "r10b-from-r9g(5) + r10c guard(r10c-1, scripts)"},
           "changedFilesVsHead": len(changed), "trackedFiles": len(final_src)},
  "sourceTree": {"fileCount": len(final_src),
                 "firstBuildManifestSha256": sha_file(f"{RES}/source-files-first.sha256"),
                 "finalBuildManifestSha256": sha_file(f"{RES}/source-files-final.sha256"),
                 "diffFilesFirstVsFinal": diff_map(first_src, final_src),
                 "fingerprintSha256": sha_file(f"{RES}/source-files-final.sha256"),
                 "manifest": "source-files-final.sha256"},
  "apiDist": {
    "fileCount": len(final_api),
    "firstRaw": {"manifestSha256": sha_file(f"{RES}/api-dist-files-first.sha256"), "buildStamp": f"version={first_ver} commit={first_commit} buildTime={first_bt}", "buildLog": "logs/build-api.log"},
    "finalCleanRebuildRaw": {"manifestSha256": sha_file(f"{RES}/api-dist-files-final.sha256"), "buildStamp": f"version={final_ver} commit={final_commit} buildTime={final_bt}", "buildLog": "logs/build-api-final.log"},
    "rawDiffFilesFirstVsFinal": diff_files,
    "rawDiffDetails": diff_details,
    "stampNormalized": {"rules": ["N1 version=YYYYMMDD-HHMM (final -> first)", "N2 buildTime=ISO8601+09:00 (final -> first)"],
                        "affectedFiles": sorted(set(stamp_affected)),
                        "sameSessionNormalizedFileMatches": norm_ok,
                        "sameSessionNormalizedFileMismatches": norm_diff,
                        "normalizedCombinedManifestSha256": stamp_combined,
                        "matchesFirstRawCombined": stamp_combined == sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256")},
    "pathAndStampNormalized": {"rules": ["P1 build root token -> <BUILD_ROOT>", "N1 version token", "N2 buildTime token"],
                               "rootToken": TREE,
                               "pathDependentApiFiles": len(path_dep_api),
                               "pathDependentAdminFiles": len(path_dep_adm),
                               "pathDependentApiFileList": path_dep_api,
                               "combinedManifestSha256": ps_combined,
                               "firstBuildCombinedManifestSha256": ps_first_combined,
                               "firstEqualsFinalInSameRootSession": ps_same_roots_session}
  },
  "adminDist": {"fileCount": len(final_adm),
                "firstRawManifestSha256": sha_file(f"{RES}/admin-dist-files-first.sha256"),
                "finalRawManifestSha256": sha_file(f"{RES}/admin-dist-files-final.sha256"),
                "diffFilesFirstVsFinal": diff_map(first_adm, final_adm)},
  "combinedSingleFingerprint": {
    "files": len(final_src) + len(final_api) + len(final_adm),
    "firstBuildRaw": sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
    "finalCleanRebuildRaw": sha_file(f"{RES}/final-single-fingerprint-final.manifest.sha256"),
    "stampNormalized": stamp_combined,
    "pathAndStampNormalized": ps_combined,
    "differingFilesRaw": [f"api-dist/{r}" for r in diff_files],
    "stampNormalizedEqualsFirstRaw": stamp_combined == sha_file(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
    "definition": f"sha256 over sorted combined manifest of git-tracked source ({len(final_src)}) + api dist ({len(final_api)}) + admin dist/public ({len(final_adm)}) = {len(final_src)+len(final_api)+len(final_adm)} lines"
  },
  "changedSourceHashes": changed_hashes,
  "notNormalized": ["가격·금액·수량 등 업무 값", "권한·게이트·분기 조건", "입력 fixture·정렬·병합 로직", "테스트 단언"],
}
open(OUT, "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({
  "firstRaw": out["combinedSingleFingerprint"]["firstBuildRaw"],
  "finalRaw": out["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
  "stampNormalized": stamp_combined,
  "stampNormalizedEqualsFirstRaw": out["combinedSingleFingerprint"]["stampNormalizedEqualsFirstRaw"],
  "pathAndStampNormalized": ps_combined,
  "pathDependentApiFiles": len(path_dep_api),
  "pathDependentAdminFiles": len(path_dep_adm),
  "rawDiffFiles": diff_files,
  "normOk": norm_ok, "normDiff": norm_diff,
  "sourceFirstEqFinal": out["sourceTree"]["diffFilesFirstVsFinal"] == [],
  "adminDiff": out["adminDist"]["diffFilesFirstVsFinal"],
  "changedFiles": len(changed),
}, ensure_ascii=False, indent=1))
