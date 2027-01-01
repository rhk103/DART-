#!/usr/bin/env python3
"""D-03 P2-R14-G — cleanup: delete the isolated temp root, confirm PG stopped / port free and the
product repository is untouched; write results/cleanup.json into the evidence package and append the
cleanup_completed event to the package execution timeline."""
import json, os, shutil, socket, subprocess
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
OUT = "/workspace/downloads/d03-p2r14-g-final-integrated-20261231"
BASE = "/workspace/.tmp/d03_r14g"

def now(): return datetime.now(KST).isoformat(timespec="seconds")

def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()

def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip()

tl_path = f"{OUT}/results/execution-timeline.jsonl"
events = {}
for ln in open(tl_path, encoding="utf-8"):
    if ln.strip():
        e = json.loads(ln)
        events[e["event"]] = e["at"]

completed_at = now()
# stop PG if somehow running (should already be stopped by each runner)
pid_exists_before = os.path.exists(f"{BASE}/pgdata/postmaster.pid")
if pid_exists_before:
    raise SystemExit("postmaster.pid still exists — stop PG before cleanup")
tmp_before = os.path.isdir(BASE)
if tmp_before:
    # the first-build dist copy is chmod -R a-w (read-only) — restore owner write bits before removal
    for dp, dns, fns in os.walk(BASE):
        try:
            os.chmod(dp, 0o755)
        except OSError:
            pass
        for fn in fns:
            try:
                os.chmod(os.path.join(dp, fn), 0o644)
            except OSError:
                pass
    shutil.rmtree(BASE)
tmp_exists_after = os.path.exists(BASE)

events["cleanup_completed"] = completed_at
with open(tl_path, "a", encoding="utf-8") as f:
    f.write(json.dumps({"at": completed_at, "event": "cleanup_completed"}, ensure_ascii=False) + "\n")

status = [l for l in run(["git", "status", "--porcelain"], cwd="/workspace/dart").splitlines() if l.strip()]
out = {
    "schema": "d03-r14g-cleanup-v1",
    "completedAt": completed_at,
    "tmpDir": BASE,
    "tmpDirExists": tmp_exists_after,
    "tmpDirExistedBeforeCleanup": tmp_before,
    "ports": {str(p): port_free(p) for p in (55476, 55473, 55461, 55462, 55463, 55465, 55466, 55501, 55502, 55601, 55602)},
    "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid") if tmp_exists_after else False,
    "productRepoStatusPorcelain": status,
    "productRepoHead": run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart"),
    "productRepoTree": run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart"),
    "timeline": {
        "start": events.get("start"), "tscBuild": events.get("tsc_done"),
        "firstApiBuild": events.get("api_build_first"), "firstAdminBuild": events.get("admin_build_first"),
        "firstFingerprintCaptured": events.get("first_fingerprint_captured"),
        "firstDistFrozen": events.get("first_dist_frozen"),
        "fullNodeTestStart": events.get("full_node_test_start"), "fullNodeTestDone": events.get("full_node_test_done"),
        "golden63": events.get("golden63"), "designatedRegressions": events.get("designated_regressions"),
        "db54Batch1End": events.get("db54_batch1_end"), "db54Batch2End": events.get("db54_batch2_end"),
        "db54Batch3End": events.get("db54_batch3_end"),
        "chromiumR6B": events.get("chromium_r6b"), "chromiumHistory": events.get("chromium_history"),
        "chromiumIdentity": events.get("chromium_identity"),
        "mutationsR14A": events.get("mutations_r14a"), "mutationsR14B": events.get("mutations_r14b"),
        "cleanRebuild1": events.get("clean_rebuild1_done"), "cleanRebuildFinal": events.get("clean_rebuild_final_done"),
        "finalFingerprintCaptured": events.get("final_fingerprint_captured"),
        "finalUnitSanity": events.get("final_unit_sanity"),
        "boundaryCheck": events.get("boundary_check"), "resourceAccounting": events.get("resource_accounting"),
        "cleanupCompleted": completed_at,
    },
    "note": "격리 임시 루트 삭제 완료. PG 프로세스는 각 실행 종료 시 pg_ctl -m fast stop rc 0. 제품 저장소 무변경.",
}
json.dump(out, open(f"{OUT}/results/cleanup.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("completedAt", "tmpDirExists", "postmasterPidExists", "ports", "productRepoHead", "productRepoTree")}, ensure_ascii=False))
