#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-03 v8.21 트랙 D — 02-t3-v227-crosscheck.json 조립."""
import datetime, hashlib, json, os, subprocess

OUTDIR = "/workspace/downloads/d03-v821-cde-verification-20261227"
EV = os.path.join(OUTDIR, "evidence")
TMP = "/workspace/.tmp/d03_v821_cde"

def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

compat = json.load(open(os.path.join(EV, "t3-ext08-fingerprints-compat.json")))
atomic = json.load(open(os.path.join(EV, "t3-ext08-atomic-assertions.json")))
diff = json.load(open(os.path.join(EV, "t3-ext08-full-snapshot-diff.json")))
classifier = json.load(open(os.path.join(EV, "golden63-v227-8way-summary.json")))
tg = json.load(open(os.path.join(EV, "tg-v227-rerun.json")))
m19 = json.load(open(os.path.join(OUTDIR, "03-mutation19-v227.json")))
pre_path = os.path.join(OUTDIR, "scripts/v821-t3-crosscheck-precommit.json")

def selftest_tail(p):
    lines = [l.strip() for l in open(p, encoding="utf-8").read().splitlines() if l.strip()]
    return lines[-1] if lines else None

def git_head():
    try:
        return subprocess.check_output(["git", "-C", "/workspace/dart", "rev-parse", "HEAD"], text=True).strip()
    except Exception as e:
        return f"ERROR:{e}"

evidence_files = {}
for name in sorted(os.listdir(EV)):
    p = os.path.join(EV, name)
    if os.path.isfile(p):
        evidence_files["evidence/" + name] = {"sha256": sha_file(p), "bytes": os.path.getsize(p)}

