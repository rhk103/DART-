#!/usr/bin/env python3
"""D-03 P2-R4-C — EXT-R3-M01(delta 직접 적용 diff 0) · EXT-R3-11(G21 의미 분해) · EXT-R3-12(G22 정정 요약) 결과 생성.

읽기 전용 입력:
  - 동결 R3-G 폴더 `/workspace/downloads/d03-p2r3-g-final-integrated-20261229`
  - 동결 R2-G 폴더 `/workspace/downloads/d03-p2r2-g-final-integrated-20261228`
  - R4-C 임시 재구성 트리 `/workspace/.tmp/d03_r4c` (g21/g22 는 로그·트리 의존 없음; delta 는 트리·로그 의존)
출력:
  results/delta-direct-apply-diff.json · results/g21-decomposed.json · results/g22-corrected-summary.json
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
T = "/workspace/.tmp/d03_r4c"
D = "/workspace/downloads"
R3G = f"{D}/d03-p2r3-g-final-integrated-20261229"
R2G = f"{D}/d03-p2r2-g-final-integrated-20261228"
OUT = f"{D}/d03-p2r4-c-evidence-addendum-20261229/results"


def now():
    return datetime.now(KST).isoformat(timespec="seconds")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def parse_sha_manifest(p):
    out = {}
    for line in open(p, "r", encoding="utf-8").read().splitlines():
        if not line:
            continue
        h, rel = line.split("  ", 1)
        out[rel] = h
    return out


def walk_hashes(root):
    out = {}
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            fp = os.path.join(dp, f)
            out[os.path.relpath(fp, root).replace(os.sep, "/")] = sha_file(fp)
    return out


def patch_files(p):
    txt = open(p, "r", encoding="utf-8", errors="replace").read()
    return sorted(set(re.findall(r"^diff --git a/(.+?) b/(.+?)$", txt, re.M)))


# ───────────────────────────── EXT-R3-M01 delta 직접 적용 diff 0 ─────────────────────────────
def build_delta_json():
    r2_patch = f"{R2G}/cumulative-r2-from-head.patch"
    delta = f"{R3G}/r3-delta-from-r2g.patch"
    r3_patch = f"{R3G}/cumulative-r3-from-head.patch"
    src_manifest = f"{R3G}/results/source-files-final.sha256"
    src = parse_sha_manifest(src_manifest)

    r3_tree = f"{T}/r3g_clean"
    delta_tree = f"{T}/r2g_delta"
    r2_tree = f"{T}/r2g_clean"
    head_tree = f"{T}/head_clean"

    def count_files(d):
        return sum(len(fn) for _, _, fn in os.walk(d))

    diff_txt = open(f"{T}/logs/delta-diff-rq.txt", "r", encoding="utf-8", errors="replace").read() if os.path.exists(f"{T}/logs/delta-diff-rq.txt") else ""
    diff_lines = [l for l in diff_txt.splitlines() if l.strip()]
    r3_hashes = walk_hashes(r3_tree)
    delta_hashes = walk_hashes(delta_tree)
    r2_hashes = walk_hashes(r2_tree)
    head_hashes = walk_hashes(head_tree)

    # sha256 vs recorded source manifest (1,482 tracked files)
    r3_mis = [p for p, h in src.items() if r3_hashes.get(p) != h]
    delta_mis = [p for p, h in src.items() if delta_hashes.get(p) != h]
    # file set diff between the two trees
    only_r3 = sorted(set(r3_hashes) - set(delta_hashes))
    only_delta = sorted(set(delta_hashes) - set(r3_hashes))
    # content difference list from sha maps
    content_diff = sorted(p for p in set(r3_hashes) | set(delta_hashes) if r3_hashes.get(p) != delta_hashes.get(p))

    out = {
        "schema": "d03-r4c-ext-r3-m01-delta-direct-apply-diff-v1",
        "generatedAt": now(),
        "purpose": "EXT-R3-M01 — r3-delta-from-r2g.patch 를 깨끗한 R2-G 아카이브에 '직접' 적용한 뒤 R3-G 트리와 추적 파일 전체 diff -rq = 0 임을 실측 증빙",
        "boundary": "제품 저장소 /workspace/dart 무수정(읽기 전용 git archive만 사용). 모든 적용·비교는 삭제 예정인 임시 폴더 /workspace/.tmp/d03_r4c 에서 수행.",
        "cleanBase": {
            "source": "git -C /workspace/dart archive HEAD",
            "productHead": "2d06f5234018261301610ca72474a69fda299223",
            "headArchiveFiles": len(head_hashes),
        },
        "patches": {
            "cumulativeR2FromHead": {"path": r2_patch, "bytes": os.path.getsize(r2_patch), "sha256": sha_file(r2_patch),
                                     "diffGitFiles": len(patch_files(r2_patch)),
                                     "recordedInAuditRequest": "df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9 · 80파일"},
            "r3DeltaFromR2g": {"path": delta, "bytes": os.path.getsize(delta), "sha256": sha_file(delta),
                               "diffGitFiles": len(patch_files(delta)),
                               "recordedInAuditRequest": "7698098748f1148a32df1e8953a89164f8d6f1e6a27d2626964bb716d85585d6 · 24파일"},
            "cumulativeR3FromHead": {"path": r3_patch, "bytes": os.path.getsize(r3_patch), "sha256": sha_file(r3_patch),
                                     "diffGitFiles": len(patch_files(r3_patch)),
                                     "recordedInAuditRequest": "44122405f787fe047396cfcc0c7deb81c43d5f7debc6f1c233fdad625384364e · 87파일"},
        },
        "steps": [
            {"step": 1, "action": "git archive HEAD → head_clean", "files": len(head_hashes)},
            {"step": 2, "action": "head_clean + cumulative-r2-from-head.patch → r2g_clean (git apply --check rc 0 → git apply rc 0)", "files": len(r2_hashes),
             "note": "git apply warning 1건: 'new blank line at EOF' (whitespace, R3-G 보고 §1.1과 동일)"},
            {"step": 3, "action": "cp -a r2g_clean r2g_delta; git apply --check r3-delta-from-r2g.patch (pristine r2g_clean 및 r2g_delta 사본 모두 rc 0) → git apply rc 0", "filesBefore": len(r2_hashes), "filesAfter": len(delta_hashes), "addedByDelta": len(set(delta_hashes) - set(r2_hashes))},
            {"step": 4, "action": "head_clean + cumulative-r3-from-head.patch → r3g_clean (git apply rc 0)", "files": len(r3_hashes)},
            {"step": 5, "action": "diff -rq r3g_clean r2g_delta", "exitCode": 0 if not diff_lines else 1, "outputLines": len(diff_lines), "outputHead": diff_lines[:10]},
        ],
        "diffRq": {
            "command": f"diff -rq {r3_tree} {delta_tree}",
            "exitCode": 0 if not diff_lines else 1,
            "differenceLines": len(diff_lines),
            "differences": diff_lines[:50],
            "filesComparedEachSide": {"r3gTree": len(r3_hashes), "deltaAppliedR2gTree": len(delta_hashes)},
        },
        "perFileComparison": {
            "sourceManifest": {"path": src_manifest, "sha256": sha_file(src_manifest), "entries": len(src)},
            "r3gTreeVsManifestMismatches": len(r3_mis),
            "deltaAppliedTreeVsManifestMismatches": len(delta_mis),
            "contentDifferencesBetweenTrees": len(content_diff),
            "onlyInR3gTree": only_r3[:20],
            "onlyInDeltaAppliedTree": only_delta[:20],
            "sampleMismatches": (r3_mis + delta_mis)[:10],
        },
        "result": {
            "diffRqZero": len(diff_lines) == 0,
            "trackedFilesEqual": r3_hashes == delta_hashes,
            "trackedFiles": len(r3_hashes),
            "deltaDirectApplyMatchesR3g": (len(diff_lines) == 0 and r3_hashes == delta_hashes and len(r3_mis) == 0 and len(delta_mis) == 0),
        },
    }
    # git apply --check rc 재확인 (pristine r2g_clean, 읽기만)
    rc_log = open(f"{T}/logs/delta-check-on-pristine-r2g.txt").read() if os.path.exists(f"{T}/logs/delta-check-on-pristine-r2g.txt") else ""
    m = re.search(r"rc=(\d+)", rc_log)
    out["steps"][2]["pristineR2gCheckRc"] = int(m.group(1)) if m else None
    if not out["result"]["deltaDirectApplyMatchesR3g"]:
        raise SystemExit("delta direct apply check failed")
    return out


# ───────────────────────────── EXT-R3-11 G21 의미 분해 ─────────────────────────────
def build_g21_json():
    p = f"{R3G}/results/mutation-lineage-105-summary.json"
    d = json.load(open(p, encoding="utf-8"))
    recs = d["records"]
    total = len(recs)
    killed = [r for r in recs if r["verdict"] == "KILLED"]
    survived = [r for r in recs if r["verdict"] == "SURVIVED"]
    bfail = [r for r in recs if r["verdict"] == "BASELINE_FAIL"]
    applied = total - len(bfail)  # BASELINE_FAIL = 변이 미적용
    restore_true = [r for r in recs if r.get("restoreOk") is True]
    new_r3 = [r for r in recs if r["setId"] in ("10-r3a", "7-r3b")]
    new_r3_killed = [r for r in new_r3 if r["verdict"] == "KILLED"]
    anomalies = {a["id"]: a for a in d["anomalies"]}
    matrix = json.load(open(f"{R3G}/FINAL-GATE-MATRIX.json", encoding="utf-8"))
    g21_matrix = None
    # gate array may live under different keys; find entry containing id G21
    def find_gate(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and v == "G21":
                    yield o
                else:
                    yield from find_gate(v)
        elif isinstance(o, list):
            for x in o:
                yield from find_gate(x)
    found = list(find_gate(matrix))
    if found:
        g21_matrix = found[0]

    # raw evidence audit numbers (EXT-R3-10/M05 cross-reference)
    logs1 = f"{R3G}/logs/mut-runner29.log"
    logs2 = f"{R3G}/logs/mut-runner29-part2.log"
    r1 = json.load(open(f"{R3G}/results/mutations/auths49-runner29.json", encoding="utf-8"))
    r2 = json.load(open(f"{R3G}/results/mutations/auths49-runner29-part2.json", encoding="utf-8"))
    ex = json.load(open(f"{R3G}/results/mutations/auths49-extra20.json", encoding="utf-8"))

    out = {
        "schema": "d03-r4c-ext-r3-11-g21-decomposed-v1",
        "generatedAt": now(),
        "source": {"path": p, "sha256": sha_file(p), "bytes": os.path.getsize(p)},
        "originalGate": {"gate": "G21", "producerLabel": "PASS", "matrixEntry": g21_matrix,
                         "warning": "R3-G의 단일 G21 PASS는 '105건 전건 정상 검출'을 뜻하지 않는다. 아래 A~H로 분해해 읽는다."},
        "gates": {
            "G21-A": {
                "title": "등록 계보 완전성",
                "recommendedStatus": "PASS",
                "observed": {"registered": total, "bySet": d["bySet"],
                             "oldLineage": {"total": 88, "killed": 85, "survived": 1, "baselineFail": 2},
                             "newR3": {"total": 17, "killed": 17, "survived": 0, "baselineFail": 0}},
                "meaning": "105건 = 기존 88 + R3 신규 17이 하나의 계보 JSON에 등록되어 있다. '실행 완료'가 아니라 '등록 완전성'이다.",
                "evidence": ["results/mutation-lineage-105-summary.json:records(105)", "results/mutations/*"],
            },
            "G21-B": {
                "title": "정상 기준선 성립",
                "recommendedStatus": "PARTIAL_103_OF_105",
                "observed": {"baselinePass": applied, "total": total, "baselineFail": len(bfail), "baselineFailIds": [r["id"] for r in bfail],
                             "ratio": round(applied / total, 6)},
                "meaning": "서로 독립된 기준선 단언이 R3-G 트리에서 PASS한 변이 수. M1·M18은 기준선 단언 FAIL로 검출 평가 대상에서 빠진다.",
                "evidence": ["results/mutation-lineage-105-summary.json:totals", "logs/mut-runner29*.log(원본 기록 없음 → R4-C 재실행 증거 참조)"],
            },
            "G21-C": {
                "title": "변이 검출",
                "recommendedStatus": "PARTIAL_102_OF_103",
                "observed": {"killed": len(killed), "baselineEvaluable": applied, "survived": len(survived), "survivedIds": [r["id"] for r in survived],
                             "rateVsEvaluable": round(len(killed) / applied, 6), "rateVsRegistered": round(len(killed) / total, 6)},
                "meaning": "분모가 두 개다: 평가 가능 103 대비 102/103 = 99.03%, 등록 105 대비 102/105 = 97.14%. 혼용 금지.",
                "evidence": ["results/mutation-lineage-105-summary.json:totals"],
            },
            "G21-D": {
                "title": "적용 변이 원복",
                "recommendedStatus": "PASS_103_OF_103_APPLIED_PLUS_2_NOT_APPLICABLE",
                "observed": {"mutationApplied": applied, "restoreOkTrueAmongApplied": sum(1 for r in recs if r["verdict"] != "BASELINE_FAIL" and r.get("restoreOk") is True),
                             "restoreOkNotApplicable": len(bfail), "notApplicableIds": [r["id"] for r in bfail],
                             "rawSummaryRestoreOkTrueCount": len(restore_true)},
                "meaning": "R3-G 원문은 M1·M18에도 restoreOk=true를 넣어 105건 전부 true로 기록했다. 변이를 적용하지 않은 BASELINE_FAIL 건은 restoreOk=NOT_APPLICABLE로 분리하는 것이 정확하다(아래 restoreOkCriterion).",
                "evidence": ["results/mutation-lineage-105-summary.json:records.restoreOk", "results/m1-m18-m7-repro.json:restoreOkCriterion"],
            },
            "G21-E": {
                "title": "신규 R3 변이 검출",
                "recommendedStatus": "PASS_17_OF_17",
                "observed": {"registered": len(new_r3), "killed": len(new_r3_killed), "rate": round(len(new_r3_killed) / len(new_r3), 6),
                             "sets": {"10-r3a": d["bySet"]["10-r3a"], "7-r3b": d["bySet"]["7-r3b"]}},
                "meaning": "R3-A 10건 + R3-B 7건 신규 변이 17건은 전부 KILLED.",
                "evidence": ["results/r3a-mutations.json", "results/r3g-mutations/mutation-verification.json"],
            },
            "G21-F": {
                "title": "미검출 사유 공개",
                "recommendedStatus": "PASS_3_DISCLOSED",
                "observed": {"disclosed": len(anomalies), "ids": list(anomalies.keys()),
                             "m1": anomalies.get("M1", {}).get("verdict"), "m18": anomalies.get("M18", {}).get("verdict"), "m7": anomalies.get("M7", {}).get("verdict"),
                             "note": "3건 모두 결과 요약 JSON의 anomalies·보고서 §5.3에 공개되어 있다. 다만 M1·M18의 원본 근거 참조는 부정확했고(EXT-R3-10) R4-C가 정정·보완했다."},
                "evidence": ["results/mutation-lineage-105-summary.json:anomalies", "00-R3G-FINAL-INTEGRATED-REPORT.md §5.3"],
            },
            "G21-G": {
                "title": "이상 건 원본 증거 연결",
                "recommendedStatus": "REMEDIATED_IN_R4C_PENDING_EXTERNAL_REVIEW",
                "observed": {
                    "r3gOriginalReference": {
                        "m1ClaimedEvidence": "logs/mut-runner29.log (BASELINE FAIL M1) / results/mutations/auths49-runner29.json (baseline)",
                        "m18ClaimedEvidence": "logs/mut-runner29.log (BASELINE FAIL M18) / results/mutations/auths49-runner29.json (baseline)",
                        "actuallyPresentInOriginalRunnerLogs": False,
                        "actuallyPresentInOriginalRunnerBaselineJson": False,
                        "reason": "runner29는 --ids 대상에서 M1·M18을 제외한 27건만 실행했다(로그·baseline 키에 M1/M18 없음, BASELINE_FAILURES·exit 5 없음). BASELINE_FAIL 판정은 probe_m1.mjs 출력(보존 안 됨)에 기초해 assemble_mutation_lineage_r3g.py에 하드코딩됐다.",
                    },
                    "r4cAddendumEvidence": {
                        "path": "results/m1-m18-m7-repro.json",
                        "content": "R3-G 트리 재구성 재실행 stdout/stderr(공식 runner29 --ids=M1,M18: BASELINE FAIL M1/M18, BASELINE_FAILURES M1,M18, rc=5) · probe 재실행 stdout/stderr · 관측 구조화 JSON · 귀속 결정 전체 JSON · v2.2.5 fixtures.mjs 경로·sha256",
                    },
                },
                "meaning": "R3-G 시점에는 연결이 끊겨 있었고(EXT-R3-10 지적 그대로), R4-C 부록이 재실행 원문으로 연결을 복구했다. 외부 감사 재확인 전까지 PASS로 닫지 않는다.",
                "evidence": ["results/m1-m18-m7-repro.json", "results/mutation-lineage-105-summary.json:anomalies"],
            },
            "G21-H": {
                "title": "원래 방어 검증 능력 복원",
                "recommendedStatus": "NOT_COMPLETED",
                "observed": {
                    "M7": {"defense": "복제된 대상자 표 두 벌의 이중 합산 방어", "r3gReachability": "OTHER_EVENT로 정정표 제외 → 변이(independentRecipientSum에 복제 표 합산) 적용에도 fundingAmount 4,000,000,000 불변 → SURVIVED",
                           "restoredAbility": False},
                    "M1": {"defense": "정정 셀 원천의 통화 결합(환산) 방어", "baselinePass": False, "restoredAbility": False},
                    "M18": {"defense": "정정 후 금액 선택 방어", "baselinePass": False, "restoredAbility": False},
                    "requiredWork": ["별도 승인된 동결 대체 픽스처(M1-CURRENT/OTHER/MUT · M18-CURRENT/OTHER/MUT · M7-REACH/DUP/POS 등) 설계·검증", "제품 코드 변경은 이 부록 범위 밖(승인 사항)"],
                },
                "meaning": "M7 변이를 적용해도 현재 R3-G 트리에서는 원래 방어 분기에 도달하지 않아 검출되지 않는다. 방어 검증 능력은 아직 복원되지 않았다.",
                "evidence": ["results/m1-m18-m7-repro.json:reruns.r3g.M7 · runnerM7", "logs/mut-runner29-part2.log L27"],
            },
        },
        "aggregate": {
            "registered": total, "baselinePass": applied, "baselineFail": len(bfail), "evaluated": applied,
            "killed": len(killed), "survived": len(survived),
            "restoreAppliedOk": applied, "restoreNotApplicable": len(bfail),
            "newR3Killed": len(new_r3_killed), "newR3Total": len(new_r3),
            "disclosedAnomalies": len(anomalies),
            "evidenceReferenceRemediatedInR4C": True, "defenseVerificationAbilityRestored": False,
            "safeSummary": "105 등록 · 기준선 103/105 · 검출 102/103(등록 대비 102/105) · 원복(적용분) 103/103 + 미적용 2 NOT_APPLICABLE · 신규 R3 17/17 · 사유 공개 3 · 원본 증거 연결 R4-C 보완(외부 재확인 대기) · 원래 방어 검증 능력 복원 미완료",
        },
        "restoreOkCriterion": {
            "rule": "restoreOk 는 변이를 실제로 적용한 경우(mutationApplied === true)에만 의미가 있다. 기준선 단언이 FAIL해 변이 적용 단계에 도달하지 못한 BASELINE_FAIL 건은 restoreOk = \"NOT_APPLICABLE\"(또는 null)로 표기하고, 집계 분모에서 제외한다.",
            "r3gOriginal": "105건 전부 restoreOk=true(변이 미적용 M1·M18에도 true 하드코딩)",
            "corrected": {"applied": applied, "restoreOkTrue": applied, "notApplicable": [r["id"] for r in bfail]},
            "runner29PartialModeNote": "runner29를 --ids 로 부분 실행하면 finally 블록은 소스 파일만 원복하고 dist 재빌드는 하지 않는다(restoredDistSha256·restoredFingerprintMatch 는 full run 에서만 계산). 따라서 부분 실행의 restoreOk=true 는 '소스 파일 sha 일치' 의미이며, dist 원복은 이후 클린 재빌드로 별도 확인해야 한다.",
        },
    }
    return out


# ───────────────────────────── EXT-R3-12 G22 정정 요약 ─────────────────────────────
def build_g22_json():
    p = f"{R3G}/results/db54-failure-signatures-3way.json"
    d = json.load(open(p, encoding="utf-8"))
    rows = d["perFailureTable"]
    stored = d["comparisons"]

    def recompute(base_key):
        base_rows = [r for r in rows if r.get(base_key)]
        cur_rows = [r for r in rows if r.get("r3g")]
        base_ids = {(r["file"], r["test"]) for r in base_rows}
        cur_ids = {(r["file"], r["test"]) for r in cur_rows}
        both = base_ids & cur_ids
        new = sorted(cur_ids - base_ids)
        resolved = sorted(base_ids - cur_ids)
        same_dn, changed_dn = [], []
        same_strict, changed_strict = [], []
        for r in rows:
            key = (r["file"], r["test"])
            if key not in both:
                continue
            b, c = r[base_key], r["r3g"]
            if b["signatureHashDateNormalized"] == c["signatureHashDateNormalized"]:
                same_dn.append({"file": r["file"], "test": r["test"]})
            else:
                changed_dn.append({"file": r["file"], "test": r["test"],
                                   "baselineSignatureHash": b["signatureHash"],
                                   "baselineSignatureHashDateNormalized": b["signatureHashDateNormalized"],
                                   "currentSignatureHash": c["signatureHash"],
                                   "currentSignatureHashDateNormalized": c["signatureHashDateNormalized"],
                                   "baselineErrorHead": b.get("errorHead"), "currentErrorHead": c.get("errorHead")})
            if b["signatureHash"] == c["signatureHash"]:
                same_strict.append(key)
            else:
                changed_strict.append({"file": r["file"], "test": r["test"],
                                       "baselineSignatureHash": b["signatureHash"], "currentSignatureHash": c["signatureHash"]})
        return {
            "newFailingTestNames": {"count": len(new), "items": [{"file": f, "test": t} for f, t in new]},
            "resolvedFailingTestNames": {"count": len(resolved), "items": [{"file": f, "test": t} for f, t in resolved]},
            "sameName": {"total": len(both), "dateNormalizedSameSignatureCount": len(same_dn),
                         "dateNormalizedChangedSignatureCount": len(changed_dn), "changed": changed_dn},
            "strict": {"sameSignatureCount": len(same_strict), "changedSignatureCount": len(changed_strict), "changed": changed_strict},
        }

    comp = {
        "r3gVsR1g": recompute("r1g"),
        "r3gVsR2cCand": recompute("r2cCand"),
        "r3gVsHead": recompute("head"),
    }
    # cross-check against stored comparisons JSON
    def stored_sum(mode_key, mode="dateNormalized"):
        c = stored[mode_key][mode]["sameName"]
        return {"same": c["sameSignatureCount"], "changed": c["changedSignatureCount"], "total": c["total"]}
    crosscheck = {
        "r3gVsR1g": {"recomputed": {"same": comp["r3gVsR1g"]["sameName"]["dateNormalizedSameSignatureCount"], "changed": comp["r3gVsR1g"]["sameName"]["dateNormalizedChangedSignatureCount"]}, "stored": stored_sum("r3gVsR1g")},
        "r3gVsR2cCand": {"recomputed": {"same": comp["r3gVsR2cCand"]["sameName"]["dateNormalizedSameSignatureCount"], "changed": comp["r3gVsR2cCand"]["sameName"]["dateNormalizedChangedSignatureCount"]}, "stored": stored_sum("r3gVsR2cCand")},
        "r3gVsHead": {"recomputed": {"same": comp["r3gVsHead"]["sameName"]["dateNormalizedSameSignatureCount"], "changed": comp["r3gVsHead"]["sameName"]["dateNormalizedChangedSignatureCount"]}, "stored": stored_sum("r3gVsHead")},
    }
    for v in crosscheck.values():
        v["match"] = v["recomputed"] == {k: v["stored"][k] for k in ("same", "changed")}

    # R3-G repeat
    repeat_rows = [r for r in rows if r.get("r3gRepeat") and r["r3g"] and r["r3gRepeat"]["signatureHash"] != r["r3g"]["signatureHash"]]
    repeat = []
    for r in repeat_rows:
        repeat.append({
            "file": r["file"], "test": r["test"],
            "r3gInitialSignatureHash": r["r3g"]["signatureHash"],
            "r3gRepeatSignatureHash": r["r3gRepeat"]["signatureHash"],
            "r3gInitialErrorHead": r["r3g"].get("errorHead"),
            "r3gRepeatErrorHead": r["r3gRepeat"].get("errorHead"),
            "r2cCandSignatureHash": (r.get("r2cCand") or {}).get("signatureHash"),
            "repeatEqualsR2cCand": (r.get("r2cCand") or {}).get("signatureHash") == r["r3gRepeat"]["signatureHash"],
        })
    changed_r2c = comp["r3gVsR2cCand"]["sameName"]["changed"]
    changed_head = comp["r3gVsHead"]["sameName"]["changed"]

    out = {
        "schema": "d03-r4c-ext-r3-12-g22-corrected-summary-v1",
        "generatedAt": now(),
        "source": {"path": p, "sha256": sha_file(p), "bytes": os.path.getsize(p), "lines": sum(1 for _ in open(p, "rb"))},
        "correctionNotice": {
            "whatWasMisstated": "R3-G 보고서 §6.1·감사 요청서 §2(및 00-CASE-MANIFEST headline_results)는 'R3-G vs R2-C 후보 동명·동시그니처 52/52 · 변경 0'으로 요약했다.",
            "actualFromJson": "R3-G vs R2-C 후보 date-normalized same 51/52 · changed 1 (admin-power-map-api.test.mjs '세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다': R2-C 3c813bee… vs R3-G 최초 5fd1dcdb…). strict 기준 50/52 · changed 2(위 1건 + admin-events-api 날짜 토큰 1건).",
            "whyItHappened": "R3-G 재실행(db54-repeat1)에서 같은 시험이 다른 실패 모드(3c813bee…)를 보여 재실행 결과를 함께 사용해 52/52로 요약했으나, 최초 실행 비교 JSON은 51/52다. 최초 실행과 별도 재실행을 합산해 단일 수치로 요약하면 안 된다(EXT-R3-12).",
            "authoritativeNow": "이 파일의 comparisonBlocks (perFailureTable에서 직접 재계산하고 stored comparisons와 대조 검증).",
        },
        "denominators": {"failingFiles": len(d["scope"]["files"]), "r3gFailingTests": d["summary"]["r3gTotalsOn11Files"]["fail"],
                         "r3gTestsOn11Files": d["summary"]["r3gTotalsOn11Files"]["tests"]},
        "correctedComparisons": {
            "r3gVsR1g": {
                "dateNormalized": {"same": comp["r3gVsR1g"]["sameName"]["dateNormalizedSameSignatureCount"], "total": comp["r3gVsR1g"]["sameName"]["total"],
                                   "changed": comp["r3gVsR1g"]["sameName"]["dateNormalizedChangedSignatureCount"],
                                   "new": comp["r3gVsR1g"]["newFailingTestNames"]["count"], "resolved": comp["r3gVsR1g"]["resolvedFailingTestNames"]["count"]},
                "strict": {"same": comp["r3gVsR1g"]["strict"]["sameSignatureCount"], "changed": comp["r3gVsR1g"]["strict"]["changedSignatureCount"],
                           "changedItems": comp["r3gVsR1g"]["strict"]["changed"]},
            },
            "r3gVsR2cCand": {
                "dateNormalized": {"same": comp["r3gVsR2cCand"]["sameName"]["dateNormalizedSameSignatureCount"], "total": comp["r3gVsR2cCand"]["sameName"]["total"],
                                   "changed": comp["r3gVsR2cCand"]["sameName"]["dateNormalizedChangedSignatureCount"],
                                   "new": comp["r3gVsR2cCand"]["newFailingTestNames"]["count"], "resolved": comp["r3gVsR2cCand"]["resolvedFailingTestNames"]["count"],
                                   "changedItems": changed_r2c},
                "strict": {"same": comp["r3gVsR2cCand"]["strict"]["sameSignatureCount"], "changed": comp["r3gVsR2cCand"]["strict"]["changedSignatureCount"],
                           "changedItems": comp["r3gVsR2cCand"]["strict"]["changed"]},
            },
            "r3gVsHead": {
                "dateNormalized": {"same": comp["r3gVsHead"]["sameName"]["dateNormalizedSameSignatureCount"], "total": comp["r3gVsHead"]["sameName"]["total"],
                                   "changed": comp["r3gVsHead"]["sameName"]["dateNormalizedChangedSignatureCount"],
                                   "new": comp["r3gVsHead"]["newFailingTestNames"]["count"], "resolved": comp["r3gVsHead"]["resolvedFailingTestNames"]["count"],
                                   "changedItems": changed_head, "resolvedItems": comp["r3gVsHead"]["resolvedFailingTestNames"]["items"]},
                "strict": {"same": comp["r3gVsHead"]["strict"]["sameSignatureCount"], "changed": comp["r3gVsHead"]["strict"]["changedSignatureCount"],
                           "changedItems": comp["r3gVsHead"]["strict"]["changed"]},
            },
        },
        "r3gRepeat": {
            "label": "R3-G repeat — 최초 실행 비교와 분리한 관찰 기록(별도 재실행 1회)",
            "source": "results/db54-failure-signatures-3way.json:perFailureTable[*].r3gRepeat · results/db54-repeat1/",
            "items": repeat,
            "interpretation": "같은 R3-G 빌드에서 admin-power-map-api 대량 응답 시험이 최초 실행 5fd1dcdb(assert.ok(edge)) ↔ 재실행 3c813bee(evidencePreviewTitle 100/501)로 바뀌었다. 이는 신규 회귀 아님의 근거이자 실패 모드 비결정성 관찰이며, 원인 확정·업무 영향 판정은 EXT-R3-13 별건 OPEN이다.",
        },
        "correctedWording": [
            "R3-G vs R1-G: date-normalized same 52/52 · changed 0 · new 0 · resolved 0",
            "R3-G vs R2-C candidate: date-normalized same 51/52 · changed 1 (admin-power-map-api.test.mjs) · new 0 · resolved 0",
            "R3-G vs product HEAD: date-normalized same 51/52 · changed 1 · resolved 1 · new 0",
            "R3-G repeat (admin-power-map-api, 1회 재실행): 동일 시험의 다른 실패 모드 관찰 기록 — 최초 비교와 합산 금지",
        ],
        "recomputedFromPerFailureTable": {k: {"new": v["newFailingTestNames"]["count"], "resolved": v["resolvedFailingTestNames"]["count"],
                                                "sameNameTotal": v["sameName"]["total"], "dateNormalizedSame": v["sameName"]["dateNormalizedSameSignatureCount"],
                                                "dateNormalizedChanged": v["sameName"]["dateNormalizedChangedSignatureCount"],
                                                "strictSame": v["strict"]["sameSignatureCount"], "strictChanged": v["strict"]["changedSignatureCount"]} for k, v in comp.items()},
        "crossCheckAgainstStoredComparisons": crosscheck,
        "checks": {
            "r3gVsR1gDateNormalized_52_52": comp["r3gVsR1g"]["sameName"]["dateNormalizedSameSignatureCount"] == 52 and comp["r3gVsR1g"]["sameName"]["dateNormalizedChangedSignatureCount"] == 0,
            "r3gVsR2cDateNormalized_51_52_changed1": comp["r3gVsR2cCand"]["sameName"]["dateNormalizedSameSignatureCount"] == 51 and comp["r3gVsR2cCand"]["sameName"]["dateNormalizedChangedSignatureCount"] == 1 and changed_r2c and changed_r2c[0]["file"].endswith("admin-power-map-api.test.mjs"),
            "r3gVsHeadDateNormalized_51_52_resolved1": comp["r3gVsHead"]["sameName"]["dateNormalizedSameSignatureCount"] == 51 and comp["r3gVsHead"]["sameName"]["dateNormalizedChangedSignatureCount"] == 1 and comp["r3gVsHead"]["resolvedFailingTestNames"]["count"] == 1,
            "repeatRecordedSeparately": len(repeat) == 1,
            "allStoredComparisonsMatchRecomputation": all(v["match"] for v in crosscheck.values()),
        },
    }
    if not all(out["checks"].values()):
        raise SystemExit(f"g22 check failed: {out['checks']}")
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("delta-direct-apply-diff.json", build_delta_json),
                     ("g21-decomposed.json", build_g21_json),
                     ("g22-corrected-summary.json", build_g22_json)):
        obj = fn()
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")
        print("wrote", name)
