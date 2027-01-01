#!/usr/bin/env python3
"""D-03 R2-G isolated PostgreSQL 18.7 runner (sandbox only, port 55464).

One invocation = one shell call (fresh PID namespace):
  start PG (127.0.0.1:55464) -> work -> pg_ctl fast stop.
Commands:
  init                     initdb + role/db + schema check
  batch --tag T --files A,B,C [--budget 250] [--force]
  f6 --tag T
  psql <sql>
"""
import argparse, json, os, re, secrets, shutil, socket, subprocess, sys, time
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")

BASE = "/workspace/.tmp/d03_r10g"
SYSROOT = f"{BASE}/pgsetup/sysroot"
PGHOME = f"{SYSROOT}/usr/lib/postgresql/18/bin"
PGDATA = f"{BASE}/pgdata"
RUN = f"{BASE}/run"
PORT = 55464
ROLE = "r10g_test"
DB = "r10g_test"
TREE = f"{BASE}/r8acheck"
PW_FILE = f"{RUN}/r10g_test.pw"
SCRIPTS = f"{BASE}/scripts"
RES = f"{BASE}/results"
NODE = "/workspace/.tools/node22/bin/node"
PSQL = "/usr/bin/psql"

def pg_env(extra=None):
    e = dict(os.environ)
    e.update({
        "LD_LIBRARY_PATH": f"{SYSROOT}/usr/lib/x86_64-linux-gnu",
        "LD_PRELOAD": f"{SYSROOT}/usr/lib/x86_64-linux-gnu/libnss_wrapper.so",
        "NSS_WRAPPER_PASSWD": f"{RUN}/passwd",
        "NSS_WRAPPER_GROUP": f"{RUN}/group",
        "PATH": f"{PGHOME}:/usr/local/bin:/usr/bin:/bin",
    })
    if extra: e.update(extra)
    return e

def du(path):
    total = 0
    if not os.path.isdir(path): return 0
    for root, _dirs, files in os.walk(path, followlinks=False):
        for f in files:
            p = os.path.join(root, f)
            try:
                if os.path.islink(p): continue
                total += os.stat(p).st_size
            except OSError: pass
    return total

def mem_available_bytes():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"): return int(line.split()[1]) * 1024
    return 0

def disk_free(path="/workspace"):
    st = os.statvfs(path); return st.f_bavail * st.f_frsize

def port_free(port=PORT):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()