out = {
    "schema": "d03-v821-cde-trackD-v1",
    "task": "D-03 v8.21 §17 트랙 D — EXT-V227-10 교정 T3 키트로 v226↔v227 교차 실행 및 변이 19개 재실행",
    "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "approval": "#173058",
    "baselines": {
        "v226": {"distPath": "/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs", "sha256": "249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7", "bytes": 703481},
        "v227": {"distPath": "/workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs", "sha256": "aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608", "bytes": 735201},
        "dartHead": git_head(),
        "dartHeadExpected": "2d06f5234018261301610ca72474a69fda299223",
    },
    "kit": {
        "path": "/workspace/downloads/d03-v227-t3-kit-20261227",
        "sha256sumsVerified": True,
        "selftest": {"noDist": selftest_tail(os.path.join(EV, "selftest-v227-kit.txt"))},
        "selftestWithV225Dist": {"result": selftest_tail(os.path.join(EV, "selftest-v227-kit-with-v225-dist.txt"))},
    },
    "precommit": {"path": pre_path, "sha256": sha_file(pre_path), "bytes": os.path.getsize(pre_path)},
    "fingerprintGate": {
        "pins": compat["fingerprintGateEvidence"]["pins"],
        "kitLoadFrozenParser_v226": compat["fingerprintGateEvidence"]["kitLoadFrozenParser_v226"],
        "kitLoadFrozenParser_v227": compat["fingerprintGateEvidence"]["kitLoadFrozenParser_v227"],
        "kitVerifyFingerprint_v226": compat["fingerprintGateEvidence"]["kitVerifyFingerprint_v226"],
        "kitVerifyFingerprint_v227": compat["fingerprintGateEvidence"]["kitVerifyFingerprint_v227"],
        "pinnedLoader_v226": compat["fingerprintGateEvidence"]["pinnedLoader_v226"],
        "pinnedLoader_v227": compat["fingerprintGateEvidence"]["pinnedLoader_v227"],
        "tamperedV227Copy": compat["fingerprintGateEvidence"]["tamperedV227Copy"],
        "postRunVerifyFingerprint": compat["fingerprintGateEvidence"]["postRunVerifyFingerprint"],
        "allFingerprintChecksPass": compat["exit"]["allFingerprintChecksPass"],
        "note": "키트 자체 loadFrozenParser 상수는 동결 v225 전용이다(v225= fdcbc73c…). 따라서 v226·v227 모두 BASELINE_SHA_MISMATCH(3) 로 거부되는 것이 정상이며, 교차 실행은 역할별 사전 고정 지문을 대조하는 핀 로더로 수행했다. 지문 검증은 제거하지 않았다. 변조 사본(v227+66B)은 거부되었다.",
    },
    "synthetic84": {
        "assertionCount": atomic["summary"]["assertionCount"],
        "allAssertionsPassed": atomic["summary"]["allAssertionsPassed"],
        "gateVerdicts": atomic["summary"]["gateVerdicts"],
        "negativeCasesVerified": atomic["summary"]["negativeCasesVerified"],
        "negativeCases": [{"case": c["case"], "executionGate": c["executionGate"], "accuracyVerdict": c["accuracyVerdict"], "reasons": c["reasons"]} for c in atomic["negativeCases"]],
        "fixtureIds": atomic["fixtureIds"],
        "assertionGroups": [g["groupId"] for g in atomic["expectations"]["assertionGroups"]],
        "evidencePath": "evidence/t3-ext08-atomic-assertions.json",
    },
    "golden63": {
        "docCount": diff["golden63"]["docCount"],
        "changedDocs": diff["golden63"]["changedDocs"],
        "totalChanges": diff["golden63"]["totalChanges"],
        "byChangeKind": diff["golden63"]["byChangeKind"],
        "byTopLevel": diff["golden63"]["byTopLevel"],
        "distinctChangedPathCount": diff["golden63"]["distinctChangedPathCount"],
        "topChangedPaths": diff["golden63"]["topChangedPaths"],
        "reproducesFrozenComparator": diff["golden63"]["reproducesFrozenComparator"],
        "grammar": {
            "topLevelKeySetPass": compat["goldenContract"]["contractSummary"]["topLevelKeySetPass"],
            "topLevelTypePass": compat["goldenContract"]["contractSummary"]["topLevelTypePass"],
            "nestedObjectKeySetChangedDocs": compat["goldenContract"]["contractSummary"]["nestedObjectKeySetChangedDocs"],
            "nestedObjectOrderViolationDocs": compat["goldenContract"]["contractSummary"]["nestedObjectOrderViolationDocs"],
            "arrayLengthChangedDocs": compat["goldenContract"]["contractSummary"]["arrayLengthChangedDocs"],
            "arrayElementKindViolations": compat["goldenContract"]["contractSummary"]["arrayElementKindViolations"],
            "arrayHoles": compat["goldenContract"]["contractSummary"]["arrayHoles"],
        },
        "nestedObjectKeySetChanges": diff["golden63"]["nestedObjectKeySetChanges"],
        "arrayLengthChanges": diff["golden63"]["arrayLengthChanges"],
        "evidencePath": "evidence/t3-ext08-full-snapshot-diff.json",
    },
    "golden63Classifier8way": {
        "tool": "d03-v227-t3-kit-20261227/scripts/classify-golden-diff.mjs",
        "label": classifier.get("label"),
        "inputs": classifier.get("inputs", {}),
        "totals": classifier.get("totals"),
        "primaryPartition": classifier.get("primaryPartition"),
        "classificationTable": [{"index": c["index"], "key": c["key"], "label": c["label"], "count": c["count"], "primaryCount": c["primaryCount"], "ruleIds": c["ruleIds"]} for c in classifier.get("classificationTable", [])],
        "sameCauseGroups": classifier.get("sameCauseGroups"),
        "topPathPatterns": classifier.get("topPathPatterns"),
        "collisionCheck": classifier.get("collisionCheck"),
        "docs": classifier.get("docs"),
        "limits": classifier.get("limits"),
        "evidencePath": "evidence/golden63-v227-8way-summary.json",
        "note": "교정 T3 키트 분류기의 고정 레지스트리 출력이다. v226→v227 38변경은 primaryPartition 상 전부 pending_policy(PENDING-V227A-TABLE-ROLE-RECIPIENT-SUBSCRIBER) 로 분류되고, downstream_impact(DOWNSTREAM-RECIPIENT-ALLOCATION-TO-API) 교차 분류 38건, sameCause V227A-TABLE-ROLE-BOUNDARY 1문서 38건이다. 다른 6분류(컨테이너 5·실질 리프 7·교정 0·예상외 0·정상값 소실 0·동일원인 반복 0)는 primary 0이다. 이는 정확성 PASS/FAIL 판정이 아니다.",
    },
    "tg00to15": {
        "label": tg.get("label"),
        "executedAt": tg.get("executedAt"),
        "kitDir": tg.get("kitDir"),
        "summary": tg.get("summary"),
        "cases": [{"id": c.get("id"), "status": c.get("status"), "title": c.get("title")} for c in tg.get("cases", [])],
        "evidencePath": "evidence/tg-v227-rerun.json",
        "note": "TG-00~15 는 교정 T3 검수기 자체의 독립 시험이다(제품 후보 dist 비의존). 교정 키트로 재실행 16/16 PASS.",
    },
    "mutation19": {
        "path": "03-mutation19-v227.json",
        "sha256": sha_file(os.path.join(OUTDIR, "03-mutation19-v227.json")),
        "summary": m19["summary"],
        "baseline": {"distSha256": m19["baseline"]["distSha256"], "distBytes": m19["baseline"]["distBytes"], "matchesFrozen": m19["baseline"]["matchesFrozen"], "allFixturesPass": m19["baseline"]["allFixturesPass"]},
        "restored": m19["restored"],
        "mappingRelocated": [{"id": m["id"], "findLine": m["findLine"], "appliedFile": m["appliedFile"], "basis": m["basis"]} for m in m19["mapping"] if m["mappingStatus"] == "relocated"],
        "note": "M15(기존 relocated 유지)·M11(v227 V227-B 분리 이후 같은 역할 코드 줄에 재배치) 2건 relocated, 나머지 17건 원문 그대로 applicable. 19/19 baseline PASS → 변이 FAIL(killed), 변이별 원복 SHA256 일치, 원복 후 재빌드 지문 = 동결 v227.",
    },
    "originalsUnchanged": {
        "kitSha256sumCheck": "rc=0 (전 파일 OK)",
        "v227ImplSha256sumCheck": "rc=0 (전 파일 OK)",
        "v226ImplSha256sumCheck": "rc=0 (전 파일 OK)",
        "dartHeadUnchanged": git_head() == "2d06f5234018261301610ca72474a69fda299223",
    },
    "evidenceFiles": evidence_files,
    "summary": {
        "fingerprintGatePass": compat["exit"]["allFingerprintChecksPass"] is True,
        "synthetic84_v226": atomic["summary"]["allAssertionsPassed"]["v226"] is True and atomic["summary"]["gateVerdicts"]["v226"]["formalAcceptance"] is True,
        "synthetic84_v227": atomic["summary"]["allAssertionsPassed"]["v227"] is True and atomic["summary"]["gateVerdicts"]["v227"]["formalAcceptance"] is True,
        "negative7Verified": all(atomic["summary"]["negativeCasesVerified"].values()),
        "golden63ChangedDocs": diff["golden63"]["changedDocs"],
        "golden63TotalChanges": diff["golden63"]["totalChanges"],
        "golden63ReproducesFrozenComparator": diff["golden63"]["reproducesFrozenComparator"]["match"],
        "classifier8wayPrimary": classifier.get("primaryPartition"),
        "tgPass": tg["summary"]["pass"],
        "tgFail": tg["summary"]["fail"],
        "mutationKilled": m19["summary"]["killed"],
        "mutationRelocated": m19["summary"]["relocated"],
        "mutationRestoredFingerprint": m19["summary"]["restoredFingerprintMatch"],
    },
    "boundaries": [
        "제품·동결 산출물·키트·/workspace/dart 무수정. 임시 트리는 /workspace/.tmp/d03_v821_cde/ 에서만 사용하며 종료 시 삭제.",
        "운영 DB·외부 API·실발송·Gemini 호출·GitHub 쓰기·Codex 호출 없음.",
        "하네스 84단언은 검수용 합성 6픽스처에 대한 사전 고정 기대이며 업무 정확성 최종 T3 합격 판정이 아니다(정식 assertion-map 은 미동결).",
        "8분류는 교정 키트 분류기의 고정 레지스트리 결과이고 정확성 판정이 아니다.",
    ],
}

p = os.path.join(OUTDIR, "02-t3-v227-crosscheck.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(json.dumps({"out": p, "sha256": sha_file(p), "summary": out["summary"]}, ensure_ascii=False, indent=1))
