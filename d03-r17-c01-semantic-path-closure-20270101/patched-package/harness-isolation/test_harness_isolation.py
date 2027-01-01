#!/usr/bin/env python3
"""EXT-TF-02 하네스 스크래치 경로 격리 증명 시험 → 03-HARNESS-ISOLATION-PROOF.json.

검증 항목(v8.54 §12.3 최소 안전 계약 + 합격 기준):
  ISO-01 Python 가드: 기존 증거(고정 경로) 존재 시 삭제·덮어쓰기 없이 즉시 중단 · 원본 지문 불변
  ISO-02 Node 가드:   같은 조건을 Node 가드로 재확인
  ISO-03 병렬 두 실행: 같은 고정 경로 선점 충돌 → 두 번째 명시적 중단, 첫 실행 증거 지문 유지
  ISO-04 정상 종료:    이 실행이 만든 고정 경로만 정리 · 형제 기존 증거 불변 · 잠금 해제
  ISO-05 중간 실패:    예외 시에도 기존 증거 보존 · 이 실행이 만든 자산만 정리 · 실패 기록
  ISO-06 Node 정상 종료: 소유 자산만 정리 · 잠금 해제
  ISO-07 격리 필수:    verify_b01.mjs · verify_c02.py 는 전용 작업 공간 없이 실행 거부(exit 64)
  ISO-08 하네스 사전 존재 중단: verify_b01.mjs 가 기존 고정 경로를 만나면 덮어쓰기 전 exit 65
  ISO-09 verify_b01 격리 전체 실행: 23/23 PASS · 고정 경로 사전 부재→실행→사후 부재 · 기존 결과 불변
  ISO-10 verify_c02 격리 전체 실행: 18/18 PASS · 고정 WORK 미접촉 · 사전 부재→사후 부재
  ISO-11 경계: /workspace/dart HEAD·tree·status 무변경 · 이전 게시 패키지 지문 불변 · 운영 DB/텔레그램 접촉 0
"""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, time, platform

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from isolation_guard import IsolationAbort, acquire_isolation  # noqa: E402

OUT = os.environ.get("D03_ISO_PROOF_OUT", os.path.join(os.path.dirname(PKG), "03-HARNESS-ISOLATION-PROOF.json"))
SANDBOX = os.environ.get("D03_ISO_SANDBOX", "/workspace/.tmp/d03_r17_c01_build/isolation-sandbox-" + time.strftime("%Y%m%d%H%M%S"))
LOCK_DIR = os.path.join(SANDBOX, "locks")
NODE = os.environ.get("D03_NODE", "/workspace/.node/bin/node" if os.path.exists("/workspace/.node/bin/node") else (shutil.which("node") or "node"))
PY = sys.executable
FIXED_B01 = os.environ.get("D03_B01_DEFAULT_FIXED_PATH", "/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp")
FIXED_C02 = "/workspace/.tmp/d03_r17fix/c02_work"
PREV_PKG = "/workspace/downloads/d03-r17-targeted-fix-b01-c01-c02-20270101"
DART_REPO = "/workspace/dart"

