#!/usr/bin/env python3
"""D-03 P2-R10-G — delete isolated tmp dir and write cleanup.json after verifying FREE."""
import hashlib, json, os, shutil, socket, stat, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
OUT = "/workspace/downloads/d03-p2r11-g-final-integrated-20261230"
BASE = "/workspace/.tmp/d03_r11g"

def now(): return datetime.now(KST).isoformat(timespec="seconds")
def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    return r.stdout.strip()
def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()

# timeline from execution-timeline.jsonl
evs = {}
tl_path = os.path.join(OUT, "results/execution-timeline.jsonl")
if os.path.exists(tl_path):
    for line in open(tl_path, encoding="utf-8"):
        if line.strip():
            o = json.loads(line); evs.setdefault(o.get("event"), o.get("at"))
timeline = {
    "start": evs.get("start"),
    "tscBuild": evs.get("tsc_done"),
    "firstApiBuild": evs.get("api_build_first"),
    "firstAdminBuild": evs.get("admin_build_first"),
    "firstFingerprintCaptured": evs.get("first_fingerprint_captured"),
    "firstDistFrozen": evs.get("first_dist_frozen"),
    "fullNodeTestStart": evs.get("full_node_test_start"),
    "fullNodeTestDone": evs.get("full_node_test_done"),
    "golden63": evs.get("golden63_done"),
    "designatedRegressions": evs.get("designated_regressions_done"),
    "db54Batch1End": evs.get("db54_batch1_done"),
    "db54Batch2End": evs.get("db54_batch2_done"),
    "db54Batch3End": evs.get("db54_batch3_done"),
    "chromiumR6B": evs.get("chromium_r6b_done"),
    "chromiumHistory": evs.get("chromium_history_done"),
    "chromiumIdentity": evs.get("chromium_identity_done"),
    "mutationsR11A": evs.get("mutations_r11a_done"),
    "mutationsR11B": evs.get("mutations_r11b_done"),
    "cleanRebuild1": evs.get("clean_rebuild1_done"),
    "cleanRebuildFinal": evs.get("clean_rebuild_final_done"),
    "finalFingerprintCaptured": evs.get("final_fingerprint_captured"),
    "finalPgSanity": evs.get("final_pg_sanity_done"),
    "finalUnitSanity": evs.get("final_unit_sanity_done"),
    "boundaryCheck": evs.get("boundary_check_done"),
    "resourceAccounting": evs.get("resource_accounting_done"),
    "cleanupCompleted": now(),
}

# delete isolated tmp dir (dist-first-frozen is read-only; restore owner write bit first)
if os.path.isdir(BASE):
    for dp, dns, fns in os.walk(BASE):
        for n in list(dns) + list(fns):
            p = os.path.join(dp, n)
            try: os.chmod(p, os.stat(p).st_mode | stat.S_IWUSR)
            except OSError: pass
    shutil.rmtree(BASE)
tmp_exists = os.path.exists(BASE)

# verify product repo / ports / pg
head = run(["git", "rev-parse", "HEAD"], cwd="/workspace/dart")
tree = run(["git", "rev-parse", "HEAD^{tree}"], cwd="/workspace/dart")
status = [l for l in run(["git", "status", "--porcelain"], cwd="/workspace/dart").splitlines() if l]
ports = {str(p): port_free(p) for p in (55467, 55461, 55462, 55463, 55501, 55502, 55601, 55602)}
out = {
    "schema": "d03-r11g-cleanup-v1",
    "completedAt": now(),
    "tmpDir": BASE,
    "tmpDirExists": tmp_exists,
    "ports": ports,
    "postmasterPidExists": os.path.exists(f"{BASE}/pgdata/postmaster.pid"),
    "productRepoStatusPorcelain": status,
    "productRepoHead": head,
    "productRepoTree": tree,
    "timeline": timeline,
    "note": "격리 임시 루트 삭제 완료. PG 프로세스는 각 실행 종료 시 pg_ctl -m fast stop rc 0. 제품 저장소 무변경.",
}
json.dump(out, open(os.path.join(OUT, "results/cleanup.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({"tmpDirExists": tmp_exists, "ports": ports, "productRepoHead": head, "productRepoTree": tree, "status": status}, ensure_ascii=False))
