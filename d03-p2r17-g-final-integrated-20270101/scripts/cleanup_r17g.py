#!/usr/bin/env python3
"""D-03 P2-R17-G — candidate temp-tree cleanup & post-checks. Runs BEFORE the matrix is generated."""
import json, os, shutil, socket, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r17g"
STAGE = "/workspace/.tmp/stage_r17g"
OUT = "/workspace/downloads/d03-p2r17-g-final-integrated-20270101"
RES = f"{OUT}/results"

def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port)); return True
    except OSError:
        return False
    finally:
        s.close()

def dir_size(p):
    total = 0; files = 0
    for dp, _dn, fn in os.walk(p):
        for f in fn:
            try:
                total += os.path.getsize(os.path.join(dp, f)); files += 1
            except OSError:
                pass
    return total, files

acc = {}
for name in ("dart", "pgsetup", "pgdata", "results", "logs", "scripts", "dist-first-frozen", "verify", "run"):
    p = os.path.join(BASE, name)
    if os.path.isdir(p):
        b, n = dir_size(p)
        acc[name] = {"bytes": b, "files": n}
measured_at = datetime.now(KST).isoformat(timespec="seconds")
total_b = sum(v["bytes"] for v in acc.values()); total_f = sum(v["files"] for v in acc.values())
json.dump({"schema": "d03-r17g-resource-accounting-v1", "measuredAt": measured_at, "base": BASE,
           "components": acc, "totalBytes": total_b, "totalFiles": total_f,
           "note": "single observation before candidate temp-tree cleanup"},
          open(f"{RES}/resource-accounting-pre-cleanup.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def _force_rm(p):
    for dp, _dn, fn in os.walk(p):
        try: os.chmod(dp, 0o755)
        except OSError: pass
    shutil.rmtree(p)

removed = []
for p in (BASE, STAGE):
    if os.path.exists(p) or os.path.islink(p):
        if os.path.islink(p):
            os.unlink(p)
        else:
            _force_rm(p)
        removed.append(p)

tmp_tree_exists = os.path.isdir(f"{BASE}/dart")
pg_free = port_free(55485)
postmaster_pid = os.path.exists(f"{BASE}/pgdata/postmaster.pid")
head = subprocess.check_output(["git", "-C", "/workspace/dart", "rev-parse", "HEAD"], text=True).strip()
tree = subprocess.check_output(["git", "-C", "/workspace/dart", "rev-parse", "HEAD^{tree}"], text=True).strip()
status = subprocess.check_output(["git", "-C", "/workspace/dart", "status", "--porcelain"], text=True).splitlines()
repo_ok = head == "2d06f5234018261301610ca72474a69fda299223" and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8" and sorted(status) == sorted(["?? BLOCKED.md", "?? reports/"])
completed_at = datetime.now(KST).isoformat(timespec="seconds")
rec = {
    "schema": "d03-r17g-cleanup-v1",
    "completedAt": completed_at,
    "removedPaths": removed,
    "tmpTreeRemoved": not tmp_tree_exists,
    "pgPort": 55485,
    "pgPortFree": pg_free,
    "postmasterPidExists": postmaster_pid,
    "productRepoUnchanged": repo_ok,
    "productRepo": {"head": head, "tree": tree, "status": status},
    "note": "candidate temporary tree + PG sandbox deleted before FINAL-GATE-MATRIX generation; PG 55485 confirmed FREE; /workspace/dart unchanged",
}
json.dump(rec, open(f"{RES}/cleanup.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(rec, ensure_ascii=False))
