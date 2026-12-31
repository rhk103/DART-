#!/usr/bin/env python3
"""D-03 R14-A 신규 변이 시험 — 변이를 shared.ts 에 적용해 단위(R14-A 시험)·HTTP(r14a_verify)로 검출 확인 후 원복."""
import hashlib, json, os, re, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r14a"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
SRC = f"{API}/src/routes/admin/shared.ts"
NODE = "/workspace/.tools/node22/bin/node"
OUT = f"{BASE}/results/mutations-r14a"
os.makedirs(OUT, exist_ok=True)

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

ORIGINAL = open(SRC, encoding="utf-8").read()
ORIGINAL_SHA = sha(SRC)

UNIT_ENV = {"PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin", "HOME": "/workspace",
            "LANG": "C.UTF-8", "NODE_ENV": "test", "NO_COLOR": "1", "FORCE_COLOR": "0"}

MUTATIONS = [
    {
        "id": "MUT-R14A-01", "kind": "unit", "target": "EXT-R13-02",
        "desc": "쌍별 후보 겹침만으로 제약을 병합(교정 전 클리크 피복 의미 복원) — 실제 공통 키의 최소 피복 아님",
        "old": "        if (constraint.amount === picked.amount && constraint.keys.includes(key)) continue;",
        "new": "        if (constraint.keys.some((candidateKey) => picked.keys.includes(candidateKey))) continue;",
    },
    {
        "id": "MUT-R14A-02", "kind": "unit", "target": "EXT-R13-03",
        "desc": "내부 탐색 예산 소진을 보수적 숫자 1로 돌려주고 상위가 예산 소진 상태를 전파하지 않아 EXACT 로 승격(교정 전 경로 복원)",
        "edits": [
            ("  const outcome = solveOwnershipUnitAssignment({ constraints, unconstrainedAmounts, budget: input.budget });\n  if (outcome.kind === \"EXHAUSTED\") return { kind: \"EXHAUSTED\" };",
             "  const outcome = solveOwnershipUnitAssignment({ constraints, unconstrainedAmounts, budget: input.budget });\n  if (outcome.kind === \"EXHAUSTED\") {\n    return { kind: \"FEASIBLE\", extraTotal: 1, selectedUnitAmounts: input.selectedUnits.map((unit) => ({ ...unit })), assignment: [] };\n  }"),
            ("        if (coverBudget.exhausted) {\n          feasibleMinStatus = \"CONSERVATIVE_ONLY\";",
             "        if (false && coverBudget.exhausted) {\n          feasibleMinStatus = \"CONSERVATIVE_ONLY\";"),
        ],
    },
    {
        "id": "MUT-R14A-03", "kind": "unit", "target": "EXT-R13-03",
        "desc": "탐색 예산 단계 계수 미작동(예산을 넘겨도 중단하지 않음)",
        "old": "  if (budget.steps > budget.budget) { budget.exhausted = true; return false; }",
        "new": "  if (false && budget.steps > budget.budget) { budget.exhausted = true; return false; }",
    },
    {
        "id": "MUT-R14A-04", "kind": "unit", "target": "EXT-R13-04",
        "desc": "선택한 단위 키가 금액을 가리지 않고 다른 금액 버킷까지 덮도록 함(한 단위 = 금액 하나 용량 검사 제거)",
        "old": "        if (constraint.amount === picked.amount && constraint.keys.includes(key)) continue;",
        "new": "        if (constraint.keys.includes(key)) continue;",
    },
    {
        "id": "MUT-R14A-05", "kind": "unit", "target": "EXT-R13-04",
        "desc": "다른 금액에 이미 선택된 단위 키를 버킷 후보에서 배제하지 않음(실행 불가능 해석을 실행 가능으로 셈)",
        "old": "      const keys = [...new Set(entry.possibleUnitKeys)].filter((key) => !boundElsewhere.has(key)).sort();",
        "new": "      const keys = [...new Set(entry.possibleUnitKeys)].sort();",
    },
    {
        "id": "MUT-R14A-06", "kind": "unit", "target": "EXT-R13-02",
        "desc": "exactnessProven 을 항상 true 로 표기(배정 증거 없이 최소성 입증 주장)",
        "old": "        exactnessProven: feasibleMinStatus === \"EXACT\",",
        "new": "        exactnessProven: true,",
    },
    {
        "id": "MUT-R14A-07", "kind": "unit", "target": "EXT-R13-03",
        "desc": "예산 소진 사유 코드를 모호 사유에서 누락",
        "old": "        if (feasibleMinProof.reason === \"SEARCH_BUDGET_EXCEEDED\") unresolvedAmbiguityCodes.add(\"OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED\");",
        "new": "        if (feasibleMinProof.reason === \"SEARCH_BUDGET_EXCEEDED\") { /* dropped */ }",
    },
    {
        "id": "MUT-R14A-08", "kind": "unit", "target": "EXT-R13-03",
        "desc": "격리 시험용 환경변수 예산을 무시(항상 기본 예산)",
        "old": "  const raw = process.env[OWNERSHIP_COVER_SEARCH_BUDGET_ENV];",
        "new": "  const raw = process.env[OWNERSHIP_COVER_SEARCH_BUDGET_ENV + \"_DISABLED\"];",
    },
    {
        "id": "MUT-R14A-09", "kind": "unit", "target": "EXT-R12-07",
        "desc": "미확인 버킷 제약이 없을 때 근거 없는 행을 위한 새 단위 금액을 합산에서 누락",
        "old": "    const freeAmounts = [...unconstrainedAmounts].sort((left, right) => left - right);",
        "new": "    const freeAmounts: number[] = [];",
    },
    {
        "id": "MUT-R14A-10", "kind": "unit", "target": "EXT-R13-02",
        "desc": "배정 증거의 단위 키를 선택 결과가 아니라 후보 키 마지막 값으로 기입",
        "old": "    const unitKey = constraint.keys.find((key) => solution.chosenByKey.get(key) === constraint.amount);",
        "new": "    const unitKey = constraint.keys[constraint.keys.length - 1];",
    },
    {
        "id": "MUT-R14A-11", "kind": "unit", "target": "EXT-R10-11/EXT-R11-07",
        "desc": "확정 초과 판정에서 실현 가능한 최소 대신 보수 하한 사용(회귀)",
        "old": "          const effectiveMinimum = feasibleMinStatus === \"EXACT\" ? feasibleMin : comparedMin;",
        "new": "          const effectiveMinimum = comparedMin;",
    },
    {
        "id": "MUT-R14A-12", "kind": "unit", "target": "EXT-R13-03",
        "desc": "searchComplete 를 항상 true 로 표기(예산 중단 사실 은폐)",
        "old": "        searchComplete: !coverBudget.exhausted && combinationCount <= 1024,",
        "new": "        searchComplete: true,",
    },
    {
        "id": "MUT-R14A-13", "kind": "http", "target": "EXT-R13-02", "mode": "default",
        "desc": "HTTP 경로 — 쌍별 후보 겹침만으로 제약 병합(교정 전 EXT-R13-02 반환)",
        "old": "        if (constraint.amount === picked.amount && constraint.keys.includes(key)) continue;",
        "new": "        if (constraint.keys.some((candidateKey) => picked.keys.includes(candidateKey))) continue;",
    },
    {
        "id": "MUT-R14A-14", "kind": "http", "target": "EXT-R13-03", "mode": "budget3",
        "desc": "HTTP 경로 — 예산 소진을 숫자 1 보수값으로 돌려주고 상위가 EXACT 로 승격(교정 전 EXT-R13-03 경로)",
        "edits": [
            ("  const outcome = solveOwnershipUnitAssignment({ constraints, unconstrainedAmounts, budget: input.budget });\n  if (outcome.kind === \"EXHAUSTED\") return { kind: \"EXHAUSTED\" };",
             "  const outcome = solveOwnershipUnitAssignment({ constraints, unconstrainedAmounts, budget: input.budget });\n  if (outcome.kind === \"EXHAUSTED\") {\n    return { kind: \"FEASIBLE\", extraTotal: 1, selectedUnitAmounts: input.selectedUnits.map((unit) => ({ ...unit })), assignment: [] };\n  }"),
            ("        if (coverBudget.exhausted) {\n          feasibleMinStatus = \"CONSERVATIVE_ONLY\";",
             "        if (false && coverBudget.exhausted) {\n          feasibleMinStatus = \"CONSERVATIVE_ONLY\";"),
        ],
    },
    {
        "id": "MUT-R14A-15", "kind": "http", "target": "EXT-R13-04", "mode": "default",
        "desc": "HTTP 경로 — 선택한 단위 키가 금액을 가리지 않고 다른 금액 버킷까지 덮음(금액 간 용량 검사 제거)",
        "old": "        if (constraint.amount === picked.amount && constraint.keys.includes(key)) continue;",
        "new": "        if (constraint.keys.includes(key)) continue;",
    },
]

