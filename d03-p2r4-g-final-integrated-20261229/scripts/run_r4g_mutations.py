#!/usr/bin/env python3
"""D-03 R4-B mutation runner — mutate new defenses (>=6), rebuild api, run W-01~16, restore source/build and verify."""
import hashlib, json, os, shutil, subprocess, sys, time
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")

BASE = "/workspace/.tmp/d03_r4g"
TREE = f"{BASE}/dart"
ADMIN = "artifacts/api-server/src/routes/admin"
NODE = "/workspace/.tools/node22/bin/node"
PY = sys.executable
RES = f"{BASE}/results"
OUT = f"{RES}/mutations-r4b"
LOGS = f"{BASE}/logs"

MUTATIONS = [
    {
        "id": "R4B-MUT-01", "defense": "EXT-R3-06 신원 기반 배열 병합(mergeIdentifiedArray) → 위치(index) 병합으로 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": "return mergeIdentifiedArray(storedOriginal, displayBaseline, displayDraft, resolver, path);",
        "new": "return displayDraft.map((item, index) => applyIntentionalExtractionChanges(storedOriginal[index], displayBaseline[index], item, path));",
        "expect": ["W-01", "W-02"],
    },
    {
        "id": "R4B-MUT-02", "defense": "W-07 conversionPriceHistory 표시 정규화 숨김 꼬리 보존 비활성",
        "file": f"{ADMIN}/shared.ts",
        "old": "if (path[path.length - 1] === \"conversionPriceHistory\") {",
        "new": "if (false && path[path.length - 1] === \"conversionPriceHistory\") {",
        "expect": ["W-07"],
    },
    {
        "id": "R4B-MUT-03", "defense": "W-08 표시 기준선·저장 버전 정합 검증 무력화(혼합 기준선 통과)",
        "file": f"{ADMIN}/shared.ts",
        "old": "    return { ok: false, reason: \"baseline-version-mismatch\" };",
        "new": "    return { ok: true, baseline };",
        "expect": ["W-08"],
    },
    {
        "id": "R4B-MUT-04", "defense": "EXT-R3-07 이력 복원 스냅샷(afterStored) 대신 요청 초안(correctedExtracted)으로 복원",
        "file": f"{ADMIN}/reports.ts",
        "old": "      const snapshot = restored.snapshot;",
        "new": "      const snapshot = restored.target.correctedExtracted;",
        "expect": ["W-11", "W-12"],
    },
    {
        "id": "R4B-MUT-05", "defense": "EXT-R3-07 이력 응답 afterStored 를 요청 초안(correctedExtracted)으로 혼동",
        "file": f"{ADMIN}/shared.ts",
        "old": "      afterStored: next ? next.previousExtracted : currentStored,",
        "new": "      afterStored: row.correctedExtracted,",
        "expect": ["W-11", "W-12"],
    },
    {
        "id": "R4B-MUT-06", "defense": "신원 미해결 객체 배열 명시적 400 제거(조용히 초안 대체)",
        "file": f"{ADMIN}/shared.ts",
        "old": "      if (!resolver) {\n        throw new CorrectionIdentityError(\n          \"UNRESOLVED_ARRAY_IDENTITY\", path.join(\".\"),\n          `${path.join(\".\") || \"(root)\"}: 업무 신원 규칙이 없는 객체 배열은 위치(index)로 병합하지 않습니다`,\n        );\n      }",
        "new": "      if (!resolver) {\n        return displayDraft;\n      }",
        "expect": ["W-15"],
    },
    {
        "id": "R4B-MUT-07", "defense": "W-05/W-06 사본 recipientDetails 신원 병합 → 이름 사전 병합으로 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": "    const mergedRecipients = applyIntentionalExtractionChanges(\n      result.recipientDetails as unknown[],\n      baselineRecipients,\n      draftRecipients,\n      [key],\n    ) as unknown[];",
        "new": "    const mergedRecipients = (draftRecipients as Record<string, unknown>[]).map((d) => {\n      const prev = (result.recipientDetails as Record<string, unknown>[]).find((p) => p?.name === d?.name);\n      return prev ? { ...prev, ...d } : d;\n    }) as unknown[];",
        "expect": ["W-05"],
    },
]

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def source_hashes():
    out = {}
    for rel in [f"{ADMIN}/shared.ts", f"{ADMIN}/reports.ts", f"{ADMIN}/power-map.ts", "artifacts/dart-admin/src/pages/reports/detail.tsx"]:
        out[rel] = sha256_file(os.path.join(TREE, rel))
    return out

def build_api(tag):
    log = os.path.join(LOGS, f"mut-build-{tag}.log")
    r = subprocess.run([NODE, "./build.mjs"], cwd=os.path.join(TREE, "artifacts/api-server"), capture_output=True, text=True, timeout=240)
    open(log, "w").write(r.stdout + "\n" + r.stderr)
    return r.returncode

def run_verify(tag):
    out_dir = os.path.join(RES, tag)
    os.makedirs(out_dir, exist_ok=True)
    env = dict(os.environ)
    env["R4B_PHASE"] = "mut"
    r = subprocess.run([PY, os.path.join(BASE, "scripts", "r4g_run.py"), "script", "--tag", tag, "--file", "r4g_verify.mjs", "--timeout", "200"],
                       cwd=BASE, env=env, capture_output=True, text=True, timeout=260)
    open(os.path.join(LOGS, f"{tag}-run.log"), "w").write(r.stdout + "\n" + r.stderr)
    res_path = os.path.join(out_dir, "r4b-w.json")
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
    # 기준 상태 확인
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
            # 원복 + 재빌드 + 원본 sha 확인
            open(path, "w", encoding="utf-8").write(original)
            rec["restoredSourceSha256"] = sha256_file(path)
            rec["restoreBuildExit"] = build_api(f"{m['id']}-restore")
            rec["restoreOk"] = rec["restoredSourceSha256"] == baseline_src[m["file"]] and rec["restoreBuildExit"] == 0
        rec["finishedAt"] = now()
        results.append(rec)
        print(json.dumps({k: rec.get(k) for k in ("id", "verdict", "killedBy", "expectedCasesHit", "restoreOk")}, ensure_ascii=False), flush=True)
    # 최종 원복 상태 전체 재검증
    final_src = source_hashes()
    final_run = run_verify("mut-final-restored")
    summary = {
        "schema": "d03-r4b-mutations-v1",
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
    json.dump({"summary": summary, "mutations": results}, open(os.path.join(OUT, "mutations-r4b.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({"summary": summary, "mutations": results}, open(os.path.join(RES, "mutations-r4b.json"), "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: v for k, v in summary.items() if k not in ("baseline", "finalRestored")}, ensure_ascii=False), flush=True)
    print("FINAL", json.dumps({"sourceMatchesBaseline": summary["finalRestored"]["sourceMatchesBaseline"], "verify": final_run}, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
