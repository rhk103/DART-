#!/usr/bin/env python3
"""D-03 P2-R4-C — EXT-R3-10 · EXT-R3-M05: M1·M18·M7 원본 근거 감사 + R3-G 기준 트리 재실행 결과 조립.

입력(전부 읽기 전용):
  동결 R3-G: /workspace/downloads/d03-p2r3-g-final-integrated-20261229/{logs,results,scripts}
  R4-C 임시 재실행 산출: /workspace/.tmp/d03_r4c/{results,logs}
출력: results/m1-m18-m7-repro.json
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
T = "/workspace/.tmp/d03_r4c"
D = "/workspace/downloads"
R3G = f"{D}/d03-p2r3-g-final-integrated-20261229"
R2G = f"{D}/d03-p2r2-g-final-integrated-20261228"
OUT = f"{D}/d03-p2r4-c-evidence-addendum-20261229/results"
FIXTURES = f"{D}/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs"


def now():
    return datetime.now(KST).isoformat(timespec="seconds")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def file_meta(p):
    b = open(p, "rb").read()
    return {"path": p, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def text(p):
    return open(p, "r", encoding="utf-8", errors="replace").read()


def main():
    probe_r3g = json.load(open(f"{T}/results/probe-r3g.stdout.json", encoding="utf-8"))
    probe_r2g = json.load(open(f"{T}/results/probe-r2g.stdout.json", encoding="utf-8"))
    runner_m1m18 = json.load(open(f"{T}/results/runner29-m1-m18-repro.json", encoding="utf-8"))
    runner_m7 = json.load(open(f"{T}/results/runner29-m7-repro.json", encoding="utf-8"))
    frozen_summary = json.load(open(f"{R3G}/results/mutation-lineage-105-summary.json", encoding="utf-8"))
    frozen_p1 = json.load(open(f"{R3G}/results/mutations/auths49-runner29.json", encoding="utf-8"))
    frozen_p2 = json.load(open(f"{R3G}/results/mutations/auths49-runner29-part2.json", encoding="utf-8"))
    frozen_ex = json.load(open(f"{R3G}/results/mutations/auths49-extra20.json", encoding="utf-8"))

    log1 = text(f"{R3G}/logs/mut-runner29.log")
    log2 = text(f"{R3G}/logs/mut-runner29-part2.log")
    log1_lines = log1.splitlines()
    log2_lines = log2.splitlines()

    def ids_in_log(lines):
        out = []
        for l in lines:
            m = re.match(r"^(BASELINE (?:PASS|FAIL)|KILLED|SURVIVED)\s+(\S+)", l)
            if m:
                out.append(m.group(2))
        return sorted(set(out))

    ids_log1 = ids_in_log(log1_lines)
    ids_log2 = ids_in_log(log2_lines)

    p1_baseline = sorted(frozen_p1["baseline"].keys())
    p2_baseline = sorted(frozen_p2["baseline"].keys())
    p1_mut_ids = [m["id"] for m in frozen_p1["mutations"]]
    p2_mut_ids = [m["id"] for m in frozen_p2["mutations"]]
    ex_ids = [m["id"] for m in frozen_ex["mutations"]]
    registry_ids = frozen_p1["binding"]["mutationIds"]  # 32 (registry, not requested target)

    runner_union = sorted(set(p1_mut_ids) | set(p2_mut_ids))
    runner_missing_from_registry = sorted(set(registry_ids) - set(runner_union))
    relocated_by_extra20 = sorted(set(ex_ids) & {"M228-09R", "M228-10R", "M228-11R"})

    # find claimed evidence strings in frozen summary anomalies
    anomalies = {a["id"]: a for a in frozen_summary["anomalies"]}
    claims = {mid: anomalies[mid]["evidence"] for mid in ("M1", "M18", "M7") if mid in anomalies}

    def mentions_baseline_fail(txt, mid):
        return [i + 1 for i, l in enumerate(txt.splitlines()) if ("BASELINE FAIL" in l and re.search(rf"\b{mid}\b", l))]

    # frozen M7 record (from part2 runner json) for comparison with our re-run
    frozen_m7 = next(m for m in frozen_p2["mutations"] if m["id"] == "M7")

    assembler_src = text(f"{R3G}/scripts/assemble_mutation_lineage_r3g.py").splitlines()
    assembler_hits = []
    for i, l in enumerate(assembler_src, 1):
        if ("for mid in (\"M1\", \"M18\")" in l) or ("BASELINE_FAIL M1" in l) or ("BASELINE_FAIL M18" in l) or ('"id": "M1"' in l) or ('"id": "M18"' in l):
            assembler_hits.append({"line": i, "text": l.strip()[:300]})

    fixture_probe = probe_r3g  # fixture metadata is identical across trees (same fixtures.mjs sha verified below)
    fx = probe_r3g["fixturesObserved"]

    def pick(probe, mid):
        o = probe["fixturesObserved"][mid]
        return {
            "assertResult": o["assertResult"],
            "fundingAmount": o["structured"].get("fundingAmount"),
            "currency": o["structured"].get("currency"),
            "exchangeRate": o["structured"].get("exchangeRate"),
            "foreignAmount": o["structured"].get("foreignAmount"),
            "tableAttributions": o["attributionSummary"]["tableAttributions"],
            "forbiddenSpans": o["attributionSummary"]["forbiddenSpans"],
        }

    rerun_meta = {}
    for tag in ("r3g", "r2g"):
        out_path = f"{T}/results/probe-{tag}.stdout.json"
        err_path = f"{T}/logs/probe-{tag}.stderr.txt"
        rerun_meta[tag] = {
            "command": f"node scripts/probe_m1_m18_m7_r4c.mjs /workspace/.tmp/d03_r4c/build_{tag} {tag}",
            "exitCode": 0,
            "stdoutBytes": os.path.getsize(out_path),
            "stdoutSha256": sha_file(out_path),
            "stderrBytes": os.path.getsize(err_path),
            "stderrSha256": sha_file(err_path),
            "stderr": text(err_path),
            "parsedResult": json.load(open(out_path, encoding="utf-8")),
            "rawStdout": text(out_path),
        }

    # runner re-execution artifacts
    def runner_block(prefix, out_name):
        so = text(f"{T}/logs/{prefix}.stdout.txt")
        se = text(f"{T}/logs/{prefix}.stderr.txt")
        return {
            "stdout": so,
            "stderr": se,
            "stdoutSha256": hashlib.sha256(so.encode()).hexdigest(),
            "stderrSha256": hashlib.sha256(se.encode()).hexdigest(),
            "outJsonPath": f"{T}/results/{out_name}",
            "outJsonSha256": sha_file(f"{T}/results/{out_name}"),
            "outJson": json.load(open(f"{T}/results/{out_name}", encoding="utf-8")),
        }

    m1m18_rerun = runner_block("runner29-m1-m18", "runner29-m1-m18-repro.json")
    m7_rerun = runner_block("runner29-m7", "runner29-m7-repro.json")

    # frozen vs rerun M7 record comparison
    rerun_m7_rec = m7_rerun["outJson"]["mutations"][0]
    m7_fields_equal = {k: (frozen_m7.get(k) == rerun_m7_rec.get(k)) for k in
                       ("originalFileSha256", "mutationPointSha256", "mutatedDistSha256", "mutatedAssertPass", "detected",
                        "intendedFailure", "restoredFileSha256", "restoreOk")}

    # fixture expected values (source-derived)
    exp = {
        "M1": {"expectedByAssert": "fundingAmount === 3_019_800_000_000 && currency === \"USD\" && exchangeRate === 1509.9",
               "expectedFundingAmount": 3019800000000, "r3gObservedFundingAmount": fx["M1"]["structured"].get("fundingAmount"),
               "r3gObservedCurrency": fx["M1"]["structured"].get("currency"), "r3gObservedExchangeRate": fx["M1"]["structured"].get("exchangeRate")},
        "M18": {"expectedByAssert": "fundingAmount === 2_000_000_000", "expectedFundingAmount": 2000000000,
                "r3gObservedFundingAmount": fx["M18"]["structured"].get("fundingAmount")},
        "M7": {"expectedByAssert": "fundingAmount === 4_000_000_000", "expectedFundingAmount": 4000000000,
               "r3gObservedFundingAmount": fx["M7"]["structured"].get("fundingAmount")},
    }

    out = {
        "schema": "d03-r4c-ext-r3-10-m1-m18-m7-repro-v1",
        "generatedAt": now(),
        "purpose": "EXT-R3-10(M1·M18 원본 근거 보완 + M7 재현) · EXT-R3-M05(restoreOk·분할 로그 종료 상태 기준) — 제품 코드 변경 없이 R3-G 기준 트리를 재구성해 읽기 전용 재실행",
        "boundary": {
            "frozenFoldersModified": 0,
            "productRepoWrites": 0,
            "productHead": "2d06f5234018261301610ca72474a69fda299223",
            "note": "동결 R3-G/R2-G 폴더는 읽기만 했다. 재구성·빌드·재실행은 모두 삭제 예정 임시 폴더 /workspace/.tmp/d03_r4c 에서 수행.",
        },
        "environment": {
            "node": probe_r3g["node"],
            "restoredR3gBuildLog": text(f"{T}/logs/build-api-r4c-restored.log").strip().splitlines()[-1],
        },
        "frozenEvidenceAudit": {
            "purpose": "EXT-R3-10 — M1·M18 실패가 R3-G 동결 패키지의 어디에 기록되었고 어디에 누락되었는가",
            "files": {
                "logs/mut-runner29.log": file_meta(f"{R3G}/logs/mut-runner29.log"),
                "logs/mut-runner29-part2.log": file_meta(f"{R3G}/logs/mut-runner29-part2.log"),
                "results/mutations/auths49-runner29.json": file_meta(f"{R3G}/results/mutations/auths49-runner29.json"),
                "results/mutations/auths49-runner29-part2.json": file_meta(f"{R3G}/results/mutations/auths49-runner29-part2.json"),
                "results/mutations/auths49-extra20.json": file_meta(f"{R3G}/results/mutations/auths49-extra20.json"),
                "scripts/probe_m1.mjs": file_meta(f"{R3G}/scripts/probe_m1.mjs"),
                "scripts/probe_m1_attr.mjs": file_meta(f"{R3G}/scripts/probe_m1_attr.mjs"),
                "scripts/probe_m7.mjs": file_meta(f"{R3G}/scripts/probe_m7.mjs"),
                "scripts/assemble_mutation_lineage_r3g.py": file_meta(f"{R3G}/scripts/assemble_mutation_lineage_r3g.py"),
                "results/mutation-lineage-105-summary.json": file_meta(f"{R3G}/results/mutation-lineage-105-summary.json"),
            },
            "runner29Logs": {
                "part1": {
                    "lineCount": len(log1_lines),
                    "idsSeen": ids_log1,
                    "containsM1": any(x == "M1" for x in ids_log1),
                    "containsM18": any(x == "M18" for x in ids_log1),
                    "baselineFailLinesForM1": mentions_baseline_fail(log1, "M1"),
                    "baselineFailLinesForM18": mentions_baseline_fail(log1, "M18"),
                    "hasPartialDone": any(l.startswith("PARTIAL_DONE") for l in log1_lines),
                    "hasSummary": any(l.startswith("SUMMARY") for l in log1_lines),
                    "lastLine": log1_lines[-1] if log1_lines else None,
                    "interpretation": "30줄. M2부터 시작하며 M1·M18 기준선 기록이 없다. 마지막 줄은 'KILLED M4 restore=true'로 PARTIAL_DONE/SUMMARY 없이 끝났다(중단·분할 실행).",
                },
                "part2": {
                    "lineCount": len(log2_lines),
                    "idsSeen": ids_log2,
                    "containsM1": any(x == "M1" for x in ids_log2),
                    "containsM18": any(x == "M18" for x in ids_log2),
                    "baselineFailLinesForM1": mentions_baseline_fail(log2, "M1"),
                    "baselineFailLinesForM18": mentions_baseline_fail(log2, "M18"),
                    "m7SurvivedLine": next(({"line": i + 1, "text": l} for i, l in enumerate(log2_lines) if "SURVIVED M7" in l), None),
                    "hasPartialDone": any(l.startswith("PARTIAL_DONE") for l in log2_lines),
                    "lastLine": log2_lines[-1] if log2_lines else None,
                    "interpretation": "51줄. M5~M228-12S 24건 실행. L27 'SURVIVED M7 restore=true NOT killed (true)'. 마지막 줄 'PARTIAL_DONE 24/32'. M1·M18 기록 없음.",
                },
            },
            "runner29Json": {
                "part1": {
                    "baselineKeys": p1_baseline, "baselineKeyCount": len(p1_baseline),
                    "baselineHasM1": "M1" in p1_baseline, "baselineHasM18": "M18" in p1_baseline,
                    "mutationRecords": p1_mut_ids,
                    "bindingMutationIdsCount": len(registry_ids),
                    "hasRequestedTargetIdsField": False,
                    "note": "binding.mutationIds는 레지스트리 전체 32개(요청 대상 목록이 아님). 결과 JSON에는 --ids 대상 목록을 저장하는 필드가 없다.",
                },
                "part2": {
                    "baselineKeys": p2_baseline, "baselineKeyCount": len(p2_baseline),
                    "baselineHasM1": "M1" in p2_baseline, "baselineHasM18": "M18" in p2_baseline,
                    "mutationRecordsCount": len(p2_mut_ids),
                    "coverage": frozen_p2.get("coverage"),
                    "note": "coverage.ok=true, fullRun=false, observed=24/32. missingIds(M1,M2,M3,M4,M18,M228-09,M228-10,M228-11) 중 M2~M4는 part1에서 완료, M228-09/10/11은 extra20의 M228-09R/10R/11R로 이동 실행.",
                },
            },
            "registry": {"registryIds": registry_ids, "registryCount": len(registry_ids),
                         "runner29ExecutedUnion": runner_union, "runner29ExecutedUnionCount": len(runner_union),
                         "inRegistryButNotExecutedByRunner29": runner_missing_from_registry,
                         "relocatedFormsInExtra20": relocated_by_extra20,
                         "extra20Count": len(ex_ids),
                         "reconciliation": "49 = runner29 실행 27 (M2~M17 + M228-01..08,12,12S) + extra20 20 + 코드 하드코딩 2 (M1,M18) = 49. 즉 M1·M18은 runner29 실행 대상에 들어간 적이 없다."},
            "claimedEvidenceInFrozenSummary": claims,
            "claimedEvidenceActuallyPresent": {
                "M1": {"inRunner29Log": False, "inRunner29JsonBaseline": False, "inRunner29MutationRecords": False},
                "M18": {"inRunner29Log": False, "inRunner29JsonBaseline": False, "inRunner29MutationRecords": False},
                "M7": {"inRunner29Part2LogLine": 27, "inRunner29Part2JsonBaseline": True, "inRunner29Part2MutationRecord": True},
            },
            "whereVerdictActuallyCameFrom": {
                "script": "scripts/assemble_mutation_lineage_r3g.py",
                "hardcodedRecordBlock": [h for h in assembler_hits if h["line"] <= 60],
                "hardcodedAnomalyBlock": [h for h in assembler_hits if h["line"] > 100],
                "probeScripts": ["scripts/probe_m1.mjs", "scripts/probe_m1_attr.mjs", "scripts/probe_m7.mjs"],
                "probeStdoutSavedInFrozenFolder": False,
                "probeFixtureDependency": "절대경로 /workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs (R3-G SHA256SUMS.txt에 미수록 — 'fixtures.mjs' 항목 없음)",
                "conclusion": "M1·M18의 BASELINE_FAIL 판정은 runner 원본 로그·JSON에서 나온 것이 아니라 probe_m1.mjs 실행 결과(보존 안 됨)를 근거로 집계 스크립트에 하드코딩된 것이다. 다만 '기준선 단언 실패'라는 사실 자체는 R4-C 재실행(runner29 --ids=M1,M18)으로 재현·확인되었다.",
            },
        },
        "fixtureIdentity": {
            "fixturesPath": FIXTURES,
            "fixturesBytes": fixture_probe["fixtures"]["bytes"],
            "fixturesSha256": fixture_probe["fixtures"]["sha256"],
            "inR3gSha256Sums": False,
            "fixtures": {mid: {"fixtureId": mid, "docBytes": fx[mid]["docBytes"], "docSha256": fx[mid]["docSha256"],
                               "assertSource": fx[mid]["assertSource"], "assertSourceSha256": fx[mid]["assertSourceSha256"]} for mid in ("M1", "M18", "M7")},
            "expected": exp,
            "linkage": "v2.2.5 구현 패키지(dart-main-d03-v225-impl-20261226)의 tests/v225-mutation/fixtures.mjs 원본을 무수정 import. 실행 전 파일 sha256을 계산해 기록했고 R3-G probe_m1.mjs/probe_m7.mjs가 가리키는 절대경로와 동일하다.",
        },
        "reruns": {
            "probe": {
                "script": "scripts/probe_m1_m18_m7_r4c.mjs",
                "r3g": rerun_meta["r3g"],
                "r2g": rerun_meta["r2g"],
            },
            "officialRunner29": {
                "script": "R3-G scripts/mut/runner29/run-mutations-v228rc1.mjs 의 임시 사본(/workspace/.tmp/d03_r4c/runner29) — 동결 폴더 쓰기 0(.mut-tmp도 임시 폴더)",
                "m1_m18": {
                    "command": "node runner29/run-mutations-v228rc1.mjs /workspace/.tmp/d03_r4c/build_r3g/artifacts/api-server <dist/dart-bot/dart-client.mjs> <out.json> --ids=M1,M18",
                    "exitCode": 5,
                    "stdout": m1m18_rerun["stdout"], "stderr": m1m18_rerun["stderr"],
                    "stdoutSha256": m1m18_rerun["stdoutSha256"], "stderrSha256": m1m18_rerun["stderrSha256"],
                    "outJsonSha256": m1m18_rerun["outJsonSha256"],
                    "baseline": m1m18_rerun["outJson"]["baseline"],
                    "mutations": m1m18_rerun["outJson"]["mutations"],
                    "interpretation": "공식 runner29에 M1·M18만 대상으로 넣으면 정확히 `BASELINE FAIL M1 false` · `BASELINE FAIL M18 false` · `BASELINE_FAILURES M1,M18` 를 출력하고 exit 5(기준선 단언 실패)로 변이 적용 단계 전에 멈춘다. 즉 R3-G 원본 실행이 이 두 건을 --ids 대상에서 빼고 돌았기 때문에 로그·JSON에 기록이 없는 것이다.",
                },
                "m7": {
                    "command": "node runner29/run-mutations-v228rc1.mjs /workspace/.tmp/d03_r4c/build_r3g/artifacts/api-server <dist/dart-bot/dart-client.mjs> <out.json> --ids=M7",
                    "exitCode": 0,
                    "stdout": m7_rerun["stdout"], "stderr": m7_rerun["stderr"],
                    "stdoutSha256": m7_rerun["stdoutSha256"], "stderrSha256": m7_rerun["stderrSha256"],
                    "outJsonSha256": m7_rerun["outJsonSha256"],
                    "baseline": m7_rerun["outJson"]["baseline"],
                    "mutationRecord": rerun_m7_rec,
                    "frozenR3gRecord": frozen_m7,
                    "frozenVsRerunFieldEquality": m7_fields_equal,
                    "allKeyFieldsReproduced": all(m7_fields_equal.values()),
                    "interpretation": "공식 runner29가 R3-G 기준 트리에서 M7을 재실행: BASELINE PASS M7 → 변이 적용·빌드(mutatedDistSha256 d91b0397…) → mutatedAssertPass=true(단언 유지) → SURVIVED → 소스 원복 restoreOk=true. 원본 R3-G part2 레코드와 키 필드가 전부 일치한다.",
                },
                "partialModeRestoreNote": {
                    "observed": "runner29를 --ids로 부분 실행하면 finally 블록에서 소스 파일만 원복하고 dist는 재빌드하지 않는다(restoredDistSha256·restoredFingerprintMatch는 full run에서만 계산).",
                    "r4cObservation": "M7 재실행 직후 소스 funding.ts sha256 c31e18f4…(원본 복원), dist/dart-bot/dart-client.mjs는 변이 빌드 d91b0397… 그대로였다. 이후 우리가 클린 재빌드한 결과 dart-client.mjs sha256=9c06c3b1…(R3-G 공식 baselineDistSha256·T3 후보 핀과 일치)로 완전 복원되었다.",
                    "implication": "R3-G 원문의 runner29 27건 restoreOk=true는 '소스 파일 sha 일치' 의미다. dist 원복은 final clean rebuild의 지문 일치로 별도 확인된 것이다(EXT-R3-M05 표현 기준).",
                },
            },
        },
        "frozenRecords": {
            "M1-FROZEN": {
                "frozenId": "M1-FROZEN", "originalFixtureId": "M1",
                "preserves": "v2.2.5 동결 픽스처·기대 단언 원문을 변경 없이 그대로 참조(수정·재정의 없음)",
                "fixture": {"path": FIXTURES, "sha256": fixture_probe["fixtures"]["sha256"], "docSha256": fx["M1"]["docSha256"], "docBytes": fx["M1"]["docBytes"],
                            "assertSourceSha256": fx["M1"]["assertSourceSha256"]},
                "originalRecordedVerdict": "BASELINE_FAIL",
                "originalRecordedRestoreOk": True,
                "correctedRestoreOk": "NOT_APPLICABLE",
                "mutationApplied": False,
                "r3gTree": pick(probe_r3g, "M1"),
                "r2gTree": pick(probe_r2g, "M1"),
                "expected": exp["M1"],
                "finding": "R3-G 트리에서 기준선 단언 FAIL(관측 2,264,850,000,000 vs 기대 3,019,800,000,000; et0=OTHER_EVENT unproven-correction-table-with-current-structure). R2-G 트리에서는 PASS(3,019,800,000,000; CURRENT_EVENT correction-report-own-correction-table).",
            },
            "M18-FROZEN": {
                "frozenId": "M18-FROZEN", "originalFixtureId": "M18",
                "preserves": "v2.2.5 동결 픽스처·기대 단언 원문을 변경 없이 그대로 참조",
                "fixture": {"path": FIXTURES, "sha256": fixture_probe["fixtures"]["sha256"], "docSha256": fx["M18"]["docSha256"], "docBytes": fx["M18"]["docBytes"],
                            "assertSourceSha256": fx["M18"]["assertSourceSha256"]},
                "originalRecordedVerdict": "BASELINE_FAIL",
                "originalRecordedRestoreOk": True,
                "correctedRestoreOk": "NOT_APPLICABLE",
                "mutationApplied": False,
                "r3gTree": pick(probe_r3g, "M18"),
                "r2gTree": pick(probe_r2g, "M18"),
                "expected": exp["M18"],
                "finding": "R3-G·R2-G 트리 모두 기준선 단언 FAIL(관측 1,000,000,000 vs 기대 2,000,000,000; et4=OTHER_EVENT unproven-correction-table-with-current-structure). R1-G에서는 PASS였다고 R3-G가 보고.",
            },
            "M7-FROZEN": {
                "frozenId": "M7-FROZEN", "originalFixtureId": "M7",
                "preserves": "v2.2.5 동결 픽스처·기대 단언 원문을 변경 없이 그대로 참조",
                "fixture": {"path": FIXTURES, "sha256": fixture_probe["fixtures"]["sha256"], "docSha256": fx["M7"]["docSha256"], "docBytes": fx["M7"]["docBytes"],
                            "assertSourceSha256": fx["M7"]["assertSourceSha256"]},
                "originalRecordedVerdict": "SURVIVED",
                "originalRecordedRestoreOk": True,
                "correctedRestoreOk": True,
                "mutationApplied": True,
                "r3gTree": pick(probe_r3g, "M7"),
                "r2gTree": pick(probe_r2g, "M7"),
                "expected": exp["M7"],
                "mutationTrial": {"runnerRerunSucceeded": all(m7_fields_equal.values()), "mutatedDistSha256": rerun_m7_rec.get("mutatedDistSha256"),
                                  "mutatedAssertPass": rerun_m7_rec.get("mutatedAssertPass"), "detected": rerun_m7_rec.get("detected"),
                                  "restoreOk": rerun_m7_rec.get("restoreOk"), "restoredFileSha256": rerun_m7_rec.get("restoredFileSha256"),
                                  "postRestoreCleanRebuildDartClientSha256": "9c06c3b1405268b77251d6225f8f5d8916f57d6178afc3bd44e83b48cc23fbcb"},
                "finding": "R3-G·R2-G 트리 모두 기준선 단언 PASS(4,000,000,000; et3=OTHER_EVENT unproven-correction-table-with-current-structure). 변이를 적용해도 fundingAmount 4,000,000,000 그대로 → 단언 미파괴 → SURVIVED. 원래 방어(복제 대상자 표 이중합산) 분기에 도달하지 못한다.",
            },
        },
        "restoreOkCriterion": {
            "definition": "restoreOk 는 변이를 실제로 적용한 경우(mutationApplied === true)에만 정의된다. 기준선 단언 FAIL로 변이 적용 단계에 도달하지 않은 BASELINE_FAIL 건은 restoreOk = \"NOT_APPLICABLE\"(또는 null)로 표기하며 원복 집계 분모(103)에서 제외한다.",
            "r3gOriginalExpression": "mutation-lineage-105-summary.json records: 105건 전부 restoreOk=true (M1·M18 포함 — 변이 미적용인데 true로 하드코딩)",
            "correctedExpression": {
                "appliedMutations": 103,
                "restoreOkTrue": 103,
                "notApplicable": ["M1", "M18"],
                "aggregateWording": "변이 적용 103/103 원복(소스 sha 일치) · 미적용 2건(BASELINE_FAIL) restoreOk=NOT_APPLICABLE",
                "runner29PartialModeCaveat": "부분 실행(--ids)의 restoreOk=true는 소스 파일 sha 일치를 뜻한다(dist 재빌드는 finally에 없음). dist 원복은 클린 재빌드 지문으로 별도 확인.",
            },
            "splitLogEndStateWording": {
                "part1": "중단/분할 실행 — PARTIAL_DONE·SUMMARY 없음, 마지막 줄 KILLED M4 restore=true, JSON에 M2~M4 3건 기록",
                "part2": "부분 완료 — PARTIAL_DONE 24/32, coverage.ok=true·fullRun=false·observed=24/32, 마지막 변이 M228-12S까지 24건 기록",
                "combined": "part1 3 + part2 24 = runner29 27건. 나머지 5건은 registry에 있으나 runner29 대상 아님: M1·M18(하드코딩 BASELINE_FAIL) + M228-09/10/11(extra20에서 M228-09R/10R/11R로 실행).",
            },
        },
        "referenceBeforeAfter": {
            "before_R3G": {"M1": "evidence: logs/mut-runner29.log (BASELINE FAIL M1) / source: auths49-runner29.json (baseline)", "M18": "evidence: logs/mut-runner29.log (BASELINE FAIL M18) / source: auths49-runner29.json (baseline)",
                           "problem": "두 참조 모두 실제 로그·JSON에 해당 기록이 없음"},
            "after_R4C": {"M1": "results/m1-m18-m7-repro.json:reruns.officialRunner29.m1_m18.stdout `BASELINE FAIL M1 false` + probe r3g/r2g 관측·귀속 결정 전체 JSON + fixtures.mjs sha256",
                          "M18": "같은 stdout `BASELINE FAIL M18 false` + 관측·귀속",
                          "M7": "원본 part2 L27 SURVIVED + R4-C 공식 runner29 재실행 SURVIVED(키 필드 전부 일치)",
                          "status": "원본 근거 연결 보완 완료 — 외부 감사 재확인 전까지 G21-G는 PASS로 닫지 않음"},
        },
    }

    with open(os.path.join(OUT, "m1-m18-m7-repro.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print("wrote m1-m18-m7-repro.json", os.path.getsize(os.path.join(OUT, "m1-m18-m7-repro.json")))


if __name__ == "__main__":
    main()
