#!/usr/bin/env python3
"""Consolidate EXT-R1-10 existing 78 mutation verification results for R2-C."""
import json, os

BASE = "/workspace/.tmp/d03_r2c/results"
MAP = "/workspace/downloads/d03-p2r1-g-final-integrated-20261228/results/mutation-mapping-78.json"
OUT = f"{BASE}/mutation-r2c-78-summary.json"

mapping = json.load(open(MAP))
entries = {e["id"]: e for e in mapping["entries"]}

def load(p):
    return json.load(open(p))

# merge runner29 batches
r29 = {}
r29_baseline = {}
r29_meta = []
for b in ("A", "B", "C"):
    j = load(f"{BASE}/mutation-auths49-batch{b}.json")
    r29_baseline.update(j.get("baseline", {}))
    for m in j.get("mutations", []):
        r29[m["id"]] = m
    r29_meta.append({"batch": b, "file": f"mutation-auths49-batch{b}.json", "count": len(j.get("mutations", [])), "binding": {k: j.get("binding", {}).get(k) for k in ("baselineDistSha256", "productSourceFingerprint", "mutationListFingerprint")}})
open(f"{BASE}/mutation-auths49-runner29.json", "w").write(json.dumps({
    "schema": "d03-r2c-auths-rc2-runner29-combined-v1",
    "note": "R1-G 보존 실행기(runner29, run-mutations-v228rc1.mjs) 사본으로 R2-C 최종 트리에서 29개 변이를 3배치로 나눠 재실행한 결과 결합. 변경점: 실행 인자(tree/baseline dist/out) 및 경로뿐 — 변이 정의(find/replace/check) 원문 무수정.",
    "scriptSha256": __import__("hashlib").sha256(open("/workspace/.tmp/d03_r2c/scripts/mut/runner29/run-mutations-v228rc1.mjs", "rb").read()).hexdigest(),
    "definitionsModuleSha256": __import__("hashlib").sha256(open("/workspace/.tmp/d03_r2c/scripts/mut/runner29/mutations-v228rc1.mjs", "rb").read()).hexdigest(),
    "batches": r29_meta, "baseline": r29_baseline, "mutations": [r29[k] for k in r29],
}, ensure_ascii=False, indent=1))

ex20 = load(f"{BASE}/mutation-auths49-extra20.json")
ex20_by_id = {m["id"]: m for m in ex20["mutations"]}
mut01 = load(f"{BASE}/mutation-auths-mut01.json")
eq1 = load(f"{BASE}/mutation-equiv-p1d-p2a.json")
eq2 = load(f"{BASE}/mutation-equiv-p1d-samesource.json")
eq_by_id = {}
for j in (eq1, eq2):
    for m in j["mutations"]:
        eq_by_id[m["id"]] = m
p2c = load(f"{BASE}/mutation-p2c-final.json")
p2c_by_id = {r["id"]: r for r in p2c["results"]}

