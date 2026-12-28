#!/usr/bin/env python3
"""D-03 R3-G — 변이 계보 전수(88 + 17 = 105) 결과 집계.

기존 계보 88 = R2-C 78 (49 AUTH-S/RC2 + 1 AUTH-S-MUT-01 + P1-D 8 + P2-A 10 + P2-C 10) + R1-A 4 + R1-B 4 + R2-A 2
신규 17 = R3-A 10 + R3-B 7
"""
import hashlib, json, os
from datetime import datetime, timezone

BASE = "/workspace/.tmp/d03_r3g"
RES = f"{BASE}/results"
OUT = f"{RES}/mutation-lineage-105-summary.json"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

records = []
def add(**kw):
    records.append(kw)

# ---- runner29 (part1: M2,M3,M4 / part2: 24) ----
p1 = json.load(open(f"{RES}/mutations/auths49-runner29.json"))
p2 = json.load(open(f"{RES}/mutations/auths49-runner29-part2.json"))
r29 = {m["id"]: m for m in p1["mutations"] + p2["mutations"]}
for mid, m in r29.items():
    add(id=mid, setId="49-auths-rc2", runner="runner29", file=m.get("file"), semanticClass=m.get("semanticClass"),
        verdict="KILLED" if m.get("detected") else "SURVIVED", killed=bool(m.get("detected")),
        baselineAssertPass=m.get("baselineAssertPass"), mutatedAssertPass=m.get("mutatedAssertPass"),
        failedBy=None, restoreOk=m.get("restoreOk"), originalFileSha256=m.get("originalFileSha256"),
        restoredFileSha256=m.get("restoredFileSha256"), note=(m.get("note") or "")[:200],
        source="results/mutations/auths49-runner29*.json")
for mid in ("M1", "M18"):
    add(id=mid, setId="49-auths-rc2", runner="runner29", file="src/dart-bot/parse/structured-fields/funding.ts",
        semanticClass="existing", verdict="BASELINE_FAIL", killed=None, baselineAssertPass=False, mutatedAssertPass=None,
        failedBy=None, restoreOk=True, note="BASELINE_FAIL — 기준선 픽스처 단언이 R3-G 트리에서 성립하지 않아 변이 검출 평가 불가(원복할 변이 미적용). 원인: R3-A/R2-A 귀속 규칙 변경으로 정정표(정정 전/후)가 OTHER_EVENT(unproven-correction-table-with-current-structure)로 제외됨",
        source="results/mutations/auths49-runner29.json (baseline) · logs/mut-runner29.log")

# ---- extra20 ----
ex = json.load(open(f"{RES}/mutations/auths49-extra20.json"))
for m in ex["mutations"]:
    add(id=m["id"], setId="49-auths-rc2", runner="extra20", file=m.get("file"), semanticClass=m.get("semanticClass"),
        verdict="KILLED" if m.get("detected") else "SURVIVED", killed=bool(m.get("detected")),
        baselineAssertPass=True, mutatedAssertPass=m.get("mutatedAssertPass"), failedBy=None,
        restoreOk=m.get("restoreOk"), auxRestoreOk=m.get("auxRestoreOk"), originalFileSha256=m.get("originalFileSha256"),
        restoredFileSha256=m.get("restoredFileSha256"), note=(m.get("note") or "")[:200],
        source="results/mutations/auths49-extra20.json")

# ---- AUTH-S-MUT-01 ----
am = json.load(open(f"{RES}/mutations/auths-mut01.json"))
add(id="AUTH-S-MUT-01", setId="1-auths-mut01", runner="authority-mutation-check", file=am["mutation"]["file"],
    semanticClass=am["mutation"].get("semanticClass"), verdict="KILLED" if am.get("killed") else "SURVIVED",
    killed=bool(am.get("killed")), baselineAssertPass=True, mutatedAssertPass=None,
    failedBy=None, restoreOk=am.get("restoreOk"), restoredDistFingerprintMatch=am.get("restoredDistFingerprintMatch"),
    anchorAdjusted=am["mutation"].get("anchorAdjusted"), note=am["mutation"].get("anchorAdjustmentReason"),
    source="results/mutations/auths-mut01.json")

# ---- equiv (P1-D 8 + P2-A 10) ----
eq = json.load(open(f"{RES}/mutations/equiv-p1d-p2a.json"))
for m in eq["mutations"]:
    setId = "8-p1d" if m["id"].startswith("P1D-") else "10-p2a"
    add(id=m["id"], setId=setId, runner="equiv", file=m.get("file"), test=m.get("test"),
        verdict="KILLED" if m.get("killed") else "SURVIVED", killed=bool(m.get("killed")),
        baselineAssertPass=True, failedBy=(m.get("failedTests") or [])[:5],
        restoreOk=m.get("restoreOk"), distRestored=m.get("distRestored"),
        equivalentNewMutation=True, note=(m.get("note") or "")[:200],
        source="results/mutations/equiv-p1d-p2a.json")

