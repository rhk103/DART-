#!/usr/bin/env python3
"""D-03 R6-B mutation runner — mutate new EXT-R5-08/09 defenses (10), rebuild api, run r6b_verify, restore source/build and verify."""
import hashlib, json, os, subprocess, sys
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")

BASE = "/workspace/.tmp/d03_r10g"
TREE = f"{BASE}/dart"
ADMIN = "artifacts/api-server/src/routes/admin"
NODE = "/workspace/.tools/node22/bin/node"
PY = sys.executable
RES = f"{BASE}/results"
OUT = f"{RES}/mutations-r6b"
LOGS = f"{BASE}/logs"
VERIFY_FILE = "r6b_verify.mjs"

MUTATIONS = [
    {
        "id": "R6B-MUT-01",
        "defense": "EXT-R5-09 개별 투자액 > 조달액 가드(INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      if (amount > fundingAmount) {",
        "new": "      if (amount > fundingAmount && false) {",
        "expect": ["R6B-01", "R6B-02", "R6B-04"],
    },
    {
        "id": "R6B-MUT-02",
        "defense": "EXT-R5-09 합산 투자액 > 조달액 가드(TOTAL_INVESTMENT_EXCEEDS_FUNDING) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "  if (hasInvestmentAmount && totalInvestmentAmount > fundingAmount) {",
        "new": "  if (hasInvestmentAmount && totalInvestmentAmount > fundingAmount && false) {",
        "expect": ["R6B-07", "R6B-08"],
    },
    {
        "id": "R6B-MUT-03",
        "defense": "EXT-R5-09 명시 investmentRatio > 100 가드(DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "    if (declaredRatio !== null && declaredRatio > 100) {",
        "new": "    if (declaredRatio !== null && declaredRatio > 100 && false) {",
        "expect": ["R6B-06"],
    },
    {
        "id": "R6B-MUT-04",
        "defense": "EXT-R5-09 acknowledgeFinancialConflict 명시 확인 허용 무력화(확인해도 거부)",
        "file": f"{ADMIN}/shared.ts",
        "old": "    if (consistencyConflicts.length > 0 && input.acknowledgeFinancialConflict !== true) {",
        "new": "    if (consistencyConflicts.length > 0) {",
        "expect": ["R6B-04", "R6B-06"],
    },
    {
        "id": "R6B-MUT-05",
        "defense": "EXT-R5-09 명시 확인 저장 시 충돌 근거(financialConsistency 메타) 보존 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      if (warnings && input.acknowledgeFinancialConflict === true) {",
        "new": "      if (warnings && input.acknowledgeFinancialConflict === true && false) {",
        "expect": ["R6B-04", "R6B-06"],
    },
    {
        "id": "R6B-MUT-06",
        "defense": "EXT-R5-09 '새로 유입된 모순만 거절' 경계 무력화(선재 모순까지 전부 거절)",
        "file": f"{ADMIN}/shared.ts",
        "old": "    const introducedByTarget: FinancialConsistencyWarning[][] = consistencyTargets.map((_target, index) =>\n      (warningsByTarget[index] ?? []).filter((warning) => !preWarningKeysByTarget[index]!.has(warningKey(warning))));",
        "new": "    const introducedByTarget: FinancialConsistencyWarning[][] = consistencyTargets.map((_target, index) =>\n      (warningsByTarget[index] ?? []));",
        "expect": ["R6B-10"],
    },
    {
        "id": "R6B-MUT-07",
        "defense": "EXT-R5-09 해소된 모순의 이전 ACKNOWLEDGED_CONFLICT 표지 제거 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      } else if (!warnings && hasAcknowledgedMarker) {",
        "new": "      } else if (!warnings && hasAcknowledgedMarker && false) {",
        "expect": ["R6B-05"],
    },
    {
        "id": "R6B-MUT-08",
        "defense": "EXT-R5-08 사본 recipientDetails 비배열 손상 형상 가드(빈 배열 치환 회귀) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      if (Object.prototype.hasOwnProperty.call(result, \"recipientDetails\") && storedShape !== null && storedShape !== undefined) {",
        "new": "      if (Object.prototype.hasOwnProperty.call(result, \"recipientDetails\") && storedShape !== null && storedShape !== undefined && false) {",
        "expect": ["R6B-11", "R6B-12"],
    },
    {
        "id": "R6B-MUT-09",
        "defense": "EXT-R5-08 사본 amountCandidates 비배열 손상 형상 가드 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      if (storedCandidates !== null && storedCandidates !== undefined && !Array.isArray(storedCandidates)) {",
        "new": "      if (storedCandidates !== null && storedCandidates !== undefined && !Array.isArray(storedCandidates) && false) {",
        "expect": ["R6B-13"],
    },
    {
        "id": "R6B-MUT-10",
        "defense": "EXT-R5-08 사본 일반 배열 키 비배열 손상 형상 가드 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      if (Array.isArray(correctedExtracted[key])\n        && storedGenericValue !== null && storedGenericValue !== undefined && !Array.isArray(storedGenericValue)) {",
        "new": "      if (Array.isArray(correctedExtracted[key])\n        && storedGenericValue !== null && storedGenericValue !== undefined && !Array.isArray(storedGenericValue) && false) {",
        "expect": ["R6B-20"],
    },
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_hashes():
    return {f"{ADMIN}/shared.ts": sha256_file(os.path.join(TREE, f"{ADMIN}/shared.ts"))}


def build_api(tag):
    log = os.path.join(LOGS, f"mut-build-{tag}.log")
    r = subprocess.run([NODE, "./build.mjs"], cwd=os.path.join(TREE, "artifacts/api-server"), capture_output=True, text=True, timeout=240)
    open(log, "w").write(r.stdout + "\n" + r.stderr)
    return r.returncode


def run_verify(tag):
    out_dir = os.path.join(RES, tag)
    os.makedirs(out_dir, exist_ok=True)
    r = subprocess.run([PY, os.path.join(BASE, "scripts", "r6b_run.py"), "script", "--tag", tag, "--file", VERIFY_FILE, "--timeout", "220"],
                       cwd=BASE, capture_output=True, text=True, timeout=280)
    open(os.path.join(LOGS, f"{tag}-run.log"), "w").write(r.stdout + "\n" + r.stderr)
    res_path = os.path.join(out_dir, "r6b-verify.json")
    data = json.load(open(res_path))
    s = data.get("summary", {})
    return {
        "exitCode": r.returncode,
        "total": s.get("total"), "pass": s.get("pass"), "fail": s.get("fail"),
        "failedCases": s.get("failedCases", []),
        "checks": s.get("checks"), "checksPass": s.get("checksPass"),
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    baseline_src = source_hashes()
    results = []
    base_build = build_api("baseline")
    base_run = run_verify("mut-baseline")
    print("BASELINE", base_build, base_run, flush=True)
    for m in MUTATIONS:
        path = os.path.join(TREE, m["file"])
        original = open(path, "r", encoding="utf-8").read()
        count = original.count(m["old"])
        rec = {"id": m["id"], "defense": m["defense"], "file": m["file"], "anchorCount": count,
               "startedAt": now(), "restoreOk": False}
        if count != 1:
            rec.update({"verdict": "ANCHOR_FAIL", "error": f"anchor count {count}"})
            results.append(rec); print(json.dumps(rec, ensure_ascii=False), flush=True); continue
        mutated = original.replace(m["old"], m["new"], 1)
        open(path, "w", encoding="utf-8").write(mutated)
        rec["mutatedSourceSha256"] = sha256_file(path)
        try:
            b = build_api(m["id"])
            rec["buildExit"] = b
            if b != 0:
                rec.update({"verdict": "BUILD_FAIL"}); continue
            run = run_verify(f"mut-{m['id']}")
            rec["run"] = run
            killed = bool(run["failedCases"])
            rec["killedBy"] = run["failedCases"]
            rec["expectedCasesHit"] = [c for c in m["expect"] if c in run["failedCases"]]
            rec["verdict"] = "KILLED" if killed else "SURVIVED"
        finally:
            open(path, "w", encoding="utf-8").write(original)
            rec["restoredSourceSha256"] = sha256_file(path)
            rec["restoreBuildExit"] = build_api(f"{m['id']}-restore")
            rec["restoreOk"] = rec["restoredSourceSha256"] == baseline_src[m["file"]] and rec["restoreBuildExit"] == 0
        rec["finishedAt"] = now()
        results.append(rec)
        print(json.dumps({k: rec.get(k) for k in ("id", "verdict", "killedBy", "expectedCasesHit", "restoreOk")}, ensure_ascii=False), flush=True)
    final_src = source_hashes()
    final_run = run_verify("mut-final-restored")
    summary = {
        "schema": "d03-r6b-mutations-v1",
        "startedAt": results[0]["startedAt"] if results else now(),
        "finishedAt": now(),
        "baseline": {"sourceHashes": baseline_src, "buildExit": base_build, "verify": base_run},
        "finalRestored": {"sourceHashes": final_src, "sourceMatchesBaseline": final_src == baseline_src, "verify": final_run},
        "total": len(results),
        "killed": sum(1 for r in results if r.get("verdict") == "KILLED"),
        "survived": sum(1 for r in results if r.get("verdict") == "SURVIVED"),
        "anchorFail": sum(1 for r in results if r.get("verdict") == "ANCHOR_FAIL"),
        "allKilled": all(r.get("verdict") == "KILLED" for r in results),
        "allRestored": all(r.get("restoreOk") for r in results) and final_src == baseline_src and final_run.get("pass") == final_run.get("total"),
    }
    json.dump({"summary": summary, "mutations": results}, open(os.path.join(OUT, "mutations-r6b.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({"summary": summary, "mutations": results}, open(os.path.join(RES, "mutations-r6b.json"), "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: v for k, v in summary.items() if k not in ("baseline", "finalRestored")}, ensure_ascii=False), flush=True)
    print("FINAL", json.dumps({"sourceMatchesBaseline": summary["finalRestored"]["sourceMatchesBaseline"], "verify": final_run}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
