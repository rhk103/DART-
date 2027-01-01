#!/usr/bin/env python3
"""R1-A 4 mutations on the final R3-G tree: apply -> build -> F6(51) -> restore -> build -> fingerprint check.

Adapted from d03-p2r1-g-final-integrated-20261228/scripts/r1a_mut.py (R1-G evidence copy) for R3-G:
  - BASE/tree paths -> /workspace/.tmp/d03_r3g
  - F6 runner -> scripts/pg_r2g.py (same f6 subcommand)
  - M2 anchor adjusted: prepareCorrection final target value renamed extracted -> finalExtracted by R3-B (same guard point / same semantics)
  - M4 baseline: P2-G power-map.ts from reconstructed P2-G archive copy (BASE/verify/p2g) instead of `git show 01-p2g:` (no such tag in R3-G tree)
"""
import hashlib, json, os, re, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r3g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
SHARED = f"{API}/src/routes/admin/shared.ts"
POWER = f"{API}/src/routes/admin/power-map.ts"
NODE = "/workspace/.tools/node22/bin/node"
OUT = f"{BASE}/results/r1a-mutations"
os.makedirs(OUT, exist_ok=True)

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def norm_dist():
    d = f"{API}/dist"; h = {}
    for root, _d, files in os.walk(d):
        for f in files:
            p = os.path.join(root, f)
            b = open(p, "rb").read()
            if p.endswith((".mjs", ".js", ".json", ".map", ".txt")):
                t = b.decode("utf-8", "replace")
                t = re.sub(r"20\d{6}-\d{4}", "<BUILD_VERSION>", t)
                t = re.sub(r"20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", "<BUILD_TIME>", t)
                b = t.encode("utf-8")
            h[os.path.relpath(p, d)] = hashlib.sha256(b).hexdigest()
    return hashlib.sha256(json.dumps(h, sort_keys=True).encode()).hexdigest(), h

