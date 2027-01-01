#!/usr/bin/env python3
"""D-03 P2-R5-D — EXT-R4-14(DB54 변경 시그니처 2건 업무 영향) · EXT-R4-15(OPEN 추적표) ·
EXT-R4-M01(G21 명칭 구분) · EXT-R4-M05(정리 직전 vs 실행 중 최대 자원) 산출.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

DL = Path("/workspace/downloads")
OUT = DL / "d03-p2r5-d-evidence-lineage-20261229/results"
R3G = DL / "d03-p2r3-g-final-integrated-20261229"
R4G = DL / "d03-p2r4-g-final-integrated-20261229"
R4C = DL / "d03-p2r4-c-evidence-addendum-20261229"
NOW = datetime.now(timezone.utc).isoformat()

# ----------------------------------------------------------------------- EXT-R4-14
sig = json.loads((R4G / "results/db54-failure-signatures-vs-r3g.json").read_text(encoding="utf-8"))
changed = sig["changed"]


def extract_block(log_path: Path, title_substr: str, max_lines=30):
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith("not ok ") and title_substr in ln:
            start = i
            break
    if start is None:
        return None
    out = [lines[start]]
    for ln in lines[start + 1 : start + 1 + max_lines]:
        if ln.startswith(("# Subtest:", "not ok ", "ok ", "1..")):
            break
        out.append(ln)
    return "\n".join(out)


def test_counts(log_path: Path):
    t = log_path.read_text(encoding="utf-8", errors="replace")
    def pick(k):
        m = re.search(rf"^# {k} (\d+)$", t, re.M)
        return int(m.group(1)) if m else None
    return {"tests": pick("tests"), "pass": pick("pass"), "fail": pick("fail"), "skipped": pick("skipped"), "cancelled": pick("cancelled")}


t1_sub = "세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다"
t2_sub = "원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도 반영된다"

db54 = {
    "schema": "d03-p2r5d-ext-r4-14-db54-changed-signature-impact-v1",
    "generatedAt": NOW,
    "source": "d03-p2r4-g-final-integrated-20261229/results/db54-failure-signatures-vs-r3g.json + 양 시점 db54-final TAP 로그",
    "baseline": "R3-G db54-final (d03-p2r3-g-final-integrated-20261229/results/db54-final)",
    "current": "R4-G db54-final (d03-p2r4-g-final-integrated-20261229/results/db54-final)",
    "summaryCounts": {
        "currentFailures": sig["currentFailures"],
        "baselineFailures": sig["baselineFailures"],
        "newFailingNames": len(sig["newFailingNames"]),
        "resolvedFailingNames": len(sig["resolvedFailingNames"]),
        "sameNameTotal": sig["sameNameTotal"],
        "sameSignatureDateNormalized": sig["sameSignatureDateNormalized"],
        "changedSignatureDateNormalized": sig["changedSignatureDateNormalized"],
        "changedSignatureStrict": sig["sameSignatureStrict"],
    },
    "metricDecomposition": {
        "newFailingTestNames": 0,
        "changedFailureSignatures": 2,
        "knownNondeterministicModes": 1,
        "changedBusinessBehavior": "최소 1건 (admin-reports-api 정정 시험 200 → 400)",
        "businessCompatibilityReviewed": "미확정 — EXT-R4-09 (R5-B) 검토 대상",
        "note": "v8.35 EXT-R4-14 권고 분해. G23 PASS 조건 '신규 실패 시험명 0'은 충족하지만 '신규 업무 동작 변경 0'은 아님.",
    },
    "cases": [
        {
            "case": "①",
            "testKey": changed[0]["key"],
            "file": "test/admin-power-map-api.test.mjs",
            "testName": t1_sub,
            "baselineErrorHead": changed[0]["baselineErrorHead"],
            "currentErrorHead": changed[0]["currentErrorHead"],
            "baselineOperator": changed[0].get("baselineOperator"),
            "currentOperator": changed[0].get("currentOperator"),
            "baselineCode": changed[0].get("baselineCode"),
            "currentCode": changed[0].get("currentCode"),
            "baselineLogBlock": extract_block(R3G / "results/db54-final/admin-power-map-api.test.mjs.log", t1_sub),
            "currentLogBlock": extract_block(R4G / "results/db54-final/admin-power-map-api.test.mjs.log", t1_sub),
            "fileCountsBaseline": test_counts(R3G / "results/db54-final/admin-power-map-api.test.mjs.log"),
            "fileCountsCurrent": test_counts(R4G / "results/db54-final/admin-power-map-api.test.mjs.log"),
            "classification": "기존 비결정 실패 모드의 반복(업무 동작 변경 아님)",
            "businessImpact": "없음 — R3-G 최초 실행(assert.ok(edge): 관계 미발견)과 R3-G repeat(100 vs 501)가 이미 기록한 두 실패 모드 중 후자가 R4-G에서 재관측됨. EXT-R3-13 → EXT-R4-15 OPEN으로 추적.",
            "evidenceLevel": "양 시점 실제 TAP 로그 블록",
            "status": "KNOWN_NONDETERMINISTIC_MODE_REPEAT",
        },
        {
            "case": "②",
            "testKey": changed[1]["key"],
            "file": "test/admin-reports-api.test.mjs",
            "testName": t2_sub,
            "baselineErrorHead": changed[1]["baselineErrorHead"],
            "currentErrorHead": changed[1]["currentErrorHead"],
            "baselineOperator": changed[1].get("baselineOperator"),
            "currentOperator": changed[1].get("currentOperator"),
            "baselineHttpStatus": 200,
            "currentHttpStatus": 400,
            "currentResponseBody": (R4G / "results/probe-admin-reports/response-body.txt").read_text(encoding="utf-8", errors="replace").strip(),
            "baselineLogBlock": extract_block(R3G / "results/db54-final/admin-reports-api.test.mjs.log", t2_sub),
            "currentLogBlock": extract_block(R4G / "results/db54-final/admin-reports-api.test.mjs.log", t2_sub),
            "fileCountsBaseline": test_counts(R3G / "results/db54-final/admin-reports-api.test.mjs.log"),
            "fileCountsCurrent": test_counts(R4G / "results/db54-final/admin-reports-api.test.mjs.log"),
            "classification": "업무 동작 변경(의도된 보호 강화 거부 후보) — EXT-R4-09 legacy 호환성 검토 대상",
            "businessImpact": "R4-B 신원 기반 사본 병합으로 구 클라이언트 경로(previousVersion 없음)에서 보고서에 없던 recipientDetails 를 추가할 때 세력지도 사본에 같은 이름 행이 이미 있으면 400 AMBIGUOUS_EXISTING_ITEM 으로 거부. R3-G까지는 이름 사전 병합으로 200 반환.",
            "evidenceLevel": "양 시점 TAP 로그 블록 + R4-G 실 HTTP 응답 본문(probe-admin-reports/response-body.txt)",
            "status": "CHANGED_BUSINESS_BEHAVIOR_CANDIDATE",
            "relatedExternalFinding": "EXT-R4-09 (MAJOR, 관리자 legacy 400 업무 호환성) — R5-B 검토·교정 대상",
        },
    ],
    "unchangedCountsNote": "두 파일의 시험 수·PASS/FAIL 수는 R3-G·R4-G 동일(admin-power-map-api 36/8/28 · admin-reports-api 5/2/3)",
}
(OUT / "db54-changed-signature-impact.json").write_text(json.dumps(db54, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

# ----------------------------------------------------------------------- EXT-R4-15
open_tracker = {
    "schema": "d03-p2r5d-ext-r4-15-open-tracker-v1",
    "generatedAt": NOW,
    "item": {
        "id": "EXT-R4-15",
        "previousId": "EXT-R3-13",
        "title": "세력지도 대량 응답 관계 누락·대표 근거 비결정성",
        "severity": "MAJOR 위험 (v8.35 §23.2: 기존 EXT-R3-13 재분류 권고)",
        "status": "OPEN",
        "ownerDecisionNeeded": "원인 조사 8항목 실행 여부(별도 승인) — R5-D는 현황 기록만",
    },
    "observedFailureModes": {
        "modeA": {"desc": "관계 자체가 조회되지 않음 (assert.ok(edge) 실패)", "evidence": "R3-G 최초 실행 db54-final admin-power-map-api.test.mjs.log L246 not ok 6 — assert.ok(edge) (operator '==', expected true)"},
        "modeB": {"desc": "관계는 존재하나 대표 근거 제목이 기대와 다름 (100 vs 501)", "evidence": "R3-G repeat(3c813bee…시그니처) 및 R4-G db54-final L249 not ok 6 — strictEqual '유상증자 대량 근거 100' vs '유상증자 대량 근거 501'"},
    },
    "observations": [
        {"round": "R3-G 최초 실행", "date": "2026-12-28", "mode": "A (관계 누락)", "signatureSha256": "5fd1dcdb…", "source": "d03-p2r3-g-final-integrated-20261229/results/db54-final/admin-power-map-api.test.mjs.log"},
        {"round": "R3-G repeat", "date": "2026-12-28", "mode": "B (100 vs 501)", "signatureSha256": "3c813bee…", "source": "d03-p2r4-c-evidence-addendum-20261229/results/g22-corrected-summary.json (R3-G repeat)"},
        {"round": "R4-G", "date": "2026-12-29", "mode": "B (100 vs 501)", "source": "d03-p2r4-g-final-integrated-20261229/results/db54-final/admin-power-map-api.test.mjs.log L249"},
    ],
    "notConfirmed": [
        "두 모드의 근본 원인 미확정",
        "단순 MINOR 표시 오류로 확정하지 않음(v8.35)",
        "업무 영향(관계 누락이 실제 소비자에게 도달하는지) 미판정",
    ],
    "requiredInvestigationFromAudit": [
        "동일 fixture·동일 후보·동일 DB 초기화 조건에서 반복 실행",
        "명시적인 데이터 정렬 유무",
        "캐시 유무 및 만료 조건",
        "조회 LIMIT와 전체 관계의 페이지 구성",
        "대표 근거 선택 기준",
        "DB 저장 행 수와 API 반환 행 수",
        "백그라운드 파생 작업 완료 시점",
        "실제 기준시각 및 시간 의존 조건",
    ],
    "forbiddenFix": "정렬을 임의로 추가해 현재 기대 숫자 501만 맞추는 것 금지(업무 의미 확정 전).",
    "nextCheck": "R5-G DB54 재실행에서 동일 시험의 실패 모드(시그니처) 기록을 계속 추적; R5-B가 power-map 응답 코드를 변경하면 재검토.",
}
(OUT / "open-tracker-ext-r4-15.json").write_text(json.dumps(open_tracker, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

# ----------------------------------------------------------------------- M01 G21 naming
m4 = json.loads((R4G / "FINAL-GATE-MATRIX.json").read_text(encoding="utf-8"))
m3 = json.loads((R3G / "FINAL-GATE-MATRIX.json").read_text(encoding="utf-8"))
g21_dec = json.loads((R4C / "results/g21-decomposed.json").read_text(encoding="utf-8"))
m01 = {
    "schema": "d03-p2r5d-ext-r4-m01-gate-g21-naming-map-v1",
    "generatedAt": NOW,
    "collision": "R3-G의 G21 = 변이 계보 105 게이트 / R4-G의 G21 = Chromium 관리자 E2E. 같은 ID 'G21'이 서로 다른 객체를 가리킴.",
    "map": [
        {"id": "G21", "producer": "R3-G (과거)", "name": "mutation lineage 105 (88 old + 17 R3)", "object": "변이 게이트", "verdict": [g["verdict"] for g in m3["gates"] if g["id"] == "G21"][0], "unambiguousName": "R3G/MUT-LINEAGE-105 (구 G21)", "subIds": "G21-A ~ G21-H (R4-C 분해)", "note": "단일 PASS가 105건 전건 정상 검출을 뜻하지 않음 — A~H로 읽는다"},
        {"id": "G22", "producer": "R3-G (과거)", "name": "DB54 failure-signature 3-baseline", "object": "DB54 실패 시그니처 3자 비교", "verdict": [g["verdict"] for g in m3["gates"] if g["id"] == "G22"][0], "unambiguousName": "R3G/DB54-SIG-3WAY (구 G22)", "subIds": None},
        {"id": "G19", "producer": "R3-G (과거)", "name": "Chromium admin e2e", "object": "Chromium", "verdict": [g["verdict"] for g in m3["gates"] if g["id"] == "G19"][0], "unambiguousName": "R3G/CHROMIUM (구 G19)", "subIds": None},
        {"id": "G21", "producer": "R4-G (현재)", "name": "Chromium admin E2E", "object": "Chromium 관리자 E2E (r4g 20/20 + r3b 15/15)", "verdict": [g["verdict"] for g in m4["gates"] if g["id"] == "G21"][0], "unambiguousName": "R4G/CHROMIUM-ADMIN-E2E (현재 G21)", "subIds": None},
        {"id": "G22", "producer": "R4-G (현재)", "name": "mutations on final single tree (full re-run)", "object": "R4 신규 변이 22건 (R4-A 15 + R4-B 7) 최종 트리 재실행", "verdict": [g["verdict"] for g in m4["gates"] if g["id"] == "G22"][0], "unambiguousName": "R4G/MUT-R4-22 (현재 G22)", "subIds": None},
        {"id": "G23", "producer": "R4-G (현재)", "name": "DB54 failure signature vs R3-G baseline", "object": "DB54 실패 시그니처 vs R3-G", "verdict": [g["verdict"] for g in m4["gates"] if g["id"] == "G23"][0], "unambiguousName": "R4G/DB54-SIG-VS-R3G (현재 G23)", "subIds": None},
    ],
    "r3gG21SubGates": {k: {"title": v.get("title"), "recommendedStatus": v.get("recommendedStatus")} for k, v in g21_dec.get("gates", {}).items()},
    "rule": "보고서에서 'G21' 단독 표기 금지 — 반드시 회차+객체명(R3-G 변이 계보 G21 / R4-G Chromium G21, 또는 제안 이름 R3G/MUT-LINEAGE-105 · R4G/CHROMIUM-ADMIN-E2E)으로 쓴다. R5-G 매트릭스는 새 G 번호를 재사용하지 않고 객체명을 함께 적는다.",
}
(OUT / "gate-g21-naming-map.json").write_text(json.dumps(m01, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

# ----------------------------------------------------------------------- M05 resource
res_pre = json.loads((R4G / "results/resource-accounting-pre-cleanup.json").read_text(encoding="utf-8"))
res_cl = json.loads((R4G / "results/resource-and-cleanup.json").read_text(encoding="utf-8"))
samples = [json.loads(l) for l in (R4G / "results/resource-samples.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
sample_rows = []
for s in samples:
    tot = (s.get("pgdataBytes") or 0) + (s.get("sysrootBytes") or 0) + (s.get("treeBytes") or 0)
    sample_rows.append({"at": s.get("at"), "tag": s.get("tag"), "pgdataBytes": s.get("pgdataBytes"), "sysrootBytes": s.get("sysrootBytes"), "treeBytes": s.get("treeBytes"), "sumBytes": tot, "memAvailableBytes": s.get("memAvailableBytes")})
own = None
own_file = OUT / "r5d-own-temp-tree.json"
if own_file.exists():
    own = json.loads(own_file.read_text(encoding="utf-8"))
m05 = {
    "schema": "d03-p2r5d-ext-r4-m05-resource-precleanup-vs-peak-v1",
    "generatedAt": NOW,
    "distinction": "정리 직전 실측(스냅샷 1회)과 실행 중 최대 사용량(연속 계측)은 다른 지표다. 정리 직전 값으로 실행 중 최대치를 입증할 수 없다.",
    "r4g": {
        "preCleanup": {"at": res_cl["at"], "totalBytes": res_cl["preCleanupTotalBytes"], "GiB": res_cl["preCleanupGiB"], "parts": res_pre.get("parts")},
        "duringRunSamples": sample_rows,
        "duringRunSampleMaxSumBytes": max((r["sumBytes"] for r in sample_rows), default=None),
        "memAvailableMinBytes": min((r["memAvailableBytes"] for r in sample_rows if r.get("memAvailableBytes")), default=None),
        "note": "resource-samples.jsonl 은 2개 표본(pgdata+sysroot+tree 합). 연속 피크가 아니므로 '실행 중 최대'로 확정하지 않는다.",
    },
    "historical": {
        "R3-G": {"preCleanupBytes": 1104902778},
        "R4-C": {"preCleanupBytes": 1413304092},
        "R4-G": {"preCleanupBytes": 974537712},
        "source": "v8.35 §27.2",
    },
    "ceilingPolicy": {
        "oneGiB": 1073741824,
        "appliesTo": "미확정(승인 사항) — PGDATA / PostgreSQL 바이너리+임시 DB / 제품 복제본 포함 임시 루트 / 동시 실행 전체 트랙 합계 중 어디인지 v8.35도 미확정으로 기재",
        "judgment": "승인 위반 단정 금지 · 운영 자원 정책 미결로 유지",
        "overageVsOneGiB": {"R3-G": 1104902778 - 1073741824, "R4-C": 1413304092 - 1073741824},
    },
    "r5dOwnTempTree": own,
    "namingRule": "표기: '정리 직전 임시 루트 실측' = preCleanupTotalBytes, '실행 중 관측 표본 최대(비연속)' = duringRunSampleMaxSumBytes. '최대 사용량'이라는 무한정 표현은 연속 계측 증거가 있을 때만.",
}
(OUT / "resource-peak-vs-precleanup.json").write_text(json.dumps(m05, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("written: db54-changed-signature-impact.json, open-tracker-ext-r4-15.json, gate-g21-naming-map.json, resource-peak-vs-precleanup.json")
print("db54 counts:", db54["summaryCounts"])
print("m05 sample max:", m05["r4g"]["duringRunSampleMaxSumBytes"], "precleanup:", res_cl["preCleanupTotalBytes"])
