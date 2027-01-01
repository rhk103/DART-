#!/usr/bin/env python3
"""D-03 P2-R13-A — 신규 방어선 변이 전수 실행.

각 변이: 앵커 유일성 확인 → 교체 → (HTTP 변이는 api 재빌드) → R13-A 단위/HTTP 시험 실행 → FAIL(KILLED) 확인
→ 원본 복원 → sha256 일치 확인 → 마지막 클린 재빌드.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r13a"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
NODE = "/workspace/.tools/node22/bin/node"
RES = f"{BASE}/results"
LOGS = f"{BASE}/logs"
ENV = dict(os.environ)
ENV["PATH"] = "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin"
ENV["NODE_ENV"] = "test"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def run(cmd, timeout=240, cwd=None):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout)
    return {"rc": p.returncode, "sec": round(time.time() - t0, 1), "out": (p.stdout + "\n" + p.stderr)[-1800:]}


def unit_test():
    return run([NODE, "--experimental-strip-types", "--test", "--test-reporter=tap",
                "test/d03-r13a-physical-origin-feasible-min.test.mjs"], cwd=API, timeout=180)


def rebuild():
    return run([NODE, "./build.mjs"], cwd=API, timeout=180)


def http_verify(tag):
    return run(["python3", f"{BASE}/scripts/r13a_run.py", "script", "--tag", tag,
                "--file", f"{BASE}/scripts/r13a_verify.mjs", "--timeout", "240"], cwd=BASE, timeout=300)


SH = "artifacts/api-server/src/routes/admin/shared.ts"

PHYS_IF = (
    "  if (physicalReceiptNo !== expectedReceiptNo || record.disclosureId !== expectedDisclosureId) {\n"
    "    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified);\n"
    "  }"
)
RETURNING_OLD = (
    "    .returning({\n"
    "      id: dartDisclosureExtractionCorrections.id,\n"
    "      receiptNo: dartDisclosureExtractionCorrections.receiptNo,\n"
    "      disclosureId: dartDisclosureExtractionCorrections.disclosureId,\n"
    "      correctedExtracted: dartDisclosureExtractionCorrections.correctedExtracted,\n"
    "    });"
)
RETURNING_NEW = (
    "    .returning({ id: dartDisclosureExtractionCorrections.id, correctedExtracted: dartDisclosureExtractionCorrections.correctedExtracted });"
)
VERIFY_UPDATED = "  verifyCorrectionHistoryBinding(updated[0], { id, envelopeInput: input.envelopeInput });"
VERIFY_REREAD = "  verifyCorrectionHistoryBinding(reread[0], { id, envelopeInput: input.envelopeInput });"
EXTRA_UNITS = "              const extraUnits = unresolvedBucketExtraUnitCount(bucket.entries, sameAmountSelectedUnitKeys);"
EXTRA_UNITS_BLANKET = "              const extraUnits = sameAmountSelectedUnitKeys.size > 0 ? 0 : (bucket.entries.length > 0 ? 1 : 0);"

# (id, file, old, new, kind, desc) — kind: unit | rebuild-http
MUTATIONS = [
    ("MUT-R13A-01", SH, PHYS_IF,
     "  if (record.disclosureId !== expectedDisclosureId) {\n    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified);\n  }",
     "unit", "물리 receipt_no 대조 제거 → PB-U02·PB-U05·PB-U08"),
    ("MUT-R13A-02", SH, PHYS_IF,
     "  if (physicalReceiptNo !== expectedReceiptNo) {\n    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified);\n  }",
     "unit", "물리 disclosure_id 대조 제거 → PB-U03·PB-U06·PB-U09"),
    ("MUT-R13A-03", SH, PHYS_IF,
     "  if ((record.receiptNo !== undefined && record.receiptNo !== null && physicalReceiptNo !== expectedReceiptNo)"
     " || (record.disclosureId !== undefined && record.disclosureId !== null && record.disclosureId !== expectedDisclosureId)) {\n"
     "    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified);\n  }",
     "unit", "물리 출처 컬럼 누락을 통과시킴 → PB-U04·PB-U06B"),
    ("MUT-R13A-04", SH, RETURNING_OLD, RETURNING_NEW,
     "rebuild-http", "UPDATE RETURNING 에서 물리 출처 컬럼 제거 → PB-X08 정상 경로·PB-X01~X04 (실 PG RETURNING)"),
    ("MUT-R13A-05", SH, VERIFY_UPDATED,
     "  if (false) verifyCorrectionHistoryBinding(updated[0], { id, envelopeInput: input.envelopeInput });",
     "unit", "UPDATE RETURNING 검증 생략 → PB-U02·PB-U03·PB-U04"),
    ("MUT-R13A-06", SH, VERIFY_REREAD,
     "  if (false) verifyCorrectionHistoryBinding(reread[0], { id, envelopeInput: input.envelopeInput });",
     "unit", "재읽기 검증 생략 → PB-U05·PB-U06·PB-U06B"),
    ("MUT-R13A-07", SH, EXTRA_UNITS, EXTRA_UNITS_BLANKET,
     "unit", "버킷 중복 귀속을 같은 금액 일치만으로 판정(교정 전 모델) → FIN-04a·b·c"),
    ("MUT-R13A-08", SH,
     "    if (entry.possibleUnitKeys.some((key) => sameAmountSelectedUnitKeys.has(key))) continue;",
     "    if (sameAmountSelectedUnitKeys.size > 0) continue;",
     "unit", "행 근거가 지명한 단위 대신 같은 금액 선택 단위 전체와 중복 가능으로 처리 → FIN-04a"),
    ("MUT-R13A-09", SH,
     "  const keyedUnits = minimumEvidenceUnitCover([...keyedGroups.values()]);",
     "  const keyedUnits = keyedGroups.size;",
     "unit", "키 집합이 겹치는 미확인 행을 한 단위로 묶지 않음 → FIN-04d"),
    ("MUT-R13A-10", SH, "  return exhausted ? 1 : best;", "  return count === 0 ? 0 : 1;",
     "unit", "서로소 키 집합의 미확인 버킷을 한 단위로 축약 → FIN-04c"),
    ("MUT-R13A-11", SH,
     "          possibleUnitKeys: strongAtCell.map((strong) => `group:${strong}`).sort(),",
     "          possibleUnitKeys: null,",
     "unit", "같은 셀 그룹 충돌 행의 지명 단위 키를 보존하지 않음 → FIN-04a·b·c"),
    ("MUT-R13A-12", SH,
     "      if (sameAmountSelectedUnitKeys.size === 0) unconstrained += 1;",
     "      unconstrained += 1;",
     "unit", "근거 없는 미확인 행이 같은 금액 선택 단위와 중복될 수 있는 기존 계약을 제거 → FIN-05"),
    ("MUT-R13A-13", SH,
     "      if (combinationCount <= 1024) {",
     "      if (combinationCount < 1024) {",
     "unit", "EXACT 경계 1,024 를 1,024 미만으로 축소 → FIN-06"),
    # ── HTTP 경로 변이 (재빌드) — r13a_verify ──
    ("MUT-R13A-14", SH, PHYS_IF,
     "  if (false) {\n    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified);\n  }",
     "rebuild-http", "HTTP 경로에서 물리 출처 대조 제거 → PB-X01~X07"),
    ("MUT-R13A-15", SH, EXTRA_UNITS, EXTRA_UNITS_BLANKET,
     "rebuild-http", "HTTP 경로에서 버킷 중복 귀속을 같은 금액 일치만으로 판정 → FIN-H01·H02·H03"),
    ("MUT-R13A-16", SH, VERIFY_REREAD,
     "  if (false) verifyCorrectionHistoryBinding(reread[0], { id, envelopeInput: input.envelopeInput });",
     "rebuild-http", "HTTP 경로에서 재읽기 검증 생략 → PB-X05·PB-X05B"),
]


def main():
    os.makedirs(RES, exist_ok=True)
    results = []
    for mid, rel, old, new, kind, desc in MUTATIONS:
        path = f"{TREE}/{rel}"
        orig = open(path, encoding="utf-8").read()
        orig_sha = sha(path)
        count = orig.count(old)
        rec = {"id": mid, "file": rel, "kind": kind, "desc": desc, "anchorCount": count, "origSha256": orig_sha}
        if count != 1:
            rec.update({"status": "ANCHOR_FAIL", "killed": False})
            results.append(rec); print(mid, "ANCHOR_FAIL", count, flush=True); continue
        mutated = orig.replace(old, new)
        try:
            open(path, "w", encoding="utf-8").write(mutated)
            if kind == "rebuild-http":
                rb = rebuild()
                rec["rebuildRc"] = rb["rc"]
                if rb["rc"] != 0:
                    rec.update({"status": "BUILD_FAIL", "killed": False, "buildOut": rb["out"][-400:]})
                    results.append(rec); print(mid, "BUILD_FAIL", flush=True); continue
                r = http_verify(f"mut-{mid}")
            else:
                r = unit_test()
            rec["testRc"] = r["rc"]
            rec["testSec"] = r["sec"]
            rec["testTail"] = r["out"][-700:]
            rec["killed"] = r["rc"] != 0
            rec["status"] = "KILLED" if rec["killed"] else "SURVIVED"
        finally:
            open(path, "w", encoding="utf-8").write(orig)
            rec["restoredSha256"] = sha(path)
            rec["restoredMatches"] = rec["restoredSha256"] == orig_sha
        results.append(rec)
        print(mid, rec["status"], f"rc={rec.get('testRc')} {rec.get('testSec')}s restored={rec['restoredMatches']}", flush=True)
    rb = rebuild()
    summary = {
        "total": len(results),
        "killed": sum(1 for r in results if r.get("killed")),
        "survived": sum(1 for r in results if r.get("status") == "SURVIVED"),
        "anchorFail": sum(1 for r in results if r.get("status") == "ANCHOR_FAIL"),
        "buildFail": sum(1 for r in results if r.get("status") == "BUILD_FAIL"),
        "allRestored": all(r.get("restoredMatches") for r in results if r.get("anchorCount", 0) >= 1),
        "cleanRebuildRc": rb["rc"],
    }
    with open(f"{RES}/mutations-r13a.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if summary["killed"] == summary["total"] and summary["allRestored"] and rb["rc"] == 0 else 1)


if __name__ == "__main__":
    main()
