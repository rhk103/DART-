#!/usr/bin/env python3
"""D-03 R5-B mutation runner — mutate new EXT-R4-07~09 defenses (8), rebuild api, run W+W2 verify, restore source/build and verify."""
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
OUT = f"{RES}/mutations-r5b"
LOGS = f"{BASE}/logs"

MUTATIONS = [
    {
        "id": "R5B-MUT-01",
        "defense": "EXT-R4-07 대응표 소비(잔여 처리에서 소비 사본 재추가 금지) → 이름 fallback 소비 미기록 회귀",
        "file": f"{ADMIN}/shared.ts",
        "old": "    if (bindingByStoredId.has(id) || draftIndex.byId.has(id)) continue;",
        "new": "    if (baselineIndex.byId.has(id) || draftIndex.byId.has(id)) continue;",
        "expect": ["W2-01", "W2-02", "W2-05", "W2-06", "W2-11"],
    },
    {
        "id": "R5B-MUT-02",
        "defense": "EXT-R4-07 둘 이상의 기준선 행이 같은 사본을 참조할 때 모호성 400(MULTIPLE_BASELINES_FOR_STORED_ITEM) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "    const claimed = bindingByStoredId.get(storedId);\n    if (claimed !== undefined) {",
        "new": "    const claimed = bindingByStoredId.get(storedId);\n    if (claimed !== undefined && false) {",
        "expect": ["W2-09"],
    },
    {
        "id": "R5B-MUT-03",
        "defense": "EXT-R4-07 동명 키 있는 사본 2개에서 임의 선택 금지(AMBIGUOUS_LEGACY_NAME) 무력화 — 첫 후보 임의 선택",
        "file": f"{ADMIN}/shared.ts",
        "old": "      const candidates = storedKeyIdsByName.get(baselineId.slice(5)) ?? [];\n      if (candidates.length > 1) {",
        "new": "      const candidates = storedKeyIdsByName.get(baselineId.slice(5)) ?? [];\n      if (candidates.length > 1 && false) {",
        "expect": ["W2-04"],
    },
    {
        "id": "R5B-MUT-04",
        "defense": "EXT-R4-08 업무 경로 계약 우선(형상 기반 분기) → 혼합형 객체 배열을 초안 통째 대체로 우회",
        "file": f"{ADMIN}/shared.ts",
        "old": "    const resolver = identityResolverFor(path);\n    if (resolver) {\n      return mergeIdentifiedArray(storedOriginal, displayBaseline, displayDraft, resolver, path);\n    }",
        "new": "    const resolver = identityResolverFor(path);\n    if (resolver && displayBaseline.every((item) => isPlainJsonObject(item)) && displayDraft.every((item) => isPlainJsonObject(item)) && storedOriginal.every((item) => isPlainJsonObject(item))) {\n      return mergeIdentifiedArray(storedOriginal, displayBaseline, displayDraft, resolver, path);\n    }",
        "expect": ["W2-13"],
    },
    {
        "id": "R5B-MUT-05",
        "defense": "EXT-R4-08 신규 키·저장본 배열 부재 경로의 업무 객체 배열 신원 검사(childResolver 분기) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "    const childPath = [...path, key];\n    const childResolver = identityResolverFor(childPath);\n    if (childResolver) {\n      // D-03 P2-R5-B(EXT-R4-08): 업무 객체 배열 경로는 저장 원본에 배열이 없거나 키가 신규여도 동일한 신원 계약을 검사한다.",
        "new": "    const childPath = [...path, key];\n    const childResolver = identityResolverFor(childPath);\n    if (childResolver && false) {\n      // D-03 P2-R5-B(EXT-R4-08): 업무 객체 배열 경로는 저장 원본에 배열이 없거나 키가 신규여도 동일한 신원 계약을 검사한다.",
        "expect": ["W2-14"],
    },
    {
        "id": "R5B-MUT-06",
        "defense": "EXT-R4-09 legacy 400 해결 경로 안내(allocationRowKey 지정·원천 편집) 제거 → 막다른 거부",
        "file": f"{ADMIN}/shared.ts",
        "old": "        `${pathLabel}: 편집 기준선에 없던 항목(${id})이 저장 원본에 이미 있어 신규 항목인지 변경인지 확정할 수 없습니다. 기존 대상자와 연결하려면 세력지도 원천에서 그 행을 편집해 주세요. 별도 신규 대상자라면 기존 행과 다른 allocationRowKey(물리 행 키)를 지정해 주세요`,",
        "new": "        `${pathLabel}: 편집 기준선에 없던 항목(${id})이 저장 원본에 이미 있어 신규 항목인지 변경인지 확정할 수 없습니다`,",
        "expect": ["W2-12"],
    },
    {
        "id": "R5B-MUT-07",
        "defense": "EXT-R4-07 LEGACY_UNIQUE_NAME 기준선 행의 물리 키 채택(같은 사본으로 병합) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      const byStored = bindingByStoredId.get(id);\n      if (byStored !== undefined) {",
        "new": "      const byStored = bindingByStoredId.get(id);\n      if (byStored !== undefined && false) {",
        "expect": ["W2-15"],
    },
    {
        "id": "R5B-MUT-08",
        "defense": "EXT-R4-07 키 있는 저장 사본과 같은 이름의 물리 근거 없는 신규 행 차단(sameNameKeyed) 무력화",
        "file": f"{ADMIN}/shared.ts",
        "old": "      const sameNameKeyed = storedKeyIdsByName.get(id.slice(5)) ?? [];\n      if (sameNameKeyed.length > 0) {",
        "new": "      const sameNameKeyed = storedKeyIdsByName.get(id.slice(5)) ?? [];\n      if (sameNameKeyed.length > 0 && false) {",
        "expect": ["W2-16"],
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
    env = dict(os.environ)
    env["R4B_PHASE"] = "mut"
    r = subprocess.run([PY, os.path.join(BASE, "scripts", "r5g_run.py"), "script", "--tag", tag, "--file", "r5g_verify_w.mjs", "--timeout", "220"],
                       cwd=BASE, env=env, capture_output=True, text=True, timeout=280)
    open(os.path.join(LOGS, f"{tag}-run.log"), "w").write(r.stdout + "\n" + r.stderr)
    res_path = os.path.join(out_dir, "r5b-w.json")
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
        "schema": "d03-r5b-mutations-v1",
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
    json.dump({"summary": summary, "mutations": results}, open(os.path.join(OUT, "mutations-r5b.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({"summary": summary, "mutations": results}, open(os.path.join(RES, "mutations-r5b.json"), "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: v for k, v in summary.items() if k not in ("baseline", "finalRestored")}, ensure_ascii=False), flush=True)
    print("FINAL", json.dumps({"sourceMatchesBaseline": summary["finalRestored"]["sourceMatchesBaseline"], "verify": final_run}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
