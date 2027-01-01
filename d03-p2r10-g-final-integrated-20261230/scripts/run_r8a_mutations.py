#!/usr/bin/env python3
"""D-03 P2-R8-A — 신규 변이 시험(EXT-R7-02~05 방어선, MUT-R8A-01~17). 적용→빌드→ZG 시험→원복."""
import hashlib, json, os, re, subprocess, sys

ROOT = "/workspace/.tmp/d03_r10g/dart"
API = f"{ROOT}/artifacts/api-server"
SRC = f"{API}/src/dart-bot/parse"
NODE = "/workspace/.tools/node22/bin/node"
OUT = "/workspace/.tmp/d03_r10g/mutations"
os.makedirs(OUT, exist_ok=True)

env = dict(os.environ)
env["PATH"] = "/workspace/.tools/node22/bin:" + env.get("PATH", "")
env["NODE_ENV"] = "test"

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

MUTS = [
 ("MUT-R8A-01", "EXT-R7-02 상위/세부 OVERLAP 전이 병합 재도입", "financial-fact-identity.ts",
  "  for (const group of orderedGroups) {\n",
  "  const transitiveGroups = orderedGroups.map((group) => (group.length > 1\n"
  "    ? [{ identity: group[0]!.identity, value: (group.find((node) => isGeneral(node.identity)) ?? group[0]!).value }]\n"
  "    : group));\n"
  "  for (const group of transitiveGroups) {\n",
  ["ZG-01", "ZG-02", "ZG-03", "ZG-06"]),
 ("MUT-R8A-02", "EXT-R7-02 상위 합계·세부 합 불일치 보류 제거", "financial-fact-identity.ts",
  '    if (generalValues.size > 1 || generalValue !== detailSum.value) return held("share-granularity-overlap-unproven");',
  '    if (false && (generalValues.size > 1 || generalValue !== detailSum.value)) return held("share-granularity-overlap-unproven");',
  ["ZG-01", "ZG-03"]),
 ("MUT-R8A-03", "EXT-R7-02 입도 겹침 쌍 수량 불일치 보류 제거", "financial-fact-identity.ts",
  '      if (generals.some((node) => node.value !== detail.value)) return held("share-granularity-overlap-unproven");',
  '      if (false && generals.some((node) => node.value !== detail.value)) return held("share-granularity-overlap-unproven");',
  ["ZF-11"]),
 ("MUT-R8A-04", "EXT-R7-03 명칭 변형(주↔주식) 정규화 제거", "financial-fact-identity.ts",
  '  if (/주$/.test(text) && !/주식$/.test(text)) text = `${text}식`;',
  '  if (false && /주$/.test(text) && !/주식$/.test(text)) text = `${text}식`;',
  ["ZG-04"]),
 ("MUT-R8A-05", "EXT-R7-03 UNKNOWN 쌍 독립 합산 허용", "financial-fact-identity.ts",
  '      if (shareSecurityRelationOf(sorted[i]!.identity, sorted[j]!.identity) === "UNKNOWN") return held("share-identity-unproven");',
  '      if (false && shareSecurityRelationOf(sorted[i]!.identity, sorted[j]!.identity) === "UNKNOWN") return held("share-identity-unproven");',
  ["ZG-04"]),
 ("MUT-R8A-06", "EXT-R7-03 명시적 종류 번호 차이 DISTINCT 판정 제거", "financial-fact-identity.ts",
  '  if (aNumbers.length > 0 && bNumbers.length > 0\n    && (aNumbers.length !== bNumbers.length || aNumbers.some((value) => !bNumbers.includes(value)))) {\n    return "DISTINCT";\n  }',
  '  if (aNumbers.length > 0 && bNumbers.length > 0\n    && (aNumbers.length !== bNumbers.length || aNumbers.some((value) => !bNumbers.includes(value)))) {\n    return "UNKNOWN";\n  }',
  ["ZG-02", "ZG-05"]),
 ("MUT-R8A-07", "EXT-R7-03 AFTER_MISSING 보완에 같은 shareClass 확대", "financial-fact-identity.ts",
  '        shareSecurityRelationOf(candidate.label, cell.label) !== "DISTINCT");',
  '        shareClassOf(candidate.label) !== shareClassOf(cell.label));',
  ["ZG-07"]),
 ("MUT-R8A-08", "EXT-R7-04 용도 구성요소 합계 안전 정수 검사 제거", "financial-fact-identity.ts",
  '  const sumResult = checkedSafeIntegerSum([...byKey.values()].map((set) => [...set][0]!));\n  if (!sumResult.ok) return { kind: "held", status: "held-unsafe-integer", reason: "unsafe-integer-sum", repeated };\n  return { kind: "resolved", value: sumResult.value, evidence: [...after], repeated };',
  '  const sumResult = { ok: true as const, value: [...byKey.values()].reduce((total, set) => total + [...set][0]!, 0) };\n  return { kind: "resolved", value: sumResult.value, evidence: [...after], repeated };',
  ["ZG-08", "ZG-09"]),
 ("MUT-R8A-09", "EXT-R7-04 신주 수 집계 결과 안전 정수 검사 제거", "financial-fact-identity.ts",
  '  const totalCheck = checkedSafeIntegerSum(totalKey !== undefined ? [componentValue.get(totalKey)!] : [...componentValue.values()]);\n  if (!totalCheck.ok) return held("unsafe-integer-sum", "held-unsafe-integer");',
  '  const totalCheck = { ok: true as const, value: (totalKey !== undefined ? [componentValue.get(totalKey)!] : [...componentValue.values()]).reduce((total, value) => total + value, 0) };',
  ["ZG-08"]),
 ("MUT-R8A-10", "EXT-R7-04 신주 수 개별 셀 안전 정수 검사 제거", "financial-fact-identity.ts",
  '  if (after.some((cell) => typeof cell.numericValue !== "number" || !Number.isSafeInteger(cell.numericValue))) {',
  '  if (false && after.some((cell) => typeof cell.numericValue !== "number" || !Number.isSafeInteger(cell.numericValue))) {',
  ["ZG-08"]),
 ("MUT-R8A-11", "EXT-R7-05 조달금액 의사결정 보류가 신주 수 보정까지 조기 반환", "structured-align.ts",
  '  const sharesRefinable = !authority || authority.newShares === "ABSENT";',
  '  const sharesRefinable = !blocksRefinement(decisions?.funding) && (!authority || authority.newShares === "ABSENT");',
  ["ZG-13"]),
 ("MUT-R8A-12", "EXT-R7-05 HELD 신주 수를 ABSENT 와 같은 보정 범주로", "structured-align.ts",
  '  const sharesRefinable = !authority || authority.newShares === "ABSENT";',
  '  const sharesRefinable = !authority || authority.newShares !== "CONFIRMED";',
  ["ZG-14", "ZG-15"]),
 ("MUT-R8A-13", "EXT-R7-05 HELD 조달금액 텍스트 항목 합 보정 허용", "structured-align.ts",
  '  const fundingRefinable = !blocksRefinement(decisions?.funding) && (!authority || authority.fundingAmount === "ABSENT");',
  '  const fundingRefinable = !blocksRefinement(decisions?.funding) && (!authority || authority.fundingAmount !== "CONFIRMED");',
  ["ZG-14"]),
 ("MUT-R8A-14", "EXT-R7-05 HELD 발행가 산술 재생성 차단 제거", "structured-align.ts",
  '  if (priceAuthority && priceAuthority.issuePrice !== "ABSENT") return structured;',
  '  if (priceAuthority && priceAuthority.issuePrice === "CONFIRMED") return structured;',
  ["ZG-14"]),
 ("MUT-R8A-15", "EXT-R7-05 발행가 권한 같은 증권 값 충돌 검사 제거", "financial-fact-identity.ts",
  '    issuePrice = priceAfter.length === 0 || missingOverlap || eventGroups.size > 1 || valueConflict ? "HELD" : "CONFIRMED";',
  '    issuePrice = priceAfter.length === 0 || missingOverlap || eventGroups.size > 1 ? "HELD" : "CONFIRMED";',
  ["ZG-12"]),
 ("MUT-R8A-16", "EXT-R7-05 간선 권한(fieldAuthority) 무시 — 복사본 권한 소실", "structured-align.ts",
  '  const authority = fieldAuthority ?? financialFieldAuthorityOfStructured(structured);',
  '  const authority = financialFieldAuthorityOfStructured(structured);',
  ["ZG-15"]),
 ("MUT-R8A-17", "EXT-R7-02 상위 합계 TOTAL 역할 표시 제거", "financial-fact-identity.ts",
  '    baseRoleOfComponent.set(totalKey, "TOTAL");',
  '    baseRoleOfComponent.set(totalKey, "COMPONENT");',
  ["ZG-02", "ZG-06"]),
]