def sample(tag, extra=None):
    os.makedirs(RES, exist_ok=True)
    rec = {"at": now(), "tag": tag, "diskFreeBytes": disk_free(), "memAvailableBytes": mem_available_bytes(),
           "pgdataBytes": du(PGDATA), "sysrootBytes": du(SYSROOT), "treeBytes": du(TREE), "portFree": port_free()}
    if extra: rec.update(extra)
    with open(f"{RES}/resource-samples.jsonl", "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

def psql_super(sql=None, input_file=None, db=DB, tuples=False):
    cmd = [PSQL, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", RUN, "-p", str(PORT), "-U", "postgres", "-d", db]
    if tuples: cmd.append("-At")
    if sql is not None: cmd += ["-c", sql]
    if input_file: cmd += ["-f", input_file]
    return subprocess.run(cmd, env=pg_env(), capture_output=True, text=True, timeout=120)

def psql_role(sql=None, input_file=None, tuples=False, extra_args=None):
    cmd = [PSQL, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", RUN, "-p", str(PORT), "-U", ROLE, "-d", DB]
    if tuples: cmd.append("-At")
    if extra_args: cmd += extra_args
    if sql is not None: cmd += ["-c", sql]
    if input_file: cmd += ["-f", input_file]
    return subprocess.run(cmd, env=pg_env(), capture_output=True, text=True, timeout=180)

def start_server(tag, verify_tcp=True):
    for p in [f"{PGDATA}/postmaster.pid", f"{RUN}/.s.PGSQL.{PORT}", f"{RUN}/.s.PGSQL.{PORT}.lock"]:
        try: os.unlink(p)
        except FileNotFoundError: pass
    log = f"{RUN}/postgres-{tag}.log"
    try: os.unlink(log)
    except FileNotFoundError: pass
    r = subprocess.run([f"{PGHOME}/pg_ctl", "-D", PGDATA, "-l", log, "-w", "-t", "60", "start"],
                       env=pg_env(), capture_output=True, text=True, timeout=90)
    if r.returncode != 0:
        raise RuntimeError(f"pg_ctl start failed rc={r.returncode}: {r.stdout} {r.stderr}")
    if verify_tcp:
        pw = open(PW_FILE).read().strip()
        r2 = subprocess.run([PSQL, "-X", "-At", "-h", "127.0.0.1", "-p", str(PORT), "-U", ROLE, "-d", DB, "-c", "select 1"],
                            env=pg_env({"PGPASSWORD": pw}), capture_output=True, text=True, timeout=20)
        if r2.returncode != 0 or r2.stdout.strip() != "1":
            raise RuntimeError(f"TCP auth verify failed: {r2.stdout} {r2.stderr}")
    return log

def stop_server():
    r = subprocess.run([f"{PGHOME}/pg_ctl", "-D", PGDATA, "-m", "fast", "-w", "-t", "60", "stop"],
                       env=pg_env(), capture_output=True, text=True, timeout=90)
    return {"rc": r.returncode, "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}

def reset_schema():
    r = psql_role(sql=f"DROP SCHEMA public CASCADE; CREATE SCHEMA public AUTHORIZATION {ROLE};")
    if r.returncode != 0: raise RuntimeError(f"reset schema failed: {r.stderr[:800]}")
    schema = f"{TREE}/tests/fixtures/local-db-schema.sql"
    r = psql_role(extra_args=["-c", "SET check_function_bodies = false"], input_file=schema)
    if r.returncode != 0: raise RuntimeError(f"schema apply failed: {r.stderr[:800]}")
    r = psql_role(sql="INSERT INTO dart_bot_settings (id) VALUES (1) ON CONFLICT (id) DO NOTHING;")
    if r.returncode != 0: raise RuntimeError(f"seed failed: {r.stderr[:800]}")
    r = psql_role(sql="select count(*) from information_schema.tables where table_schema='public';", tuples=True)
    try: return int(r.stdout.strip() or 0)
    except Exception: return None

def redact(text, pw):
    return text.replace(pw, "***") if pw else text

def cmd_init():
    os.makedirs(RUN, exist_ok=True); os.makedirs(RES, exist_ok=True)
    with open(f"{RUN}/passwd", "w") as f:
        f.write(f"r1g:x:1000:1000:r1g:{RUN}:/bin/sh\npostgres:x:1000:1000:postgres:{RUN}:/bin/sh\n")
    with open(f"{RUN}/group", "w") as f:
        f.write("r1g:x:1000:\npostgres:x:1000:\n")
    pw = secrets.token_hex(16)
    with open(PW_FILE, "w") as f: f.write(pw + "\n")
    os.chmod(PW_FILE, 0o600)
    if not (os.path.isdir(PGDATA) and os.path.exists(f"{PGDATA}/PG_VERSION")):
        if os.path.isdir(PGDATA): shutil.rmtree(PGDATA)
        r = subprocess.run([f"{PGHOME}/initdb", "-D", PGDATA, "-U", "postgres", "--auth-local=trust", "--auth-host=scram-sha-256",
                            "--encoding=UTF8", "--locale=C", "-E", "UTF8"], env=pg_env(), capture_output=True, text=True, timeout=180)
        os.makedirs(f"{BASE}/logs", exist_ok=True)
        open(f"{BASE}/logs/initdb.log", "w").write(redact(r.stdout + "\n" + r.stderr, pw))
        if r.returncode != 0: raise RuntimeError(f"initdb failed rc={r.returncode}: {r.stderr[-1000:]}")
        conf = (f"\n# D-03 R1-G isolated overrides\nshared_buffers = 64MB\nmax_wal_size = 64MB\nmin_wal_size = 32MB\n"
                f"temp_file_limit = 64MB\nfsync = off\nfull_page_writes = off\njit = off\ntimezone = 'Asia/Seoul'\n"
                f"listen_addresses = '127.0.0.1'\nport = {PORT}\nunix_socket_directories = '{RUN}'\n"
                f"log_lock_waits = on\ndeadlock_timeout = 1s\nlog_min_error_statement = error\nlog_statement = 'ddl'\n"
                f"log_error_verbosity = verbose\nlog_line_prefix = '%m [%p] %q%u@%d '\n")
        with open(f"{PGDATA}/postgresql.conf", "a") as f: f.write(conf)
    log = start_server("init", verify_tcp=False)
    try:
        r = psql_super(sql=f"CREATE ROLE {ROLE} LOGIN PASSWORD '{pw}' NOSUPERUSER NOCREATEDB NOCREATEROLE;", db="postgres")
        if r.returncode != 0: raise RuntimeError(f"role create failed: {r.stderr}")
        r = psql_super(sql=f"CREATE DATABASE {DB} OWNER {ROLE};", db="postgres")
        if r.returncode != 0: raise RuntimeError(f"db create failed: {r.stderr}")
        tables = reset_schema()
        sv = subprocess.run([f"{PGHOME}/postgres", "--version"], env=pg_env(), capture_output=True, text=True).stdout.strip()
        print(json.dumps({"init": "ok", "tables": tables, "serverVersion": sv,
                          "serverVersionSql": psql_super(sql="select version();", tuples=True).stdout.strip()}, ensure_ascii=False))
    finally:
        st = stop_server()
        print("stop", st, "portFree", port_free())

def base_env(url):
    return {
        "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin",
        "HOME": "/workspace", "LANG": "C.UTF-8", "NO_COLOR": "1", "FORCE_COLOR": "0",
        "NODE_OPTIONS": f"--import {SCRIPTS}/r2g_egress_guard.mjs --import {SCRIPTS}/r5g_timer_unref.mjs",
        "R5G_TIMER_UNREF_LOG": os.environ.get("R5G_TIMER_UNREF_LOG", f"{BASE}/logs/db54-timer-unref.jsonl"),
        "NODE_ENV": "test", "DATABASE_URL": url, "TEST_CLIENT_DATABASE_URL": url,
        "SESSION_SECRET": "dart-test-session-secret", "TELEGRAM_BOT_TOKEN": "123456789:dart-test-bot-token",
        "GEMINI_API_KEY": "dart-test-gemini-key", "DART_API_KEY": "dart-test-dart-key",
        "TELEGRAM_CHUNK_RETRY": "off", "R2C_EGRESS_LOG": os.environ.get("R2C_EGRESS_LOG", ""),
    }

def parse_tap(text):
    tap = {"tests": 0, "pass": 0, "fail": 0, "skipped": 0, "durationMs": None}
    failures = []
    for line in text.splitlines():
        m = re.match(r"^# (tests|pass|fail|skipped|cancelled) ([0-9]+)$", line)
        if m:
            if m.group(1) == "cancelled": continue
            tap[m.group(1)] = int(m.group(2)); continue
        m = re.match(r"^# duration_ms ([0-9.]+)$", line)
        if m: tap["durationMs"] = float(m.group(1)); continue
        m = re.match(r"^not ok [0-9]+ - (.*)$", line)
        if m: failures.append(m.group(1))
    return tap, failures

def cmd_batch(args):
    out_dir = f"{RES}/{args.tag}"; os.makedirs(out_dir, exist_ok=True)
    state_path = f"{out_dir}/state.json"
    state = json.load(open(state_path)) if os.path.exists(state_path) else {"files": {}, "order": []}
    if args.force: state = {"files": {}, "order": []}
    files = [x.strip() for x in args.files.split(",") if x.strip()]
    todo = [f for f in files if f not in state["files"]]
    pre = {"diskFreeGiB": round(disk_free() / 2**30, 3), "memAvailableGiB": round(mem_available_bytes() / 2**30, 3), "portFree": port_free()}
    pre["gatePass"] = pre["diskFreeGiB"] >= 50 and pre["memAvailableGiB"] >= 1.5 and pre["portFree"]
    if not pre["gatePass"]: raise SystemExit(f"PRECHECK FAILED: {pre}")
    log = start_server(args.tag)
    pw = open(PW_FILE).read().strip()
    url = f"postgres://{ROLE}:{pw}@127.0.0.1:{PORT}/{DB}"
    t_start = time.time()
    ran = []
    try:
        while todo and (time.time() - t_start) < args.budget:
            f = todo.pop(0)
            tables = reset_schema()
            egress_log = f"{out_dir}/{os.path.basename(f)}.egress.jsonl"
            if os.path.exists(egress_log): os.unlink(egress_log)
            env = base_env(url); env["R2C_EGRESS_LOG"] = egress_log
            cmd = [NODE, "--experimental-strip-types", "--test", "--test-reporter=tap",
                   "--import", f"{TREE}/tests/test-db-shim.mjs", "--test-timeout=300000", f]
            t0 = time.time(); rc = None; timed_out = False
            prot = subprocess.Popen(cmd, cwd=f"{TREE}/artifacts/api-server", env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                out, _ = prot.communicate(timeout=min(200, max(30, args.budget - (time.time() - t_start) + 40)))
                rc = prot.returncode
            except subprocess.TimeoutExpired:
                timed_out = True
                try: os.killpg(prot.pid, 9)
                except Exception: pass
                out, _ = prot.communicate(timeout=10); rc = prot.returncode
            text = redact(out.decode("utf-8", "replace"), pw)
            open(f"{out_dir}/{os.path.basename(f)}.log", "w").write(text)
            tap, failures = parse_tap(text)
            rec = {"file": f, "exitCode": rc, "timedOut": timed_out, "durationSec": round(time.time() - t0, 2),
                   "tap": tap, "notOk": failures, "tables": tables}
            state["files"][f] = rec
            if f not in state["order"]: state["order"].append(f)
            with open(state_path, "w") as fh: json.dump(state, fh, ensure_ascii=False, indent=1)
            ran.append(rec)
            print(json.dumps({"file": f, "rc": rc, "tap": tap, "notOk": len(failures), "sec": rec["durationSec"]}, ensure_ascii=False), flush=True)
    finally:
        st = stop_server()
        batch_log = f"{out_dir}/postgres-server-batch-{time.strftime('%Y%m%d-%H%M%S')}.log"
        try: open(f"{out_dir}/postgres-server.log", "w").write(redact(open(log, errors="replace").read(), pw))
        except Exception: pass
        try: open(batch_log, "w").write(redact(open(log, errors="replace").read(), pw))
        except Exception: pass
        summary = {"tag": args.tag, "ran": len(ran), "remaining": len([f for f in files if f not in state["files"]]),
                   "durationSec": round(time.time() - t_start, 1), "stop": st, "portFree": port_free(),
                   "postmasterPidExists": os.path.exists(f"{PGDATA}/postmaster.pid"), "precheck": pre,
                   "batchServerLog": os.path.basename(batch_log), "finishedAt": time.strftime('%Y-%m-%dT%H:%M:%S%z')}
        with open(f"{out_dir}/last-run.json", "w") as fh: json.dump(summary, fh, ensure_ascii=False, indent=1)
        sample(f"after-batch-{args.tag}", {"stop": st, "portFree": port_free()})
        print(json.dumps(summary, ensure_ascii=False))

def cmd_f6(args):
    out_dir = f"{RES}/{args.tag}"; os.makedirs(out_dir, exist_ok=True)
    pre = {"diskFreeGiB": round(disk_free() / 2**30, 3), "memAvailableGiB": round(mem_available_bytes() / 2**30, 3), "portFree": port_free()}
    pre["gatePass"] = pre["diskFreeGiB"] >= 50 and pre["memAvailableGiB"] >= 1.5 and pre["portFree"]
    if not pre["gatePass"]: raise SystemExit(f"PRECHECK FAILED: {pre}")
    log = start_server(args.tag)
    pw = open(PW_FILE).read().strip()
    url = f"postgres://{ROLE}:{pw}@127.0.0.1:{PORT}/{DB}"
    t0 = time.time(); rc = None; timed_out = False
    try:
        tables = reset_schema()
        http_log = f"{out_dir}/f6.http.jsonl"; egress_log = f"{out_dir}/f6.egress.jsonl"; out_json = f"{out_dir}/f6.json"
        for p in (http_log, egress_log, out_json):
            if os.path.exists(p): os.unlink(p)
        env = base_env(url)
        env.update({"NODE_OPTIONS": f"--import {SCRIPTS}/r2g_egress_guard.mjs --import {SCRIPTS}/f6_http_probe.mjs",
                    "F6_HTTP_LOG": http_log, "F6_EGRESS_LOG": egress_log, "F6_TREE": TREE, "F6_OUT": out_json, "F6_TABLES": str(tables)})
        node_log = f"{out_dir}/f6-node.log"
        prot = subprocess.Popen([NODE, f"{SCRIPTS}/f6_verify.mjs"], cwd=f"{TREE}/artifacts/api-server", env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            out, _ = prot.communicate(timeout=args.timeout); rc = prot.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            try: os.killpg(prot.pid, 9)
            except Exception: pass
            out, _ = prot.communicate(timeout=10); rc = prot.returncode
        text = redact(out.decode("utf-8", "replace"), pw)
        open(node_log, "w").write(text)
        print("NODE_TAIL:", "\n".join(text.splitlines()[-4:])[-1200:], flush=True)
    finally:
        st = stop_server()
        try: open(f"{out_dir}/postgres-server.log", "w").write(redact(open(log, errors="replace").read(), pw))
        except Exception: pass
        try:
            res = json.load(open(out_json))
            summ = res.get("summary") or {k: res[k] for k in list(res)[:12] if not isinstance(res[k], (list, dict))}
            print("F6_SUMMARY:", json.dumps(summ, ensure_ascii=False)[:1200])
            fails = [x for x in res.get("results", []) if not x.get("pass")]
            print("F6_FAILS:", len(fails), [ (x.get("id"), x.get("path")) for x in fails ][:20])
        except Exception as e:
            print("F6_OUT_PARSE_ERR", e)
        summary = {"tag": args.tag, "exitCode": rc, "timedOut": timed_out, "durationSec": round(time.time() - t0, 1),
                   "stop": st, "portFree": port_free(), "postmasterPidExists": os.path.exists(f"{PGDATA}/postmaster.pid"),
                   "httpCalls": sum(1 for _ in open(f"{out_dir}/f6.http.jsonl")) if os.path.exists(f"{out_dir}/f6.http.jsonl") else 0,
                   "egressBlocked": sum(1 for _ in open(f"{out_dir}/f6.egress.jsonl")) if os.path.exists(f"{out_dir}/f6.egress.jsonl") else 0}
        with open(f"{out_dir}/summary.json", "w") as fh: json.dump(summary, fh, ensure_ascii=False, indent=1)
        sample(f"after-f6-{args.tag}", {"stop": st, "portFree": port_free()})

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("init")
    b = sub.add_parser("batch"); b.add_argument("--tag", required=True); b.add_argument("--files", required=True)
    b.add_argument("--budget", type=int, default=250); b.add_argument("--force", action="store_true")
    f6 = sub.add_parser("f6"); f6.add_argument("--tag", required=True); f6.add_argument("--timeout", type=int, default=220)
    a = ap.parse_args()
    if a.cmd == "init": cmd_init()
    elif a.cmd == "batch": cmd_batch(a)
    elif a.cmd == "f6": cmd_f6(a)
    else: ap.print_help()

if __name__ == "__main__":
    main()
