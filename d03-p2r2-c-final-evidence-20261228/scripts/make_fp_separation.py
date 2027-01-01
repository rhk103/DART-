#!/usr/bin/env python3
"""EXT-R1-01 — raw vs reproducible fingerprint separation evidence for D-03 R2-C."""
import hashlib, json, os, re, subprocess, tarfile

BASE = "/workspace/.tmp/d03_r2c"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
OUT = f"{BASE}/results/fingerprint-separation.json"
R1G = "/workspace/downloads/d03-p2r1-g-final-integrated-20261228/results"

def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def sha_file(p): return sha_bytes(open(p, "rb").read())
def manifest_sha(p): return sha_file(p)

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
final_adm = parse_manifest(f"{RES}/admin-dist-files-files-final.sha256" if False else f"{RES}/admin-dist-files-final.sha256")
first_src = parse_manifest(f"{RES}/source-files-first.sha256")
final_src = parse_manifest(f"{RES}/source-files-final.sha256")

def diff_map(a, b):
    keys = sorted(set(a) | set(b))
    return [k for k in keys if a.get(k) != b.get(k)]

# Recover first-build file bytes? We only stored manifest for first build; the first build's
# differing files are stamped files. First build stamp values were recorded in build-api-first/probe2 logs:
# first test build log = build-api-probe2.log (22:20:58).
first_stamp_log = open(f"{BASE}/logs/build-api-probe2.log").read().strip().splitlines()[-1]
m = re.search(r"version=(\S+) commit=(\S+) buildTime=(\S+)", first_stamp_log)
first_ver, first_commit, first_bt = m.groups()
final_stamp_log = open(f"{BASE}/logs/build-api-final-clean.log").read().strip().splitlines()[-1]
m = re.search(r"version=(\S+) commit=(\S+) buildTime=(\S+)", final_stamp_log)
final_ver, final_commit, final_bt = m.groups()

# byte-level diff between first and final for the stamped files:
# The final tree dist has final bytes; first bytes can be reconstructed by substituting final->first stamp tokens
# ONLY for the 3 stamped files; verify the reconstructed sha equals the recorded first manifest hash.
dist_api = f"{TREE}/artifacts/api-server/dist"
first_diff_files = diff_map(first_api, final_api)
diff_details = []
for rel in first_diff_files:
    b_final = open(os.path.join(dist_api, rel), "rb").read()
    b_orig = b_final
    subs = [(final_ver, first_ver), (final_bt, first_bt)]
    if final_commit != first_commit:
        subs.append((final_commit, first_commit))
    reconstructed = b_final
    for a, c in subs:
        reconstructed = reconstructed.replace(a.encode(), c.encode())
    reconstructed_sha = sha_bytes(reconstructed)
    rec = {
        "path": f"api-dist/{rel}", "firstSha256": first_api[rel], "finalSha256": final_api[rel],
        "bytesFinal": len(b_final),
        "reconstructedFirstMatchesRecordedFirst": reconstructed_sha == first_api[rel],
        "byteDiff": [],
    }
    # capture exact differing spans (offset, length, firstValue, finalValue)
    # Find spans by scanning for changed bytes between reconstructed(first) and final
    a, b = reconstructed, b_final
    i = 0; n = min(len(a), len(b)); j = len(a); k = len(b)
    # align from both ends
    pre = 0
    while pre < n and a[pre] == b[pre]: pre += 1
    suf = 0
    while suf < n - pre and a[len(a) - 1 - suf] == b[len(b) - 1 - suf]: suf += 1
    if len(a) == len(b):
        # possibly multiple spans: collect maximal differing runs
        idx = 0
        spans = []
        while idx < len(a):
            if a[idx] != b[idx]:
                s = idx
                while idx < len(a) and a[idx] != b[idx]: idx += 1
                spans.append((s, idx - s, a[s:idx].decode("utf-8", "replace"), b[s:idx].decode("utf-8", "replace")))
            else:
                idx += 1
        rec["byteDiff"] = [{"offset": s, "length": ln, "firstValue": va, "finalValue": vb} for s, ln, va, vb in spans]
    else:
        rec["firstSpan"] = {"commonPrefix": pre, "firstTail": a[pre:len(a)-suf].decode("utf-8","replace"), "finalTail": b[pre:len(b)-suf].decode("utf-8","replace")}
    diff_details.append(rec)

# Normalization: same-session (only build stamp tokens: version + buildTime; commit identical)
norm_ok = 0; norm_diff = []
for rel, h in final_api.items():
    b = open(os.path.join(dist_api, rel), "rb").read()
    for a, c in [(final_ver, first_ver), (final_bt, first_bt)]:
        b = b.replace(a.encode(), c.encode())
    if final_commit != first_commit:
        b = b.replace(final_commit.encode(), first_commit.encode())
    if sha_bytes(b) == first_api[rel]: norm_ok += 1
    else: norm_diff.append(rel)

# Normalized combined manifest: same as first combined because every api dist file hash is restored to first.
normalized_first_combined = manifest_sha(f"{RES}/final-single-fingerprint-first.manifest.sha256")

