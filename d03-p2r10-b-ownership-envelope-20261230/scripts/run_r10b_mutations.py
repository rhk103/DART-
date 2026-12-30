#!/usr/bin/env python3
"""D-03 P2-R10-B — 신규 방어선 변이 전수 실행(앵커 유일성 → 교체 → api 재빌드 → d10b_verify(실 PG18.7 55462+HTTP) → 원복).

각 변이는 shared.ts · correction-history-snapshot.ts · reports.ts 의 보호 문구 하나를 무력화하고,
d10b_verify 가 지정 케이스에서 FAIL 하는지(KILLED) 확인한다. 변이마다 원본 백업·원복 후 sha256 일치를 검증한다.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r10b"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
SHARED = f"{API}/src/routes/admin/shared.ts"
SNAP = f"{API}/src/lib/correction-history-snapshot.ts"
REPORTS = f"{API}/src/routes/admin/reports.ts"
NODE_PATH = "/workspace/.tools/node22/bin"
OUT = f"{BASE}/results/mutations-r10b.json"
MUT_DIR = f"{BASE}/results/mutations-r10b"
os.makedirs(MUT_DIR, exist_ok=True)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


MUTANTS = [
    ("R10B-MUT-01", SHARED,
     "EXT-R9-05: 미확인 공동 금액을 확인 단위와 중복 가능성 없이 항상 하한에 더한다(교정 전 의미)",
     [("        if (!attestedUnitAmounts.has(amount)) unresolvedMinValues.push(amount);",
       "        unresolvedMinValues.push(amount);")],
     ["R10B-01"]),
    ("R10B-MUT-02", SHARED,
     "EXT-R9-05: 미확인·중복 후보가 있어도 소유권 상태를 PROVEN 으로 고정",
     [('      const ownershipEvidenceStatus: "PROVEN" | "UNVERIFIED" | "CONFLICT" = (unitAmountConflict || jointConflictRows.length > 0)\n        ? "CONFLICT"\n        : (unresolvedPositiveJointRows.length > 0 || duplicateLegacyRows.length > 0) ? "UNVERIFIED" : "PROVEN";',
       '      const ownershipEvidenceStatus: "PROVEN" | "UNVERIFIED" | "CONFLICT" = (unitAmountConflict || jointConflictRows.length > 0)\n        ? "CONFLICT"\n        : "PROVEN";')],
     ["R10B-01"]),
    ("R10B-MUT-03", SHARED,
     "EXT-R9-06: 같은 소유 단위의 복수 금액 충돌을 무시(첫 금액만 사용)",
     [("        if (amounts.length > 1) unitAmountConflict = true;",
       "        if (false) unitAmountConflict = true;")],
     ["R10B-07", "R10B-08"]),
    ("R10B-MUT-04", SHARED,
     "EXT-R9-07: 근거 충돌 보고를 조달액 초과 여부에 종속시킨다(교정 전 의미)",
     [("        if (comparedMax > limit || conflictEvidence) {",
       "        if (comparedMax > limit) {")],
     ["R10B-08"]),
    ("R10B-MUT-05", SHARED,
     "R10B-15: 같은 이름·금액의 레거시 행을 중복 후보로 분리하지 않고 최소 합계에 넣는다",
     [("        if (row.nameFallback && row.compactName.length > 0\n          && keyedIndividualNameAmounts.has(`${row.compactName}|${row.amount as number}`)) {",
       "        if (false) {")],
     ["R10B-15"]),
    ("R10B-MUT-06", SHARED,
     "EXT-R9-08 ②: 안전 정수 검사를 소유 단위 축약 전 원본 행 합계로 되돌린다",
     [("      const jointMin = safeAmountSum([...unitMinValues, ...unresolvedMinValues]);",
       "      const jointMin = safeAmountSum(jointRows.map((row) => row.amount as number));")],
     ["R10B-10"]),
    ("R10B-MUT-07", SHARED,
     "EXT-R9-08 ①: 안전 합계 미확인인데도 부정확한 합계를 확정 필드에 기록",
     [("          fundingComparison: \"UNKNOWN\",\n          ownershipEvidenceStatus,",
       "          fundingComparison: \"UNKNOWN\",\n          totalInvestmentAmount: positiveRows.reduce((sum, row) => sum + (row.amount as number), 0),\n          ownershipEvidenceStatus,")],
     ["R10B-11"]),
    ("R10B-MUT-08", SHARED,
     "EXT-R9-08 ③: 선언 비율 경고 신원에서 분모 후보 역할 구성을 뺀다",
     [("        denominatorCandidateTimepoints: declaredRatioCandidateTokens,\n      };",
       "      };")],
     ["R10B-12"]),
    ("R10B-MUT-09", SHARED,
     "EXT-R9-08 ④: revision 안전 정수 검사를 Number.isInteger 로 되돌린다",
     [("  return typeof value === \"number\" && Number.isSafeInteger(value) && value > 0 ? value : null;",
       "  return typeof value === \"number\" && Number.isInteger(value) && value > 0 ? value : null;")],
     ["R10B-13"]),
    ("R10B-MUT-10", SHARED,
     "EXT-R9-08 ④: 재발 경고를 생략 원장에서 빼지 않는다(재발을 해소로 센다)",
     [("  for (const identity of identitySet) {\n    const digest = resolvedIdentityDigest(identity);\n    if (omittedDigestSet.has(digest)) {\n      omittedDigestSet.delete(digest);\n      resolvedOmitted = Math.max(0, resolvedOmitted - 1);\n    }\n  }",
       "  for (const identity of identitySet) {\n    const digest = resolvedIdentityDigest(identity);\n    if (false) {\n      omittedDigestSet.delete(digest);\n      resolvedOmitted = Math.max(0, resolvedOmitted - 1);\n    }\n  }")],
     ["R10B-14"]),
    ("R10B-MUT-11", SNAP,
     "EXT-R9-09: v3 봉투의 생성 출처 대조를 끈다(복사 봉투 통과)",
     [("  if (isV3Envelope(decoded)) {\n    // EXT-R9-09",
       "  if (false) {\n    // EXT-R9-09")],
     ["HT-23"]),
    ("R10B-MUT-12", SNAP,
     "EXT-R9-09: 과거 v2 봉투의 자동 쓰기 복원 차단을 해제한다(교정 전 의미)",
     [("    if (!isV3Envelope(decoded)) {\n      // EXT-R9-09: 과거 v2 봉투",
       "    if (false) {\n      // EXT-R9-09: 과거 v2 봉투")],
     ["HT-24"]),
    ("R10B-MUT-13", SNAP,
     "EXT-R9-09: v3 봉투에서 행 공시 id 부재 판정을 끈다",
     [("    if (disclosureId === null) return { status: \"unverified\", issue: \"ORIGIN_PROVENANCE_ABSENT\" };",
       "    if (false) return { status: \"unverified\", issue: \"ORIGIN_PROVENANCE_ABSENT\" };")],
     ["HT-25"]),
    ("R10B-MUT-14", REPORTS,
     "EXT-R9-09: reports 정정 봉투 생성에서 공시 출처를 넘기지 않는다(신규 쓰기가 v2 로 회귀)",
     [("        // EXT-R9-09: 생성 시점 공시 출처를 서버가 결정해 v3 봉투로 결박한다.\n        originReceiptNo: row.receiptNo,\n        originDisclosureId: row.id,\n",
       "")],
     ["HT-24"]),
]


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def build():
    env = dict(os.environ)
    env["PATH"] = f"{NODE_PATH}:/usr/local/bin:/usr/bin:/bin"
    r = run([f"{NODE_PATH}/node", "./build.mjs"], cwd=API, env=env, timeout=300)
    return r


def verify(tag):
    env = dict(os.environ)
    env["PATH"] = f"{NODE_PATH}:/usr/local/bin:/usr/bin:/bin"
    r = run(["python3", f"{BASE}/scripts/r6b_run.py", "script", "--tag", tag, "--file", "d10b_verify.mjs", "--timeout", "300"],
            cwd=BASE, env=env, timeout=420)
    path = f"{BASE}/results/{tag}/r10b-verify.json"
    if not os.path.exists(path):
        return None, r.stdout[-800:]
    d = json.load(open(path))
    return d["summary"], ""


def main():
    originals = {p: open(p, "rb").read() for p in (SHARED, SNAP, REPORTS)}
    origin_sha = {p: sha(p) for p in originals}
    results = []
    ok_all = True
    try:
        for mid, path, desc, edits, expected in MUTANTS:
            src = originals[path].decode("utf-8")
            applied = 0
            mutated = src
            for old, new in edits:
                if mutated.count(old) != 1:
                    results.append({"id": mid, "file": os.path.basename(path), "desc": desc,
                                    "verdict": "ANCHOR_FAIL", "count": mutated.count(old), "expectedFailed": expected})
                    ok_all = False
                    print(f"{mid} ANCHOR_FAIL count={mutated.count(old)}", flush=True)
                    break
                mutated = mutated.replace(old, new)
                applied += 1
            else:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(mutated)
                b = build()
                if b.returncode != 0:
                    results.append({"id": mid, "file": os.path.basename(path), "desc": desc,
                                    "verdict": "BUILD_FAIL", "expectedFailed": expected, "log": b.stderr[-400:]})
                    ok_all = False
                else:
                    summary, note = verify(f"mut-{mid.lower()}")
                    failed = set(summary.get("failedCases", [])) if summary else set()
                    killed = bool(failed & set(expected))
                    results.append({"id": mid, "file": os.path.basename(path), "desc": desc, "appliedEdits": applied,
                                    "expectedFailed": expected, "actualFailed": sorted(failed), "verdict": "KILLED" if killed else "SURVIVED",
                                    **({"note": note} if note else {})})
                    if not killed:
                        ok_all = False
                    print(f"{mid} {'KILLED' if killed else 'SURVIVED'} failed={sorted(failed)[:6]}", flush=True)
                # restore
                with open(path, "wb") as f:
                    f.write(originals[path])
                b = build()
                results[-1]["restored"] = sha(path) == origin_sha[path]
                results[-1]["restoreBuildRc"] = b.returncode
                if not results[-1]["restored"] or b.returncode != 0:
                    ok_all = False
    finally:
        for p, data in originals.items():
            with open(p, "wb") as f:
                f.write(data)
        build()
    final = {p: sha(p) for p in originals}
    summary = {
        "total": len(MUTANTS), "executed": len(results),
        "killed": sum(1 for r in results if r["verdict"] == "KILLED"),
        "survived": sum(1 for r in results if r["verdict"] == "SURVIVED"),
        "anchorFail": sum(1 for r in results if r["verdict"] == "ANCHOR_FAIL"),
        "buildFail": sum(1 for r in results if r["verdict"] == "BUILD_FAIL"),
        "allKilled": ok_all,
        "originSha": origin_sha, "finalSha": final, "restoredIdentical": origin_sha == final,
        "finishedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with open(OUT, "w") as f:
        json.dump({"summary": summary, "mutants": results}, f, ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if ok_all and summary["restoredIdentical"] else 1)


main()
