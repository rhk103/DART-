#!/usr/bin/env python3
"""P1-C isolated PG18 DB54 test runner (sandbox only).

Each invocation runs inside one harness shell call (fresh PID namespace):
  1. precheck (disk >= 50GiB, MemAvailable >= 1.5GiB, port 55432 free)
  2. remove stale pid/socket files, start PostgreSQL 18.7 at 127.0.0.1:55432
  3. reset public schema, apply local-db-schema.sql, seed dart_bot_settings(id=1)
  4. run remaining DB54 test files sequentially (minimal fake-key env, 300s/file timeout)
  5. stop PostgreSQL cleanly, persist results.json + resource log
"""
import argparse, json, os, re, shutil, signal, socket, subprocess, sys, time
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now():
    return datetime.now(KST).isoformat(timespec="seconds")

BASE = "/workspace/.tmp"
SETUP = f"{BASE}/p1c-setup"
SYSROOT = f"{SETUP}/sysroot"
PGHOME = f"{SYSROOT}/usr/lib/postgresql/18/bin"
PGSHARE = f"{SYSROOT}/usr/share/postgresql/18"
PGDATA = f"{BASE}/p1c-pgdata"
RUN = f"{BASE}/p1c-run"
WORK = f"{BASE}/p1c-work"
TREE = f"{WORK}/dart"
API = f"{TREE}/artifacts/api-server"
LOGS = f"{WORK}/logs"
RESULTS = f"{WORK}/results.json"
RESLOG = f"{WORK}/resource-samples.jsonl"
NODE = "/workspace/.tools/node22/bin/node"
SCHEMA = f"{TREE}/tests/fixtures/local-db-schema.sql"
SHIM = f"{TREE}/tests/test-db-shim.mjs"
PW_FILE = f"{RUN}/p0c_test.pw"
PORT = 55432

def pg_env():
    e = dict(os.environ)
    e.update({
        "LD_LIBRARY_PATH": f"{SYSROOT}/usr/lib/x86_64-linux-gnu",
        "LD_PRELOAD": f"{SYSROOT}/usr/lib/x86_64-linux-gnu/libnss_wrapper.so",
        "NSS_WRAPPER_PASSWD": f"{RUN}/passwd",
        "NSS_WRAPPER_GROUP": f"{RUN}/group",
        "PATH": f"{PGHOME}:/usr/local/bin:/usr/bin:/bin",
    })
    return e

def du(path):
    total = 0
    for root, dirs, files in os.walk(path, followlinks=False):
        for f in files:
            p = os.path.join(root, f)
            try:
                if os.path.islink(p):
                    continue
                total += os.path.getsize(p)
            except OSError:
                pass
    return total

def mem_available_bytes():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    return 0

def disk_free(path):
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize

def port_free(port):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()

def precheck():
    disk = disk_free("/workspace")
    mem = mem_available_bytes()
    pf = port_free(PORT)
    rec = {"at": now(), "diskFreeBytes": disk, "diskFreeGiB": round(disk / 2**30, 3),
           "memAvailableBytes": mem, "memAvailableGiB": round(mem / 2**30, 3),
           "port55432Free": pf}
    ok = disk >= 50 * 2**30 and mem >= int(1.5 * 2**30) and pf
    rec["gateG04Pass"] = ok
    return rec