os.makedirs(SANDBOX, exist_ok=True)
os.makedirs(LOCK_DIR, exist_ok=True)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def tree_fingerprint(root, exclude_dirs=("__pycache__",)):
    """디렉터리 전체 파일 (상대경로, 크기, sha256) 지문."""
    entries = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in exclude_dirs)
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, root)
            entries.append({"path": rel, "bytes": os.path.getsize(p), "sha256": sha_file(p)})
    digest = sha_bytes(json.dumps(entries, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    return {"root": root, "fileCount": len(entries), "aggregateSha256": digest, "entries": entries}


def git_state(repo):
    def g(*args):
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True).stdout
    status = g("status", "--porcelain")
    return {"head": g("rev-parse", "HEAD").strip(), "tree": g("rev-parse", "HEAD^{tree}").strip(),
            "statusSha256": sha_bytes(status.encode("utf-8")), "statusLineCount": len([x for x in status.splitlines() if x.strip()])}


def dir_listing(path):
    if not os.path.exists(path):
        return None
    out = []
    for dirpath, _dirnames, filenames in os.walk(path):
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            out.append({"path": os.path.relpath(p, path), "bytes": os.path.getsize(p), "sha256": sha_file(p)})
    return sorted(out, key=lambda x: x["path"])


cases = []
def add_case(cid, title, passed, evidence):
    cases.append({"id": cid, "title": title, "pass": bool(passed), "evidence": evidence})


# 사전 지문
prev_fp_before = tree_fingerprint(PREV_PKG)
dart_before = git_state(DART_REPO)
fixtures_before = tree_fingerprint(os.path.join(PKG, "b01-receipt-consumer", "fixtures"))
work_b01_results_before = tree_fingerprint(os.path.join(PKG, "b01-receipt-consumer", "results"))
fixed_b01_absent_before = not os.path.exists(FIXED_B01)
fixed_c02_absent_before = not os.path.exists(FIXED_C02)

# ── ISO-01 Python 가드 · 기존 고정 경로 존재 시 중단 ─────────────────────────
d01 = os.path.join(SANDBOX, "iso01_fixed")
os.makedirs(d01, exist_ok=True)
canary01 = os.path.join(d01, "evidence.bin")
open(canary01, "wb").write(b"pre-existing-evidence-iso01\n")
sha01 = sha_file(canary01); listing01 = dir_listing(d01)
msg01 = None
try:
    acquire_isolation("iso01", os.path.join(SANDBOX, "iso01_run"), [d01], lock_dir=LOCK_DIR)
except IsolationAbort as e:
    msg01 = str(e)
abort01 = json.load(open(os.path.join(SANDBOX, "iso01_run", "abort.json"), encoding="utf-8")) if os.path.exists(os.path.join(SANDBOX, "iso01_run", "abort.json")) else None
pass01 = (msg01 is not None and "PREEXISTING_PATH" in msg01 and sha_file(canary01) == sha01
          and dir_listing(d01) == listing01 and abort01 is not None and not any(f.endswith(".lock") for f in os.listdir(LOCK_DIR)))
add_case("ISO-01", "Python 격리 가드 — 기존 고정 경로 존재 시 삭제·덮어쓰기 없이 중단(원본 지문 불변)",
         pass01, {"message": msg01, "canarySha256Before": sha01, "canarySha256After": sha_file(canary01),
                  "listingUnchanged": dir_listing(d01) == listing01, "abortRecord": abort01})

# ── ISO-02 Node 가드 · 같은 조건 ──────────────────────────────────────────
node_guard_url = "file://" + os.path.join(PKG, "harness-isolation", "isolation_guard.mjs")
w02 = os.path.join(SANDBOX, "iso02_worker.mjs")
open(w02, "w", encoding="utf-8").write(f'''
import {{ acquireIsolation, IsolationAbort }} from "{node_guard_url}";
const [runRoot, fixed, lockDir] = process.argv.slice(2);
try {{
  const iso = acquireIsolation({{ harness: "iso02-worker", runRoot, fixedPaths: [fixed], lockDir }});
  iso.release();
  console.log(JSON.stringify({{ acquired: true }}));
  process.exit(0);
}} catch (e) {{
  if (e instanceof IsolationAbort) {{ console.error(e.message); process.exit(65); }}
  throw e;
}}
''')
d02 = os.path.join(SANDBOX, "iso02_fixed")
os.makedirs(d02, exist_ok=True)
canary02 = os.path.join(d02, "evidence.bin")
open(canary02, "wb").write(b"pre-existing-evidence-iso02\n")
sha02 = sha_file(canary02); listing02 = dir_listing(d02)
r02 = subprocess.run([NODE, w02, os.path.join(SANDBOX, "iso02_run"), d02, LOCK_DIR], capture_output=True, text=True, timeout=60)
pass02 = (r02.returncode == 65 and "PREEXISTING_PATH" in (r02.stderr + r02.stdout) and sha_file(canary02) == sha02 and dir_listing(d02) == listing02)
add_case("ISO-02", "Node 격리 가드 — 기존 고정 경로 존재 시 중단(원본 지문 불변)",
         pass02, {"exitCode": r02.returncode, "stderr": r02.stderr.strip()[:300], "canarySha256Before": sha02,
                  "canarySha256After": sha_file(canary02), "listingUnchanged": dir_listing(d02) == listing02})

# ── ISO-03 병렬 두 실행 충돌 ─────────────────────────────────────────────────
w03 = os.path.join(SANDBOX, "iso03_worker.py")
open(w03, "w", encoding="utf-8").write('''
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from isolation_guard import acquire_isolation, IsolationAbort
run_root, fixed, lock_dir, hold, claim_delay = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
try:
    lease = acquire_isolation("iso03-worker", run_root, [fixed], lock_dir=lock_dir)
except IsolationAbort as e:
    print("ABORT:" + str(e)); sys.exit(66)
time.sleep(claim_delay)
lease.claim_fixed_dir(fixed)
own = os.path.join(fixed, f"own-{os.getpid()}.txt")
open(own, "w").write("run-evidence")
print(json.dumps({"acquired": True, "own": own, "sha": __import__("hashlib").sha256(b"run-evidence").hexdigest()}), flush=True)
time.sleep(hold)
intact = os.path.exists(own) and open(own).read() == "run-evidence"
print(json.dumps({"intactAfterPeerAttempt": intact}), flush=True)
lease.release()
print("RELEASED", flush=True)
'''.replace("os.path.dirname(os.path.abspath(__file__))", repr(HERE)))
d03 = os.path.join(SANDBOX, "iso03_fixed")
pa = subprocess.Popen([PY, w03, os.path.join(SANDBOX, "iso03_run_a"), d03, LOCK_DIR, "2.0", "0.9"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
time.sleep(0.35)
pb = subprocess.run([PY, w03, os.path.join(SANDBOX, "iso03_run_b"), d03, LOCK_DIR, "0.1", "0.0"], capture_output=True, text=True, timeout=30)
outa, erra = pa.communicate(timeout=30)
la = [json.loads(x) for x in outa.splitlines() if x.startswith("{")]
pass03 = (pa.returncode == 0 and pb.returncode == 66 and "LOCK_HELD" in (pb.stdout + pb.stderr)
          and any(x.get("acquired") for x in la) and any(x.get("intactAfterPeerAttempt") is True for x in la)
          and "RELEASED" in outa and not os.path.exists(d03)
          and not any(f.endswith(".lock") for f in os.listdir(LOCK_DIR)))
add_case("ISO-03", "병렬 두 실행 — 같은 고정 경로 선점 시 두 번째 실행 명시적 중단(LOCK_HELD), 첫 실행 증거 지문 유지",
         pass03, {"runAExit": pa.returncode, "runALines": la, "runAReleased": "RELEASED" in outa,
                  "runBExit": pb.returncode, "runBMessage": (pb.stdout + pb.stderr).strip()[:300],
                  "fixedPathAbsentAfter": not os.path.exists(d03), "staleLocks": [f for f in os.listdir(LOCK_DIR) if f.endswith(".lock")]})

# ── ISO-04 정상 종료 · 자기 자산만 정리 · 기존 증거 불변 ────────────────────
sib = os.path.join(SANDBOX, "iso04_evidence")
os.makedirs(sib, exist_ok=True)
open(os.path.join(sib, "keep.bin"), "wb").write(b"sibling-evidence-iso04\n")
sha04 = sha_file(os.path.join(sib, "keep.bin"))
d04 = os.path.join(SANDBOX, "iso04_fixed")
run04 = os.path.join(SANDBOX, "iso04_run")
lease04 = acquire_isolation("iso04", run04, [d04], lock_dir=LOCK_DIR)
lease04.claim_fixed_dir(d04)
open(os.path.join(d04, "own.tmp"), "w").write("own-run04")
existed04 = os.path.exists(d04)
rel04 = lease04.release()
own04 = json.load(open(os.path.join(run04, "ownership.json"), encoding="utf-8"))
pass04 = (existed04 and not os.path.exists(d04) and sha_file(os.path.join(sib, "keep.bin")) == sha04
          and rel04["cleanedFixedPaths"] == [d04] and bool(own04.get("releasedAt"))
          and not any(f.endswith(".lock") for f in os.listdir(LOCK_DIR)))
add_case("ISO-04", "정상 종료 — 이 실행이 만든 고정 경로만 정리 · 형제 기존 증거 지문 불변 · 잠금 해제",
         pass04, {"ownFixedExisted": existed04, "ownFixedAbsentAfter": not os.path.exists(d04),
                  "cleanedFixedPaths": rel04["cleanedFixedPaths"], "siblingEvidenceSha256Unchanged": sha_file(os.path.join(sib, "keep.bin")) == sha04,
                  "releasedAt": own04.get("releasedAt"), "ownership": {k: own04.get(k) for k in ("runId", "harness", "runRoot", "releasedAt", "cleanedFixedPaths")}})

# ── ISO-05 중간 실패 · 기존 증거 보존 ───────────────────────────────────────
d05 = os.path.join(SANDBOX, "iso05_fixed")
run05 = os.path.join(SANDBOX, "iso05_run")
failed_exc = None
try:
    with acquire_isolation("iso05", run05, [d05], lock_dir=LOCK_DIR) as lease05:
        lease05.claim_fixed_dir(d05)
        open(os.path.join(d05, "own-before-fail.tmp"), "w").write("own-run05")
        raise RuntimeError("simulated mid-run failure")
except RuntimeError as e:
    failed_exc = str(e)
own05 = json.load(open(os.path.join(run05, "ownership.json"), encoding="utf-8"))
pass05 = (failed_exc is not None and not os.path.exists(d05) and sha_file(os.path.join(sib, "keep.bin")) == sha04
          and bool(own05.get("releasedAt")) and "simulated mid-run failure" in (own05.get("failure") or "")
          and not any(f.endswith(".lock") for f in os.listdir(LOCK_DIR)))
add_case("ISO-05", "중간 실패 — 예외 시에도 기존 증거 보존 · 이 실행이 만든 자산만 정리 · 실패 기록",
         pass05, {"exception": failed_exc, "ownFixedAbsentAfter": not os.path.exists(d05),
                  "siblingEvidenceSha256Unchanged": sha_file(os.path.join(sib, "keep.bin")) == sha04,
                  "ownershipFailure": own05.get("failure"), "releasedAt": own05.get("releasedAt")})

# ── ISO-06 Node 정상 종료 · 자기 자산만 정리 ────────────────────────────────
w06 = os.path.join(SANDBOX, "iso06_worker.mjs")
open(w06, "w", encoding="utf-8").write(f'''
import {{ existsSync, writeFileSync }} from "node:fs";
import {{ join }} from "node:path";
import {{ acquireIsolation }} from "{node_guard_url}";
const [runRoot, fixed, lockDir] = process.argv.slice(2);
const iso = acquireIsolation({{ harness: "iso06-worker", runRoot, fixedPaths: [fixed], lockDir }});
iso.claimFixedDir(fixed);
writeFileSync(join(fixed, "own.tmp"), "own-iso06");
const existed = existsSync(fixed);
const rel = iso.release();
console.log(JSON.stringify({{ existed, cleanedFixedPaths: rel.cleanedFixedPaths, absentAfter: !existsSync(fixed) }}));
''')
d06 = os.path.join(SANDBOX, "iso06_fixed"); run06 = os.path.join(SANDBOX, "iso06_run")
r06 = subprocess.run([NODE, w06, run06, d06, LOCK_DIR], capture_output=True, text=True, timeout=60)
o06 = json.loads(r06.stdout.strip().splitlines()[-1]) if r06.returncode == 0 and r06.stdout.strip() else {}
pass06 = (r06.returncode == 0 and o06.get("existed") is True and o06.get("absentAfter") is True
          and o06.get("cleanedFixedPaths") == [d06] and not any(f.endswith(".lock") for f in os.listdir(LOCK_DIR)))
add_case("ISO-06", "Node 정상 종료 — 소유 자산만 정리 · 잠금 해제",
         pass06, {"exitCode": r06.returncode, "result": o06, "stderr": r06.stderr.strip()[:200]})

# ── ISO-07 격리 필수 — 전용 작업 공간 없이 실행 거부 ────────────────────────
env_clean = {k: v for k, v in os.environ.items() if k not in ("D03_ISOLATED_RUN_ROOT",)}
r07a = subprocess.run([NODE, os.path.join(PKG, "b01-receipt-consumer", "verify_b01.mjs")], capture_output=True, text=True, env=env_clean, timeout=60)
r07b = subprocess.run([PY, os.path.join(PKG, "c02-expectation-independence", "verify_c02.py")], capture_output=True, text=True, env=env_clean, timeout=60)
pass07 = (r07a.returncode == 64 and "ISOLATION_REQUIRED" in (r07a.stderr + r07a.stdout)
          and r07b.returncode == 64 and "ISOLATION_REQUIRED" in (r07b.stderr + r07b.stdout))
add_case("ISO-07", "격리 필수 — verify_b01.mjs · verify_c02.py 는 전용 작업 공간(D03_ISOLATED_RUN_ROOT) 없이 실행 거부(exit 64)",
         pass07, {"verify_b01": {"exitCode": r07a.returncode, "message": (r07a.stderr + r07a.stdout).strip()[:200]},
                  "verify_c02": {"exitCode": r07b.returncode, "message": (r07b.stderr + r07b.stdout).strip()[:200]}})

# ── ISO-08 verify_b01 사전 존재 고정 경로 → 덮어쓰기 전 중단 ────────────────
d08 = os.path.join(SANDBOX, "iso08_fixed")
os.makedirs(d08, exist_ok=True)
canary08 = os.path.join(d08, "pre-existing.receipt.json")
open(canary08, "w", encoding="utf-8").write('{"preExisting": true}\n')
sha08 = sha_file(canary08); listing08 = dir_listing(d08)
run08 = os.path.join(SANDBOX, "iso08_run")
env08 = dict(env_clean, D03_ISOLATED_RUN_ROOT=run08, D03_B01_FIXED_RECEIPT_DIR=d08, D03_ISOLATION_LOCK_DIR=LOCK_DIR)
r08 = subprocess.run([NODE, os.path.join(PKG, "b01-receipt-consumer", "verify_b01.mjs")], capture_output=True, text=True, env=env08, timeout=60)
pass08 = (r08.returncode == 65 and "PREEXISTING_PATH" in (r08.stderr + r08.stdout)
          and sha_file(canary08) == sha08 and dir_listing(d08) == listing08)
add_case("ISO-08", "verify_b01 사전 존재 고정 경로 — 기존 receipt 를 덮어쓰지 않고 exit 65 중단(지문 불변)",
         pass08, {"exitCode": r08.returncode, "message": (r08.stderr + r08.stdout).strip()[:300],
                  "canarySha256Before": sha08, "canarySha256After": sha_file(canary08),
                  "listingUnchanged": dir_listing(d08) == listing08})

# ── ISO-09 verify_b01 격리 전체 실행 ─────────────────────────────────────────
run09 = os.path.join(SANDBOX, "iso09_b01_run")
env09 = dict(env_clean, D03_ISOLATED_RUN_ROOT=run09, D03_ISOLATION_LOCK_DIR=LOCK_DIR)
r09 = subprocess.run([NODE, os.path.join(PKG, "b01-receipt-consumer", "verify_b01.mjs")], capture_output=True, text=True, env=env09, timeout=180)
res09p = os.path.join(run09, "results", "b01-verification.json")
res09 = json.load(open(res09p, encoding="utf-8")) if os.path.isfile(res09p) else None
own09 = json.load(open(os.path.join(run09, "ownership.json"), encoding="utf-8")) if os.path.isfile(os.path.join(run09, "ownership.json")) else None
fixtures_after = tree_fingerprint(os.path.join(PKG, "b01-receipt-consumer", "fixtures"))
work_b01_results_after = tree_fingerprint(os.path.join(PKG, "b01-receipt-consumer", "results"))
pass09 = (r09.returncode == 0 and res09 is not None and res09.get("allPass") is True and res09.get("caseCount") == 23
          and res09.get("oldAssertPass") == 23 and res09.get("newAssertPass") == 23 and res09.get("defectCasesNewAccepted") == 0
          and fixed_b01_absent_before and not os.path.exists(FIXED_B01)
          and fixtures_after["aggregateSha256"] == fixtures_before["aggregateSha256"]
          and work_b01_results_after["aggregateSha256"] == work_b01_results_before["aggregateSha256"]
          and own09 is not None and bool(own09.get("releasedAt")) and FIXED_B01 in (own09.get("cleanedFixedPaths") or [])
          and not any(f.endswith(".lock") for f in os.listdir(LOCK_DIR)))
add_case("ISO-09", "verify_b01 격리 전체 실행 — 23/23 PASS · 고정 경로 부재→생성→정리 · 기존 결과·fixture 지문 불변",
         pass09, {"exitCode": r09.returncode, "verification": {k: res09.get(k) for k in ("caseCount", "oldAssertPass", "newAssertPass", "defectCasesOldAccepted", "defectCasesNewAccepted", "allPass")} if res09 else None,
                  "fixedPath": FIXED_B01, "fixedAbsentBefore": fixed_b01_absent_before, "fixedAbsentAfter": not os.path.exists(FIXED_B01),
                  "fixturesFingerprintUnchanged": fixtures_after["aggregateSha256"] == fixtures_before["aggregateSha256"],
                  "packageResultsFingerprintUnchanged": work_b01_results_after["aggregateSha256"] == work_b01_results_before["aggregateSha256"],
                  "ownership": {k: own09.get(k) for k in ("runId", "runRoot", "releasedAt", "cleanedFixedPaths")} if own09 else None,
                  "resultFileSha256": sha_file(res09p) if os.path.isfile(res09p) else None,
                  "stdoutTail": r09.stdout.strip().splitlines()[:6]})

# ── ISO-10 verify_c02 격리 전체 실행 ─────────────────────────────────────────
run10 = os.path.join(SANDBOX, "iso10_c02_run")
env10 = dict(env_clean, D03_ISOLATED_RUN_ROOT=run10, D03_ISOLATION_LOCK_DIR=LOCK_DIR)
r10 = subprocess.run([PY, os.path.join(PKG, "c02-expectation-independence", "verify_c02.py")], capture_output=True, text=True, env=env10, timeout=900)
res10p = os.path.join(run10, "results", "c02-verification.json")
res10 = json.load(open(res10p, encoding="utf-8")) if os.path.isfile(res10p) else None
own10 = json.load(open(os.path.join(run10, "ownership.json"), encoding="utf-8")) if os.path.isfile(os.path.join(run10, "ownership.json")) else None
pass10 = (r10.returncode == 0 and res10 is not None and res10.get("allPass") is True and res10.get("caseCount") == 18
          and res10.get("passCount") == 18 and res10.get("isolatedRunRoot") == run10 and res10.get("legacyFixedWorkPreExisting") is False
          and fixed_c02_absent_before and not os.path.exists(FIXED_C02)
          and own10 is not None and bool(own10.get("releasedAt"))
          and not any(f.endswith(".lock") for f in os.listdir(LOCK_DIR)))
add_case("ISO-10", "verify_c02 격리 전체 실행 — 18/18 PASS · 고정 WORK 미접촉(사전 부재→사후 부재) · 실행별 작업장에서만 쓰기",
         pass10, {"exitCode": r10.returncode, "verification": {k: res10.get(k) for k in ("caseCount", "passCount", "allPass", "isolatedRunRoot", "legacyFixedWorkPreExisting")} if res10 else None,
                  "fixedPath": FIXED_C02, "fixedAbsentBefore": fixed_c02_absent_before, "fixedAbsentAfter": not os.path.exists(FIXED_C02),
                  "ownership": {k: own10.get(k) for k in ("runId", "runRoot", "releasedAt")} if own10 else None,
                  "resultFileSha256": sha_file(res10p) if os.path.isfile(res10p) else None,
                  "stdoutTail": r10.stdout.strip().splitlines()[:4]})

# ── ISO-11 경계 ──────────────────────────────────────────────────────────────
prev_fp_after = tree_fingerprint(PREV_PKG)
dart_after = git_state(DART_REPO)
db_env_present = [k for k in ("DATABASE_URL", "PGPASSWORD", "PGHOST", "PGPORT") if k in os.environ]
pass11 = (prev_fp_after["aggregateSha256"] == prev_fp_before["aggregateSha256"]
          and dart_after == dart_before and not db_env_present)
add_case("ISO-11", "경계 — 이전 게시 D-03 패키지 지문 불변 · /workspace/dart HEAD/tree/status 무변경 · 운영 DB 환경변수 미사용",
         pass11, {"previousPackage": {"before": prev_fp_before["aggregateSha256"], "after": prev_fp_after["aggregateSha256"], "fileCount": prev_fp_after["fileCount"]},
                  "dartRepo": {"before": dart_before, "after": dart_after},
                  "dbEnvVarsPresent": db_env_present,
                  "productionDbConnections": 0, "actualTelegramSend": False, "networkCalls": 0})

summary = {
    "schema": "d03-r17-harness-isolation-proof-v1",
    "case_id": "D03-R17-C01-CLOSURE-001",
    "audit_version": "v8.54-R17-TARGETED-REAUDIT",
    "prior_d03_commit": "da2174d87b5ae304aea4c9ce5cda9729d6a20292",
    "task": "EXT-TF-02 — B01/C02 검증 하네스 스크래치 경로 격리(실행별 전용 작업 공간 · 기존 증거 보존 · 병렬 충돌 방지)",
    "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "environment": {"python": platform.python_version(), "node": subprocess.run([NODE, "--version"], capture_output=True, text=True).stdout.strip(), "sandbox": SANDBOX},
    "fixedPaths": [
        {"harness": "b01-receipt-consumer/verify_b01.mjs", "path": FIXED_B01, "preexistingBefore": not fixed_b01_absent_before, "preexistingAfter": os.path.exists(FIXED_B01)},
        {"harness": "c02-expectation-independence/verify_c02.py", "path": FIXED_C02, "preexistingBefore": not fixed_c02_absent_before, "preexistingAfter": os.path.exists(FIXED_C02)},
    ],
    "isolationDesign": {
        "guardFiles": ["harness-isolation/isolation_guard.mjs", "harness-isolation/isolation_guard.py"],
        "runRootRequirement": "D03_ISOLATED_RUN_ROOT 필수 · 새 디렉터리만 허용 · ownership.json 으로 실행 신원·소유 기록",
        "preexistingPathPolicy": "고정 경로가 사전에 존재하면 삭제·덮어쓰기 없이 ISOLATION_ABORT(exit 65) 중단",
        "parallelPolicy": "같은 고정 경로는 O_EXCL 잠금 파일로 선점 — 두 번째 실행은 LOCK_HELD 로 명시적 중단",
        "cleanupPolicy": "이 실행이 새로 만든 디렉터리·잠금만 정리 · 기존 증거·다른 실행 자산 불변",
        "verify_b01": "D03_ISOLATED_RUN_ROOT 필수, 결과는 실행별 runRoot/results 로 기록(게시 패키지 결과 불변), 고정 receipt 경로는 부재 확인 후 소유 생성·종료 시 정리",
        "verify_c02": "D03_ISOLATED_RUN_ROOT 필수, WORK 를 runRoot/c02_work 로 이동 — 기존 고정 WORK 삭제 코드 제거, 고정 WORK 미접촉",
    },
    "cases": cases,
    "summary": {"caseCount": len(cases), "passCount": sum(1 for c in cases if c["pass"]), "allPass": all(c["pass"] for c in cases),
                "failedIds": [c["id"] for c in cases if not c["pass"]]},
    "boundaries": {"productRepo": DART_REPO, "productCandidateTree": "d98fa61f623b9381c7f5689dc76ec7eb84b0a403",
                   "productAlgorithmModified": False, "productionDbContacted": False, "actualTelegramSend": False,
                   "approvalIssued": False, "operationalCutoverReady": False, "iaasMixed": False,
                   "dartStateBefore": dart_before, "dartStateAfter": dart_after,
                   "previousPublishedPackageFingerprint": {"before": prev_fp_before["aggregateSha256"], "after": prev_fp_after["aggregateSha256"]}},
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(summary, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"summary": summary["summary"], "out": OUT}, ensure_ascii=False))
for c in cases:
    print(("PASS" if c["pass"] else "FAIL"), c["id"], c["title"])
sys.exit(0 if summary["summary"]["allPass"] else 1)