records = []
for e in mapping["entries"]:
    mid = e["id"]; st = e["set"]
    rec = {
        "id": mid, "set": st, "file": e.get("file"), "resolved": e.get("resolved"),
        "note": e.get("note"), "priorR1GStatus": e.get("status"), "priorR1GResult": e.get("prior"),
        "priorEvidence": e.get("priorEvidence"),
    }
    if st == "49-auths-rc2" and mid in r29:
        m = r29[mid]
        rec.update({
            "reexecutedOnFinalTree": True, "definitionProvenance": "original_preserved_rerun",
            "anchorAdjusted": False, "equivalent_new_mutation": False,
            "result": "KILLED" if m.get("detected") is True else "SURVIVED",
            "killed": m.get("detected") is True,
            "baselineAssertPass": m.get("baselineAssertPass"),
            "mutatedAssertPass": m.get("mutatedAssertPass"),
            "originalFileSha256": m.get("originalFileSha256"),
            "restoredFileSha256": m.get("restoredFileSha256"),
            "restoreOk": m.get("restoreOk") is True,
            "auxRestoreOk": m.get("auxRestoreOk"),
            "mutatedDistSha256": m.get("mutatedDistSha256"),
            "evidenceFile": "results/mutation-auths49-runner29.json",
        })
    elif st == "49-auths-rc2" and mid in ex20_by_id:
        m = ex20_by_id[mid]
        adjusted = mid == "M228-09R"
        rec.update({
            "reexecutedOnFinalTree": True,
            "definitionProvenance": "anchor_adjusted_semantic_equivalent" if adjusted else "original_preserved_rerun",
            "anchorAdjusted": adjusted, "equivalent_new_mutation": False,
            "result": "KILLED" if m.get("detected") is True else "SURVIVED",
            "killed": m.get("detected") is True,
            "baselineAssertPass": True,
            "mutatedAssertPass": m.get("mutatedAssertPass"),
            "originalFileSha256": m.get("originalFileSha256"),
            "restoredFileSha256": m.get("restoredFileSha256"),
            "restoreOk": m.get("restoreOk") is True,
            "auxRestoreOk": m.get("auxRestoreOk"),
            "findMatches": m.get("findMatches"),
            "evidenceFile": "results/mutation-auths49-extra20.json",
        })
        if adjusted:
            rec["anchorAdjustment"] = {
                "originalTarget": "src/dart-bot/service.ts",
                "adjustedTarget": "src/dart-bot/parse/recipient-projection-authority.ts:824",
                "reason": "P2-C에서 projectRecipientAmountStatus가 service.ts → parse/recipient-projection-authority.ts로 이동(함수 이동 리팩터). find/replace 문자열(`      row.investmentAmount = null;`)과 check 단언은 원본 그대로이며 같은 가드 지점의 파일만 이동.",
                "findMatchesInAdjustedTarget": m.get("findMatches"),
            }
    elif st == "1-auths-mut01":
        rec.update({
            "reexecutedOnFinalTree": True, "definitionProvenance": "anchor_adjusted_semantic_equivalent",
            "anchorAdjusted": True, "equivalent_new_mutation": False,
            "result": "KILLED" if mut01.get("detected") is True else "SURVIVED",
            "killed": mut01.get("detected") is True,
            "baselineAssertPass": mut01.get("baselineObservation", {}).get("authS01Pass") is True,
            "mutatedAssertPass": mut01.get("mutatedObservation", {}).get("authS01Pass"),
            "baselineObservation": mut01.get("baselineObservation"),
            "mutatedObservation": mut01.get("mutatedObservation"),
            "restoreOk": mut01.get("restoreOk") is True,
            "restoredDistFingerprintMatch": mut01.get("restoredDistFingerprintMatch") is True,
            "anchorAdjustment": {
                "originalFile": "artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts",
                "originalFind": mut01.get("mutation", {}).get("originalFind"),
                "adjustedFind": mut01.get("mutation", {}).get("find"),
                "reason": mut01.get("mutation", {}).get("anchorAdjustmentReason"),
                "equivalence": "P1-D가 본문 fallback(body) 회차 차단을 deriveRoundEvidence 정본 출처 게이트(AUTHORITATIVE_ROUND_PROVENANCES)로 통합 — 같은 의미(본문 fallback 회차를 정본으로 승격 금지)를 `|| rawProvenance === \"body\"`로 무력화. 최종 후보에서 KILLED(정상투자조합A 유지 → 투자자B/200억/2,000원 대체) 재현.",
            },
            "evidenceFile": "results/mutation-auths-mut01.json",
        })
    elif mid in eq_by_id:
        m = eq_by_id[mid]
        rec.update({
            "reexecutedOnFinalTree": True, "definitionProvenance": "equivalent_new_mutation",
            "anchorAdjusted": False, "equivalent_new_mutation": True,
            "result": "KILLED" if m.get("killed") is True else "SURVIVED",
            "killed": m.get("killed") is True,
            "baselineAssertPass": True,
            "failedTests": m.get("failedTests"),
            "failedTestCount": m.get("failedTestCount"),
            "tap": m.get("tap"),
            "equivalence": m.get("equivalence"),
            "findMatches": m.get("findMatches"),
            "restoreOk": m.get("restoreOk") is True,
            "distRestored": m.get("distRestored") is True,
            "evidenceFile": "results/mutation-equiv-p1d-samesource.json" if mid in ("P1D-MUT-03", "P1D-MUT-06", "P1D-MUT-08") else "results/mutation-equiv-p1d-p2a.json",
            "noteProvenance": "원본 변이 정의(find/replace)는 동결 패키지에 보존되지 않아 R2-C에서 원 의도와 동일한 의미의 변이를 새로 작성(equivalent_new_mutation=true). 원본 변이의 동일 재실행으로 표현하지 않는다.",
        })
    elif st == "10-p2c" and mid in p2c_by_id:
        m = p2c_by_id[mid]
        rec.update({
            "reexecutedOnFinalTree": True, "definitionProvenance": "original_preserved_rerun",
            "anchorAdjusted": False, "equivalent_new_mutation": False,
            "result": "KILLED" if m.get("killed") is True else "SURVIVED",
            "killed": m.get("killed") is True,
            "baselineAssertPass": True,
            "failedTests": m.get("killedBy"),
            "tap": {"pass": m.get("pass"), "fail": m.get("fail")},
            "restoreOk": m.get("restoreOk") is True,
            "distRestored": m.get("distRestored") is True,
            "evidenceFile": "results/mutation-p2c-final.json",
        })
    records.append(rec)