# ---- P2-C 10 ----
p2c = json.load(open(f"{RES}/p2c-mutations/p2c-mutations-final.json"))
for m in p2c["results"]:
    add(id=m["id"], setId="10-p2c", runner="p2c", file=m.get("file"), test="test/d03-p2c-identity-evidence.test.mjs",
        verdict="KILLED" if m.get("killed") else "SURVIVED", killed=bool(m.get("killed")), baselineAssertPass=True,
        failedBy=m.get("killedBy"), restoreOk=m.get("restoreOk"), distRestored=m.get("distRestored"),
        note=(m.get("desc") or "")[:200], source="results/p2c-mutations/p2c-mutations-final.json")

# ---- R1-A 4 ----
r1a = json.load(open(f"{RES}/r1a-mutations/mutations-r1a-final.json"))
for m in r1a["mutations"]:
    add(id=f"R1A-{m['id']}", setId="4-r1a", runner="r1a", file="artifacts/api-server/src/routes/admin/shared.ts",
        verdict=m["verdict"], killed=m["verdict"] == "KILLED", baselineAssertPass=True,
        failedBy=m["result"].get("failed", [])[:5], failedCount=m["result"].get("failedCount"),
        restoreOk=m["restore"]["sourceMatch"] and m["restore"]["distFpMatch"],
        anchorAdjusted=m.get("anchorAdjusted", False), anchorAdjustmentReason=m.get("anchorAdjustmentReason"),
        note=m.get("name"), source="results/r1a-mutations/mutations-r1a-final.json")

# ---- R1-B 4 ----
r1b = json.load(open(f"{RES}/r1b-mutations/mutation-verification.json"))
for m in r1b["mutations"]:
    add(id=f"R1B-{m['id']}", setId="4-r1b", runner="r1b", file=m.get("file"), test="test/d03-r1b-rc2-semantic.test.mjs",
        verdict=m["verdict"], killed=m["verdict"] == "KILLED", baselineAssertPass=True,
        failedBy=[x["name"] for x in m.get("semanticFailures", [])][:5],
        restoreOk=bool(m["restored"]["sourceHashMatch"] and m["restored"]["distFingerprintMatch"] and m["restored"]["bundleMatch"]),
        note=m.get("label"), source="results/r1b-mutations/mutation-verification.json")

# ---- R2-A 2 ----
r2a = json.load(open(f"{RES}/r2a-mutations/mutation-verification.json"))
for m in r2a["results"]:
    add(id=m["id"], setId="2-r2a", runner="r2a", file="artifacts/api-server/src/dart-bot/parse/table-event-attribution.ts",
        verdict=m["verdict"], killed=bool(m["killed"]), baselineAssertPass=True,
        failedBy=[f"{t['testFile']}:{f}" for t in m["tests"] for f in (t.get("failed") or [])][:5],
        failedCount=sum(t.get("failedCount", 0) for t in m["tests"]),
        restoreOk=m["restore"]["sourceMatch"] and m["restore"]["distFingerprintMatch"],
        note=m.get("description"), source="results/r2a-mutations/mutation-verification.json")

# ---- R3-A 10 ----
r3a = json.load(open(f"{RES}/r3a-mutations.json"))
for m in r3a["mutants"]:
    add(id=m["id"], setId="10-r3a", runner="r3a", file=m.get("file"),
        verdict=m.get("status"), killed=m.get("status") == "KILLED", baselineAssertPass=True,
        failedBy=m.get("failedTests"), restoreOk=bool(r3a["restore"].get("sourceRestored") and r3a["restore"].get("distRestored")),
        note=m.get("defense"), source="results/r3a-mutations.json")

# ---- R3-B 7 ----
r3b = json.load(open(f"{RES}/r3g-mutations/mutation-verification.json"))
for m in r3b["results"]:
    add(id=m["id"], setId="7-r3b", runner="r3b", file="artifacts/api-server/src/routes/admin/shared.ts",
        verdict=m["verdict"], killed=bool(m.get("killed")), baselineAssertPass=True,
        failedBy=(m.get("run") or {}).get("failedCases"), checksPass=(m.get("run") or {}).get("checksPass"),
        checks=(m.get("run") or {}).get("checks"),
        restoreOk=bool(m["restore"]["sourceMatch"] and m["restore"]["distFingerprintMatch"]),
        note=m.get("defense"), source="results/r3g-mutations/mutation-verification.json")

# ---- summary ----
from collections import OrderedDict
by_set = OrderedDict()
for r in records:
    s = by_set.setdefault(r["setId"], {"total": 0, "killed": 0, "survived": 0, "baselineFail": 0})
    s["total"] += 1
    if r["verdict"] == "KILLED": s["killed"] += 1
    elif r["verdict"] == "SURVIVED": s["survived"] += 1
    elif r["verdict"] == "BASELINE_FAIL": s["baselineFail"] += 1

