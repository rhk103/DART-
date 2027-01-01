#!/usr/bin/env python3
"""D-03 R8-B mutation runner — mutate EXT-R7-06/07/08 defenses (12), rebuild api, run R8-B verify (R8B-01~18), restore source and verify.

Usage: run_r8b_mutations.py [ID ...]   (no args = all; already-KILLED records are skipped)
"""
import hashlib, json, os, subprocess, sys
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")

BASE = "/workspace/.tmp/d03_r11g"
TREE = f"{BASE}/dart"
ADMIN = "artifacts/api-server/src/routes/admin"
NODE = "/workspace/.tools/node22/bin/node"
PY = sys.executable
RES = f"{BASE}/results"
OUT = f"{RES}/mutations-r8b"
LOGS = f"{BASE}/logs"
R8B_FILE = "r8b_verify.mjs"

MUTATIONS = [
    {
        "id": "R8B-MUT-01",
        "defense": "EXT-R7-06 분모 후보 금액 불일치(시점 불일치) 판정 무력화 → 우선순위 단일 선택 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": '  if (new Set(candidates.map((candidate) => candidate.amount)).size > 1) {',
        "new": '  if (new Set(candidates.map((candidate) => candidate.amount)).size > 1 && false) {',
        "expect": ["R8B-01", "R8B-02"],
    },
    {
        "id": "R8B-MUT-02",
        "defense": "EXT-R7-06 음수 분모(무효 금액) 분기 무력화 → 0원 분모로 오분류",
        "file": f"{ADMIN}/shared.ts",
        "old": '  if (negative) return { kind: "invalid", amount: negative.amount, source: negative.source };',
        "new": '  if (negative && false) return { kind: "invalid", amount: negative.amount, source: negative.source };',
        "expect": ["R8B-03"],
    },
    {
        "id": "R8B-MUT-03",
        "defense": "EXT-R7-06 공동·그룹 총액을 개별 투자금액으로 비교(소유권 확정 제거) 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": '      const individualRows = positiveRows.filter((row) => !isJointOwnershipClass(row.ownershipClass));',
        "new": '      const individualRows = positiveRows;',
        "expect": ["R8B-04"],
    },
    {
        "id": "R8B-MUT-04",
        "defense": "EXT-R7-06 반복된 같은 그룹 총액의 중복 합산 방지 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": '        if (countedJointKeys.has(key)) continue;',
        "new": '        if (countedJointKeys.has(key) && false) continue;',
        "expect": ["R8B-05"],
    },
    {
        "id": "R8B-MUT-05",
        "defense": "EXT-R7-07 경고 신원의 행 신원(물리 키·이름 계약) 제거 → 금액 배열만 비교",
        "file": f"{ADMIN}/shared.ts",
        "old": '  return `${row.rowRef ?? "unidentified"}|amt:${row.amount as number}|own:${row.ownershipClass}`;',
        "new": '  return `amt:${row.amount as number}|own:${row.ownershipClass}`;',
        "expect": ["R8B-07", "R8B-10"],
    },
    {
        "id": "R8B-MUT-06",
        "defense": "EXT-R7-07 경고 신원의 사건·증권 범위(factScope) 제거 → 증권 역할 변경 미검출",
        "file": f"{ADMIN}/shared.ts",
        "old": '  const factScope = financialFactScopeIdentity(record);',
        "new": '  const factScope: Record<string, unknown> = {};',
        "expect": ["R8B-08"],
    },
    {
        "id": "R8B-MUT-07",
        "defense": "EXT-R7-08 경고 신원 없는 레거시 확인 표지를 '표지 없음'으로 오인(자동 승계)",
        "file": f"{ADMIN}/shared.ts",
        "old": '    return { trust: "UNVERIFIED_LEGACY_ACKNOWLEDGEMENT", acknowledgedIdentities: [], raw: value, reason: "legacy_marker_without_warning_identities" };',
        "new": '    return { trust: "ABSENT", acknowledgedIdentities: [], raw: null, reason: "legacy_marker_without_warning_identities" };',
        "expect": ["R8B-11"],
    },
    {
        "id": "R8B-MUT-08",
        "defense": "EXT-R7-08 확인 표지 근거 해시 검증 무력화(손상 표지 신뢰)",
        "file": f"{ADMIN}/shared.ts",
        "old": '  if (value.evidenceSha256 !== sha256Hex(JSON.stringify(identities))) {',
        "new": '  if (value.evidenceSha256 !== sha256Hex(JSON.stringify(identities)) && false) {',
        "expect": ["R8B-12"],
    },
    {
        "id": "R8B-MUT-09",
        "defense": "EXT-R7-08 기존 표지가 현재 경고 신원을 모두 덮는지(범위) 확인 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": '        && acknowledgedIdentitiesCoverWarnings(baselineMarker.acknowledgedIdentities, warnings);',
        "new": '        && true;',
        "expect": ["R8B-12"],
    },
    {
        "id": "R8B-MUT-10",
        "defense": "EXT-R7-08 저장 대상이 들고 온 표지(복원 스냅샷 유입)만 있을 때 승계 허용 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": '  if (baselineTrust === "ABSENT" && carriedTrust === "ABSENT") return null;',
        "new": '  if (baselineTrust === "ABSENT") return null;',
        "expect": ["R8B-13"],
    },
    {
        "id": "R8B-MUT-11",
        "defense": "EXT-R7-08 명시 확인 시 과거(스냅샷) 표지 개정 계보 승계 제거 → 재확인 개정 번호 소실",
        "file": f"{ADMIN}/shared.ts",
        "old": '''          const previous = acknowledgeRequested
            ? (analysis.carriedMarker.trust === "VERIFIED_SERVER" ? analysis.carriedMarker.raw
              : analysis.baselineMarker.trust === "VERIFIED_SERVER" ? analysis.baselineMarker.raw : null)
            : analysis.baselineMarker.raw;''',
        "new": '''          const previous = acknowledgeRequested
            ? (analysis.baselineMarker.trust === "VERIFIED_SERVER" ? analysis.baselineMarker.raw : null)
            : analysis.baselineMarker.raw;''',
        "expect": ["R8B-13"],
    },
    {
        "id": "R8B-MUT-12",
        "defense": "EXT-R7-07 물리 행 키 없는 행의 명시적 이름 호환 신원 제거",
        "file": f"{ADMIN}/shared.ts",
        "old": '  return compactName ? `name:${compactName}` : null;',
        "new": '  return null;',
        "expect": ["R8B-09"],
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
        f"{ADMIN}/shared.ts", f"{ADMIN}/power-map.ts", f"{ADMIN}/reports.ts",
    ]}


