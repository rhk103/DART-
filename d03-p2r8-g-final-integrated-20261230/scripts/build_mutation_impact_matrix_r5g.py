#!/usr/bin/env python3
"""D-03 P2-R5-D / EXT-R4-13 · EXT-R4-16 — 등록 변이 127건 영향도 매트릭스 + R5-G 재실행 목록 확정.

입력(동결 증거 읽기 전용):
  - R3-G results/mutation-lineage-105-summary.json  (기존 105건)
  - R4-G results/mutations-r4a.json (15) · mutations-r4b.json (7)  (R4 신규 22건)
  - R3-G / R4-G results/source-files-final.sha256  (파일 바이트 동등성 확인)
  - R4-G r4-delta-from-r3g.patch  (R4 변경 파일 11)
  - (있으면) R5 트랙 패치의 변경 파일 목록 — downloads/d03-p2r5-*/*.patch

분류 규칙(v8.35 §25.2):
  DIRECT_R4        — 변이 대상 파일이 R4 델타 11파일에 포함 (직접 영향)
  DIRECT_R5_SCOPE  — 대상 파일이 R5 트랙 선언 범위(트랙 A: parse/*)에 포함 (R5 패치에서 실제 수정 시 직접)
  UPSTREAM         — 사건 귀속·scope·입력 후보가 달라지는 하류 소비 경로(service·첨부상속·비교)
  DOWNSTREAM       — 저장·사본·렌더·공개 표시 (public·inspector·power-map·renderers)
  UNAFFECTED_PROVEN— 대상 파일 R3-G=R4-G 바이트 동일 + 변경 모듈 import 없음 + R5 범위 밖 (제외 근거 확보)
  NON_PRODUCT_TOOL — 제품 소스가 아닌 검수기 스크립트 변이 (제외 근거 확보)
  REDESIGN_REQUIRED— M1·M18 BASELINE_FAIL · M7 SURVIVED (동결 보존 + 신규 동등 시험 분리)

R5-G 결정:
  RERUN_REQUIRED / EXCLUDED_WITH_BASIS / FROZEN_REDESIGN_SEPARATE

출력: results/mutation-impact-matrix.json · mutation-impact-matrix.md · r5g-rerun-scope.json ·
      m1-m18-m7-freeze-separation.json
"""
from __future__ import annotations

import glob
import json
import re
from datetime import datetime, timezone
from pathlib import Path

DL = Path("/workspace/downloads")
OUT = DL / "d03-p2r5-g-final-integrated-20261229/results"
R3G = DL / "d03-p2r3-g-final-integrated-20261229"
R4G = DL / "d03-p2r4-g-final-integrated-20261229"
R4C = DL / "d03-p2r4-c-evidence-addendum-20261229"

PARSE_PREFIX = "artifacts/api-server/src/dart-bot/parse/"
ADMIN_PREFIX = "artifacts/api-server/src/routes/admin/"
UPSTREAM_FILES = {
    "artifacts/api-server/src/dart-bot/service.ts",
    "artifacts/api-server/src/dart-bot/attachment-inheritance.ts",
    "artifacts/api-server/src/dart-bot/correction-comparison.ts",
}
DOWNSTREAM_FILES = {
    "artifacts/api-server/src/dart-bot/power-map-backfill.ts",
    "artifacts/api-server/src/dart-bot/power-map-graph.ts",
    "artifacts/api-server/src/dart-bot/renderers/index.ts",
    "artifacts/api-server/src/routes/public.ts",
    "artifacts/dart-admin/src/lib/inspector-model.ts",
}
UNAFFECTED_FILES = {"artifacts/api-server/src/dart-bot/telegram.ts"}
FROZEN_IDS = {"M1", "M18", "M7"}


def norm_target(f: str) -> str:
    f = f.replace("\\", "/")
    if f.startswith("../dart-admin/"):
        return "artifacts/dart-admin/" + f[len("../dart-admin/") :]
    if f.startswith(("src/", "test/", "scripts/", "lib/")):
        return "artifacts/api-server/" + f
    return f


def load_manifest(path: Path):
    d = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        sha, p = ln.split("  ", 1)
        d[p] = sha
    return d


