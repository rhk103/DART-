#!/usr/bin/env python3
"""D-03 P2-R6-A 신규 방어선 변이 시험 — EXT-R5-02~05·ZE-01~18 방어선별 변이를 넣어
신규 ZE 시험/지정 회귀가 실패(KILLED)하는지 확인하고 원복한다.
Usage: python3 run_r6a_mutations.py <out.json>
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

TREE = "/workspace/.tmp/d03_r11g/dart"
API = os.path.join(TREE, "artifacts/api-server")
NODE = "/workspace/.tools/node22/bin/node"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/d03-p2r6-a-finance-identity-20261229/results/mutations-r6a.json"
R6A = "test/d03-r6a-finance-identity-ze.test.mjs"
R5A = "test/d03-r5a-financial-cell-authority.test.mjs"
ZC = "test/d03-r4a-attribution-zc.test.mjs"
P2A = "test/d03-p2a-price-regression.test.mjs"

FILES = {
    "attr": "src/dart-bot/parse/table-event-attribution.ts",
    "identity": "src/dart-bot/parse/financial-fact-identity.ts",
    "issuance": "src/dart-bot/parse/structured-fields/issuance.ts",
    "funding": "src/dart-bot/parse/structured-fields/funding.ts",
    "conversion": "src/dart-bot/parse/structured-fields/conversion.ts",
    "assemble": "src/dart-bot/parse/structured-assemble.ts",
    "price": "src/dart-bot/parse/price-evidence.ts",
    "align": "src/dart-bot/parse/structured-align.ts",
    "doc": "src/dart-bot/parse/document-attribution.ts",
}

MUTANTS = [
    {
        "id": "MUT-R6A-01",
        "defense": "EXT-R5-02 물리 셀 신원(documentRef+tableRef+anchorRow+anchorColumn) — cellRef 단독 중복 제거 금지",
        "file": "identity",
        "old": "  const after = dedupePhysical(numericAfter(confirmed));\n  if (missingCells.length > 0) {",
        "new": "  const after = (() => { const seen = new Set(); return numericAfter(confirmed).filter((c) => { if (seen.has(c.cellRef)) return false; seen.add(c.cellRef); return true; }); })();\n  if (missingCells.length > 0) {",
        "tests": [R6A],
        "expect": ["ZE-01", "ZE-02"],
    },
    {
        "id": "MUT-R6A-02",
        "defense": "EXT-R5-03 신주 수를 사건 그룹·주식 종류·업무 사실 단위로 합산(물리 위치별 합산 금지)",
        "file": "identity",
        "old": "  for (const cell of after) {\n    const key = classKeyOf(cell);",
        "new": "  for (const cell of after) {\n    const key = physicalCellKey(cell);",
        "tests": [R6A],
        "expect": ["ZE-03", "ZE-04"],
    },
    {
        "id": "MUT-R6A-03",
        "defense": "EXT-R5-03 복수 확정 사건 그룹의 문서 단위 최종 필드 보류(사건 혼입·전역 합산 금지)",
        "file": "identity",
        "old": "  const eventGroups = uniqueEventGroups(confirmed);\n  if (eventGroups.length > 1) return held(\"held-multiple-event-groups\", \"multiple-confirmed-event-groups\", eventGroups, confirmed);\n  // 정정 후 공란(AFTER_MISSING)",
        "new": "  const eventGroups = uniqueEventGroups(confirmed);\n  if (false && eventGroups.length > 1) return held(\"held-multiple-event-groups\", \"multiple-confirmed-event-groups\", eventGroups, confirmed);\n  // 정정 후 공란(AFTER_MISSING)",
        "tests": [R6A],
        "expect": ["ZE-06", "ZE-07", "ZE-08"],
    },
    {
        "id": "MUT-R6A-04",
        "defense": "EXT-R5-03 정정 후 공란을 다른 표의 유효값으로 보완하지 않음(ZE-16)",
        "file": "identity",
        "old": "      if (numericClasses.has(classKeyOf(cell))) return held(\"held-after-missing\", \"after-missing-complemented-by-other-table\", eventGroups, confirmed);",
        "new": "      if (false && numericClasses.has(classKeyOf(cell))) return held(\"held-after-missing\", \"after-missing-complemented-by-other-table\", eventGroups, confirmed);",
        "tests": [R6A],
        "expect": ["ZE-16"],
    },
    {
        "id": "MUT-R6A-05",
        "defense": "EXT-R5-03 주식 종류(보통주/우선주)를 구성요소로 구분",
        "file": "identity",
        "old": "  if (/보통주/.test(text)) return \"보통주식\";\n  if (/우선주/.test(text)) return \"우선주식\";",
        "new": "  if (/보통주/.test(text)) return \"보통주식\";\n  if (/우선주/.test(text)) return \"보통주식\";",
        "tests": [R6A],
        "expect": ["ZE-01", "ZE-02", "ZE-05"],
    },
    {
        "id": "MUT-R6A-06",
        "defense": "EXT-R5-04 한 표 내부 산술 정합(corroboratedShares)을 다른 표와의 사건 동일성 근거로 확대 금지",
        "file": "attr",
        "old": "    if (numericMatches.length >= 2) return \"SAME_EVENT_PROVEN\";\n    return \"COMPATIBLE_BUT_UNPROVEN\";",
        "new": "    if (numericMatches.length >= 2) return \"SAME_EVENT_PROVEN\";\n    if (numericMatches[0]!.kind === \"shares\") {\n      const corroborated = [...numericMatches[0]!.values].some((value) => a.corroboratedShares.has(value) || b.corroboratedShares.has(value));\n      if (corroborated) return \"SAME_EVENT_PROVEN\";\n    }\n    return \"COMPATIBLE_BUT_UNPROVEN\";",
        "tests": [R6A, ZC],
        "expect": ["ZE-09", "ZC-07"],
    },
    {
        "id": "MUT-R6A-07",
        "defense": "EXT-R5-04 공통 숫자 1개(COMPATIBLE)도 클러스터에 넣어 미입증(numeric-only-identity-unproven)으로 차단",
        "file": "attr",
        "old": "      if (rel !== \"SAME_EVENT_PROVEN\" && rel !== \"SAME_EVENT_UNPROVEN_NUMERIC\"\n        && !(rel === \"COMPATIBLE_BUT_UNPROVEN\" && sharesNumericIdentity(factsList[i]!, factsList[j]!))) continue;",
        "new": "      if (rel !== \"SAME_EVENT_PROVEN\" && rel !== \"SAME_EVENT_UNPROVEN_NUMERIC\") continue;",
        "tests": [R6A, R5A],
        "expect": ["ZE-09", "R4-04-A", "R4-04-B"],
    },
    {
        "id": "MUT-R6A-08",
        "defense": "EXT-R5-03 같은 정정사항 절 안 보완표(기준 표 사실의 부분집합 반복) 종속 규칙",
        "file": "attr",
        "old": "    const rel = options.subordinatePairs?.has(pairKey(i, j))\n      ? \"SAME_EVENT_PROVEN\"\n      : compareEventIdentity(factsList[i]!, factsList[j]!);",
        "new": "    const rel = compareEventIdentity(factsList[i]!, factsList[j]!);",
        "tests": [R6A, R5A],
        "expect": ["C1C2-06"],
    },
    {
        "id": "MUT-R6A-09",
        "defense": "EXT-R5-05 조달금액 용도 구성요소를 라벨별 최초 값이 아니라 값 집합으로 구성(충돌 보류)",
        "file": "identity",
        "old": "  if ([...byKey.values()].some((set) => set.size > 1)) {\n    return { status: \"held-conflict\", value: null, reason: \"same-purpose-values-conflict\", eventGroups, evidence: confirmed, repeatedEvidence };\n  }\n  let sum = 0;\n  for (const set of byKey.values()) sum += [...set][0]!;\n  return { status: \"resolved\", value: sum, reason: null, eventGroups, evidence: after, repeatedEvidence };\n}\n\n/**\n * 귀속 기록의 CONFIRMED 셀에 집계 역할을 붙인다",
        "new": "  let sum = 0;\n  for (const set of byKey.values()) sum += [...set][0]!;\n  return { status: \"resolved\", value: sum, reason: null, eventGroups, evidence: after, repeatedEvidence };\n}\n\n/**\n * 귀속 기록의 CONFIRMED 셀에 집계 역할을 붙인다",
        "tests": [R6A],
        "expect": ["ZE-11"],
    },
    {
        "id": "MUT-R6A-10",
        "defense": "EXT-R5-05 통화 혼합 금지(서로 다른 통화 동일 숫자 합산 금지)",
        "file": "identity",
        "old": "  const after = dedupePhysical(numericAfter(components));\n  if (after.length === 0) return held(\"held-after-missing\", \"no-after-value\", eventGroups, confirmed);\n  const currencies = new Set(after.map((cell) => (cell.currency ?? \"\").toUpperCase() || \"UNSPECIFIED_CURRENCY\"));\n  if (currencies.size > 1) return held(\"held-other-currency\", \"mixed-currency\", eventGroups, confirmed);",
        "new": "  const after = dedupePhysical(numericAfter(components));\n  if (after.length === 0) return held(\"held-after-missing\", \"no-after-value\", eventGroups, confirmed);\n  const currencies = new Set(after.map((cell) => (cell.currency ?? \"\").toUpperCase() || \"UNSPECIFIED_CURRENCY\"));\n  if (false && currencies.size > 1) return held(\"held-other-currency\", \"mixed-currency\", eventGroups, confirmed);",
        "tests": [R6A],
        "expect": ["ZE-14"],
    },
    {
        "id": "MUT-R6A-11",
        "defense": "EXT-R5-05 원·천원·백만원 단위 원 환산 계약",
        "file": "identity",
        "old": "  return cell.numericValue * fundingUnitFactor(cell.unit);",
        "new": "  return cell.numericValue;",
        "tests": [R6A],
        "expect": ["ZE-15"],
    },
    {
        "id": "MUT-R6A-12",
        "defense": "EXT-R5-05 확정 물리 셀 집계값을 정렬 단계 텍스트 항목 합 보정이 덮지 않음(집계 잠금)",
        "file": "align",
        "old": "  const aggregationLocked = isFinancialAggregationLocked(structured);",
        "new": "  const aggregationLocked = false;",
        "tests": [R6A],
        "expect": ["ZE-15", "ZE-18"],
    },
    {
        "id": "MUT-R6A-13",
        "defense": "ZE-17 가격 충돌 전용 표의 비고 열 숫자 제외",
        "file": "price",
        "old": "const REMARK_HEADER_RE = /^(?:비고|참고|주석|비고란|정정\\s*사유|사유)$/;",
        "new": "const REMARK_HEADER_RE = /$^/;",
        "tests": [R6A, R5A],
        "expect": ["ZE-17"],
    },
    {
        "id": "MUT-R6A-14",
        "defense": "EXT-R5-02/03 사건 그룹 참조(eventGroupRef)를 물리 셀 근거까지 전파",
        "file": "attr",
        "old": "      financialCells: candidate.facts.cells.map((cell) => ({ ...cell, authority: financialAuthority, eventGroupRef: excluded ? null : eventGroupRef })),",
        "new": "      financialCells: candidate.facts.cells.map((cell) => ({ ...cell, authority: financialAuthority, eventGroupRef: null })),",
        "tests": [R6A],
        "expect": ["ZE-01", "ZE-03"],
    },
    {
        "id": "MUT-R6A-15",
        "defense": "EXT-R5-03 확정 ISSUE_PRICE 공란(AFTER_MISSING) 보정 금지 게이트",
        "file": "assemble",
        "old": "        if (confirmedPriceCells.some((cell) => cell.afterMissing === true && numericPriceClasses.has(priceClassKey(cell)))) {",
        "new": "        if (false && confirmedPriceCells.some((cell) => cell.afterMissing === true && numericPriceClasses.has(priceClassKey(cell)))) {",
        "tests": [R6A],
        "expect": ["ZE-16"],
    },
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_dist_file(path):
    data = open(path, "rb").read()
    data = re.sub(rb"\d{8}-\d{4}", b"BUILDVER", data)
    data = re.sub(rb"20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", b"BUILDTIME", data)
    return hashlib.sha256(data).hexdigest()


def snapshot_dist():
    out = {}
    dist = os.path.join(API, "dist")
    for root, _dirs, files in os.walk(dist):
        for name in sorted(files):
            p = os.path.join(root, name)
            out[os.path.relpath(p, dist)] = norm_dist_file(p)
    return out


def build():
    env = dict(os.environ, PATH="/workspace/.tools/node22/bin:" + os.environ.get("PATH", ""))
    r = subprocess.run([NODE, "./build.mjs"], cwd=API, env=env, capture_output=True, text=True, timeout=240)
    if r.returncode != 0:
        raise RuntimeError("build failed: " + (r.stdout + r.stderr)[-1000:])


def run_tests(test_files):
    env = dict(os.environ, PATH="/workspace/.tools/node22/bin:" + os.environ.get("PATH", ""), NODE_ENV="test",
               DATABASE_URL="postgres://r6a:r6a@127.0.0.1:5497/r6a")
    r = subprocess.run([NODE, "--experimental-strip-types", "--test", *test_files],
                       cwd=API, env=env, capture_output=True, text=True, timeout=240)
    text = r.stdout + r.stderr
    failed = []
    for m in re.finditer(r"^not ok \d+ - (.+)$", text, re.M):
        failed.append(m.group(1).strip())
    return r.returncode, failed


build()
baseline_src = {k: sha(os.path.join(API, rel)) for k, rel in FILES.items()}
baseline_dist = snapshot_dist()
baseline_tests_rc, baseline_tests_failed = run_tests([R6A, R5A, ZC, P2A])
backups = {k: open(os.path.join(API, rel), "rb").read() for k, rel in FILES.items()}

results = []
for m in MUTANTS:
    path = os.path.join(API, FILES[m["file"]])
    text = open(path, encoding="utf-8").read()
    edits = m.get("edits") or [[m["old"], m["new"]]]
    bad = [(old[:60], text.count(old)) for old, _new in edits if text.count(old) != 1]
    if bad:
        results.append({"id": m["id"], "defense": m["defense"], "file": FILES[m["file"]], "status": "NOT_APPLIED",
                        "detail": f"old string occurrences={bad}"})
        continue
    mutated = text
    for old, new in edits:
        mutated = mutated.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(mutated)
    try:
        build()
        rc, failed = run_tests(m["tests"])
        killed = rc != 0 and len(failed) > 0
        matched = [e for e in m["expect"] if any(e in f for f in failed)]
        results.append({
            "id": m["id"], "defense": m["defense"], "file": FILES[m["file"]],
            "mutation": ({"edits": edits} if m.get("edits") else {"old": m["old"], "new": m["new"]}),
            "tests": m["tests"],
            "expectedFailures": m["expect"],
            "matchedExpected": matched,
            "testExitCode": rc,
            "failedTests": failed,
            "status": "KILLED" if killed else "SURVIVED",
        })
    finally:
        open(path, "wb").write(backups[m["file"]])

build()
restored_src = {k: sha(os.path.join(API, rel)) for k, rel in FILES.items()}
restored_dist = snapshot_dist()
restored_tests_rc, restored_tests_failed = run_tests([R6A, R5A, ZC, P2A])
restore = {
    "sourceRestored": restored_src == baseline_src,
    "distRestored": restored_dist == baseline_dist,
    "sourceHashes": restored_src,
    "distFileCount": len(restored_dist),
    "distManifestSha256": hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(restored_dist.items())).encode()).hexdigest(),
    "baselineTestsPass": baseline_tests_rc == 0 and not baseline_tests_failed,
    "restoredTestsPass": restored_tests_rc == 0 and not restored_tests_failed,
}
summary = {
    "total": len(results),
    "killed": sum(1 for r in results if r["status"] == "KILLED"),
    "survived": sum(1 for r in results if r["status"] == "SURVIVED"),
    "notApplied": sum(1 for r in results if r["status"] == "NOT_APPLIED"),
    "allExpectedMatched": all(len(r.get("matchedExpected", [])) > 0 for r in results if r["status"] == "KILLED"),
}
json.dump({"phase": "post-fix", "tree": TREE,
           "generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
           "summary": summary, "restore": restore, "mutants": results},
          open(OUT, "w"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False),
      json.dumps({"sourceRestored": restore["sourceRestored"], "distRestored": restore["distRestored"],
                  "restoredTestsPass": restore["restoredTestsPass"]}))
for r in results:
    print(r["id"], r["status"], r.get("detail", ""), r.get("matchedExpected"), [f[:55] for f in r.get("failedTests", [])][:4])