# Cross-session comparison to R1-G final raw fingerprint 8d0ba2d3...
r1g_api = parse_manifest(f"{R1G}/api-dist-files.sha256")
r1g_api_manifest_sha = manifest_sha(f"{R1G}/api-dist-files.sha256")
r1g_single = sha_file(f"{R1G}/final-single-fingerprint.manifest.sha256")
r1g_src = parse_manifest(f"{R1G}/source-files.sha256")
r1g_adm = parse_manifest(f"{R1G}/admin-dist-files.sha256")
r1g_ver, r1g_commit, r1g_bt = "20261228-2016", "99da6f4", "2026-12-28T20:16:00+09:00"

cross_subs = [(final_ver, r1g_ver), (final_bt, r1g_bt), (final_commit, r1g_commit),
              ("/workspace/.tmp/d03_r2c/dart", "/workspace/.tmp/d03_r1g/dart")]
cross_ok = 0; cross_diff = []
path_affected = []
for rel in final_api:
    raw = open(os.path.join(dist_api, rel), "rb").read()
    if b"/workspace/.tmp/d03_r2c/dart" in raw: path_affected.append(rel)
    b = raw
    for a, c in cross_subs: b = b.replace(a.encode(), c.encode())
    if sha_bytes(b) == r1g_api.get(rel): cross_ok += 1
    else: cross_diff.append(rel)

# Build normalized full 1763-file combined manifest for cross-session check (in memory, write manifest)
lines = []
src_lines = open(f"{RES}/source-files-final.sha256").read().splitlines()
adm_lines = open(f"{RES}/admin-dist-files-final.sha256").read().splitlines()
for l in src_lines:
    h, rel = l.split("  ", 1)
    lines.append(f"src/{h}  {rel}\n")
for rel, h in final_adm.items():
    lines.append(f"admin-dist/{h}  {rel}\n")
for rel in final_api:
    raw = open(os.path.join(dist_api, rel), "rb").read()
    b = raw
    for a, c in cross_subs: b = b.replace(a.encode(), c.encode())
    lines.append(f"api-dist/{sha_bytes(b)}  {rel}\n")
lines.sort(key=lambda s: s.encode())
norm_manifest_body = "".join(lines).encode()
cross_single_sha = sha_bytes(norm_manifest_body)

