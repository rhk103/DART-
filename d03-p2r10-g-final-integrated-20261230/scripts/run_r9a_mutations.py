#!/usr/bin/env python3
"""D-03 P2-R9-A — 신규 변이 시험 러너 (parse/* 교정 방어선 제거 → 검출 확인 → 원복)."""
import hashlib, json, os, re, subprocess, time

BASE = "/workspace/.tmp/d03_r10g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
TARGET = f"{API}/src/dart-bot/parse/financial-fact-identity.ts"
NODE = "/workspace/.tools/node22/bin/node"
EGRESS = f"{BASE}/scripts/r2g_egress_guard.mjs"
LOGDIR = f"{BASE}/results/mutations"
os.makedirs(LOGDIR, exist_ok=True)
TEST_FILES = [
    "test/d03-r9a-finance-scope-zh.test.mjs",
    "test/d03-r8a-finance-identity-zg.test.mjs",
    "test/d03-r7a-finance-identity-zf.test.mjs",
    "test/d03-r6a-finance-identity-ze.test.mjs",
]

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

# (id, defect, description, find, replace, expected-failing prefixes)
MUTATIONS = [
    ("MUT-R9A-01", "EXT-R8-02", "총액을 첫 상위 합계(TOTAL) 하나로 축소(교정 전 동작 재도입)",
     "  const totalCheck = checkedSafeIntegerSum(contributions);",
     "  const totalCheck = checkedSafeIntegerSum(parentChecks.length > 0 ? [parentChecks[0]!.total] : contributions);",
     ["ZH-01", "ZH-02", "ZH-03", "ZH-05", "ZH-11", "ZH-15"]),
    ("MUT-R9A-02", "EXT-R8-02", "범위 라벨 단독 요소(generals-only)의 기여액을 전체 합산에서 누락",
     "      componentValue.set(key, generals[0]!.value);\n      contributions.push(generals[0]!.value);\n      continue;",
     "      componentValue.set(key, generals[0]!.value);\n      continue;",
     ["ZH-01", "ZH-02", "ZH-15"]),
    ("MUT-R9A-03", "EXT-R8-02", "상위 합계와 세부 합계를 이중 합산",
     "    contributions.push(generalValue);\n    parentChecks.push({",
     "    contributions.push(generalValue);\n    for (const node of details) contributions.push(node.value);\n    parentChecks.push({",
     ["ZH-02", "ZH-03", "ZH-11", "ZH-16"]),
    ("MUT-R9A-04", "EXT-R8-02", "전체 기여액 합계의 안전 정수 검사 제거",
     "  const totalCheck = checkedSafeIntegerSum(contributions);\n  if (!totalCheck.ok) return held(\"unsafe-integer-sum\", \"held-unsafe-integer\");",
     "  const totalCheck = { ok: true as const, value: contributions.reduce((sum, value) => sum + value, 0) };\n  if (!totalCheck.ok) return held(\"unsafe-integer-sum\", \"held-unsafe-integer\");",
     ["ZH-05"]),
    ("MUT-R9A-05", "EXT-R8-02", "복수 상위 합계 교차검증을 마지막 하나만 남김(덮어쓰기)",
     "      parentCheck: parentChecks[0] ?? null,\n      parentChecks,\n    },",
     "      parentCheck: parentChecks[0] ?? null,\n      parentChecks: parentChecks.slice(-1),\n    },",
     ["ZH-03", "ZH-11"]),
    ("MUT-R9A-06", "EXT-R8-02", "상위 합계 교차검증 matched 를 근거 없이 false 로",
     "      componentSum: detailSum.value,\n      matched: true,\n    });",
     "      componentSum: detailSum.value,\n      matched: false,\n    });",
     ["ZH-01", "ZH-02", "ZH-03", "ZH-11", "ZH-16"]),
    ("MUT-R9A-07", "EXT-R8-03", "복합 종류 번호 부분 교집합을 DISTINCT(독립)로 판정",
     "    // 부분 교집합(복합 라벨 ↔ 부분 종류, 제1·2종 ↔ 제2·3종) — 완전히 독립된 증권이 아니다 — OVERLAP 경계.\n    return \"OVERLAP\";",
     "    return \"DISTINCT\";",
     ["ZH-06", "ZH-07", "ZH-08", "ZH-17"]),
    ("MUT-R9A-08", "EXT-R8-03", "같은 번호 집합·다른 나열 순서를 DISTINCT(독립)로 판정",
     "    if (aSet.size === bSet.size && shared.length === aSet.size) return \"UNKNOWN\";",
     "    if (aSet.size === bSet.size && shared.length === aSet.size) return \"DISTINCT\";",
     ["ZH-08"]),
    ("MUT-R9A-09", "EXT-R8-03", "복합 라벨을 범위 라벨(상위 후보)로 취급하지 않음",
     "function isCompositeShareClassLabel(label: string): boolean {\n  return shareClassNumbersOf(label).length > 1;\n}",
     "function isCompositeShareClassLabel(label: string): boolean {\n  return false;\n}",
     ["ZH-06", "ZH-17"]),
    ("MUT-R9A-10", "EXT-R8-03", "UNKNOWN 신원 쌍의 독립 합산 보류 제거",
     "      if (shareSecurityRelationOf(sorted[i]!.identity, sorted[j]!.identity) === \"UNKNOWN\") return held(\"share-identity-unproven\");",
     "      if (false && shareSecurityRelationOf(sorted[i]!.identity, sorted[j]!.identity) === \"UNKNOWN\") return held(\"share-identity-unproven\");",
     ["ZH-08", "ZG-04"]),
    ("MUT-R9A-11", "EXT-R8-03", "범위 라벨끼리 값 불일치 시 보류 제거",
     "      if (new Set(generals.map((node) => node.value)).size > 1) return held(\"share-granularity-overlap-unproven\");",
     "      if (new Set(generals.map((node) => node.value)).size > 100) return held(\"share-granularity-overlap-unproven\");",
     ["ZH-07"]),
    ("MUT-R9A-12", "EXT-R8-03", "입도 겹침 쌍(범위 라벨↔세부) 값 불일치 보류 제거",
     "      if (generals.some((node) => node.value !== detail.value)) return held(\"share-granularity-overlap-unproven\");",
     "      if (generals.some((node) => node.value !== detail.value)) { /* mutation: allow */ }",
     ["ZH-06", "ZF-11"]),
    ("MUT-R9A-13", "EXT-R8-03", "상위 합계·세부 합 불일치 보류 제거",
     "    if (generalValues.size > 1 || generalValue !== detailSum.value) return held(\"share-granularity-overlap-unproven\");",
     "    if (generalValues.size > 1) return held(\"share-granularity-overlap-unproven\");",
     ["ZH-04", "ZH-17", "ZG-01", "ZG-03"]),
    ("MUT-R9A-14", "EXT-R8-03B", "ISSUE_PRICE 를 신주 수 가산 리졸버로 되돌림(단가 TOTAL 오표시)",
     "      const target = entry.fieldRole === \"ISSUE_PRICE\" ? priceGroups : shareGroups;",
     "      const target = shareGroups;",
     ["ZH-09", "ZH-14"]),
    ("MUT-R9A-15", "EXT-R8-03B", "가격 범위 라벨 불일치를 UNKNOWN 대신 COMPONENT 로",
     "        baseRoleOfIdentity.set(node.identity, \"UNKNOWN\");",
     "        baseRoleOfIdentity.set(node.identity, \"COMPONENT\");",
     ["ZH-09", "ZH-14"]),
    ("MUT-R9A-16", "EXT-R8-03B", "가격 입도 겹침 동일 값 반복을 1회로 묶지 않고 각각 독립으로",
     "      const key = group[0]!.identity;\n      for (const node of group) {\n        componentKeyOfIdentity.set(node.identity, key);\n        baseRoleOfIdentity.set(node.identity, \"COMPONENT\");\n      }\n      continue;",
     "      for (const node of group) {\n        componentKeyOfIdentity.set(node.identity, node.identity);\n        baseRoleOfIdentity.set(node.identity, \"COMPONENT\");\n      }\n      continue;",
     ["ZH-13"]),
    ("MUT-R9A-17", "EXT-R8-03B", "가격 같은 신원 상이 값 충돌 검사 제거",
     "  for (const list of priceGroups.values()) {\n    if (list.some((entry) => !Number.isFinite(entry.value) || !Number.isSafeInteger(entry.value))) {\n      for (const entry of list) assign(entry, \"UNKNOWN\");\n      continue;\n    }\n    const byIdentity = new Map<string, Set<number>>();\n    for (const entry of list) {\n      const identity = shareIdentityOfEntry(entry);\n      const set = byIdentity.get(identity) ?? new Set<number>();\n      set.add(entry.value);\n      byIdentity.set(identity, set);\n    }\n    if ([...byIdentity.values()].some((set) => set.size > 1)) {\n      for (const entry of list) assign(entry, \"UNKNOWN\");\n      continue;\n    }",
     "  for (const list of priceGroups.values()) {\n    if (list.some((entry) => !Number.isFinite(entry.value) || !Number.isSafeInteger(entry.value))) {\n      for (const entry of list) assign(entry, \"UNKNOWN\");\n      continue;\n    }\n    const byIdentity = new Map<string, Set<number>>();\n    for (const entry of list) {\n      const identity = shareIdentityOfEntry(entry);\n      const set = byIdentity.get(identity) ?? new Set<number>();\n      set.add(entry.value);\n      byIdentity.set(identity, set);\n    }",
     ["ZH-10"]),
    ("MUT-R9A-18", "EXT-R8-03B", "가격 신원 UNKNOWN 쌍 보류 제거",
     "        return { kind: \"held\", reason: \"price-identity-unproven\" };",
     "        /* mutation: allow unknown pair */",
     ["ZH-13"]),
    ("MUT-R9A-19", "EXT-R8-02", "상위 합계 TOTAL 역할 표시 제거",
     "    baseRoleOfComponent.set(totalKey, \"TOTAL\");",
     "    baseRoleOfComponent.set(totalKey, \"COMPONENT\");",
     ["ZH-02", "ZH-15", "ZH-17", "ZG-02"]),
    ("MUT-R9A-20", "EXT-R8-02", "입도 겹침 쌍(details 1개) 요소의 기여액 누락",
     "      componentValue.set(key, detail.value);\n      contributions.push(detail.value);\n      continue;",
     "      componentValue.set(key, detail.value);\n      continue;",
     ["ZH-06", "ZF-11"]),
]

