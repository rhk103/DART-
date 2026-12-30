#!/usr/bin/env python3
"""D-03 P2-R7-A — 신규 변이 시험(EXT-R6-04~08 방어선). 적용→빌드→ZF 시험→원복."""
import hashlib, json, os, re, shutil, subprocess, sys

ROOT = "/workspace/.tmp/d03_r11g/dart"
API = f"{ROOT}/artifacts/api-server"
SRC = f"{API}/src/dart-bot"
NODE = "/workspace/.tools/node22/bin/node"
OUT = "/workspace/.tmp/d03_r11g/mutations"
os.makedirs(OUT, exist_ok=True)

env = dict(os.environ)
env["PATH"] = "/workspace/.tools/node22/bin:" + env.get("PATH", "")
env["NODE_ENV"] = "test"

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

MUTS = [
 ("MUT-R7A-01", "EXT-R6-04 직접 총액 충돌 보류 제거", "parse/financial-fact-identity.ts",
  "    if (values.size > 1) {\n      return held(\"held-conflict\", \"direct-total-values-conflict\"",
  "    if (false && values.size > 1) {\n      return held(\"held-conflict\", \"direct-total-values-conflict\"",
  ["ZF-02"]),
 ("MUT-R7A-02", "EXT-R6-04 라벨 다른 반복 직접 총액 합산", "parse/financial-fact-identity.ts",
  "        value: directTotal.value,\n        reason: null,\n        eventGroups,\n        evidence: directTotal.evidence,",
  "        value: directTotal.value + directTotal.repeated.reduce((t, c) => t + (resolvedFundingCellValue(c) ?? 0), 0),\n        reason: null,\n        eventGroups,\n        evidence: directTotal.evidence,",
  ["ZF-01"]),
 ("MUT-R7A-03", "EXT-R6-04 총액·구성요소 교차검증 일치 항상 참", "parse/financial-fact-identity.ts",
  "      const matched = componentResult.value === directTotal.value;",
  "      const matched = true;",
  ["ZF-04"]),
 ("MUT-R7A-04", "EXT-R6-04 불일치 사유 코드 보존 제거", "parse/financial-fact-identity.ts",
  "      if (!matched) conflicts.push(\"direct-total-component-mismatch\");",
  "      if (!matched) { /* removed */ }",
  ["ZF-04"]),
 ("MUT-R7A-05", "EXT-R6-04 총액 우선 대신 구성요소 합계 채택", "parse/financial-fact-identity.ts",
  "      crossCheck,\n    };",
  "      crossCheck,\n      ...(crossCheck && !crossCheck.matched ? { value: componentResult.value } : {}),\n    };",
  ["ZF-04"]),
 ("MUT-R7A-06", "EXT-R6-04 상충 직접 총액을 TOTAL 로 표시", "parse/financial-fact-identity.ts",
  "    if (distinct.size > 1) {\n      for (const entry of list) roleOf.set(`${entry.record}:${entry.cell}`, \"UNKNOWN\");\n      continue;\n    }",
  "    if (distinct.size > 1 && list[0]!.base !== \"TOTAL\") {\n      for (const entry of list) roleOf.set(`${entry.record}:${entry.cell}`, \"UNKNOWN\");\n      continue;\n    }",
  ["ZF-02"]),
 ("MUT-R7A-07", "EXT-R6-04 반복 직접 총액을 TOTAL 로 표시", "parse/financial-fact-identity.ts",
  "    list.forEach((entry, index) => roleOf.set(`${entry.record}:${entry.cell}`, index === 0 ? entry.base : \"REPEATED_EVIDENCE\"));",
  "    list.forEach((entry) => roleOf.set(`${entry.record}:${entry.cell}`, entry.base));",
  ["ZF-01"]),
 ("MUT-R7A-08", "EXT-R6-06 단일 외화 원화 자동 확정 허용", "parse/financial-fact-identity.ts",
  "  if (currency !== \"\" && currency !== \"KRW\") return { ok: false, reason: \"foreign-currency-unconverted\" };",
  "  if (false && currency !== \"\" && currency !== \"KRW\") return { ok: false, reason: \"foreign-currency-unconverted\" };",
  ["ZF-06", "ZF-07"]),
 ("MUT-R7A-09", "EXT-R6-06 미지원 단위 계수 1 승격", "parse/financial-fact-identity.ts",
  "  } else if (unit !== \"\" && !unitIsKrw) {\n    return { ok: false, reason: \"unsupported-unit\" };\n  }",
  "  } else if (unit !== \"\" && !unitIsKrw) {\n    return { ok: true, value: cell.numericValue };\n  }",
  ["ZF-08"]),
 ("MUT-R7A-10", "EXT-R6-05 증권 신원을 일반 주식 종류로 축약", "parse/financial-fact-identity.ts",
  "  const identityOf = (cell: FinancialCellEvidence): string => shareSecurityIdentityOf(cell.label) ?? \"UNKNOWN_SHARE_CLASS\";",
  "  const identityOf = (cell: FinancialCellEvidence): string => shareClassOf(cell.label) ?? shareSecurityIdentityOf(cell.label) ?? \"UNKNOWN_SHARE_CLASS\";",
  ["ZF-09", "ZF-10"]),
 ("MUT-R7A-11", "EXT-R6-05 입도 겹침(포괄 구분) 관계 제거", "parse/financial-fact-identity.ts",
  "  if (isCatchAllShareClassLabel(a) && bClass !== \"보통주식\") return \"OVERLAP\";",
  "  if (false && isCatchAllShareClassLabel(a) && bClass !== \"보통주식\") return \"OVERLAP\";",
  ["ZF-11"]),
 ("MUT-R7A-12", "EXT-R6-05 입도 겹침 상이 수량 보류 제거", "parse/financial-fact-identity.ts",
  "    if (distinctValues.size > 1) {\n      return {\n        status: \"held-conflict\",\n        value: null,\n        reason: \"share-granularity-overlap-unproven\",",
  "    if (false && distinctValues.size > 1) {\n      return {\n        status: \"held-conflict\",\n        value: null,\n        reason: \"share-granularity-overlap-unproven\",",
  ["ZF-11"]),
 ("MUT-R7A-13", "EXT-R6-07 같은 정체성 집합 보완표 승격 허용", "parse/table-event-attribution.ts",
  "  if (supplement.identity.size >= anchor.identity.size) return \"UNATTRIBUTED\";",
  "  if (supplement.identity.size > anchor.identity.size) return \"UNATTRIBUTED\";",
  ["ZF-12"]),
 ("MUT-R7A-14", "EXT-R6-07 보완표 새 가격 사실 확정 허용", "parse/table-event-attribution.ts",
  "  if (hasNewPriceFact) return \"UNATTRIBUTED\";",
  "  if (false && hasNewPriceFact) return \"UNATTRIBUTED\";",
  ["ZF-14"]),
 ("MUT-R7A-15", "EXT-R6-07 가격 충돌 보완표를 REPEAT_ONLY 로 승격", "parse/table-event-attribution.ts",
  "  if (priceConflict) return \"CONFLICT_ONLY\";",
  "  if (priceConflict) return \"REPEAT_ONLY\";",
  ["ZF-13"]),
 ("MUT-R7A-16", "EXT-R6-08 조달액 확정이 신주 수 보정까지 차단", "parse/structured-align.ts",
  "  const sharesConfirmed = authority?.newShares === \"CONFIRMED\";",
  "  const sharesConfirmed = authority?.newShares === \"CONFIRMED\" || fundingConfirmed;",
  ["ZF-17"]),
 ("MUT-R7A-17", "EXT-R6-08 신주 수 확정 잠금 무시", "parse/structured-align.ts",
  "  const sharesConfirmed = authority?.newShares === \"CONFIRMED\";",
  "  const sharesConfirmed = false;",
  ["ZF-15", "ZF-16", "ZF-18"]),
 ("MUT-R7A-18", "EXT-R6-08 간선 권한 무시(Symbol 만 사용)", "parse/structured-align.ts",
  "  const authority = fieldAuthority ?? financialFieldAuthorityOfStructured(structured);",
  "  const authority = financialFieldAuthorityOfStructured(structured);",
  ["ZF-18"]),
 ("MUT-R7A-19", "EXT-R6-08 필드별 권한 계산에서 신주 수 권한 소실", "parse/financial-fact-identity.ts",
  "  const newShares = authorityStateOf(aggregateNewShares(cells).status);",
  "  const newShares: FinancialFieldAuthorityState = \"ABSENT\";",
  ["ZF-15"]),
]