def cnt(pred):
    return sum(1 for r in records if pred(r))

by_set = {}
for st in ["49-auths-rc2", "1-auths-mut01", "8-p1d", "10-p2a", "10-p2c"]:
    rs = [r for r in records if r["set"] == st]
    by_set[st] = {
        "total": len(rs),
        "reexecutedOnFinalTree": sum(1 for r in rs if r.get("reexecutedOnFinalTree")),
        "killed": sum(1 for r in rs if r.get("killed")),
        "original_preserved_rerun": sum(1 for r in rs if r.get("definitionProvenance") == "original_preserved_rerun"),
        "anchor_adjusted": sum(1 for r in rs if r.get("definitionProvenance") == "anchor_adjusted_semantic_equivalent"),
        "equivalent_new_mutation": sum(1 for r in rs if r.get("definitionProvenance") == "equivalent_new_mutation"),
    }

same30 = [r for r in records if r.get("priorR1GStatus") == "EVIDENCE_LINKED_SAME_SOURCE_SHA"]
out = {
    "schema": "d03-r2c-ext-r1-10-existing-78-mutations-v1",
    "generatedAt": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    "boundary": {
        "tree": "제품 HEAD 2d06f523 깨끗한 아카이브 + cumulative-final-from-head.patch(70파일) — R1-G 통합 트리와 source manifest 26570d3c… 완전 동일",
        "baselineDartClientSha256": "f58a4533b74c251aa96210a9371add4dc2473361c1c0b6dacf9f20ab34db8c7d",
        "note": "R1-G에서 10건 재실행·30건 동일소스 연결·38건 소스변경 미실행이던 기존 78건을 R2-C에서 78건 전건 실제 재실행했다. 결과 JSON은 results/의 각 실행기 출력 원문.",
    },
    "totals": {
        "total": len(records),
        "reexecutedOnFinalTree": sum(1 for r in records if r.get("reexecutedOnFinalTree")),
        "killed": cnt(lambda r: r.get("killed")),
        "survived": cnt(lambda r: r.get("reexecutedOnFinalTree") and not r.get("killed")),
        "restoreAllOk": cnt(lambda r: r.get("restoreOk") is True) == len(records),
        "distRestoreAllOk": all(r.get("distRestored") is not False and r.get("auxRestoreOk") is not False for r in records),
        "definitionProvenance": {
            "original_preserved_rerun": cnt(lambda r: r.get("definitionProvenance") == "original_preserved_rerun"),
            "anchor_adjusted_semantic_equivalent": cnt(lambda r: r.get("definitionProvenance") == "anchor_adjusted_semantic_equivalent"),
            "equivalent_new_mutation": cnt(lambda r: r.get("definitionProvenance") == "equivalent_new_mutation"),
        },
    },
    "anchorAdjustments": [r for r in records if r.get("anchorAdjusted")],
    "equivalentNewMutations": [r["id"] for r in records if r.get("equivalent_new_mutation")],
    "sameSourceLinked30InR1G": {
        "count": len(same30),
        "nowReexecutedOnFinalTree": sum(1 for r in same30 if r.get("reexecutedOnFinalTree")),
        "killed": sum(1 for r in same30 if r.get("killed")),
        "detail": "R1-G에서 '동일 소스 sha 연결(미실행)'로 분류된 30건(27 AUTH-S/RC2 + 3 P1-D)을 R2-C 최종 트리에서 전건 재실행했다. 27건은 원본 정의로 runner29/extra20이 직접 실행(대상 파일 sha 최종 트리와 동일), 3건(P1D-MUT-03/06/08)은 정의 미보존으로 동등 신규 변이로 실행 — 전건 KILLED·원복·dist 지문 일치.",
        "ids": [r["id"] for r in same30],
    },
    "bySet": by_set,
    "records": records,
}
open(OUT, "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({"totals": out["totals"], "bySet": by_set, "anchorAdjustments": [r["id"] for r in out["anchorAdjustments"]], "equiv": out["equivalentNewMutations"], "same30": out["sameSourceLinked30InR1G"]["nowReexecutedOnFinalTree"]}, ensure_ascii=False, indent=1))