def build_api(tag):
    log = os.path.join(LOGS, f"mut8-build-{tag}.log")
    r = subprocess.run([NODE, "./build.mjs"], cwd=os.path.join(TREE, "artifacts/api-server"), capture_output=True, text=True, timeout=240)
    open(log, "w").write(r.stdout + "\n" + r.stderr)
    return r.returncode


def run_verify(prefix):
    out_dir = os.path.join(RES, prefix)
    os.makedirs(out_dir, exist_ok=True)
    r = subprocess.run([PY, os.path.join(BASE, "scripts", "r6b_run.py"), "script", "--tag", prefix, "--file", R8B_FILE, "--timeout", "220"],
                       cwd=BASE, capture_output=True, text=True, timeout=280)
    open(os.path.join(LOGS, f"{prefix}-run.log"), "w").write(r.stdout + "\n" + r.stderr)
    data = json.load(open(os.path.join(out_dir, "r8b-verify.json")))
    s = data.get("summary", {})
    return {
        "exitCode": r.returncode,
        "total": s.get("total"), "pass": s.get("pass"), "fail": s.get("fail"),
        "failedCases": s.get("failedCases", []),
        "checks": s.get("checks"), "checksPass": s.get("checksPass"),
    }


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
        b = build_api("r8b-baseline")
        run = run_verify("mut8-r8b-baseline")
        base = {"sourceHashes": baseline_src, "buildExit": b, "verify": run}
        write_json(baseline_path, base)
    print("BASELINE", base["buildExit"], json.dumps(base["verify"], ensure_ascii=False), flush=True)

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
                run = run_verify(f"mut8-{m['id']}")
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
        final_build = build_api("r8b-final-restored")
        final_run = run_verify("mut8-r8b-final-restored")
        final_rec = {"sourceHashes": final_src, "sourceMatchesBaseline": final_src == baseline_src, "buildExit": final_build, "verify": final_run}
        write_json(os.path.join(OUT, "final-restored.json"), final_rec)
        summary = {
            "schema": "d03-r8b-mutations-v1",
            "finishedAt": now(),
            "baseline": base,
            "finalRestored": final_rec,
            "total": len(recs),
            "killed": sum(1 for r in recs if r.get("verdict") == "KILLED"),
            "survived": sum(1 for r in recs if r.get("verdict") == "SURVIVED"),
            "anchorFail": sum(1 for r in recs if r.get("verdict") == "ANCHOR_FAIL"),
            "allKilled": all(r.get("verdict") == "KILLED" for r in recs),
            "allRestored": all(r.get("restoreOk") for r in recs) and final_src == baseline_src and final_build == 0
                           and final_run["pass"] == final_run["total"],
        }
        combined = {"summary": summary, "mutations": recs}
        write_json(os.path.join(OUT, "mutations-r8b.json"), combined)
        write_json(os.path.join(RES, "mutations-r8b.json"), combined)
        print("SUMMARY", json.dumps({k: v for k, v in summary.items() if k not in ("baseline", "finalRestored")}, ensure_ascii=False), flush=True)
        print("FINAL", json.dumps({"sourceMatchesBaseline": final_rec["sourceMatchesBaseline"], "buildExit": final_build, "verify": final_run}, ensure_ascii=False), flush=True)
    else:
        print("PARTIAL", len(recs), "/", len(MUTATIONS), flush=True)


if __name__ == "__main__":
    main()
