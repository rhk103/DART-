#!/usr/bin/env python3
"""D-03 P2-R10-G — R10-A 신규 변이 13건 전수 재실행 (parse/financial-fact-identity.ts).

각 변이는 R10-A 교정 방어선 하나를 무력화하고 ZI/ZH/ZG/ZF/ZE 시험에서 검출(KILLED)되는지 확인한다.
"""
import hashlib, json, os, re, subprocess, time

BASE = "/workspace/.tmp/d03_r10g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
TARGET = f"{API}/src/dart-bot/parse/financial-fact-identity.ts"
NODE = "/workspace/.tools/node22/bin/node"
EGRESS = f"{BASE}/scripts/r2g_egress_guard.mjs"
LOGDIR = f"{BASE}/results/mutations-r10a"
os.makedirs(LOGDIR, exist_ok=True)
TEST_FILES = [
    "test/d03-r10a-finance-overlap-zi.test.mjs",
    "test/d03-r9a-finance-scope-zh.test.mjs",
    "test/d03-r8a-finance-identity-zg.test.mjs",
    "test/d03-r7a-finance-identity-zf.test.mjs",
    "test/d03-r6a-finance-identity-ze.test.mjs",
]

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

# (id, defect, description, find, replace, expected-failing prefixes)
MUTATIONS = [
    ("MUT-R10A-01", "EXT-R9-03", "범위 라벨만 있는 연결 요소(generals-only)의 같은 값 축약 재도입(교정 전 동작)",
     '''      if (generals.length > 1) return held("share-granularity-overlap-unproven");
      const key = generals[0]!.identity;''',
     '''      if (generals.length > 1 && new Set(generals.map((node) => node.value)).size > 1) return held("share-granularity-overlap-unproven");
      const key = generals[0]!.identity;''',
     ["ZI-01", "ZI-03", "ZI-04", "ZI-06"]),
    ("MUT-R10A-02", "EXT-R9-03", "부분 겹침 복합 범위의 포함배제 합집합 계산 제거(항상 보류)",
     '''      const unionTotal = deriveCompositeUnionTotal(generalA, generalB, details);
      if (unionTotal === null) return held("share-granularity-overlap-unproven");''',
     '''      const unionTotal: number | null = null;
      if (unionTotal === null) return held("share-granularity-overlap-unproven");''',
     ["ZI-02"]),
    ("MUT-R10A-03", "EXT-R9-03", "포함배제에서 교집합 차감 누락(A+B 이중 합산)",
     '''  const total = checkedSafeIntegerSum([generalA.value, generalB.value, -intersectionSum.value]);''',
     '''  const total = checkedSafeIntegerSum([generalA.value, generalB.value]);''',
     ["ZI-02"]),
    ("MUT-R10A-04", "EXT-R9-03", "교집합 세부 근거 누락 허용(미확인 교집합을 0으로 간주)",
     '''    const value = byNumber.get(number);
    if (value === undefined) return null;
    intersectionValues.push(value);''',
     '''    const value = byNumber.get(number);
    if (value === undefined) continue;
    intersectionValues.push(value);''',
     ["ZI-02"]),
    ("MUT-R10A-05", "EXT-R9-03", "포함된 세부 합 > 복합 라벨 값 모순 검사 제거",
     '''    if (detailSum.value > labelValue) return null;''',
     '''    /* mutation: skip detailSum > labelValue check */''',
     ["ZI-02"]),
    ("MUT-R10A-06", "EXT-R9-03", "복합 라벨의 모든 종류가 세부로 덮였을 때 합 일치 검사 제거",
     '''    if (detailValues.length === labelNumbers.length && detailSum.value !== labelValue) return null;''',
     '''    /* mutation: skip full coverage sum equality check */''',
     ["ZI-02"]),
    ("MUT-R10A-07", "EXT-R9-03", "부분 겹침 복합 분기 우회(구 details.length===1 분기로 낙하)",
     '''    if (compositeGenerals.length >= 2) {''',
     '''    if (false && compositeGenerals.length >= 2) {''',
     ["ZI-02"]),
    ("MUT-R10A-08", "EXT-R9-04", "가격 같은 값 그룹 전체를 단일 구성요소로 축약(교정 전 동작)",
     '''    if (sameValue && generals.length <= 1 && details.length <= 1) {''',
     '''    if (sameValue) {''',
     ["ZI-07", "ZI-09", "ZI-10"]),
    ("MUT-R10A-09", "EXT-R9-04", "독립 세부 증권 2개 이상(같은 값)도 반복 1회로 축약 허용",
     '''    if (sameValue && generals.length <= 1 && details.length <= 1) {''',
     '''    if (sameValue && generals.length <= 1 && details.length <= 2) {''',
     ["ZI-07", "ZI-09"]),
    ("MUT-R10A-10", "EXT-R9-04", "범위 라벨 2개 이상(같은 값)도 하나의 구성요소로 축약 허용",
     '''    if (sameValue && generals.length <= 1 && details.length <= 1) {''',
     '''    if (sameValue && generals.length <= 2 && details.length <= 1) {''',
     ["ZI-09"]),
    ("MUT-R10A-11", "EXT-R9-04", "단가 범위 라벨(일반·포괄·복합)을 UNKNOWN 대신 COMPONENT 로 표시",
     '''      if (isGeneral(node.identity)) {
        baseRoleOfIdentity.set(node.identity, "UNKNOWN");
      } else {''',
     '''      if (isGeneral(node.identity)) {
        baseRoleOfIdentity.set(node.identity, "COMPONENT");
      } else {''',
     ["ZI-07", "ZI-09", "ZH-09", "ZH-14"]),
    ("MUT-R10A-12", "EXT-R9-03", "신주 수 대표 셀 선택을 입력 순서 의존으로 되돌림(순서 반전 시 역할 뒤바뀜)",
     '''// 대표 셀은 입력 순서가 아니라 구성요소 대표 신원(component == identity)인 첫 셀이다 — 순서 반전에도 역할이 같다(EXT-R9-03).
    const seen = new Set<string>();
    for (const entry of list) {
      const identity = shareIdentityOfEntry(entry);
      const component = resolution.assignment.componentKeyOfIdentity.get(identity) ?? identity;
      if (identity !== component || seen.has(component)) {
        assign(entry, "REPEATED_EVIDENCE");
        continue;
      }
      seen.add(component);
      assign(entry, resolution.assignment.baseRoleOfComponent.get(component) ?? entry.base);
    }''',
     '''// mutation: input-order-dependent representative selection (EXT-R9-03 regression)
    const seen = new Set<string>();
    for (const entry of list) {
      const identity = shareIdentityOfEntry(entry);
      const component = resolution.assignment.componentKeyOfIdentity.get(identity) ?? identity;
      if (seen.size > 0) {
        assign(entry, "REPEATED_EVIDENCE");
        continue;
      }
      seen.add(component);
      assign(entry, resolution.assignment.baseRoleOfComponent.get(component) ?? entry.base);
    }''',
     ["ZI-10"]),
    ("MUT-R10A-13", "EXT-R9-04", "단가 대표 셀 선택을 입력 순서 의존으로 되돌림(순서 반전 시 역할 뒤바뀜)",
     '''// 대표 셀은 입력 순서가 아니라 구성요소 대표 신원(component == identity)인 첫 셀이다 — 순서 반전에도 역할이 같다(EXT-R9-04).
    const seen = new Set<string>();
    for (const entry of list) {
      const identity = shareIdentityOfEntry(entry);
      const baseRole = resolution.assignment.baseRoleOfIdentity.get(identity) ?? "UNKNOWN";
      if (baseRole === "UNKNOWN") {
        assign(entry, "UNKNOWN");
        continue;
      }
      const component = resolution.assignment.componentKeyOfIdentity.get(identity) ?? identity;
      if (identity !== component || seen.has(component)) {
        assign(entry, "REPEATED_EVIDENCE");
        continue;
      }
      seen.add(component);
      assign(entry, "COMPONENT");
    }''',
     '''// mutation: input-order-dependent price representative selection (EXT-R9-04 regression)
    const seen = new Set<string>();
    for (const entry of list) {
      const identity = shareIdentityOfEntry(entry);
      const baseRole = resolution.assignment.baseRoleOfIdentity.get(identity) ?? "UNKNOWN";
      if (baseRole === "UNKNOWN") {
        assign(entry, "UNKNOWN");
        continue;
      }
      const component = resolution.assignment.componentKeyOfIdentity.get(identity) ?? identity;
      if (seen.size > 0) {
        assign(entry, "REPEATED_EVIDENCE");
        continue;
      }
      seen.add(component);
      assign(entry, "COMPONENT");
    }''',
     ["ZI-10"]),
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
        "R2C_EGRESS_LOG": f"{BASE}/logs/mut-r10a.egress.jsonl",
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
        rec["restoredSha256"] = sha(TARGET)
        rec["restoredIdentical"] = rec["restoredSha256"] == orig_sha
        if not rec["killed"] or not rec["restoredIdentical"]:
            all_killed = False
        open(f"{LOGDIR}/{mid}.log", "w", encoding="utf-8").write(text)
        results.append(rec)
        print(json.dumps({k: rec[k] for k in ("id", "defect", "status", "anchorMatches", "matchedExpected", "durationSec")}, ensure_ascii=False), flush=True)
    restored_sha = sha(TARGET)
    summary = {
        "schema": "d03-r10a-mutations-r10g-v1",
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
    json.dump(summary, open(f"{BASE}/results/mutations-r10a.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: summary[k] for k in ("total", "killed", "survived", "anchorFail", "restoredIdentical", "allKilled")}, ensure_ascii=False))

if __name__ == "__main__":
    main()