START = int(sys.argv[1]) if len(sys.argv) > 1 else 0
END = int(sys.argv[2]) if len(sys.argv) > 2 else len(MUTS)
results = []
ok_all = True
for mid, desc, rel, old, new, expect in MUTS[START:END]:
    path = f"{SRC}/{rel}"
    original = open(path, encoding="utf-8").read()
    if old not in original:
        results.append({"id": mid, "desc": desc, "applied": False, "killed": False, "reason": "ANCHOR_FAIL"})
        ok_all = False
        continue
    open(path, "w", encoding="utf-8").write(original.replace(old, new, 1))
    try:
        b = subprocess.run([NODE, "./build.mjs"], cwd=API, env=env, capture_output=True, text=True, timeout=180)
        if b.returncode != 0:
            results.append({"id": mid, "desc": desc, "applied": True, "killed": False, "reason": "BUILD_FAIL", "log": b.stdout[-500:] + b.stderr[-500:]})
            ok_all = False
            continue
        r = subprocess.run([NODE, "--experimental-strip-types", "--test", "test/d03-r7a-finance-identity-zf.test.mjs"],
                           cwd=API, env=env, capture_output=True, text=True, timeout=180)
        log = r.stdout + r.stderr
        open(f"{OUT}/{mid}.log", "w", encoding="utf-8").write(log)
        failed = re.findall(r"^not ok \d+ - (ZF-\d+)", log, flags=re.M)
        killed = r.returncode != 0 and len(failed) > 0
        expected_hit = all(any(x == f for f in failed) for x in expect)
        results.append({"id": mid, "desc": desc, "file": rel, "applied": True, "killed": killed,
                        "failedTests": failed, "expected": expect, "expectedMatched": expected_hit})
        print(mid, "KILLED" if killed else "SURVIVED", failed, flush=True)
        if not (killed and expected_hit):
            ok_all = False
    finally:
        open(path, "w", encoding="utf-8").write(original)

batch_name = f"{OUT}/mutations-r7a-{START}-{END-1}.json"
summary = {"schema": "d03-r7a-mutations-batch-v1", "range": [START, END], "total": len(MUTS[START:END]),
           "killed": sum(1 for x in results if x.get("killed")),
           "survived": sum(1 for x in results if x.get("applied") and not x.get("killed")),
           "anchorFail": sum(1 for x in results if not x.get("applied")),
           "allKilled": ok_all, "results": results}
json.dump(summary, open(batch_name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"range": [START, END], "total": len(results), "killed": summary["killed"], "allKilled": ok_all}, ensure_ascii=False))
sys.exit(0 if ok_all else 1)