old_sets = ["49-auths-rc2", "1-auths-mut01", "8-p1d", "10-p2a", "10-p2c", "4-r1a", "4-r1b", "2-r2a"]
new_sets = ["10-r3a", "7-r3b"]
def sum_sets(keys):
    return {"total": sum(by_set[k]["total"] for k in keys), "killed": sum(by_set[k]["killed"] for k in keys),
            "survived": sum(by_set[k]["survived"] for k in keys), "baselineFail": sum(by_set[k]["baselineFail"] for k in keys)}

out = {
    "schema": "d03-r3g-ext-r2-10-mutation-lineage-105-v1",
    "generatedAt": datetime.now(timezone.utc).isoformat(),
    "tree": "/workspace/.tmp/d03_r3g/dart (HEAD 2d06f523 + R2-G + R3-A + R3-B; tag r3b/r3g)",
    "scope": "기존 계보 88건(R2-C 78 + R1-A 4 + R1-B 4 + R2-A 2) + 신규 R3-A 10 + R3-B 7 = 105건을 최종 R3-G 단일 트리에서 실실행. 각 러너 원문 결과와 원복 지문 확인 포함.",
    "totals": {"total": len(records),
               "killed": sum(1 for r in records if r["verdict"] == "KILLED"),
               "survived": sum(1 for r in records if r["verdict"] == "SURVIVED"),
               "baselineFail": sum(1 for r in records if r["verdict"] == "BASELINE_FAIL"),
               "restoreAllOk": all(r.get("restoreOk") is True for r in records if r.get("restoreOk") is not None),
               "oldLineage": sum_sets(old_sets), "newR3": sum_sets(new_sets)},
    "bySet": by_set,
    "anomalies": [
        {"id": "M1", "setId": "49-auths-rc2", "verdict": "BASELINE_FAIL",
         "why": "v2.2.5 동결 픽스처(M1: [기재정정] 전환사채 + 정정 전/후 표)에서 정정표가 CURRENT_EVENT가 아니라 OTHER_EVENT(unproven-correction-table-with-current-structure)로 귀속됨 → 기대 fundingAmount 3,019,800,000,000(USD) 대신 2,264,850,000,000. R2-G 트리에서는 CURRENT_EVENT(correction-report-own-correction-table)로 기준선 PASS였음 → R3-A의 '정정사항 절 안 정정표만 직접 연결(C1)' 규칙 도입에 따른 변화. 변이 전 기준선이 이미 FAIL이라 검출 평가 불가.",
         "evidence": ["logs/mut-runner29.log (BASELINE FAIL M1)", "scripts/probe_m1.mjs · probe_m1_attr.mjs 실측: r2g=CURRENT_EVENT / r3g=OTHER_EVENT"]},
        {"id": "M18", "setId": "49-auths-rc2", "verdict": "BASELINE_FAIL",
         "why": "v2.2.5 동결 픽스처(M18: 유상증자 공고 + 정정 전/후 표)에서 정정표가 R2-G 트리에서 이미 OTHER_EVENT(unproven-correction-table-with-current-structure)로 제외 → 기대 fundingAmount 2,000,000,000 대신 1,000,000,000. R1-G 트리(R2-C 재실행 시점)에서는 기준선 PASS였음 → R2-A의 E3(정정표 밖 현재 구조가 있으면 정정표를 OTHER_EVENT로) 규칙 도입에 따른 변화. 변이 전 기준선이 이미 FAIL이라 검출 평가 불가.",
         "evidence": ["logs/mut-runner29.log (BASELINE FAIL M18)", "scripts/probe_m1.mjs 실측: r2g/r3g 모두 fundingAmount 1,000,000,000"]},
        {"id": "M7", "setId": "49-auths-rc2", "verdict": "SURVIVED",
         "why": "v2.2.5 동결 픽스처(M7: 정상 유상증자 공고 + 중복 대상자 표 2벌 + 정정 전/후 표 발행금액 4B→8B)에서 정정표가 R2-G·R3-G 트리에서 OTHER_EVENT(unproven-correction-table-with-current-structure)로 제외 → 변이(independentRecipientSum에 복제 표 합산)를 넣어도 fundingAmount가 4,000,000,000 그대로라 단언이 깨지지 않아 미검출. R1-G 트리(R2-C)에서는 CURRENT_EVENT였어 KILLED. R2-G 트리에서도 동일하게 미검출(probe 실측). R3-A/R3-B 변경이 아닌 R2-A 귀속 규칙에 기인.",
         "evidence": ["logs/mut-runner29-part2.log (SURVIVED M7)", "scripts/probe_m7.mjs 실측: r2g/r3g 모두 fundingAmount 4,000,000,000 · 테이블 et3 OTHER_EVENT"]}
    ],
    "records": records,
}
open(OUT, "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({"totals": out["totals"], "bySet": out["bySet"]}, ensure_ascii=False, indent=1))
print("records", len(records))