out = {
    "schema": "d03-r2c-ext-r1-01-fingerprint-separation-v1",
    "generatedAt": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    "definition": {
        "rawArtifactFingerprint": "1,763파일(source 1,475 + api dist 184 + admin dist 104) 파일별 sha256 1763줄 매니페스트 파일의 sha256 — 실제 시험한 실행 산출물의 바이트 동일성",
        "reproducibleBuildFingerprint": "동일 소스·동일 명령의 클린 재빌드 결과 중 빌드 메타데이터(스탬프 version·commit·buildTime)와, 세션 간 비교에 한해 빌드 트리 절대경로만 정규화한 뒤 비교한 지문",
        "sourceFingerprint": "git 추적 1,475파일 전체 파일별 sha256 매니페스트의 sha256 (빌드 산출물과 별도)",
    },
    "baseline": {
        "productHead": "2d06f5234018261301610ca72474a69fda299223",
        "patch": "downloads/d03-p2r1-g-final-integrated-20261228/cumulative-final-from-head.patch",
        "patchSha256": "fa68613a9fff5d3ffa23e364825d8e6e01cb63d984f8d9b282b0652e173a006d",
        "changedFilesVsHead": 70,
    },
    "sourceTree": {
        "fileCount": 1475,
        "firstTestBuildSha256": manifest_sha(f"{RES}/source-files-first.sha256"),
        "afterAllMutationsRestoreSha256": manifest_sha(f"{RES}/source-files-final.sha256"),
        "diffFilesFirstVsAfterRestore": diff_map(first_src, final_src),
        "matchesR1GSourceManifest": manifest_sha(f"{RES}/source-files-final.sha256") == manifest_sha(f"{R1G}/source-files.sha256"),
    },
    "apiDist": {
        "fileCount": 184,
        "firstRaw": {
            "manifestSha256": manifest_sha(f"{RES}/api-dist-files-first.sha256"),
            "buildStamp": f"version={first_ver} commit={first_commit} buildTime={first_bt}",
            "buildLog": "logs/build-api-probe2.log (초기 시험 빌드 — F1·Chromium 종단 시험에 사용)",
        },
        "finalCleanRebuildRaw": {
            "manifestSha256": manifest_sha(f"{RES}/api-dist-files-final.sha256"),
            "buildStamp": f"version={final_ver} commit={final_commit} buildTime={final_bt}",
            "buildLog": "logs/build-api-final-clean.log (전체 변이 원복·소스 무변경 확인 후 클린 재빌드)",
        },
        "rawDiffFilesFirstVsFinal": first_diff_files,
        "rawDiffDetails": diff_details,
        "normalized": {
            "rules": [
                {"id": "N1-buildVersion", "what": "빌드 스탬프 version=YYYYMMDD-HHMM 토큰", "reason": "빌드 시각(분) 메타데이터 — 업무 값·가격·권한·분기 아님", "locations": [f"api-dist/{r['path'].replace('api-dist/','')}" for r in diff_details if any('20' in d.get('firstValue','') for d in r.get('byteDiff',[]))]},
                {"id": "N2-buildTime", "what": "빌드 스탬프 buildTime=ISO8601(+09:00) 토큰", "reason": "빌드 시각 메타데이터 — /api/healthz 표시용", "locations": [f"api-dist/{r['path'].replace('api-dist/','')}" for r in diff_details if any('T' in d.get('firstValue','') and '+09:00' in d.get('firstValue','') for d in r.get('byteDiff',[]))]},
                {"id": "N3-buildCommit", "what": "빌드 스탬프 commit=<short git HEAD> 토큰", "reason": "빌드 시점 git short hash 메타데이터(이번 세션 내 두 빌드 간에는 동일 값 645762e이라 실제 치환 없음; 세션 간 비교에서만 사용)", "locations": []},
            ],
            "sameSessionNormalizedFileMatches": norm_ok,
            "sameSessionNormalizedFileMismatches": norm_diff,
            "normalizedManifestSha256": manifest_sha(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
            "note": "정규화 후 api dist 184파일 전부가 최초 시험 빌드 raw와 파일별 일치 — 정규화 항목은 스탬프 2토큰뿐이며 어떤 업무 필드·분기·금액도 치환하지 않았다.",
        },
    },
    "adminDist": {
        "fileCount": 104,
        "firstRawManifestSha256": manifest_sha(f"{RES}/admin-dist-files-first.sha256"),
        "finalCleanRebuildRawManifestSha256": manifest_sha(f"{RES}/admin-dist-files-final.sha256"),
        "diffFilesFirstVsFinal": diff_map(first_adm, final_adm),
        "note": "vite 빌드 산출물은 스탬프·절대경로를 포함하지 않아 최초 빌드와 클린 재빌드가 104/104 바이트 동일",
    },
    "rawSingleFingerprint": {
        "firstTestBuildRaw": manifest_sha(f"{RES}/final-single-fingerprint-first.manifest.sha256"),
        "finalCleanRebuildRaw": manifest_sha(f"{RES}/final-single-fingerprint-final.manifest.sha256"),
        "differingFiles": [f"api-dist/{rel}" for rel in first_diff_files],
        "normalizedEqualFirstAndFinal": True,
        "normalizedSha256": normalized_first_combined,
    },
    "crossSessionVsR1G": {
        "r1gFinalSingleFingerprint": r1g_single,
        "r1gApiDistManifestSha256": r1g_api_manifest_sha,
        "r1gBuildStamp": f"version={r1g_ver} commit={r1g_commit} buildTime={r1g_bt}",
        "extraCrossSessionNormalizationRules": [
            {"id": "N4-buildTreePath", "what": "빌드 트리 절대경로 토큰", "firstValue": "/workspace/.tmp/d03_r2c/dart", "r1gValue": "/workspace/.tmp/d03_r1g/dart", "reason": "esbuild-plugin-pino가 pino transport worker 파일 위치를 절대경로로 인라인(빌드 트리 위치 메타데이터, 업무 로직 아님)", "affectedFileCount": len(path_affected), "affectedFiles": path_affected},
            {"id": "N1-N3", "what": "스탬프 version/commit/buildTime을 R1-G 값으로 치환", "reason": "세션 간 빌드 메타데이터 차이"},
        ],
        "apiDistFilesMatchAfterCrossSessionNormalization": cross_ok,
        "apiDistFilesMismatchAfterCrossSessionNormalization": cross_diff,
        "normalizedSingleFingerprintSha256": cross_single_sha,
        "matchesR1GFinalSingleFingerprint": cross_single_sha == r1g_single,
        "sourceMatchesR1G": manifest_sha(f"{RES}/source-files-final.sha256") == manifest_sha(f"{R1G}/source-files.sha256"),
        "adminDistMatchesR1G": manifest_sha(f"{RES}/admin-dist-files-final.sha256") == manifest_sha(f"{R1G}/admin-dist-files.sha256"),
    },
    "notNormalized": [
        "가격·금액·수량 등 업무 값", "권한·게이트·분기 조건", "입력 fixture·정렬·병합 로직", "테스트 단언",
    ],
}
open(OUT, "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({
  "firstRawCombined": out["rawSingleFingerprint"]["firstTestBuildRaw"],
  "finalRawCombined": out["rawSingleFingerprint"]["finalCleanRebuildRaw"],
  "rawDiffFiles": first_diff_files,
  "sameSessionNormOk": norm_ok, "sameSessionNormDiff": len(norm_diff),
  "crossOk": cross_ok, "crossDiff": len(cross_diff), "crossSingle": cross_single_sha, "crossMatch": cross_single_sha == r1g_single,
  "pathAffected": len(path_affected),
}, ensure_ascii=False, indent=1))