START = int(sys.argv[1]) if len(sys.argv) > 1 else 0
END = int(sys.argv[2]) if len(sys.argv) > 2 else len(MUTS)
results = []
ok_all = True
for mid, desc, fname, old, new, expect in MUTS[START:END]:
    path = f"{SRC}/{fname}"
    original = open(path, encoding="utf-8").read()
    if original.count(old) != 1:
        results.append({"id": mid, "desc": desc, "applied": False, "killed": False, "reason": f"ANCHOR_FAIL(count={original.count(old)})"})
        ok_all = False
        print(mid, "ANCHOR_FAIL", original.count(old), flush=True)
        continue
    open(path, "w", encoding="utf-8").write(original.replace(old, new, 1))
    try:
        b = subprocess.run([NODE, "./build.mjs"], cwd=API, env=env, capture_output=True, text=True, timeout=180)
        if b.returncode != 0:
            results.append({"id": mid, "desc": desc, "applied": True, "killed": False, "reason": "BUILD_FAIL", "log": b.stdout[-500:] + b.stderr[-500:]})
            ok_all = False
            continue
        r = subprocess.run([NODE, "--experimental-strip-types", "--test", "test/d03-r8a-finance-identity-zg.test.mjs", "test/d03-r7a-finance-identity-zf.test.mjs"],
                           cwd=API, env=env, capture_output=True, text=True, timeout=180)
        log = r.stdout + r.stderr
        open(f"{OUT}/{mid}.log", "w", encoding="utf-8").write(log)
        failed = re.findall(r"^not ok \d+ - ((?:ZG|ZF)-\d+)", log, flags=re.M)
        # also catch ZF failures? only ZG test file is run here
        killed = r.returncode != 0 and len(failed) > 0
        expected_hit = all(any(x == f for f in failed) for x in expect)
        results.append({"id": mid, "desc": desc, "file": fname, "applied": True, "killed": killed,
                        "failedTests": failed, "expected": expect, "expectedMatched": expected_hit})
        print(mid, "KILLED" if killed else "SURVIVED", failed, flush=True)
        if not (killed and expected_hit):
            ok_all = False
    finally:
        open(path, "w", encoding="utf-8").write(original)

batch_name = f"{OUT}/mutations-r8a-{START}-{END-1}.json"
summary = {"schema": "d03-r8a-mutations-batch-v1", "range": [START, END], "total": len(MUTS[START:END]),
           "killed": sum(1 for x in results if x.get("killed")),
           "survived": sum(1 for x in results if x.get("applied") and not x.get("killed")),
           "anchorFail": sum(1 for x in results if not x.get("applied")),
           "allKilled": ok_all, "results": results}
json.dump(summary, open(batch_name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"range": [START, END], "total": len(results), "killed": summary["killed"], "allKilled": ok_all}, ensure_ascii=False))
sys.exit(0 if ok_all else 1)