def run_tests():
    env = dict(os.environ)
    env.update({
        "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin",
        "HOME": "/workspace", "LANG": "C.UTF-8", "NO_COLOR": "1", "FORCE_COLOR": "0",
        "NODE_ENV": "test",
        "SESSION_SECRET": "dart-test-session-secret",
        "TELEGRAM_BOT_TOKEN": "123456789:dart-test-bot-token",
        "GEMINI_API_KEY": "dart-test-gemini-key",
        "DART_API_KEY": "dart-test-dart-key",
        "TELEGRAM_CHUNK_RETRY": "off",
        "NODE_OPTIONS": f"--import {EGRESS}",
        "R2C_EGRESS_LOG": f"{BASE}/logs/mut-r9a.egress.jsonl",
    })
    env.pop("DATABASE_URL", None)
    env.pop("TEST_CLIENT_DATABASE_URL", None)
    r = subprocess.run([NODE, "--experimental-strip-types", "--test", "--test-reporter=tap",
                        "--test-timeout=120000", *TEST_FILES],
                       cwd=API, env=env, capture_output=True, text=True, timeout=280)
    text = r.stdout + ("\n" + r.stderr if r.stderr else "")
    fails = [m.group(1).strip() for m in re.finditer(r"^not ok \d+ - (.*)$", text, re.M)]
    return r.returncode, fails, text