def mutation_edits(m):
    return m["edits"] if "edits" in m else [(m["old"], m["new"])]

def apply_mutation(m):
    text = ORIGINAL
    for old, new in mutation_edits(m):
        if ORIGINAL.count(old) != 1:
            raise RuntimeError(f"{m['id']}: anchor count {ORIGINAL.count(old)} for {old[:60]!r}")
        text = text.replace(old, new, 1)
    open(SRC, "w", encoding="utf-8").write(text)

def restore():
    open(SRC, "w", encoding="utf-8").write(ORIGINAL)

def run_unit():
    r = subprocess.run([NODE, "--experimental-strip-types", "--test", "--test-reporter=tap",
                        "test/d03-r14a-ownership-cover-exactness.test.mjs"],
                       cwd=API, env={**UNIT_ENV, "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin"},
                       capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    failed = re.findall(r"^not ok \d+ - ((?:F13|FIN)[^\n]*)", out, re.M)
    summary = {k: int(v) for k, v in re.findall(r"^# (tests|pass|fail) (\d+)$", out, re.M)}
    return r.returncode, failed, summary, out

def build_api(tag):
    r = subprocess.run([NODE, "./build.mjs"], cwd=API, env={**UNIT_ENV, "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin"},
                       capture_output=True, text=True, timeout=300)
    open(f"{BASE}/logs/mut-build-{tag}.log", "w").write(r.stdout + r.stderr)
    return r.returncode

def run_http(m):
    mode = m["mode"]
    env = dict(os.environ)
    env["R14A_MODE"] = mode
    if mode == "budget3":
        env["DART_OWNERSHIP_COVER_SEARCH_BUDGET"] = "3"
    else:
        env.pop("DART_OWNERSHIP_COVER_SEARCH_BUDGET", None)
    tag = f"mut-{m['id']}"
    r = subprocess.run([sys.executable, f"{BASE}/scripts/r14a_run.py", "script", "--tag", tag, "--file", "r14a_verify.mjs", "--timeout", "180"],
                       cwd=BASE, env=env, capture_output=True, text=True, timeout=400)
    open(f"{OUT}/{m['id']}-run.log", "w").write(r.stdout + r.stderr)
    res_path = f"{BASE}/results/{tag}/r14a-verify-{mode}.json"
    try:
        data = json.load(open(res_path))
    except Exception as e:
        return r.returncode, [], {"error": str(e)}, None
    s = data.get("summary", {})
    return r.returncode, s.get("failedCases", []), s, res_path

results = []
for m in MUTATIONS:
    t0 = time.time()
    try:
        apply_mutation(m)
        if m["kind"] == "unit":
            rc, failed, summary, out = run_unit()
            d = f"{OUT}/{m['id']}"
            os.makedirs(d, exist_ok=True)
            open(f"{d}/tap.log", "w").write(out)
            killed = rc != 0 and len(failed) > 0
            rec = {"id": m["id"], "kind": "unit", "target": m["target"], "desc": m["desc"], "rc": rc,
                   "failedTests": failed, "summary": summary, "killed": killed}
        else:
            build_rc = build_api(m["id"])
            rc, failed, summary, res_path = run_http(m)
            d = f"{OUT}/{m['id']}"
            os.makedirs(d, exist_ok=True)
            if res_path and os.path.exists(res_path):
                open(f"{d}/verify.json", "w").write(open(res_path).read())
            killed = build_rc == 0 and rc != 0 and len(failed) > 0
            rec = {"id": m["id"], "kind": "http", "target": m["target"], "desc": m["desc"], "mode": m["mode"],
                   "buildRc": build_rc, "rc": rc, "failedCases": failed, "summary": summary, "killed": killed}
        rec["durationSec"] = round(time.time() - t0, 2)
        results.append(rec)
        print(("KILLED " if rec["killed"] else "SURVIVED ") + m["id"] + " " + json.dumps(rec.get("failedTests") or rec.get("failedCases"), ensure_ascii=False)[:200], flush=True)
    finally:
        restore()
        if m["kind"] == "http":
            build_rc = build_api("restore")
            if build_rc != 0:
                print("RESTORE BUILD FAILED", flush=True)

restore()
rebuilt_rc = build_api("clean-final")
restored_identical = sha(SRC) == ORIGINAL_SHA
summary = {
    "schema": "d03-r14a-mutations-v1",
    "total": len(results),
    "killed": sum(1 for r in results if r["killed"]),
    "survived": [r["id"] for r in results if not r["killed"]],
    "allKilled": all(r["killed"] for r in results),
    "originalSha256": ORIGINAL_SHA,
    "restoredSha256": sha(SRC),
    "restoredIdentical": restored_identical,
    "cleanRebuildRc": rebuilt_rc,
    "mutations": results,
}
json.dump(summary, open(f"{BASE}/results/mutations-r14a.json", "w"), ensure_ascii=False, indent=1)
print("SUMMARY", json.dumps({k: summary[k] for k in ("total", "killed", "survived", "allKilled", "restoredIdentical", "cleanRebuildRc")}, ensure_ascii=False))
sys.exit(0 if summary["allKilled"] and restored_identical and rebuilt_rc == 0 else 1)