def build():
    r = subprocess.run([NODE, "./build.mjs"], cwd=API, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError("build failed: " + (r.stderr or r.stdout)[-800:])
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""

M1_FIND = "  const inputIssues = validateAmountStatusConsistency(extracted);"
M1_REPL = "  const inputIssues: string[] = []; // M1: input validation removed"
M2_FIND = """  const targets: Array<{ label: string; value: unknown }> = [
    { label: "정정 extracted", value: finalExtracted },
    ...mergedCopies.map((copy) => ({ label: copy.label, value: copy.extracted as unknown })),
  ];"""
M2_REPL = "  const targets: Array<{ label: string; value: unknown }> = []; // M2: final revalidation removed"
M3_FIND = """  const inputIssues = validateAmountStatusConsistency(extracted);
  if (inputIssues.length > 0) {
    return fail("input", `금액 상태 일관성 오류: ${inputIssues.join(" / ")}`, inputIssues);
  }"""
M3_REPL = """  const inputIssues = validateAmountStatusConsistency(extracted);
  if (inputIssues.length > 0) {
    // M3: silent repair — HELD/CONFLICT row investmentAmount auto-null instead of rejecting
    for (const row of ((extracted as { recipientDetails?: Array<Record<string, unknown>> }).recipientDetails ?? [])) {
      if (row && (row.amountStatus === "HELD" || row.amountStatus === "CONFLICT") && row.investmentAmount !== null && row.investmentAmount !== undefined) {
        row.investmentAmount = null;
      }
    }
  }"""

orig_shared = open(SHARED, "rb").read()
orig_power = open(POWER, "rb").read()
base_shared_sha, base_power_sha = sha(SHARED), sha(POWER)
base_dist_fp, _ = norm_dist()
base_app_sha = sha(f"{API}/dist/app.mjs")

def run_f6(tag):
    r = subprocess.run(["python3", f"{BASE}/scripts/pg_r2g.py", "f6", "--tag", tag, "--timeout", "150"], capture_output=True, text=True, timeout=280)
    if r.returncode != 0:
        raise RuntimeError("pg_r2g f6 failed: " + (r.stderr or r.stdout)[-800:])
    j = json.load(open(f"{BASE}/results/{tag}/f6.json"))
    summ = j.get("summary") or {}
    failed = []
    for x in j.get("results", []):
        if not x.get("pass"):
            failed.append(f"{x.get('path')}:{x.get('id')}→{x.get('observed',{}).get('status') if isinstance(x.get('observed'),dict) else x.get('status')}")
    return {"summary": summ, "failedCount": len(failed), "failed": failed[:40]}

def restore():
    open(SHARED, "wb").write(orig_shared); open(POWER, "wb").write(orig_power)
    build()
    fp, _ = norm_dist()
    return {"sharedSha": sha(SHARED), "powerSha": sha(POWER), "sourceMatch": sha(SHARED) == base_shared_sha and sha(POWER) == base_power_sha,
            "distFp": fp, "distFpMatch": fp == base_dist_fp, "appSha": sha(f"{API}/dist/app.mjs")}

report = {"baseline": {"sharedSha": base_shared_sha, "powerSha": base_power_sha, "distFp": base_dist_fp, "appSha": base_app_sha}, "mutations": []}

for mid, name, apply_fn in [
    ("M1", "입력 검증 제거 (inputIssues=[])", lambda: open(SHARED, "w").write(orig_shared.decode().replace(M1_FIND, M1_REPL, 1))),
    ("M2", "최종 저장 객체 재검증 제거 (targets=[])", lambda: open(SHARED, "w").write(orig_shared.decode().replace(M2_FIND, M2_REPL, 1))),
    ("M3", "조용한 수선 (HELD/CONFLICT investmentAmount=null 자동 치환)", lambda: open(SHARED, "w").write(orig_shared.decode().replace(M3_FIND, M3_REPL, 1))),
]:
    t0 = time.time()
    apply_fn()
    src = open(SHARED).read()
    if mid == "M1" and M1_REPL not in src: raise RuntimeError("M1 edit not applied")
    if mid in ("M2", "M3") and ("M2: final" not in src and "M3: silent" not in src): raise RuntimeError(f"{mid} edit not applied")
    stamp = build()
    mut_app_sha = sha(f"{API}/dist/app.mjs")
    res = run_f6(f"mut-r1a-{mid}")
    open(SHARED, "wb").write(orig_shared)
    build()
    fp, _ = norm_dist()
    restored = {"sharedSha": sha(SHARED), "sourceMatch": sha(SHARED) == base_shared_sha, "distFp": fp, "distFpMatch": fp == base_dist_fp,
                "appSha": sha(f"{API}/dist/app.mjs"), "appShaMatch": sha(f"{API}/dist/app.mjs") == base_app_sha}
    killed = res["failedCount"] > 0
    rec = {"id": mid, "name": name, "mutatedAppSha": mut_app_sha, "buildStamp": stamp, "result": res,
           "verdict": "KILLED" if killed else "SURVIVED", "restore": restored, "durationSec": round(time.time() - t0, 1)}
    if mid == "M2":
        rec["anchorAdjusted"] = True
        rec["anchorAdjustmentReason"] = "R3-B가 prepareCorrection 최종 검증 대상 변수명을 extracted → finalExtracted로 변경(같은 지점·같은 의미). targets 배열을 빈 배열로 만드는 동일 변이."
    report["mutations"].append(rec)
    print(json.dumps({k: rec[k] for k in ("id", "verdict", "durationSec")}, ensure_ascii=False), "failed", res["failedCount"], "restore", restored["sourceMatch"], restored["distFpMatch"], restored["appShaMatch"], flush=True)

# M4: revert power-map.ts to P2G original
t0 = time.time()
p2g_power = open(f"{BASE}/verify/p2g/artifacts/api-server/src/routes/admin/power-map.ts", "rb").read()
open(POWER, "wb").write(p2g_power)
stamp = build()
mut_app_sha = sha(f"{API}/dist/app.mjs")
res = run_f6("mut-r1a-M4")
open(POWER, "wb").write(orig_power)
build()
fp, _ = norm_dist()
restored = {"powerSha": sha(POWER), "sourceMatch": sha(POWER) == base_power_sha, "distFp": fp, "distFpMatch": fp == base_dist_fp,
            "appSha": sha(f"{API}/dist/app.mjs"), "appShaMatch": sha(f"{API}/dist/app.mjs") == base_app_sha}
rec = {"id": "M4", "name": "power-map 경로 공통 검증 미호출 (power-map.ts P2G 원본 복원)", "mutatedAppSha": mut_app_sha, "buildStamp": stamp,
       "result": res, "verdict": "KILLED" if res["failedCount"] > 0 else "SURVIVED", "restore": restored, "durationSec": round(time.time() - t0, 1),
       "anchorAdjusted": True,
       "anchorAdjustmentReason": "R1-G에서는 `git show 01-p2g:...power-map.ts`(P2-G 상태)로 복원. R3-G 트리에는 01-p2g 태그가 없어, P2-G 누적패치(cumulative-from-product-head.patch, 517f3972…)를 깨끗한 HEAD에 적용해 재구성한 P2-G 아카이브의 power-map.ts(sha256 c75bddda…)로 동일하게 복원."}
report["mutations"].append(rec)
print(json.dumps({k: rec[k] for k in ("id", "verdict", "durationSec")}, ensure_ascii=False), "failed", res["failedCount"], "restore", restored["sourceMatch"], restored["distFpMatch"], restored["appShaMatch"], flush=True)

report["allKilled"] = all(m["verdict"] == "KILLED" for m in report["mutations"])
report["allRestored"] = all(m["restore"]["sourceMatch"] and m["restore"]["distFpMatch"] for m in report["mutations"])
json.dump(report, open(f"{OUT}/mutations-r1a-final.json", "w"), ensure_ascii=False, indent=1)
print("DONE allKilled", report["allKilled"], "allRestored", report["allRestored"])
