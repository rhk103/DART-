#!/usr/bin/env python3
"""D-03 P2-R7-C 신규 변이 시험 — 롤백 가드(6) + 이력 귀속 모듈(8) = 14건. 전건 KILLED + 원복 확인."""
import hashlib, json, os, re, subprocess, sys, time
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r11g"
SCRIPTS = f"{BASE}/scripts"
RES = f"{BASE}/results"
NODE = "/workspace/.tools/node22/bin/node"
GUARD = f"{SCRIPTS}/rollback_guard.mjs"
LIB = f"{BASE}/dart/artifacts/api-server/src/lib/correction-history-snapshot.ts"
API_DIR = f"{BASE}/dart/artifacts/api-server"
HT_TEST = "test/d03-r7c-history-attribution.test.mjs"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

GUARD_MUTS = [
    ("MUT-R7C-01", "EXT-R6-13/RB-05", "백업 O_EXCL 보호 제거(기존 백업 덮어쓰기 허용)",
     [("fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL", "fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_TRUNC")]),
    ("MUT-R7C-02", "EXT-R6-13/RB-04", "백업 재읽기·바이트·sha·행 검증 건너뜀",
     [("    // 재읽기 검증 — 바이트 동일성 · sha256 · 행 전수 일치\n",
       "    return { bytes: bytes.length, sha256, dirFsync, readBackVerified: true, readBackBytes: bytes.length, readBackSha256: sha256 };\n    // 재읽기 검증 — 바이트 동일성 · sha256 · 행 전수 일치\n")]),
    ("MUT-R7C-03", "EXT-R6-14/RB-09·RB-10", "이력 테이블 EXCLUSIVE 쓰기 통제 락 제거",
     [("await client.query(`LOCK TABLE ${TABLE} IN EXCLUSIVE MODE`);", "/* mutation: write gate removed */")]),
    ("MUT-R7C-04", "EXT-R6-14/RB-13", "복원 시 대상 환경·DB 신원 대조 제거",
     [("if (identityMismatches.length > 0) {", "if (false && identityMismatches.length > 0) {")]),
    ("MUT-R7C-05", "EXT-R6-14/RB-11·RB-14·RB-16", "복원 precondition·사후 검증 제거(부분 복원 커밋 허용)",
     [("if (bad.length > 0) {", "if (false && bad.length > 0) {"),
      ("if (verifyFailures.length > 0) {", "if (false && verifyFailures.length > 0) {")]),
    ("MUT-R7C-06", "EXT-R6-14/RB-14", "복원 시 행 접수번호 불일치 사전 차단 제거",
     [('        if (dbRow.receiptNo !== row.receiptNo) { states.push({ row, state: "receipt_mismatch", dbReceiptNo: dbRow.receiptNo }); continue; }\n', "")]),
]

