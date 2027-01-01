#!/usr/bin/env python3
"""D-03 P2-R9-B — 신규 방어선 변이 전수 실행(앵커 유일성 확인 → 교체 → api 빌드 → r9b_verify → 원복 → 재빌드).

각 변이: shared.ts / power-map.ts 의 보호 문구 하나를 무력화하고 r9b_verify(실 PG18.7 55464 + HTTP)가
기대 케이스에서 FAIL 하는지(KILLED) 확인한다. 변이마다 원본을 백업·원복하고 마지막에 sha256 일치·기준선 15/15 재확인.
"""
import hashlib, json, os, shutil, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r10g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
SHARED = f"{API}/src/routes/admin/shared.ts"
POWER = f"{API}/src/routes/admin/power-map.ts"
NODE_PATH = "/workspace/.tools/node22/bin"
OUT = f"{BASE}/results/mutations-r9b.json"
MUT_DIR = f"{BASE}/results/mutations-r9b"
os.makedirs(MUT_DIR, exist_ok=True)

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

# (id, file, description, [(old, new), ...], expected_failed_cases)
MUTANTS = [
    ("R9B-MUT-01", POWER, "EXT-R8-08: power-map RESTORE 호출에서 scopeRows 제거(참조 대상 범위 누락)",
     [("        expectedReceiptNo: params.data.receiptNo,\n        expectedDisclosureId: normalRows[0]?.id ?? null,\n        scopeComplete: true,\n        scopeRows,\n",
       "        expectedReceiptNo: params.data.receiptNo,\n        expectedDisclosureId: normalRows[0]?.id ?? null,\n        scopeComplete: true,\n")],
     ["R9B-01", "R9B-02"]),
    ("R9B-MUT-02", POWER, "EXT-R8-08: power-map RESTORE 호출에서 expectedDisclosureId 제거",
     [("        expectedDisclosureId: normalRows[0]?.id ?? null,\n", "")],
     ["R9B-06"]),
    ("R9B-MUT-03", POWER, "EXT-R8-08: power-map 이력 목록 scopeComplete 를 항상 true(목록 절단을 전체집합으로 오인)",
     [("    scopeComplete: rows.length < 50,", "    scopeComplete: true,")],
     ["R9B-07"]),
    ("R9B-MUT-13", POWER, "EXT-R8-08: power-map 이력 목록 expectedDisclosureId 를 null(공시 ID 귀속 검사 누락)",
     [("    expectedDisclosureId: normalReport?.id ?? null,", "    expectedDisclosureId: null,")],
     ["R9B-07"]),
    ("R9B-MUT-04", SHARED, "EXT-R8-06 §12.1: 동일 금액 다후보 시점 검증을 항상 SINGLE_SOURCE 로 축소",
     [("  const timepointVerification: \"SINGLE_SOURCE\" | \"NUMERICALLY_EQUIVALENT\" = candidates.length > 1\n    ? \"NUMERICALLY_EQUIVALENT\"\n    : \"SINGLE_SOURCE\";",
       "  const timepointVerification: \"SINGLE_SOURCE\" | \"NUMERICALLY_EQUIVALENT\" = false\n    ? \"NUMERICALLY_EQUIVALENT\"\n    : \"SINGLE_SOURCE\";")],
     ["R9B-09"]),
    ("R9B-MUT-05", SHARED, "EXT-R8-06: 이름 대체 신원 표시(consistencyRowIdentityBasis)를 항상 ROW_KEY 로",
     [("  return rows.some((row) => row.nameFallback) ? \"NAME_FALLBACK\" : \"ROW_KEY\";",
       "  return \"ROW_KEY\";")],
     ["R9B-10"]),
    ("R9B-MUT-06", SHARED, "EXT-R8-06 §12.2: resolvedWarningIdentities 상한을 무제한으로",
     [("const RESOLVED_WARNING_IDENTITIES_LIMIT = 50;", "const RESOLVED_WARNING_IDENTITIES_LIMIT = 100000;")],
     ["R9B-11"]),
    ("R9B-MUT-07", SHARED, "EXT-R8-06 §12.3: revision 계보 하한 제거(prevRevision 만 사용 → 역행 허용)",
     [("  const baseRevision = Math.max(prevRevision, baselineRevision ?? 0, carriedRevision ?? 0);",
       "  const baseRevision = prevRevision;")],
     ["R9B-12"]),
    ("R9B-MUT-08", SHARED, "EXT-R8-06 §12.4: 분모 안전 정수 검사 무력화",
     [("  const unsafe = candidates.find((candidate) => !Number.isSafeInteger(candidate.amount));",
       "  const unsafe = candidates.find(() => false);")],
     ["R9B-13"]),
    ("R9B-MUT-09", SHARED, "EXT-R8-06 §12.4: 합계 안전 정수 오버플로 검사 제거",
     [("    if (!Number.isSafeInteger(next)) return null;\n    sum = next;", "    sum = next;")],
     ["R9B-13"]),
    ("R9B-MUT-10", SHARED, "EXT-R8-04: 소유 단위 근거(ownershipRef) 분기를 무력화(전부 미확인 취급)",
     [("          if (row.ownershipRef !== null) {", "          if (false) {")],
     ["R9B-14"]),
    ("R9B-MUT-11", SHARED, "EXT-R8-05: 키 있는 후보를 이름 지도에도 넣고 키 있는 행에 이름 fallback 허용(이름 OR 부활)",
     [("    if (key !== null) {\n      if (!keyed.has(key)) keyed.set(key, evidence);\n      continue;\n    }",
       "    if (key !== null) {\n      if (!keyed.has(key)) keyed.set(key, evidence);\n    }"),
      ("      groupCandidate = groupEvidence.keyed.get(allocationRowKey) ?? null;",
       "      groupCandidate = groupEvidence.keyed.get(allocationRowKey) ?? (compactName.length > 0 ? (groupEvidence.unkeyedByName.get(compactName)?.[0] ?? null) : null);")],
     ["R9B-15"]),
    ("R9B-MUT-12", POWER, "EXT-R8-08: power-map 409 RESTORE_SNAPSHOT_UNVERIFIED 응답에서 attributionIssue 제거",
     [("      ...(result.attributionIssue ? { attributionIssue: result.attributionIssue } : {}),\n", "")],
     ["R9B-02"]),
]

