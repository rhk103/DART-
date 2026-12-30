#!/usr/bin/env python3
"""D-03 R7-B mutation runner (resumable) — mutate EXT-R6-09/10/11/M05 defenses (14), rebuild api, run FC-01~16 + M05 verify, restore source and verify.
Usage: run_r7b_mutations.py [ID ...]   (no args = all; already-KILLED records are skipped)
"""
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
OUT = f"{RES}/mutations-r7b"
LOGS = f"{BASE}/logs"
FC_FILE = "r7b_fc_verify.mjs"
M05_FILE = "r7b_m05_verify.mjs"

MUTATIONS = [
    {
        "id": "R7B-MUT-01",
        "defense": "EXT-R6-09 분모 미확인 시 명시 비율 > 100 독립 검사 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": '    if (declaredRatio !== null && declaredRatio > 100) {',
        "new": '    if (declaredRatio !== null && declaredRatio > 100 && denominator.kind !== "missing") {',
        "expect": ["FC-01"],
    },
    {
        "id": "R7B-MUT-02",
        "defense": "EXT-R6-10 확인된 0원 분모를 미기재처럼 건너뛰는 양수 전용 선택 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": '  if (funding !== null) return { kind: funding > 0 ? "positive" : "zero", amount: funding, source: "fundingAmount" };',
        "new": '  if (funding !== null && funding > 0) return { kind: "positive", amount: funding, source: "fundingAmount" };',
        "expect": ["FC-04"],
    },
    {
        "id": "R7B-MUT-03",
        "defense": "EXT-R6-10 실제 발행 0원 vs 계획 양수 시점 불일치(UNVERIFIED_SCOPE) 분기 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "  if (actualZeroSource !== null && positivePlanSource !== null) {",
        "new": "  if (actualZeroSource !== null && positivePlanSource !== null && false) {",
        "expect": ["FC-03", "FC-13"],
    },
    {
        "id": "R7B-MUT-04",
        "defense": "EXT-R6-10 통화 범위 미확인(UNVERIFIED_SCOPE) 분기 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "    if (!currencyVerified) {",
        "new": "    if (!currencyVerified && false) {",
        "expect": ["FC-13"],
    },
    {
        "id": "R7B-MUT-05",
        "defense": "EXT-R6-10 공동·그룹 총액 소유권 중복(UNVERIFIED_SCOPE) 분기 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "        if (ownershipOverlapRows.length > 0) {",
        "new": "        if (ownershipOverlapRows.length > 0 && false) {",
        "expect": ["FC-14"],
    },
    {
        "id": "R7B-MUT-06",
        "defense": "EXT-R6-11 경고 업무 신원에 표현(이름·위치) 혼합 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": '''          const identityPayload = {
            code: "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING",
            rowRef: row.allocationRowKey ? `key:${row.allocationRowKey}` : null,''',
        "new": '''          const identityPayload = {
            code: "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING",
            name: row.name ?? null,
            target: row.target,
            rowRef: row.allocationRowKey ? `key:${row.allocationRowKey}` : null,''',
        "expect": ["FC-05", "FC-06"],
    },
    {
        "id": "R7B-MUT-07",
        "defense": "EXT-R6-11 합계 경고 업무 신원에서 대상자별 구성 제거 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": '''            derivedRatioPercent: derived ?? null,
            composition: compositionIdentities,
          };''',
        "new": '''            derivedRatioPercent: derived ?? null,
          };''',
        "expect": ["FC-07"],
    },
    {
        "id": "R7B-MUT-08",
        "defense": "EXT-R6-11 기존 확인 표지 부분 해소 시 재구성 분기 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "        if (input.acknowledgeFinancialConflict === true || previousMarker !== null) {",
        "new": "        if (input.acknowledgeFinancialConflict === true) {",
        "expect": ["FC-08"],
    },
    {
        "id": "R7B-MUT-09",
        "defense": "EXT-R6-11 서버 소유 확인 표지(클라이언트 초안 제거) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "  const sanitizedExtracted = stripClientFinancialConsistency(extracted) as Record<string, unknown>;",
        "new": "  const sanitizedExtracted = extracted as Record<string, unknown>;",
        "expect": ["FC-15"],
    },
    {
        "id": "R7B-MUT-10",
        "defense": "EXT-R6-11 모순 전체 해소 시 확인 표지 제거 분기 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": '      } else if (Object.prototype.hasOwnProperty.call(target.record, "financialConsistency")) {',
        "new": '      } else if (Object.prototype.hasOwnProperty.call(target.record, "financialConsistency") && false) {',
        "expect": ["FC-09"],
    },
    {
        "id": "R7B-MUT-11",
        "defense": "EXT-R6-11 복원 모순 유입 기준선(현재 저장본) 무력화(스냅샷 기준 회귀)",
        "file": f"{ADMIN}/shared.ts",
        "old": "    const consistencyBaseline = input.consistencyBaseline !== undefined ? input.consistencyBaseline : input.storedOriginal;",
        "new": "    const consistencyBaseline = input.storedOriginal;",
        "expect": ["FC-16"],
    },
    {
        "id": "R7B-MUT-12",
        "defense": "EXT-R6-11 명시 확인 없는 모순 저장 거부 게이트 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "    if (consistencyConflicts.length > 0 && input.acknowledgeFinancialConflict !== true) {",
        "new": "    if (consistencyConflicts.length > 0 && input.acknowledgeFinancialConflict !== true && false) {",
        "expect": ["FC-01", "FC-03", "FC-07", "FC-14"],
    },
    {
        "id": "R7B-MUT-13",
        "defense": "EXT-R6-M05 사본 병합 오류의 구조화 code 전달 제거",
        "file": f"{ADMIN}/shared.ts",
        "old": '      return fail("final", `${label}: ${sibling.label}: ${error.message}`, [], { code: error.code });',
        "new": '      return fail("final", `${label}: ${sibling.label}: ${error.message}`, []);',
        "expect": ["M05-01", "M05-02", "M05-03"],
    },
    {
        "id": "R7B-MUT-14",
        "defense": "EXT-R6-M05 정본 병합 오류의 구조화 code 전달 제거",
        "file": f"{ADMIN}/shared.ts",
        "old": '      return fail("input", `${label}: ${error.message}`, [], { code: error.code });',
        "new": '      return fail("input", `${label}: ${error.message}`, []);',
        "expect": ["M05-05"],
    },
]
BY_ID = {m["id"]: m for m in MUTATIONS}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_hashes():
    return {f: sha256_file(os.path.join(TREE, f)) for f in [
        f"{ADMIN}/shared.ts", f"{ADMIN}/reports.ts", f"{ADMIN}/power-map.ts",
    ]}


def build_api(tag):
    log = os.path.join(LOGS, f"mut-build-{tag}.log")
    r = subprocess.run([NODE, "./build.mjs"], cwd=os.path.join(TREE, "artifacts/api-server"), capture_output=True, text=True, timeout=240)
    open(log, "w").write(r.stdout + "\n" + r.stderr)
    return r.returncode


def run_script(tag, script, json_name):
    out_dir = os.path.join(RES, tag)
    os.makedirs(out_dir, exist_ok=True)
    r = subprocess.run([PY, os.path.join(BASE, "scripts", "r6b_run.py"), "script", "--tag", tag, "--file", script, "--timeout", "220"],
                       cwd=BASE, capture_output=True, text=True, timeout=280)
    open(os.path.join(LOGS, f"{tag}-run.log"), "w").write(r.stdout + "\n" + r.stderr)
    res_path = os.path.join(out_dir, json_name)
    data = json.load(open(res_path))
    s = data.get("summary", {})
    return {
        "exitCode": r.returncode,
        "total": s.get("total"), "pass": s.get("pass"), "fail": s.get("fail"),
        "failedCases": s.get("failedCases", []),
        "checks": s.get("checks"), "checksPass": s.get("checksPass"),
    }


def run_verify(prefix):
    fc = run_script(f"{prefix}-fc", FC_FILE, "r7b-fc-verify.json")
    m05 = run_script(f"{prefix}-m05", M05_FILE, "r7b-m05-verify.json")
    return {"fc": fc, "m05": m05, "failedCases": list(fc.get("failedCases", [])) + list(m05.get("failedCases", []))}


def write_json(path, data):
    tmp = path + ".tmp"
    json.dump(data, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    argv = [a for a in sys.argv[1:] if a]
    wanted = argv or [m["id"] for m in MUTATIONS]
    for wid in wanted:
        if wid not in BY_ID:
            raise SystemExit(f"unknown mutation id {wid}")
    baseline_src = source_hashes()
    baseline_path = os.path.join(OUT, "baseline.json")
    base = None
    if os.path.exists(baseline_path):
        b = json.load(open(baseline_path))
        if b.get("sourceHashes") == baseline_src:
            base = b
    if base is None:
        # ensure working tree is not mutated before baseline build
        b = build_api("r7b-baseline")
        run = run_verify("mut-r7b-baseline")
        base = {"sourceHashes": baseline_src, "buildExit": b, "verify": run}
        write_json(baseline_path, base)
    print("BASELINE", base["buildExit"], json.dumps({k: base["verify"][k] for k in ("fc", "m05")}, ensure_ascii=False), flush=True)

    for mid in wanted:
        rec_path = os.path.join(OUT, f"rec-{mid}.json")
        if os.path.exists(rec_path):
            prev = json.load(open(rec_path))
            if prev.get("verdict") == "KILLED" and prev.get("restoreOk"):
                print("SKIP(done)", mid, flush=True)
                continue
        m = BY_ID[mid]
        path = os.path.join(TREE, m["file"])
        original = open(path, "r", encoding="utf-8").read()
        count = original.count(m["old"])
        rec = {"id": m["id"], "defense": m["defense"], "file": m["file"], "anchorCount": count,
               "startedAt": now(), "restoreOk": False}
        if count != 1:
            rec.update({"verdict": "ANCHOR_FAIL", "error": f"anchor count {count}"})
            write_json(rec_path, rec); print(json.dumps(rec, ensure_ascii=False), flush=True); continue
        mutated = original.replace(m["old"], m["new"], 1)
        open(path, "w", encoding="utf-8").write(mutated)
        rec["mutatedSourceSha256"] = sha256_file(path)
        try:
            b = build_api(m["id"])
            rec["buildExit"] = b
            if b != 0:
                rec.update({"verdict": "BUILD_FAIL"})
            else:
                run = run_verify(f"mut-{m['id']}")
                rec["run"] = run
                killed = bool(run["failedCases"])
                rec["killedBy"] = run["failedCases"]
                rec["expectedCasesHit"] = [c for c in m["expect"] if c in run["failedCases"]]
                rec["verdict"] = "KILLED" if killed else "SURVIVED"
        finally:
            open(path, "w", encoding="utf-8").write(original)
            rec["restoredSourceSha256"] = sha256_file(path)
            rec["restoreOk"] = rec["restoredSourceSha256"] == baseline_src[m["file"]]
        rec["finishedAt"] = now()
        write_json(rec_path, rec)
        print(json.dumps({k: rec.get(k) for k in ("id", "verdict", "killedBy", "expectedCasesHit", "restoreOk")}, ensure_ascii=False), flush=True)

    recs = []
    for m in MUTATIONS:
        rp = os.path.join(OUT, f"rec-{m['id']}.json")
        if os.path.exists(rp): recs.append(json.load(open(rp)))
    if len(recs) == len(MUTATIONS) and all(r.get("verdict") == "KILLED" for r in recs):
        final_src = source_hashes()
        final_build = build_api("r7b-final-restored")
        final_run = run_verify("mut-r7b-final-restored")
        final_rec = {"sourceHashes": final_src, "sourceMatchesBaseline": final_src == baseline_src, "buildExit": final_build, "verify": final_run}
        write_json(os.path.join(OUT, "final-restored.json"), final_rec)
        summary = {
            "schema": "d03-r7b-mutations-v1",
            "finishedAt": now(),
            "baseline": base,
            "finalRestored": final_rec,
            "total": len(recs),
            "killed": sum(1 for r in recs if r.get("verdict") == "KILLED"),
            "survived": sum(1 for r in recs if r.get("verdict") == "SURVIVED"),
            "anchorFail": sum(1 for r in recs if r.get("verdict") == "ANCHOR_FAIL"),
            "allKilled": all(r.get("verdict") == "KILLED" for r in recs),
            "allRestored": all(r.get("restoreOk") for r in recs) and final_src == baseline_src and final_build == 0
                           and final_run["fc"].get("pass") == final_run["fc"].get("total")
                           and final_run["m05"].get("pass") == final_run["m05"].get("total"),
        }
        combined = {"summary": summary, "mutations": recs}
        write_json(os.path.join(OUT, "mutations-r7b.json"), combined)
        write_json(os.path.join(RES, "mutations-r7b.json"), combined)
        print("SUMMARY", json.dumps({k: v for k, v in summary.items() if k not in ("baseline", "finalRestored")}, ensure_ascii=False), flush=True)
        print("FINAL", json.dumps({"sourceMatchesBaseline": final_rec["sourceMatchesBaseline"], "buildExit": final_build, "fc": final_run["fc"], "m05": final_run["m05"]}, ensure_ascii=False), flush=True)
    else:
        print("PARTIAL", len(recs), "/", len(MUTATIONS), flush=True)


if __name__ == "__main__":
    main()