LIB_MUTS = [
    ("MUT-R7C-07", "EXT-R6-12/HT-03", "귀속: 범위 접수번호 불일치 검사 무력화",
     [("if (context.scopeReceiptNo !== null && receipt !== context.scopeReceiptNo) {",
       "if (false && context.scopeReceiptNo !== null && receipt !== context.scopeReceiptNo) {")]),
    ("MUT-R7C-08", "EXT-R6-12/HT-04", "귀속: scopeComplete 대상 이력 부재 검사 무력화",
     [('if (context.scopeComplete) return { status: "unverified", issue: "RESTORE_TARGET_MISSING" };',
       'if (false && context.scopeComplete) return { status: "unverified", issue: "RESTORE_TARGET_MISSING" };')]),
    ("MUT-R7C-09", "EXT-R6-12/HT-05", "귀속: RESTORE 대상 다른 접수번호(외부 공시) 검사 무력화",
     [("if (targetReceipt !== null && targetReceipt !== receipt) {",
       "if (false && targetReceipt !== null && targetReceipt !== receipt) {")]),
    ("MUT-R7C-10", "EXT-R6-12/HT-06", "귀속: RESTORE 대상 원천 불일치 검사 무력화",
     [("if (targetDecoded.source !== decoded.source) {",
       "if (false && targetDecoded.source !== decoded.source) {")]),
    ("MUT-R7C-11", "EXT-R6-12/HT-03", "귀속: 기대 공시 id 불일치 검사 무력화",
     [("if (context.expectedDisclosureId !== null && disclosureId !== null && disclosureId !== context.expectedDisclosureId) {",
       "if (false && context.expectedDisclosureId !== null && disclosureId !== null && disclosureId !== context.expectedDisclosureId) {")]),
    ("MUT-R7C-12", "EXT-R6-12/HT-07", "귀속: 행 id 부재 시 검증 불가 대신 verified 로 통과",
     [('if (rowId === null) return { status: "unverified", issue: "ROW_IDENTITY_ABSENT" };',
       "if (rowId === null) return ATTRIBUTION_VERIFIED;")]),
    ("MUT-R7C-13", "EXT-R6-12/HT-03·04·05·06", "귀속: describe 의 귀속 실패 격리(override) 제거",
     [('if (attribution.status === "unverified") {', 'if (false && attribution.status === "unverified") {')]),
    ("MUT-R7C-14", "EXT-R6-12/HT-06", "귀속: RESTORE 대상이 직접 스냅샷인지 검사 무력화",
     [('if (targetDecoded.kind !== "direct") {', 'if (false && targetDecoded.kind !== "direct") {')]),
]

def apply_mutation(path, pairs):
    text = open(path, encoding="utf-8").read()
    for find, repl in pairs:
        n = text.count(find)
        if n != 1:
            raise RuntimeError(f"anchor not unique ({n}) in {path}: {find[:70]!r}")
        text = text.replace(find, repl)
    open(path, "w", encoding="utf-8").write(text)