def sample(tag, extra=None):
    rec = {
        "at": now(), "tag": tag,
        "diskFreeBytes": disk_free("/workspace"),
        "memAvailableBytes": mem_available_bytes(),
        "pgdataBytes": du(PGDATA) if os.path.isdir(PGDATA) else 0,
        "sysrootBytes": du(SYSROOT) if os.path.isdir(SYSROOT) else 0,
        "treeBytes": du(TREE) if os.path.isdir(TREE) else 0,
    }
    rec["envTotalBytes"] = rec["pgdataBytes"] + rec["sysrootBytes"] + rec["treeBytes"]
    if extra:
        rec.update(extra)
    with open(RESLOG, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

def start_server():
    pgdata = PGDATA
    # stale artifacts from a previous (killed) PID namespace
    for p in [f"{pgdata}/postmaster.pid", f"{RUN}/.s.PGSQL.{PORT}", f"{RUN}/.s.PGSQL.{PORT}.lock"]:
        try:
            os.unlink(p)
        except FileNotFoundError:
            pass
    log = f"{RUN}/postgres.log"
    r = subprocess.run([f"{PGHOME}/pg_ctl", "-D", pgdata, "-l", log, "-w", "-t", "60", "start"],
                       env=pg_env(), capture_output=True, text=True, timeout=90)
    if r.returncode != 0:
        raise RuntimeError(f"pg_ctl start failed rc={r.returncode}: {r.stdout} {r.stderr}\nlog tail: {tail(log)}")
    # verify connection over TCP as p0c_test
    r2 = subprocess.run(["/usr/bin/pg_isready", "-h", "127.0.0.1", "-p", str(PORT)], env=pg_env(),
                        capture_output=True, text=True, timeout=20)
    if r2.returncode != 0:
        raise RuntimeError(f"pg_isready failed: {r2.stdout} {r2.stderr}")
    return log

def stop_server():
    r = subprocess.run([f"{PGHOME}/pg_ctl", "-D", PGDATA, "-m", "fast", "-w", "-t", "60", "stop"],
                       env=pg_env(), capture_output=True, text=True, timeout=90)
    return {"rc": r.returncode, "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}

def tail(path, n=40):
    try:
        lines = open(path, errors="replace").read().splitlines()
        return "\n".join(lines[-n:])
    except Exception as e:
        return f"<no log: {e}>"

def psql(args, sql=None, input_file=None):
    cmd = ["/usr/bin/psql", "-X", "-q", "-v", "ON_ERROR_STOP=1",
           "-h", RUN, "-p", str(PORT), "-U", "p0c_test", "-d", "p0c_test"] + args
    if sql is not None:
        cmd += ["-c", sql]
    if input_file:
        cmd += ["-f", input_file]
    return subprocess.run(cmd, env=pg_env(), capture_output=True, text=True, timeout=120)

def reset_schema():
    r = psql([], sql="DROP SCHEMA public CASCADE; CREATE SCHEMA public AUTHORIZATION p0c_test;")
    if r.returncode != 0:
        raise RuntimeError(f"reset schema failed: {r.stderr[:800]}")
    r = psql(["-c", "SET check_function_bodies = false"], input_file=SCHEMA)
    if r.returncode != 0:
        raise RuntimeError(f"schema apply failed: {r.stderr[:800]}")
    r = psql([], sql="INSERT INTO dart_bot_settings (id) VALUES (1) ON CONFLICT (id) DO NOTHING;")
    if r.returncode != 0:
        raise RuntimeError(f"seed failed: {r.stderr[:800]}")
    r = psql(["-At"], sql="select count(*) from information_schema.tables where table_schema='public';")
    return int(r.stdout.strip() or 0)

def dump_dir_size_sql():
    r = psql(["-At"], sql="select pg_database_size('p0c_test');")
    try:
        return int(r.stdout.strip())
    except Exception:
        return None

TAP_RE_OK = re.compile(r"^ok (\d+) - (.*?)(?: # (SKIP|TODO)(.*))?$")
TAP_RE_NOT = re.compile(r"^not ok (\d+) - (.*)$")

def parse_tap(text):
    tap = {"tests": 0, "suites": 0, "pass": 0, "fail": 0, "cancelled": 0, "skipped": 0, "todo": 0, "durationMs": None}
    top = {"ok": 0, "notOk": 0, "skipped": 0}
    failures = []
    for line in text.splitlines():
        m = re.match(r"^# (tests|suites|pass|fail|cancelled|skipped|todo) (\d+)$", line)
        if m:
            tap[m.group(1)] = int(m.group(2)); continue
        m = re.match(r"^# duration_ms ([0-9.]+)$", line)
        if m:
            tap["durationMs"] = float(m.group(1)); continue
        m = TAP_RE_OK.match(line)
        if m:
            top["ok"] += 1
            if m.group(3) == "SKIP": top["skipped"] += 1
            continue
        m = TAP_RE_NOT.match(line)
        if m:
            top["notOk"] += 1
            failures.append(m.group(2))
    tap["topLevel"] = top
    return tap, failures

def child_env():
    pw = open(PW_FILE).read().strip()
    url = f"postgres://p0c_test:{pw}@127.0.0.1:{PORT}/p0c_test"
    return {
        "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin",
        "HOME": "/workspace",
        "LANG": "C.UTF-8",
        "NO_COLOR": "1",
        "FORCE_COLOR": "0",
        "NODE_OPTIONS": "--import /workspace/.tmp/p1c-work/p1c_egress_guard.mjs",
        "NODE_ENV": "test",
        "DATABASE_URL": url,
        "TEST_CLIENT_DATABASE_URL": url,
        "SESSION_SECRET": "dart-test-session-secret",
        "TELEGRAM_BOT_TOKEN": "123456789:dart-test-bot-token",
        "GEMINI_API_KEY": "dart-test-gemini-key",
        "DART_API_KEY": "dart-test-dart-key",
        "TELEGRAM_CHUNK_RETRY": "off",
    }

LOAD_SIGNATURES = [
    "DATABASE_URL must be set", "ECONNREFUSED", "ECONNRESET", "EAI_AGAIN",
    "password authentication failed", "does not exist", "Cannot find module",
    "ERR_MODULE_NOT_FOUND", "SASL: SCRAM-SERVER-FIRST-MESSAGE", "timeout",
]

def run_file(rel, index, timeout_s):
    base = os.path.basename(rel)
    log_path = f"{LOGS}/{index:02d}-{base}.log"
    env = child_env()
    cmd = [NODE, "--experimental-strip-types", "--test", "--test-force-exit",
           "--test-reporter=tap", "--import", SHIM, f"--test-timeout={timeout_s*1000}", rel]
    t0 = time.time()
    started = now()
    timed_out = False
    with open(log_path, "wb") as out:
        p = subprocess.Popen(cmd, cwd=API, env=env, stdout=out, stderr=subprocess.STDOUT,
                             start_new_session=True)
        try:
            rc = p.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            rc = p.wait(timeout=10)
    dur = round(time.time() - t0, 3)
    text = open(log_path, errors="replace").read()
    tap, failures = parse_tap(text)
    sigs = sorted({s for s in LOAD_SIGNATURES if s in text})
    return {
        "relativeFile": rel, "status": "timeout" if timed_out else "completed",
        "exitCode": rc if not timed_out else None, "timedOut": timed_out,
        "durationSec": dur, "startedAt": started, "finishedAt": now(),
        "tap": tap, "notOkTests": failures[:30], "notOkCount": len(failures),
        "errorSignatures": sigs, "logPath": log_path,
    }

def load_results():
    if os.path.exists(RESULTS):
        return json.load(open(RESULTS))
    return {"meta": {}, "files": {}, "batches": []}

def save_results(res):
    tmp = RESULTS + ".tmp"
    json.dump(res, open(tmp, "w"), ensure_ascii=False, indent=2)
    os.replace(tmp, RESULTS)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-seconds", type=int, default=250)
    ap.add_argument("--file-timeout", type=int, default=300)
    ap.add_argument("--only", nargs="*", default=None, help="explicit relative file list (ignores completed filter)")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    os.makedirs(LOGS, exist_ok=True)

    inv = json.load(open("/workspace/downloads/d03-p0c-isolated-db-plan-20261228/db-54-dependency-inventory.json"))
    meta_by_file = {f["relativeFile"]: f for f in inv["testFiles"]}
    order = sorted(inv["testFiles"], key=lambda f: (0 if f["inGateFiles"] else 1, f.get("gateOrder") or 0, f["relativeFile"]))
    order_files = [f["relativeFile"] for f in order]
    json.dump({"order": order_files, "gate": [f["relativeFile"] for f in order if f["inGateFiles"]],
               "nonGate": [f["relativeFile"] for f in order if not f["inGateFiles"]]},
              open(f"{WORK}/order.json", "w"), indent=2)

    res = load_results()
    res["meta"].update({
        "task": "D-03 P1-C isolated PG18 DB54 verification",
        "productHead": "2d06f5234018261301610ca72474a69fda299223",
        "patch": "d03-p0a-repro-audit-20261228/cumulative-diff-from-product-head.patch",
        "pgVersion": "18.7 (Debian 18.7-1.pgdg13+5)",
        "port": PORT,
        "expectedFiles": len(order_files),
    })
    if args.status:
        done = [f for f in order_files if res["files"].get(f, {}).get("status") in ("completed", "timeout")]
        print(json.dumps({"done": len(done), "expected": len(order_files),
                          "remaining": [f for f in order_files if f not in done]}, ensure_ascii=False))
        return

    pre = precheck()
    sample("precheck", {"precheck": pre})
    if not pre["gateG04Pass"]:
        print(json.dumps({"error": "PRECHECK_GATE_FAILED", "precheck": pre})); sys.exit(3)

    t_start = time.time()
    log = start_server()
    batch = {"startedAt": now(), "files": [], "precheck": pre}
    try:
        tables = reset_schema()
        batch["schemaTables"] = tables
        batch["dbSizeAfterSchema"] = dump_dir_size_sql()

        todo = [f for f in order_files if f not in res["files"] or res["files"][f].get("status") not in ("completed", "timeout")]
        if args.only:
            todo = [f for f in args.only]
        for rel in todo:
            elapsed = time.time() - t_start
            if elapsed > args.budget_seconds:
                break
            idx = order_files.index(rel) if rel in order_files else 99
            r = run_file(rel, idx, args.file_timeout)
            m = meta_by_file.get(rel, {})
            r["inGate"] = m.get("inGateFiles")
            r["gateOrder"] = m.get("gateOrder")
            r["staticTestCaseCount"] = m.get("staticTestCaseCount")
            r["failureRows"] = [{"seq": fr.get("seq"), "tapNum": fr.get("tapNum"), "level": fr.get("level"),
                                 "testName": fr.get("testName"), "reason": fr.get("environmentBlockedReason")}
                                for fr in m.get("failureRows", [])]
            res["files"][rel] = r
            batch["files"].append({"file": rel, "exitCode": r["exitCode"], "timedOut": r["timedOut"],
                                   "durationSec": r["durationSec"], "tap": r["tap"]})
            save_results(res)
            s = sample("after_file", {"file": rel, "durationSec": r["durationSec"],
                                      "dbSizeSql": dump_dir_size_sql(), "pgdataBytes": du(PGDATA)})
            print(f"[{idx:02d}] rc={r['exitCode']} t={r['durationSec']}s tap={r['tap']['pass']}P/{r['tap']['fail']}F/{r['tap']['skipped']}S pgdata={s['pgdataBytes']/2**20:.1f}MiB :: {rel}", flush=True)
            if s["pgdataBytes"] > 600 * 2**20:
                batch["abort"] = "PGDATA_OVER_600MiB"
                break
    finally:
        stop = stop_server()
        batch["stop"] = stop
        batch["finishedAt"] = now()
        batch["serverLogTail"] = tail(log, 15)
        res["batches"].append(batch)
        save_results(res)
        sample("after_stop", {"postmasterPidExists": os.path.exists(f"{PGDATA}/postmaster.pid")})
    done = [f for f in order_files if res["files"].get(f, {}).get("status") in ("completed", "timeout")]
    print(json.dumps({"batchFiles": len(batch["files"]), "doneTotal": len(done), "expected": len(order_files),
                      "stopRc": stop["rc"], "remaining": len(order_files) - len(done)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