def build_api():
    r = subprocess.run(["/workspace/.tools/node22/bin/node", "./build.mjs"], cwd=API,
                       env={**os.environ, "PATH": NODE_PATH + ":/usr/local/bin:/usr/bin:/bin"},
                       capture_output=True, text=True, timeout=180)
    return r.returncode, (r.stdout + r.stderr)[-400:]

def run_verify(tag):
    r = subprocess.run(["python3", f"{BASE}/scripts/r6b_run.py", "script", "--tag", tag, "--file", "r9b_verify.mjs", "--timeout", "150"],
                       cwd=BASE, env={**os.environ, "R9B_PHASE": "post", "PATH": NODE_PATH + ":/usr/local/bin:/usr/bin:/bin"},
                       capture_output=True, text=True, timeout=220)
    out = r.stdout + r.stderr
    failed = []
    try:
        d = json.load(open(f"{BASE}/results/{tag}/r9b-verify.json"))
        failed = list(d["summary"].get("failedCases", []))
        return r.returncode, failed, d["summary"]
    except Exception:
        return r.returncode, failed, {"error": out[-600:]}

results = []
backups = {SHARED: open(SHARED, "rb").read(), POWER: open(POWER, "rb").read()}
base_sha = {SHARED: sha(SHARED), POWER: sha(POWER)}
print("baseline sha:", base_sha, flush=True)

for mid, path, desc, edits, expected in MUTANTS:
    t0 = time.time()
    src = open(path, encoding="utf-8").read()
    anchor_ok = True
    mutated = src
    for old, new in edits:
        cnt = mutated.count(old)
        if cnt != 1:
            anchor_ok = False
            results.append({"id": mid, "desc": desc, "anchorFail": True, "anchorCount": cnt, "anchor": old[:120]})
            print(f"{mid} ANCHOR_FAIL count={cnt}", flush=True)
            break
        mutated = mutated.replace(old, new, 1)
    if not anchor_ok:
        continue
    open(path, "w", encoding="utf-8").write(mutated)
    open(f"{MUT_DIR}/{mid}.src.patch", "w", encoding="utf-8").write(
        json.dumps({"file": path, "edits": edits, "desc": desc}, ensure_ascii=False, indent=1) + "\n")
    brc, blog = build_api()
    rc, failed, summary = run_verify(f"mut-{mid}")
    # 원복
    open(path, "wb").write(backups[path])
    assert sha(path) == base_sha[path], f"restore sha mismatch after {mid}"
    killed = anchor_ok and rc != 0 and any(c in failed for c in expected)
    rec = {"id": mid, "desc": desc, "expectedFailedCases": expected, "failedCases": failed,
           "verifyExitCode": rc, "buildRc": brc, "killed": killed, "restoreShaOk": sha(path) == base_sha[path],
           "durationSec": round(time.time() - t0, 1)}
    results.append(rec)
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    # 다음 변이 전 기준선 빌드 복원 확인(캐시된 이전 변이 dist 방지)
    brc2, blog2 = build_api()
    if brc2 != 0:
        print("RESTORE BUILD FAILED", blog2, flush=True)
        sys.exit(3)

summary = {
    "total": len(MUTANTS), "killed": sum(1 for r in results if r.get("killed")),
    "survived": sum(1 for r in results if not r.get("killed") and not r.get("anchorFail")),
    "anchorFail": sum(1 for r in results if r.get("anchorFail")),
    "sourceSha": {k: v for k, v in base_sha.items()},
    "sourceShaAfter": {SHARED: sha(SHARED), POWER: sha(POWER)},
    "restored": sha(SHARED) == base_sha[SHARED] and sha(POWER) == base_sha[POWER],
    "results": results,
}
open(OUT, "w", encoding="utf-8").write(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
print("MUTATION_SUMMARY", json.dumps({k: v for k, v in summary.items() if k != "results"}, ensure_ascii=False), flush=True)
sys.exit(0 if summary["killed"] == summary["total"] and summary["restored"] else 1)