def run(cmd, env=None, timeout=260, cwd=None):
    e = dict(os.environ); e.update(env or {})
    r = subprocess.run(cmd, env=e, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    return r.returncode, (r.stdout or "") + (r.stderr or "")

def run_guard_mutation(mid, pairs):
    before_sha = sha256(GUARD)
    apply_mutation(GUARD, pairs)
    tag = f"mut-{mid}"
    out_dir = f"{RES}/{tag}"
    if os.path.isdir(out_dir):
        subprocess.run(["rm", "-rf", out_dir])
    rc, out = run(["python3", f"{SCRIPTS}/r7c_iso_runner.py", "script", "--tag", tag, "--file", "r7c_rb_verify.mjs", "--timeout", "240"],
                  env={"R7C_GUARD": GUARD, "R7C_PHASE": "post"})
    result_file = f"{out_dir}/r7c-rb-post.json"
    detail = {"runnerRc": rc}
    killed = False
    if os.path.exists(result_file):
        data = json.load(open(result_file))
        s = data.get("summary", {})
        detail["summary"] = s
        detail["failed"] = s.get("failed", [])
        detail["failedCheckNames"] = [c["id"] + " " + c["name"] for c in data.get("checks", []) if not c.get("pass")][:4]
        killed = s.get("fail", 0) > 0
    else:
        detail["outputTail"] = out[-400:]
    open(f"{out_dir}/mutation-output.log", "w").write(out)
    # 원복
    orig = open(f"{BASE}/guard-original.mjs", encoding="utf-8").read()
    open(GUARD, "w", encoding="utf-8").write(orig)
    after_sha = sha256(GUARD)
    detail["restoredShaMatches"] = (before_sha == after_sha)
    return killed, detail

def run_lib_mutation(mid, pairs):
    before_sha = sha256(LIB)
    apply_mutation(LIB, pairs)
    out_dir = f"{RES}/mut-{mid}"
    os.makedirs(out_dir, exist_ok=True)
    rc_b, out_b = run([NODE, "./build.mjs"], cwd=API_DIR, timeout=120)
    rc_t, out_t = run([NODE, "--test", HT_TEST], cwd=API_DIR, timeout=120)
    m = re.search(r"^# tests (\d+)\n# pass (\d+)\n# fail (\d+)", out_t, re.M)
    fails = [l for l in out_t.splitlines() if l.startswith("not ok ")]
    killed = rc_b == 0 and rc_t != 0 and (m is None or int(m.group(3)) > 0)
    detail = {"buildRc": rc_b, "testRc": rc_t,
              "tap": {"tests": int(m.group(1)), "pass": int(m.group(2)), "fail": int(m.group(3))} if m else None,
              "notOk": [x[:160] for x in fails[:6]]}
    open(f"{out_dir}/mutation-output.log", "w").write(out_t[-8000:])
    # 원복 + 재빌드 + 기준시험 재확인
    orig = open(f"{BASE}/lib-original.ts", encoding="utf-8").read()
    open(LIB, "w", encoding="utf-8").write(orig)
    after_sha = sha256(LIB)
    rc_b2, _ = run([NODE, "./build.mjs"], cwd=API_DIR, timeout=120)
    rc_t2, out_t2 = run([NODE, "--test", HT_TEST], cwd=API_DIR, timeout=120)
    detail["restoredShaMatches"] = (before_sha == after_sha)
    detail["restoredRebuildRc"] = rc_b2
    detail["restoredTestRc"] = rc_t2
    return killed, detail

def main():
    stamp = datetime.now(KST).isoformat(timespec="seconds")
    guard_orig = open(GUARD, encoding="utf-8").read()
    lib_orig = open(LIB, encoding="utf-8").read()
    open(f"{BASE}/guard-original.mjs", "w", encoding="utf-8").write(guard_orig)
    open(f"{BASE}/lib-original.ts", "w", encoding="utf-8").write(lib_orig)
    base_guard_sha = sha256(GUARD)
    base_lib_sha = sha256(LIB)
    results = {"startedAt": stamp, "base": {"guardSha256": base_guard_sha, "libSha256": base_lib_sha}, "mutations": []}
    for mid, ext, desc, pairs in GUARD_MUTS:
        t0 = time.time()
        killed, detail = run_guard_mutation(mid, pairs)
        rec = {"id": mid, "target": "scripts/rollback_guard.mjs", "ext": ext, "mutation": desc,
               "verdict": "KILLED" if killed else "SURVIVED", "sec": round(time.time() - t0, 1), **detail}
        results["mutations"].append(rec)
        print(rec["verdict"], mid, desc, detail.get("failed") or detail.get("tap"), flush=True)
    for mid, ext, desc, pairs in LIB_MUTS:
        t0 = time.time()
        killed, detail = run_lib_mutation(mid, pairs)
        rec = {"id": mid, "target": "artifacts/api-server/src/lib/correction-history-snapshot.ts", "ext": ext, "mutation": desc,
               "verdict": "KILLED" if killed else "SURVIVED", "sec": round(time.time() - t0, 1), **detail}
        results["mutations"].append(rec)
        print(rec["verdict"], mid, desc, detail.get("tap"), flush=True)
    results["finishedAt"] = datetime.now(KST).isoformat(timespec="seconds")
    results["final"] = {"guardSha256": sha256(GUARD), "libSha256": sha256(LIB),
                        "allRestored": sha256(GUARD) == base_guard_sha and sha256(LIB) == base_lib_sha}
    results["summary"] = {"total": len(results["mutations"]),
                          "killed": sum(1 for m in results["mutations"] if m["verdict"] == "KILLED"),
                          "survived": sum(1 for m in results["mutations"] if m["verdict"] == "SURVIVED"),
                          "allRestored": results["final"]["allRestored"]}
    os.makedirs(RES, exist_ok=True)
    json.dump(results, open(f"{RES}/mutations-r7c.json", "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps(results["summary"], ensure_ascii=False))
    sys.exit(0 if results["summary"]["survived"] == 0 and results["summary"]["allRestored"] else 1)

if __name__ == "__main__":
    main()