def main():
    original = open(TARGET, encoding="utf-8").read()
    orig_sha = sha(TARGET)
    results = []
    all_killed = True
    for mid, defect, desc, find, repl, expected in MUTATIONS:
        count = original.count(find)
        rec = {"id": mid, "defect": defect, "description": desc, "anchorMatches": count, "expectedFailing": expected}
        if count != 1:
            rec.update({"status": "ANCHOR_FAIL"})
            all_killed = False
            results.append(rec)
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            continue
        mutated = original.replace(find, repl)
        open(TARGET, "w", encoding="utf-8").write(mutated)
        t0 = time.time()
        try:
            rc, fails, text = run_tests()
        finally:
            open(TARGET, "w", encoding="utf-8").write(original)
        rec["durationSec"] = round(time.time() - t0, 1)
        rec["testRc"] = rc
        rec["failingTests"] = fails
        hits = [name for name in fails if any(name.startswith(p) for p in expected)]
        rec["killed"] = len(hits) > 0
        rec["matchedExpected"] = hits
        rec["status"] = "KILLED" if rec["killed"] else "SURVIVED"
        if not rec["killed"]:
            all_killed = False
        open(f"{LOGDIR}/{mid}.log", "w", encoding="utf-8").write(text)
        results.append(rec)
        print(json.dumps({k: rec[k] for k in ("id", "defect", "status", "anchorMatches", "matchedExpected", "durationSec")}, ensure_ascii=False), flush=True)
    restored_sha = sha(TARGET)
    summary = {
        "schema": "d03-r9a-mutations-v1",
        "target": TARGET,
        "originalSha256": orig_sha,
        "restoredSha256": restored_sha,
        "restoredIdentical": orig_sha == restored_sha,
        "total": len(results),
        "killed": sum(1 for r in results if r["status"] == "KILLED"),
        "survived": sum(1 for r in results if r["status"] == "SURVIVED"),
        "anchorFail": sum(1 for r in results if r["status"] == "ANCHOR_FAIL"),
        "allKilled": all_killed and orig_sha == restored_sha,
        "results": results,
    }
    json.dump(summary, open(f"{BASE}/results/mutations-r9a.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: summary[k] for k in ("total", "killed", "survived", "anchorFail", "restoredIdentical", "allKilled")}, ensure_ascii=False))

if __name__ == "__main__":
    main()