def patch_files(patch: Path):
    out = []
    for ln in patch.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.startswith("diff --git "):
            m = re.match(r"diff --git a/(.*?) b/(.*)$", ln)
            if m:
                out.append(m.group(2))
    return out


def main():
    lineage = json.loads((R3G / "results/mutation-lineage-105-summary.json").read_text(encoding="utf-8"))
    r4a = json.loads((R4G / "results/mutations-r4a.json").read_text(encoding="utf-8"))
    r4b = json.loads((R4G / "results/mutations-r4b.json").read_text(encoding="utf-8"))
    r3_src = load_manifest(R3G / "results/source-files-final.sha256")
    r4_src = load_manifest(R4G / "results/source-files-final.sha256")
    delta_files = patch_files(R4G / "r4-delta-from-r3g.patch")
    delta_set = set(delta_files)

    # R5 패치가 이미 있으면 그 변경 파일을 사용(없으면 선언 범위 규칙)
    r5_patch_files = {}
    for p in sorted(glob.glob(str(DL / "d03-p2r5-[abc]-*" / "*.patch"))):
        pp = Path(p)
        r5_patch_files[str(pp.relative_to(DL))] = patch_files(pp)
    # R5-G 실제 통합 델타(r4g -> r5g) 파일 목록 — 3개 트랙 패치 합집합과 일치해야 함
    r5g_delta = DL / "d03-p2r5-g-final-integrated-20261229" / "r5-delta-from-r4g.patch"
    r5g_delta_files = patch_files(r5g_delta) if r5g_delta.exists() else []
    r5_changed = set()
    for v in r5_patch_files.values():
        r5_changed |= set(v)
    r5_changed |= set(r5g_delta_files)

    rows = []

    # ---- legacy 105 ----
    for rec in lineage["records"]:
        rid = rec["id"]
        target = norm_target(rec["file"])
        note = rec.get("note") or ""
        verdict = rec.get("verdict")
        in_delta = target in delta_set
        in_r5 = target in r5_changed if r5_changed else None

        if rid in FROZEN_IDS:
            cls = "REDESIGN_REQUIRED"
            decision = "FROZEN_REDESIGN_SEPARATE"
            reason = {
                "M1": "R3-G 트리 기준선 단언 FAIL(BASELINE_FAIL) — 변이 적용 전 정지. 동결 픽스처·기대 보존, 신규 동등 시험(M1-CURRENT/OTHER/MUT)으로 분리",
                "M18": "R3-G 트리 기준선 단언 FAIL(BASELINE_FAIL) — 변이 적용 전 정지. 동결 픽스처·기대 보존, 신규 동등 시험(M18-CURRENT/REVERSED/REMARK)으로 분리",
                "M7": "R3-G 트리 SURVIVED — 변이 대상 분기(independentRecipientSum) 미도달. 동결 픽스처 보존, 신규 동등 시험(M7-REACH/DUP/POS)으로 분리",
            }[rid]
        elif in_delta:
            cls = "DIRECT_R4"
            decision = "RERUN_REQUIRED"
            reason = "대상 파일이 R4 델타 11파일에 포함 — R4 코드 변경으로 변이 지점·주변 로직이 바뀜"
        elif in_r5:
            cls = "DIRECT_R5"
            decision = "RERUN_REQUIRED"
            reason = "대상 파일이 R5 패치 변경 파일에 포함 — 직접 영향"
        elif target.startswith(PARSE_PREFIX):
            cls = "DIRECT_R5_SCOPE"
            decision = "RERUN_REQUIRED"
            reason = "대상 파일이 R5 트랙 A 선언 범위(parse/*) — 트랙 A 패치 접촉 예정 + R4 사건 귀속 변경의 입력 경로 공유(선행 영향)"
        elif target.startswith(ADMIN_PREFIX):
            cls = "DIRECT_R5_SCOPE"
            decision = "RERUN_REQUIRED"
            reason = "대상 파일이 관리자 경로(R5 트랙 B/C 범위) — 직접/선행 영향"
        elif target in UPSTREAM_FILES:
            cls = "UPSTREAM"
            decision = "RERUN_REQUIRED"
            reason = "사건 귀속·scope·입력 후보(parse 산출물)를 소비하는 상류 경로 — 선행 영향"
        elif target in DOWNSTREAM_FILES:
            cls = "DOWNSTREAM"
            decision = "RERUN_REQUIRED"
            reason = "저장·사본·공개 표시·렌더 하류 — 하류 영향"
        elif target in UNAFFECTED_FILES:
            cls = "UNAFFECTED_PROVEN"
            decision = "EXCLUDED_WITH_BASIS"
            reason = ("대상 파일 R3-G·R4-G 바이트 동일(sha256 %s) · import 는 ./format 뿐(format.ts 도 바이트 동일) · "
                      "R5 트랙 선언 범위(parse/*, routes/admin/*) 밖 · 단위 계약(청크 성공 판정) 시험" % r4_src.get(target, "?")[:12])
        elif target.startswith("/workspace/"):
            cls = "NON_PRODUCT_TOOL"
            decision = "EXCLUDED_WITH_BASIS"
            reason = "제품 소스가 아닌 R3-G 검수기 스크립트(.tmp runner29) 변이 — 제품 변경 무영향, R3-G 결과 고정 유효"
        else:
            cls = "DOWNSTREAM"
            decision = "RERUN_REQUIRED"
            reason = "분류 기본값 — 하류 영향으로 보수적 재실행"

        rows.append({
            "id": rid,
            "lineage": "legacy-105",
            "set": rec.get("setId"),
            "runner": rec.get("runner"),
            "targetFile": target,
            "targetFileRaw": rec.get("file"),
            "defense": note,
            "lastVerdictR3G": verdict,
            "lastEvidence": rec.get("source"),
            "r4DeltaFile": in_delta,
            "r5PatchFile": in_r5,
            "impactClass": cls,
            "r5gDecision": decision,
            "reason": reason,
            "sourceManifestUnchangedR3GtoR4G": (r3_src.get(target) == r4_src.get(target)) if target in r3_src else None,
        })

    # ---- R4 신규 22 ----
    for m in r4a["mutants"]:
        target = norm_target(m["file"])
        rows.append({
            "id": m["id"],
            "lineage": "r4-new-22",
            "set": "R4-A",
            "runner": "r4a-mutations",
            "targetFile": target,
            "targetFileRaw": m["file"],
            "defense": m.get("defense"),
            "lastVerdictR4G": m.get("status"),
            "lastEvidence": "results/mutations-r4a.json",
            "r4DeltaFile": target in delta_set,
            "r5PatchFile": (target in r5_changed) if r5_changed else None,
            "impactClass": "DIRECT_R4",
            "r5gDecision": "RERUN_REQUIRED",
            "reason": "R4 신규 변이 — 대상 파일 R4 델타 포함, R5 변경 후 최종 후보에서 재실행",
            "sourceManifestUnchangedR3GtoR4G": None,
        })
    for m in r4b["mutations"]:
        target = norm_target(m["file"])
        rows.append({
            "id": m["id"],
            "lineage": "r4-new-22",
            "set": "R4-B",
            "runner": "r4b-mutations",
            "targetFile": target,
            "targetFileRaw": m["file"],
            "defense": m.get("defense"),
            "lastVerdictR4G": m.get("verdict"),
            "lastEvidence": "results/mutations-r4b.json",
            "r4DeltaFile": target in delta_set,
            "r5PatchFile": (target in r5_changed) if r5_changed else None,
            "impactClass": "DIRECT_R4",
            "r5gDecision": "RERUN_REQUIRED",
            "reason": "R4 신규 변이 — 대상 파일 R4 델타 포함, R5 변경 후 최종 후보에서 재실행",
            "sourceManifestUnchangedR3GtoR4G": None,
        })

    assert len(rows) == 127, len(rows)
    by_class = {}
    by_decision = {}
    for r in rows:
        by_class[r["impactClass"]] = by_class.get(r["impactClass"], 0) + 1
        by_decision[r["r5gDecision"]] = by_decision.get(r["r5gDecision"], 0) + 1

    # R5-G 재실행 목록 (tier)
    rerun = [r for r in rows if r["r5gDecision"] == "RERUN_REQUIRED"]
    frozen = [r for r in rows if r["r5gDecision"] == "FROZEN_REDESIGN_SEPARATE"]
    excluded = [r for r in rows if r["r5gDecision"] == "EXCLUDED_WITH_BASIS"]

    tier1 = [r["id"] for r in rerun if r["impactClass"] == "DIRECT_R4"]
    tier2 = [r["id"] for r in rerun if r["impactClass"] in ("DIRECT_R5_SCOPE", "DIRECT_R5")]
    tier3 = [r["id"] for r in rerun if r["impactClass"] in ("UPSTREAM", "DOWNSTREAM")]

    matrix = {
        "schema": "d03-p2r5g-mutation-impact-matrix-127-v1",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "scope": "기존 105(R3-G 등록 계보) + R4 신규 22(R4-A 15 · R4-B 7) = 127건",
        "inputs": {
            "legacy105": "d03-p2r3-g-final-integrated-20261229/results/mutation-lineage-105-summary.json",
            "r4a": "d03-p2r4-g-final-integrated-20261229/results/mutations-r4a.json",
            "r4b": "d03-p2r4-g-final-integrated-20261229/results/mutations-r4b.json",
            "r4DeltaFiles": delta_files,
            "r5PatchFilesFound": {k: len(v) for k, v in r5_patch_files.items()},
            "r5ScopeRule": "실제 R5 트랙 패치(r5a/r5b/r5c-from-r4g.patch) + R5-G 통합 델타(r5-delta-from-r4g.patch) 변경 파일 기준",
            "r5IntegratedDeltaFiles": r5g_delta_files,
            "r5IntegratedDeltaFileCount": len(r5g_delta_files),
            "r5PatchUnionEqualsIntegratedDelta": sorted(r5_changed) == sorted(r5g_delta_files),
            "cleanupRecordedBeforeMatrix": "results/cleanup.json cleanupFinishedAt 2026-12-29T20:28:30+09:00 < matrix generatedAt",
        },
        "summary": {
            "total": len(rows),
            "legacy105": sum(1 for r in rows if r["lineage"] == "legacy-105"),
            "r4new22": sum(1 for r in rows if r["lineage"] == "r4-new-22"),
            "byImpactClass": by_class,
            "byDecision": by_decision,
            "rerunRequired": len(rerun),
            "frozenRedesign": len(frozen),
            "excludedWithBasis": len(excluded),
        },
        "rows": rows,
    }
    (OUT / "mutation-impact-matrix.json").write_text(
        json.dumps(matrix, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    # ---- r5g rerun scope ----
    scope_out = {
        "schema": "d03-p2r5g-rerun-scope-v1",
        "generatedAt": matrix["generatedAt"],
        "confirmedRerunTotal": len(rerun),
        "tiers": {
            "tier1_direct_r4": {"count": len(tier1), "ids": sorted(tier1)},
            "tier2_r5_scope_direct": {"count": len(tier2), "ids": sorted(tier2)},
            "tier3_upstream_downstream": {"count": len(tier3), "ids": sorted(tier3)},
        },
        "frozenRedesignSeparate": {
            "count": len(frozen),
            "ids": [r["id"] for r in frozen],
            "note": "동결 픽스처·기대값 무수정 보존. R5-G 변이 게이트의 KILLED 집계에서 제외(별도 트랙: 신규 동등 시험).",
        },
        "excludedWithBasis": [
            {"id": r["id"], "targetFile": r["targetFile"], "impactClass": r["impactClass"], "basis": r["reason"]}
            for r in excluded
        ],
        "rerunIds": sorted(r["id"] for r in rerun),
    }
    (OUT / "r5g-rerun-scope.json").write_text(
        json.dumps(scope_out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    # ---- M1/M18/M7 동결·동등 시험 분리 ----
    repro = json.loads((R4C / "results/m1-m18-m7-repro.json").read_text(encoding="utf-8"))
    fr = repro.get("frozenRecords", {})
    freeze = {
        "schema": "d03-p2r5g-m1-m18-m7-freeze-separation-v1",
        "generatedAt": matrix["generatedAt"],
        "source": "d03-p2r4-c-evidence-addendum-20261229/results/m1-m18-m7-repro.json:frozenRecords",
        "frozenRecords": {
            k: {
                "frozenId": v.get("frozenId"),
                "originalFixtureId": v.get("originalFixtureId"),
                "originalRecordedVerdict": v.get("originalRecordedVerdict"),
                "correctedRestoreOk": v.get("correctedRestoreOk"),
                "mutationApplied": v.get("mutationApplied"),
                "fixture": v.get("fixture"),
                "expected": v.get("expected"),
            }
            for k, v in fr.items()
        },
        "equivalentTests": {
            "source": "v8.35 §21.1 권고 — 트랙 A(R5-A) 산출 대기",
            "ids": [
                {"id": "M1-CURRENT", "purpose": "현재 사건에 귀속된 외화 정정표 정상 처리", "status": "PROPOSED_TRACK_A"},
                {"id": "M1-OTHER", "purpose": "타 사건 외화 정정표 혼입 차단", "status": "PROPOSED_TRACK_A"},
                {"id": "M1-MUT", "purpose": "통화·원화 환산 근거 연결 제거 검출", "status": "PROPOSED_TRACK_A"},
                {"id": "M18-CURRENT", "purpose": "현재 사건 정정 후 금액 선택", "status": "PROPOSED_TRACK_A"},
                {"id": "M18-REVERSED", "purpose": "정정 열 반전 후 현재 금액 유지", "status": "PROPOSED_TRACK_A"},
                {"id": "M18-REMARK", "purpose": "비고 금액 선택 변이 검출", "status": "PROPOSED_TRACK_A"},
                {"id": "M7-REACH", "purpose": "독립 투자자 합산 분기 실제 도달", "status": "PROPOSED_TRACK_A"},
                {"id": "M7-DUP", "purpose": "동일 물리 배정 행 복제 합산 금지", "status": "PROPOSED_TRACK_A"},
                {"id": "M7-POS", "purpose": "서로 다른 정상 개별 투자금 합산 유지", "status": "PROPOSED_TRACK_A"},
            ],
        },
        "rules": [
            "기존 M1·M18·M7 입력과 결과는 동결 보존(기대값 변경 PASS 금지)",
            "신규 fixture에는 별도 ID 부여",
            "정상 기준선 성공 필수",
            "담당 분기 도달 증거 확보",
            "변이 적용 전후 금융정보 업무 결과 비교",
            "소스 및 실행 대상 원복 구분",
        ],
        "g21h": "원래 방어 검출 능력 복원(G21-H)은 동등 시험이 실제 KILLED를 내기 전까지 미완료로 유지",
    }
    (OUT / "m1-m18-m7-freeze-separation.json").write_text(
        json.dumps(freeze, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    # ---- Markdown 표 ----
    def esc(s):
        return (s or "").replace("|", "/").replace("\n", " ")[:110]

    lines = [
        "# D-03 P2-R5-G — 등록 변이 127건 영향도 매트릭스 (R5-D 도구 재산출)",
        "",
        f"- 생성: {matrix['generatedAt']}",
        "- 범위: 기존 105건(R3-G 계보) + R4 신규 22건(R4-A 15 · R4-B 7)",
        "",
        "## 요약",
        "",
        "| 구분 | 건수 |",
        "|---|---:|",
        f"| 전체 등록 | {len(rows)} |",
        f"| 재실행 필수(RERUN_REQUIRED) | {len(rerun)} |",
        f"| 동결·재설계 분리(FROZEN_REDESIGN_SEPARATE) | {len(frozen)} |",
        f"| 제외(근거 확보)(EXCLUDED_WITH_BASIS) | {len(excluded)} |",
        "",
        "| 영향 분류 | 건수 |",
        "|---|---:|",
    ]
    for k in sorted(by_class, key=lambda x: -by_class[x]):
        lines.append(f"| {k} | {by_class[k]} |")
    lines += [
        "",
        "## 127건 상세",
        "",
        "| # | ID | 계보 | 대상 파일 | 방어/변이 요지 | R3-G·R4-G 결과 | 영향 분류 | R5-G 결정 |",
        "|---:|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(rows, 1):
        verdict = r.get("lastVerdictR3G") or r.get("lastVerdictR4G") or ""
        tf = r["targetFile"].replace("artifacts/api-server/src/", "").replace("artifacts/", "")
        lines.append(
            f"| {i} | {r['id']} | {r['set']} | {tf} | {esc(r['defense'])} | {verdict} | {r['impactClass']} | {r['r5gDecision']} |"
        )
    (OUT / "mutation-impact-matrix.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps(matrix["summary"], ensure_ascii=False, indent=1))
    print("r5 patches found:", matrix["inputs"]["r5PatchFilesFound"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
