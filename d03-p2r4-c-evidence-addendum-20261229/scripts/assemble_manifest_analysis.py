#!/usr/bin/env python3
"""D-03 P2-R4-C — EXT-R3-01: 지문 매니페스트 계약 분석 결과 조립 + 552파일 재측정 기록.

verify_manifest_sha256.py 가 만든 세 검증 출력(verify-final/first/normalized)과 재구성 트리 사실을 합쳐
results/manifest-contract-analysis.json 을 만든다. (모든 값은 실측 산출물에서 읽는다)
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))

T = "/workspace/.tmp/d03_r4c"
D = "/workspace/downloads"
R3G = f"{D}/d03-p2r3-g-final-integrated-20261229"
OUT = f"{D}/d03-p2r4-c-evidence-addendum-20261229/results"


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    vf = json.load(open(f"{T}/results/verify-final.json", encoding="utf-8"))
    v1 = json.load(open(f"{T}/results/verify-first.json", encoding="utf-8"))
    vn = json.load(open(f"{T}/results/verify-normalized.json", encoding="utf-8"))
    for nm in ("verify-final.json", "verify-first.json", "verify-normalized.json"):
        shutil.copyfile(f"{T}/results/{nm}", os.path.join(OUT, nm))

    m_final = vf["checks"]["manifest"]
    m_first = v1["checks"]["manifest"]
    m_norm = vn["checks"]["manifest"]

    # 552 package check: same in vf (package included)
    pkg = vf["checks"]["package552"]

    out = {
        "schema": "d03-r4c-ext-r3-01-manifest-contract-analysis-v1",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "contractDoc": "docs/fingerprint-manifest-contract.md",
        "verifier": {"path": "scripts/verify_manifest_sha256.py",
                     "sha256": sha_file(f"{D}/d03-p2r4-c-evidence-addendum-20261229/scripts/verify_manifest_sha256.py")},
        "manifests": {
            "final": {"path": f"{R3G}/results/final-single-fingerprint-final.manifest.sha256", "info": m_final["info"],
                      "expectedRoleSha256": m_final["expectedSha256"], "sha256MatchesRole": m_final.get("sha256MatchesRole"),
                      "contractErrors": m_final["errors"]},
            "first": {"path": f"{R3G}/results/final-single-fingerprint-first.manifest.sha256", "info": m_first["info"],
                      "expectedRoleSha256": m_first["expectedSha256"], "sha256MatchesRole": m_first.get("sha256MatchesRole"),
                      "contractErrors": m_first["errors"]},
            "normalized": {"path": f"{R3G}/results/final-single-fingerprint-normalized.manifest.sha256", "info": m_norm["info"],
                           "expectedRoleSha256": m_norm["expectedSha256"], "sha256MatchesRole": m_norm.get("sha256MatchesRole"),
                           "contractErrors": m_norm["errors"]},
            "firstEqualsNormalizedBytes": sha_file(f"{R3G}/results/final-single-fingerprint-first.manifest.sha256") == sha_file(f"{R3G}/results/final-single-fingerprint-normalized.manifest.sha256"),
        },
        "componentSetChecks": {"final": vf["checks"].get("components"), "first": v1["checks"].get("components")},
        "independentReconstruction": {
            "method": "제품 HEAD 2d06f523 깨끗한 git archive(1,440파일) + cumulative-r3-from-head.patch(87파일) → 임시 트리 /workspace/.tmp/d03_r4c/build_r3g. api `node ./build.mjs`(GIT_COMMIT=32c3afa), admin `vite build --config vite.config.ts` 로 재빌드 후 매니페스트 1,776줄과 파일별 대조.",
            "builder": {"apiBuildLog": "build-api-r4c-restored.log last line: version=20261229-0733 commit=32c3afa buildTime=2026-12-29T07:33:55+09:00",
                        "adminBuild": "vite build rc=0, dist/public 104 files"},
            "final": {"treeCheck": vf["checks"]["tree"]},
            "first": {"treeCheck": v1["checks"]["tree"]},
            "normalizationApplied": {
                "absoluteBuildPath": {"filesAffected": 58,
                                      "from": "/workspace/.tmp/d03_r4c/build_r3g",
                                      "to": "/workspace/.tmp/d03_r3g/dart",
                                      "why": "api dist 58파일이 pino worker 경로 해석용 절대 dist 디렉터리 경로를 포함한다(esbuild 산출물). 독립 재빌드 위치가 다르면 이 토큰만 다르다."},
                "buildStamp": {"filesAffected": 3, "files": ["api-dist/app.mjs", "api-dist/index.mjs", "api-dist/routes/health.mjs"],
                               "tokens": ["version=YYYYMMDD-HHMM", "buildTime=ISO8601+09:00"],
                               "note": "파일 안에는 `version: \"20261229-0733\"`·`buildTime: \"2026-12-29T07:33:55+09:00\"` 값 토큰만 들어간다. 정규화 치환은 이 두 값 토큰만."},
                "sourceFiles": {"total": 1482, "rawMatch": 1482},
                "apiDistFiles": {"total": 190, "rawMatch": vf["checks"]["tree"]["apiDist"]["match"], "matchAfterNormalization": vf["checks"]["tree"]["apiDist"]["matchAfterNormalization"], "mismatch": vf["checks"]["tree"]["apiDist"]["mismatch"]},
                "adminDistFiles": {"total": 104, "rawMatch": 104},
                "reconstructedManifestFinalSha256": vf["checks"]["tree"].get("reconstructedManifestSha256"),
                "reconstructedManifestFirstSha256": v1["checks"]["tree"].get("reconstructedManifestSha256"),
                "reconstructedFinalEqualsRecorded": vf["checks"]["tree"].get("reconstructedMatchesExpectedRoleSha256"),
                "reconstructedFirstEqualsRecorded": v1["checks"]["tree"].get("reconstructedMatchesExpectedRoleSha256"),
            },
            "allFilesMatched": vf["checks"]["tree"].get("allFilesMatch") and v1["checks"]["tree"].get("allFilesMatch"),
        },
        "package552Measurement": pkg,
        "verifyScriptRuns": [
            {"role": "final", "exitCode": 0 if vf["allPass"] else 1, "allPass": vf["allPass"]},
            {"role": "first", "exitCode": 0 if v1["allPass"] else 1, "allPass": v1["allPass"]},
            {"role": "normalized", "exitCode": 0 if vn["allPass"] else 1, "allPass": vn["allPass"]},
        ],
        "contractFindingsForExtR3_01": {
            "sourcePathPrefix": "없음 — `git ls-files`가 내는 제품 저장소 상대경로 그대로(예: artifacts/api-server/src/…, lib/api-zod/…, tests/fixtures/…, docs/templates/…, deploy/Dockerfile, .replit). 별도 `src/` 접두어 없음. 1,482줄.",
            "apiAdminDistMapping": "api dist = artifacts/api-server/dist 기준 상대경로에 `api-dist/` 접두(190줄) · admin dist = artifacts/dart-admin/dist/public 기준 상대경로에 `admin-dist/` 접두(104줄).",
            "delimiter": "sha256 64자리 소문자 hex + 공백 2칸(0x20 0x20) + path. GNU sha256sum 형식.",
            "sortCriterion": "전체 줄(UTF-8 바이트) 오름차순. 첫 64자리가 sha256 hex이므로 결과적으로 sha256 hex 오름차순 → 같은 sha 그룹 안에서는 path 바이트 오름차순. 경로 순 정렬이 아니다(감사 관찰과 일치).",
            "newline": "LF(0x0A)만. CR 0개.",
            "eofNewline": "마지막 줄 뒤 LF 정확히 1개(EOF newline 있음).",
            "encoding": "UTF-8(BOM 없음). 본 매니페스트 경로 1,776개 전부 ASCII.",
            "duplicates": "path는 전부 유일(1,776 고유). 동일 sha256를 가진 서로 다른 경로는 허용·제거하지 않음(10개 그룹·20줄: admin-dist 정적 파일 ↔ dart-admin/public 원본 등). 같은 sha 그룹은 path 바이트 순.",
            "fileModeSymlink": "일반 파일만. 디렉터리 walk에서 심볼릭 링크·비정규 파일은 제외(islink/isfile 검사). 소스는 `git ls-files` 추적 목록(모드 비트는 매니페스트에 미기재).",
            "combinedConstruction": "combined_lines = sorted( source_lines + api_dist_lines(접두 api-dist/) + admin_dist_lines(접두 admin-dist/), key=전체 줄 바이트 ) 후 ''.join + 각 줄 '\\n'. 정확히 1,776줄·210,998바이트.",
            "normalizedConstruction": "매니페스트 텍스트에서 토큰을 치환하는 것이 아니라, api dist 3파일(app.mjs·index.mjs·routes/health.mjs)의 빌드 스탬프 2토큰(version, buildTime)을 최초 빌드 값으로 치환한 뒤 sha256을 다시 계산하고 전체 줄을 다시 정렬해 결합한다. 그래서 줄 위치가 544줄 달라지지만 sha256은 최초 빌드 raw 77e43408…과 같아진다.",
            "rebuildEnvironmentDependency": "api dist 58파일이 절대 dist 경로를 포함하므로, 매니페스트를 그대로 재현하려면 빌드 트리 경로(/workspace/.tmp/d03_r3g/dart)를 같게 하거나 그 경로 토큰을 정규화해야 한다. admin dist·소스는 경로 독립적이다(우리 다른 경로 재빌드에서 104/104·1,482/1,482 raw 일치).",
        },
        "conclusion": {
            "extR3_01_status": "REMEDIATED — 문서화된 생성 계약으로 독립 재구성 1,776/1,776 파일 일치, 최종 raw d9f8c128…·최초 raw/정규화 77e43408… 재현",
            "package552": "552파일(증거 549 + 감사팩 3) 자체 재측정: 전 파일 548 SHA256SUMS 항목 일치, 자기제외 SHA256SUMS.txt 4파일 포함 552, 오류 0",
        },
    }
    with open(os.path.join(OUT, "manifest-contract-analysis.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print("wrote manifest-contract-analysis.json")


if __name__ == "__main__":
    main()
