#!/usr/bin/env python3
"""D-03 P2-R4-C — EXT-R3-M02 / M03 / M04 / M05 정리(명칭 분리 · 자원 상한/실측 · 수량 표현 · restoreOk 기준).

동결 R3-G 증거를 읽어 사실만 재배치하고, R4-C 임시 폴더 실측값을 함께 기록한다.
출력: results/ext-r3-minors-reconciliation.json
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
T = "/workspace/.tmp/d03_r4c"
D = "/workspace/downloads"
R3G = f"{D}/d03-p2r3-g-final-integrated-20261229"
OUT = f"{D}/d03-p2r4-c-evidence-addendum-20261229/results"
GIB = 1024 ** 3


def now():
    return datetime.now(KST).isoformat(timespec="seconds")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def du_bytes(path):
    total = 0
    for dp, _dn, fn in os.walk(path):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                total += os.lstat(fp).st_size
            except FileNotFoundError:
                pass
    return total


def main():
    fp_compat = f"{R3G}/results/t3/evidence/t3-ext08-fingerprints-compat.json"
    legacy = f"{R3G}/results/t3/t3-legacy-comparator-separation.json"
    res_clean = f"{R3G}/results/resource-and-cleanup.json"
    pre_res = f"{R3G}/results/resource-accounting-pre-cleanup.json"
    samples = f"{R3G}/results/resource-samples.jsonl"
    compat = json.load(open(fp_compat, encoding="utf-8"))
    leg = json.load(open(legacy, encoding="utf-8"))
    rc = json.load(open(res_clean, encoding="utf-8"))
    pre = json.load(open(f"{R3G}/results/resource-and-cleanup.json", encoding="utf-8"))["preCleanup"]
    smp = [json.loads(l) for l in open(samples, encoding="utf-8") if l.strip()]
    p = compat["fingerprintGateEvidence"]["pins"]
    max_pg = max(s["pgdataBytes"] for s in smp)
    max_tree = max(s["treeBytes"] for s in smp)
    sysroot = smp[0]["sysrootBytes"]
    sampled_three_max_sum = max_pg + max_tree + sysroot
    min_disk_free = min(s["diskFreeBytes"] for s in smp)

    # R4-C temp measurement (before cleanup)
    r4c_breakdown = {}
    for name in sorted(os.listdir(T)):
        fp = os.path.join(T, name)
        if os.path.isdir(fp):
            r4c_breakdown[name] = du_bytes(fp)
        else:
            r4c_breakdown[name] = os.path.getsize(fp)
    r4c_total = du_bytes(T)

    out = {
        "schema": "d03-r4c-ext-r3-minors-m02-m05-reconciliation-v1",
        "generatedAt": now(),
        "boundary": "동결 R3-G 폴더 무수정(읽기만). R4-C 임시 폴더 /workspace/.tmp/d03_r4c 는 측정 직후 삭제.",
        "EXT-R3-M02_T3_naming_separation": {
            "issue": "T3 로그·증거가 v225·v226 이라는 과거 하네스 키 이름을 계속 쓰므로 구 버전 제품이 시험된 것으로 오해될 수 있고, 최종 후보 바인딩 필드가 제시되지 않았다.",
            "actualBinding": {
                "fixtureSchemaVersion": "v225 = 동결 v2.2.5 기준선 / v226 = 후보 핀 자리(역사적 하네스 키 이름). R3-G 실행에서는 v226 핀 자리에 R3-G 빌드 9c06c3b1…을 교체해 넣었다. 이름 자체는 구 제품 실행 증거가 아니다.",
                "baselineProductFingerprint": {"distSha256": p["v225"]["sha256"], "bytes": p["v225"]["bytes"], "role": "v2.2.5 동결 기준선 dist-v225.mjs"},
                "candidateDistFingerprint": {"distSha256": p["v226"]["sha256"], "bytes": p["v226"]["bytes"], "role": "R3-G 최종 단일 트리 빌드 dart-client(dist) — runner29 binding.baselineDistSha256 9c06c3b1…과 동일"},
                "candidateSourceFingerprint": {"sha256": "4ffbf7bef118711236b053cf67562e4d351bcbe70db7a7820544d540575caf16", "files": 1482, "source": "results/source-files-final.sha256"},
                "legacyComparatorCompatible": False,
                "legacyGoldenReproduced": False,
            },
            "legacyComparator": {
                "fieldCompatible": leg["legacyComparatorCompatibility"]["fieldCompatible"],
                "cause": "키트 diffSnapshot 은 changeKind 를 내는데 동결 비교기(t3-diff-golden.mjs)는 kind/change/type 을 읽어 290항목 kind=null",
                "savedOutput": leg["legacyGoldenReproduction"]["frozenComparatorSavedOutput"],
                "recomputedWithR2CFinalCandidate": {"changedDocs": leg["legacyGoldenReproduction"]["recomputedWithR2CFinalCandidate"]["changedDocs"], "changeEntries": leg["legacyGoldenReproduction"]["recomputedWithR2CFinalCandidate"]["changeEntries"]},
                "entryCountDifference": leg["legacyGoldenReproduction"]["entryCountDifference"],
                "causeOfDifference": "문서 1건(20260513000874) 후보 드리프트 — 290→185(-105)",
                "nestedObjectKeySetChangeDoc": leg["nestedObjectKeySetChange"]["docs"][0]["receipt"] if leg["nestedObjectKeySetChange"].get("docs") else None,
                "nestedObjectKeyPath": (leg["nestedObjectKeySetChange"]["docs"][0]["path"] if leg["nestedObjectKeySetChange"].get("docs") else None),
                "openLedgerReminder": "20260402002912(treasuryBondSale.corporateEntities 키 5개 제거) 등 중첩 키 변화 문서는 기존 미결 원장에 유지한다.",
            },
            "recommendedNaming": [
                "T3-SYNTHETIC = 합성 계약 84/84 PASS (v2.2.5 기준선 vs R3-G 후보 핀 {9c06c3b1…}) — R3-G 게이트 G20의 PASS 근거",
                "T3-NEGATIVE = 음성 대조 7/7 verified",
                "T3-FINGERPRINT-GATE = PASS (v225 핀 ok · R3-G 핀 ok · v225 전용 상수 거부 BASELINE_SHA_MISMATCH(3) · 변조 사본 거부 · 사후 재확인 ok)",
                "T3-LEGACY-COMPARATOR-COMPATIBILITY = false — 과거 비교기 필드 불일치(별도 분리 유지)",
                "T3-LEGACY-GOLDEN-REPRODUCTION = false — 43문서 290→185(-105) 후보 드리프트(별도 분리 유지)",
                "'T3 84/84'만으로 legacy 재현 성공을 암시하지 않는다.",
            ],
            "evidence": {"fingerprintsCompat": {"path": fp_compat, "sha256": sha_file(fp_compat)},
                         "legacySeparation": {"path": legacy, "sha256": sha_file(legacy)}},
        },
        "EXT-R3-M03_resource_cap_vs_measured": {
            "issue": "R3-G 임시 전체 1,104,902,778 B(≈1.03 GiB)가 1 GiB(1,073,741,824 B)를 31,160,954 B(2.90%) 초과했다. 상한이 어느 대상에 적용되는지와 '피크 사용량' 계측이 분리돼 있지 않았다.",
            "r3g": {
                "preCleanupAt": pre["at"],
                "preCleanupTotalBytes": pre["totalBytes"],
                "preCleanupBreakdown": pre["breakdown"],
                "over1GiBBytes": pre["totalBytes"] - GIB,
                "oneGiBBytes": GIB,
                "overPercent": round((pre["totalBytes"] - GIB) / GIB * 100, 2),
                "sampledSeries": {
                    "samples": len(smp),
                    "rangeAt": [smp[0]["at"], smp[-1]["at"]],
                    "maxPgdataBytes": max_pg, "maxTreeBytes": max_tree, "sysrootBytes": sysroot,
                    "sampledThreeComponentsMaxSumBytes": sampled_three_max_sum,
                    "sampledThreeComponentsMaxSumUpToGiB": round(sampled_three_max_sum / GIB, 3),
                    "minDiskFreeBytes": min_disk_free,
                    "coverage": "resource-samples.jsonl 8개 표본은 pgdata·sysroot·treeBytes 만 기록한다. tempVerifyArchives(155MB)·results·logs·scripts·run·f1out·t3 등 나머지 항목은 표본에 없어 '실행 전체의 연속 피크'는 계측되지 않았다.",
                },
                "cleanup": rc["cleanup"],
            },
            "measurementVocabulary": {
                "preCleanupSize": "정리 직전(02:20:10) 한 시점의 전체 디렉터리 크기 — 실측값 1,104,902,778 B",
                "peakUsage": "실행 전체 구간의 최대 동시 사용량 — 연속 계측 없음(표본 3항목 최대 합 868,777,724 B < 1 GiB 이나 누락 항목 있음). 미확인으로 표기.",
                "upperLimitTarget": "미확정(사용자 승인 항목). PGDATA만(122,781,612 B)·PGDATA+sysroot+패키지(<1 GiB)는 1 GiB 미만, 전체 임시 작업 공간은 >1 GiB. 어떤 기준이 적용되는지 이 부록은 단정하지 않는다.",
            },
            "r4c": {
                "at": now(),
                "root": T,
                "totalBytes": r4c_total,
                "breakdown": r4c_breakdown,
                "over1GiBBytes": r4c_total - GIB,
                "note": "R4-C도 재구성 빌드 트리 2개(build_r3g·build_r2g)와 정리 트리 사본 때문에 정리 직전 총량이 1 GiB를 넘었다. 피크 계측이 아니라 정리 전 실측이다.",
            },
            "recommendation": "1) 상한 적용 대상 집합(PGDATA만 / PG 산출물 / 전체 임시 루트)과 동시 실행 합산 여부를 사용자 승인으로 확정. 2) 모든 하위 항목을 포함한 주기 샘플링으로 피크를 기록. 3) 임시 빌드 트리는 한 번에 하나만 유지해 정리 전 총량을 1 GiB 아래로 낮춘다.",
            "evidence": {"resourceAndCleanup": {"path": res_clean, "sha256": sha_file(res_clean)},
                         "resourceSamples": {"path": samples, "sha256": sha_file(samples)},
                         "resourceAccountingPreCleanup": {"path": pre_res, "sha256": sha_file(pre_res)}},
        },
        "EXT-R3-M04_quantity_549_vs_552": {
            "issue": "감사 요청서 머리의 '증거 3폴더 합 549파일'과 매니페스트 총계 '552파일' 표현 구분이 필요하다.",
            "reconciliation": {
                "evidenceFolders": {"d03-p2r3-a-attribution-fix-20261228": 34, "d03-p2r3-b-admin-integrity-20261228": 166, "d03-p2r3-g-final-integrated-20261229": 349, "sum": 549},
                "auditPackFiles": 3,
                "totalPackageFiles": 552,
                "internalChecksumEntries": {"r3a": 33, "r3b": 165, "r3g": 348, "auditPack": 2, "sum": 548},
                "selfExcludedSha256sumsTxtFiles": 4,
                "identity": "548 + 4 = 552 · 549(증거) + 3(감사팩) = 552",
            },
            "recommendedWording": [
                "증거 3폴더 파일 수 = 549 (R3-A 34 + R3-B 166 + R3-G 349)",
                "감사팩 파일 수 = 3 (00-CASE-MANIFEST.json · 01-AUDIT-REQUEST.md · SHA256SUMS.txt)",
                "전체 패키지 파일 수 = 552 = 549 + 3",
                "내부 SHA256SUMS 항목 수 = 548 (33/165/348/2), 각 폴더의 SHA256SUMS.txt 자기 자신 4개는 제외(비순환)",
                "R4-C 자체 재측정: 552파일 전수 파일 수·바이트·548항목 해시 일치 확인(manifest-contract-analysis.json:package552Measurement)",
            ],
            "r4cRecheck": "552파일 · 20,623,922 B · SHA256SUMS 548항목 전원 OK · 실패 0 · 자기제외 4.",
        },
        "EXT-R3-M05_restoreOk_and_splitLog": {
            "issue": "M1·M18은 변이를 적용하지 않았는데 restoreOk=true로 표현됐고, runner29 분할 로그의 종료 상태(PARTIAL_DONE 등) 표현이 불명확했다.",
            "restoreOkCriterion": {
                "definition": "restoreOk 는 변이가 실제로 적용된 경우(mutationApplied === true)에만 정의된다. 기준선 단언 FAIL(BASELINE_FAIL)로 변이 적용 단계에 도달하지 않으면 restoreOk = NOT_APPLICABLE(또는 null), 원복 집계 분모에서 제외.",
                "appliedMutations": 103, "restoreOkTrue": 103, "notApplicable": ["M1", "M18"],
                "r3gOriginalExpression": "summary records 105건 전부 restoreOk=true (M1·M18 하드코딩). 보고서 문구 '원복 103/103'과 records의 105 true는 분모가 다르다.",
                "runner29PartialModeCaveat": "runner29 --ids 부분 실행의 finally는 소스 파일만 원복하고 dist는 재빌드하지 않는다(restoredDistSha256·restoredFingerprintMatch는 full run에서만 계산). 부분 실행 restoreOk=true = 소스 sha 일치. dist 원복은 클린 재빌드 지문으로 별도 확인.",
                "r4cObserved": "M7 재실행에서 소스 원복 후 dist가 변이 빌드 d91b0397…로 남아 있었고, 클린 재빌드 후 dart-client.mjs 9c06c3b1…(공식 baseline)로 복원됨을 실측.",
            },
            "splitLogEndState": {
                "part1": {"file": "logs/mut-runner29.log", "lines": 30, "lastLine": "KILLED M4 restore=true", "hasPartialDone": False, "hasSummary": False,
                          "state": "분할 실행 part1이 M4에서 중단(종료 표식 없음). JSON에 M2·M3·M4 3건 기록."},
                "part2": {"file": "logs/mut-runner29-part2.log", "lines": 51, "lastLine": "PARTIAL_DONE 24/32", "hasPartialDone": True, "hasSummary": False,
                          "state": "부분 완료 — PARTIAL_DONE 24/32, coverage {ok:true, fullRun:false, observed:24/32}."},
                "combined": "part1 3 + part2 24 = 27건 실행. registry 32개 중 미실행 5개 = M1·M18(하드코딩 BASELINE_FAIL) + M228-09/10/11(extra20에서 M228-09R/10R/11R로 실행).",
            },
            "evidence": "results/m1-m18-m7-repro.json:frozenEvidenceAudit · restoreOkCriterion",
        },
    }
    with open(os.path.join(OUT, "ext-r3-minors-reconciliation.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print("wrote ext-r3-minors-reconciliation.json")


if __name__ == "__main__":
    main()
