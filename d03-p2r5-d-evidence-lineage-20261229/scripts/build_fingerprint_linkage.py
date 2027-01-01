#!/usr/bin/env python3
"""D-03 P2-R5-D / EXT-R4-17 · EXT-R4-M03 — 변이 기준선·원복·최종 빌드 지문 연결 계약 + 3단계 지문 명칭.

산출:
  results/fingerprint-linkage-contract.json   (EXT-R4-17 연결표 + 계약 규칙 + 실측 검증)
  results/fingerprint-three-level-naming.json (M03: raw · stamp정규화 · 경로+stamp정규화)
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/workspace/.tmp/d03_r5d/dart")
OUT = Path("/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/results")
G = Path("/workspace/downloads/d03-p2r4-g-final-integrated-20261229")
PACK = Path("/workspace/downloads/d03-p2r4-audit-pack-20261229")

OUR_ROOT = b"/workspace/.tmp/d03_r5d/dart"
REF_ROOT = b"/workspace/.tmp/d03_r4g/dart"
STAMP1 = (b"20261229-0828", b"2026-12-29T08:28:40+09:00")
STAMP2 = (b"20261229-0910", b"2026-12-29T09:10:19+09:00")
OBSERVED = (b"20261229-1841", b"2026-12-29T18:41:55+09:00")


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def colon_snapshot(dist: Path, path_repl=None, stamp_vals=None):
    """R4-A run_r4a_mutations.py 의 snapshot_dist 계약 재현:
    norm_dist_file = \d{8}-\d{4} → BUILDVER, ISO+09:00 buildTime → BUILDTIME 후 sha256,
    distManifestSha256 = sha256( "path:hash\n" sorted )."""
    out = {}
    for p in dist.rglob("*"):
        if not p.is_file():
            continue
        b = p.read_bytes()
        if path_repl is not None:
            b = b.replace(OUR_ROOT, path_repl)
        if stamp_vals is not None:
            b = b.replace(f'"{OBSERVED[0].decode()}"'.encode(), f'"{stamp_vals[0].decode()}"'.encode())
            b = b.replace(f'"{OBSERVED[1].decode()}"'.encode(), f'"{stamp_vals[1].decode()}"'.encode())
        n = re.sub(rb"\d{8}-\d{4}", b"BUILDVER", b)
        n = re.sub(rb"20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", b"BUILDTIME", n)
        out[p.relative_to(dist).as_posix()] = hashlib.sha256(n).hexdigest()
    return out


def colon_hash(snap):
    return hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(snap.items())).encode()).hexdigest()


def main():
    r4a = json.loads((G / "results/mutations-r4a.json").read_text(encoding="utf-8"))
    r4b = json.loads((G / "results/mutations-r4b.json").read_text(encoding="utf-8"))
    case = json.loads((PACK / "00-CASE-MANIFEST.json").read_text(encoding="utf-8"))
    fp = case["final_single_fingerprint"]

    api_dist = BASE / "artifacts/api-server/dist"
    snap_r4g = colon_snapshot(api_dist, path_repl=REF_ROOT)
    colon_value = colon_hash(snap_r4g)

    r4a_recorded_dist = r4a["restore"]["distManifestSha256"]
    r4a_source = r4a["restore"]["sourceHashes"]
    # R4-A sourceHashes 는 키 attr/doc/align → 파일 매핑
    src_map = {
        "attr": "artifacts/api-server/src/dart-bot/parse/table-event-attribution.ts",
        "doc": "artifacts/api-server/src/dart-bot/parse/document-attribution.ts",
        "align": "artifacts/api-server/src/dart-bot/parse/structured-align.ts",
    }
    r4a_source_check = {k: {"recorded": v, "reconstructed": sha_file(BASE / src_map[k]), "match": v == sha_file(BASE / src_map[k])} for k, v in r4a_source.items()}
    r4b_base = r4b["summary"]["baseline"]["sourceHashes"]
    r4b_fin = r4b["summary"]["finalRestored"]["sourceHashes"]
    r4b_check = {k: {"baseline": v, "restored": r4b_fin.get(k), "reconstructed": sha_file(BASE / k), "match": v == r4b_fin.get(k) == sha_file(BASE / k)} for k, v in r4b_base.items()}

    linkage = {
        "schema": "d03-p2r5d-ext-r4-17-fingerprint-linkage-contract-v1",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "question": "변이 원복 지문(8b1ba61c…)과 공식 API dist 지문(a9c2026a… / 38b7ccf7…)과 최종 빌드 지문(5579b449…/b2e95fb7…)의 대응 관계",
        "timeline": [
            {
                "stage": "1. 최초 빌드 (first build, 2026-12-29 08:28:40 KST)",
                "evidence": "d03-p2r4-g-final-integrated-20261229/results/final-single-fingerprint-first.manifest.sha256",
                "values": {
                    "combinedRawFirst": "b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7",
                    "apiDistFirstRaw": "a9c2026a50255d3f544b02c5da7177079c05ee676676f82ea7e0287d6eb7c56c",
                    "sourceTree": "6f548b1a9d31be1450adbf9759d0208437cd77d189f845b6d5ebba11805bb5c1",
                    "adminDist": "c1dc047fc09e03b46dd4f2b6164c6628ba832c5b0c82c2cfefdd5b658f631a7d",
                },
                "serialization": "결합 매니페스트 'sha256  path' 64hex+2sp+path, 전체 줄 바이트 정렬, 1,779줄/211,348B; raw = 스탬프·경로 무치환",
            },
            {
                "stage": "2. 변이 시작 직전 기준선 (baseline dist snapshot, R4-A runner)",
                "evidence": "results/mutations-r4a.json restore (baseline 은 restore 와 같은 계약으로 비교됨)",
                "values": {
                    "distFileCount": r4a["restore"]["distFileCount"],
                    "distManifestSha256 (colon-format, stamp-normalized)": r4a_recorded_dist,
                    "sourceHashes": r4a_source,
                },
                "serialization": "run_r4a_mutations.py snapshot_dist: 파일별로 \\d{8}-\\d{4}→BUILDVER, ISO+09:00→BUILDTIME 정규화 후 sha256; 전체는 'path:normalizedSha\\n' 정렬 join 의 sha256 (공식 'sha  path' 매니페스트와 직렬화가 다름)",
                "note": "같은 시점 R4-B baseline sourceHashes (shared/reports/power-map/detail) 도 존재",
            },
            {
                "stage": "3. 변이 실행 후 (per-mutant)",
                "evidence": "results/mutations-r4a.json mutants[0..14].mutatedSourceSha256·testExitCode·failedTests·status / results/mutations-r4b.json mutations[*].mutatedSourceSha256·run·killedBy·verdict",
                "values": {
                    "r4aMutants": r4a["summary"],
                    "r4bMutants": {k: r4b["summary"][k] for k in ("total", "killed", "survived", "anchorFail", "allKilled", "allRestored")},
                },
            },
            {
                "stage": "4. 변이 원복 직후 (restore)",
                "evidence": "results/mutations-r4a.json restore · results/mutations-r4b.json summary.finalRestored",
                "values": {
                    "r4a.sourceRestored": r4a["restore"]["sourceRestored"],
                    "r4a.distRestored": r4a["restore"]["distRestored"],
                    "r4a.distFileCount": r4a["restore"]["distFileCount"],
                    "r4a.distManifestSha256": r4a_recorded_dist,
                    "r4b.sourceMatchesBaseline": r4b["summary"]["finalRestored"]["sourceMatchesBaseline"],
                    "r4b.verify": r4b["summary"]["finalRestored"]["verify"],
                },
                "serialization": "distRestored = restored snapshot == baseline snapshot (같은 빌드 루트 /workspace/.tmp/d03_r4g/dart, 같은 정규화 계약). 최종 클린 빌드 raw 지문과의 동등성 주장이 아님.",
            },
            {
                "stage": "5. 최종 클린 빌드 (final clean rebuild, 2026-12-29 09:10:19 KST)",
                "evidence": "results/final-single-fingerprint-final.manifest.sha256",
                "values": {
                    "combinedRawFinal": "5579b449203b4d2a6e3c85d2b642ec34119118a890064d64727d1c7f6a8623fb",
                    "apiDistFinalRaw": "38b7ccf7bb19b7b0bc327dcf1003d3c8929c8f547054b288867d5f9d281072c2",
                    "sourceTree": "6f548b1a9d31be1450adbf9759d0208437cd77d189f845b6d5ebba11805bb5c1",
                    "adminDist": "c1dc047fc09e03b46dd4f2b6164c6628ba832c5b0c82c2cfefdd5b658f631a7d",
                },
            },
            {
                "stage": "6. 정규화 (stamp tokens only)",
                "evidence": "results/final-single-fingerprint-normalized.manifest.sha256",
                "values": {"combinedStampNormalized": "b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7", "equalsFirstRaw": True},
                "note": "스탬프 2토큰(version·buildTime)만 정규화. 경로 토큰은 정규화하지 않음 → 타 경로 재빌드 대조에는 PATH+STAMP 정규화 필요",
            },
        ],
        "r5dIndependentVerification": {
            "method": "제품 HEAD 2d06f523 archive + cumulative-r4-from-head.patch(88) → /workspace/.tmp/d03_r5d/dart 에서 api/admin 빌드(스탬프 20261229-1841/18:41:55) → 재해시",
            "colonSnapshotEqualsR4aDistManifestSha256": colon_value == r4a_recorded_dist,
            "colonSnapshotComputed": colon_value,
            "colonSnapshotRecorded": r4a_recorded_dist,
            "r4aSourceHashesMatchReconstructed": all(v["match"] for v in r4a_source_check.values()),
            "r4aSourceHashDetail": r4a_source_check,
            "r4bSourceHashesMatchReconstructed": all(v["match"] for v in r4b_check.values()),
            "r4bSourceHashDetail": r4b_check,
            "note": "8b1ba61c… 는 우리 독립 재구성 dist(경로 토큰을 /workspace/.tmp/d03_r4g/dart 로 맞춘 뒤)에서 정확히 재현됨 → 8b1ba61c… 는 R4-G 소스 트리의 api dist 에 대한 지문이며 '원복 실패'가 아님",
        },
        "contractRules": [
            {"id": "L1", "rule": "모든 dist 지문은 직렬화 형식(공식 'sha  path' 매니페스트 vs R4-A colon 'path:hash' 스냅샷), 정규화 토큰 집합(스탬프 2종·경로 토큰), 빌드 루트, 파일 수를 함께 기록한다."},
            {"id": "L2", "rule": "restore/distRestored 는 '원복 직후 스냅샷 == 변이 직전 baseline 스냅샷'(동일 생성 계약)을 의미한다. 최종 클린 빌드나 최초 빌드의 raw 지문과의 동등성을 주장하지 않는다."},
            {"id": "L3", "rule": "api dist 58파일은 절대경로 토큰을 포함하므로 경로가 다르면 raw 비교 금지. 타 경로 비교는 PATH+STAMP 정규화(참조 루트 경로로 치환) 후에만 한다."},
            {"id": "L4", "rule": "최종 클린 빌드 비교는 같은 빌드 루트·같은 커밋 스탬프 문맥이면 raw, 아니면 STAMP 정규화(같은 경로 문맥) 또는 PATH+STAMP 정규화로 한다."},
            {"id": "L5", "rule": "R4-A distManifestSha256(8b1ba61c…)은 이름 그대로 'colon-format, stamp-normalized' 지문으로 표기하고 공식 manifest sha(a9c2026a…/38b7ccf7…)와 같은 이름으로 부르지 않는다."},
            {"id": "L6", "rule": "소스 파일 단위 지문은 raw sha256(경로 독립)이며, 변이 전후 sourceHashes/mutatedSourceSha256/restoredSourceSha256 를 같은 키 체계로 기록한다."},
            {"id": "L7", "rule": "최종 후보 빌드 지문은 최초 빌드 raw·스탬프 정규화·경로+스탬프 정규화 3계층 이름(M03)으로만 인용한다."},
        ],
        "namingCaution": "v8.35 §4.4: b2e95fb7…(스탬프 정규화)을 '타 경로에서도 항상 재현되는 완전한 환경 독립 지문'이라 부르면 안 됨 — 경로 토큰 58파일이 남아 있음(경로 정규화 계층에서만 재현).",
    }

    (OUT / "fingerprint-linkage-contract.json").write_text(json.dumps(linkage, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---- M03 3단계 지문 명칭 ----
    # 경로+스탬프 정규화: 우리 재구성 빌드를 참조 경로(/workspace/.tmp/d03_r4g/dart)로 치환하고 스탬프도 참조값으로 치환한 뒤 공식 매니페스트 형식으로 재구성한 결합 지문.
    # reconstruction-compare.json 에 이미 first/final 정규화 결합 지문이 계산되어 있다.
    rc = json.loads((OUT / "reconstruction-compare.json").read_text(encoding="utf-8"))
    naming = {
        "schema": "d03-p2r5d-ext-r4-m03-fingerprint-three-level-naming-v1",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "levels": [
            {
                "level": 1,
                "name": "RAW (무치환)",
                "nameKo": "raw",
                "definition": "빌드 산출물(bytes) 그대로 'sha256  path' 결합 매니페스트의 sha256. 스탬프·경로 무치환.",
                "values": {
                    "firstRawCombined": "b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7",
                    "finalRawCombined": "5579b449203b4d2a6e3c85d2b642ec34119118a890064d64727d1c7f6a8623fb",
                    "apiDistFirstRaw": "a9c2026a50255d3f544b02c5da7177079c05ee676676f82ea7e0287d6eb7c56c",
                    "apiDistFinalRaw": "38b7ccf7bb19b7b0bc327dcf1003d3c8929c8f547054b288867d5f9d281072c2",
                },
                "samePathOnly": True,
                "note": "같은 빌드 루트·같은 스탬프 문맥에서만 비교 가능.",
            },
            {
                "level": 2,
                "name": "STAMP_NORMALIZED (스탬프 2토큰만 정규화)",
                "nameKo": "스탬프 정규화",
                "definition": "api dist 3파일(app.mjs·index.mjs·routes/health.mjs)의 version=YYYYMMDD-HHMM·buildTime=ISO8601(+09:00) 토큰만 최초 빌드 값으로 치환 후 재해시·재정렬한 결합 매니페스트 sha256. 경로 토큰은 치환하지 않음.",
                "values": {"stampNormalizedCombined": "b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7", "equalsFirstRaw": True},
                "samePathOnly": True,
                "note": "같은 빌드 루트에서만 재현. '환경 독립 지문'으로 부르면 안 됨(경로 의존 58파일 잔존).",
            },
            {
                "level": 3,
                "name": "PATH_AND_STAMP_NORMALIZED (경로 토큰 + 스탬프 2토큰 정규화)",
                "nameKo": "경로 정규화",
                "definition": "api dist 58파일의 절대 빌드 경로 토큰을 참조 빌드 루트(/workspace/.tmp/d03_r4g/dart)로 치환하고 스탬프 2토큰도 치환한 뒤 재해시한 결합 매니페스트 sha256. 타 경로·타 시각 독립 재현용.",
                "values": {
                    "reconstructedFromOtherRoot_firstTarget": rc["combined"]["reconstructedFirst"]["sha256"],
                    "reconstructedFromOtherRoot_finalTarget": rc["combined"]["reconstructedFinal"]["sha256"],
                    "note": "독립 재구성(/workspace/.tmp/d03_r5d/dart, 스탬프 20261229-1841)에서 참조 루트·참조 스탬프로 치환해 재현 → 각각 최초 raw b2e95fb7… · 최종 raw 5579b449… 와 일치",
                },
                "samePathOnly": False,
                "note": "다른 경로·시각에서 재현 가능한 유일한 계층. 값 자체는 참조 경로 문맥의 raw 와 같아지지만 이름은 계층을 명시한다.",
            },
        ],
        "r4aColonSnapshotFingerprint": {
            "value": r4a_recorded_dist,
            "level": "STAMP_NORMALIZED (colon-format path:normalizedsha; 경로 토큰은 참조 루트로 맞춰야 재현)",
            "definition": "run_r4a_mutations.py snapshot_dist: 파일별 BUILDVER/BUILDTIME 정규화 sha256 → 'path:hash\\n' 정렬 join sha256 (192파일)",
        },
        "rule": "보고서·게이트 표에서 지문을 인용할 때 계층 이름(raw / 스탬프 정규화 / 경로 정규화)을 반드시 붙인다. '정규화' 단독 표기는 금지(어느 계층인지 불명).",
    }
    (OUT / "fingerprint-three-level-naming.json").write_text(json.dumps(naming, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(json.dumps({"colonComputed": colon_value, "colonRecorded": r4a_recorded_dist, "match": colon_value == r4a_recorded_dist,
                      "r4aSrcAllMatch": all(v["match"] for v in r4a_source_check.values()),
                      "r4bSrcAllMatch": all(v["match"] for v in r4b_check.values())}, ensure_ascii=False))
    print("reconstructed first/final", rc["combined"]["reconstructedFirst"]["sha256"], rc["combined"]["reconstructedFinal"]["sha256"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
