#!/usr/bin/env python3
"""D-03 R16-A isolated runner (sandbox only, port 55477).

Commands:
  init
  script --tag T --file <node script> [--timeout 220]
  f6 --tag T [--timeout 220]
"""
import argparse, json, os, secrets, shutil, socket, subprocess, sys, time
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now(): return datetime.now(KST).isoformat(timespec="seconds")

BASE = "/workspace/.tmp/d03_r16a"
SYSROOT = f"{BASE}/pgsetup/sysroot"
PGHOME = f"{SYSROOT}/usr/lib/postgresql/18/bin"
PGDATA = f"{BASE}/pgdata"
RUN = f"{BASE}/run"
PORT = 55480
ROLE = "r16a_test"
DB = "r16a_test"
TREE = os.environ.get("R9B_TREE", f"{BASE}/dart")
PW_FILE = f"{RUN}/r16a_test.pw"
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

def port_free(port=PORT):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port)); return True
    except OSError: return False
    finally: s.close()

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

def base_env(url, out_dir):
    return {
        "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin",
        "HOME": "/workspace", "LANG": "C.UTF-8", "NO_COLOR": "1", "FORCE_COLOR": "0",
        "NODE_OPTIONS": f"--import {SCRIPTS}/r1g_egress_guard.mjs",
        "NODE_ENV": "test", "DATABASE_URL": url, "TEST_CLIENT_DATABASE_URL": url,
        "SESSION_SECRET": "dart-test-session-secret", "TELEGRAM_BOT_TOKEN": "123456789:dart-test-bot-token",
        "GEMINI_API_KEY": "dart-test-gemini-key", "DART_API_KEY": "dart-test-dart-key",
        "TELEGRAM_CHUNK_RETRY": "off", "R1G_EGRESS_LOG": os.environ.get("R1G_EGRESS_LOG", ""),
        "LD_LIBRARY_PATH": "/workspace/.tools/pw-libs",
        "R2B_TREE": TREE, "R2B_OUT_DIR": out_dir, "R2B_PORT": str(PORT), "R2B_RUN_DIR": RUN,
        "R2B_EGRESS_LOG": f"{out_dir}/egress.jsonl", "R2B_HTTP_LOG": f"{out_dir}/http.jsonl",
        "R3B_PHASE": os.environ.get("R3B_PHASE", "post"),
        "R4B_PHASE": os.environ.get("R4B_PHASE", "post"),
        **{k: os.environ[k] for k in ("R7C_GUARD", "R7C_PHASE", "R8C_PHASE", "R6C_HEAD_TREE", "R6C_R4G_TREE", "R7B_FC_PHASE", "R7B_M05_PHASE", "R8B_PHASE", "R9B_PHASE", "R9C_GUARD", "R9C_PHASE", "R5C_PHASE", "R10B_PHASE", "R14A_MODE", "DART_OWNERSHIP_COVER_SEARCH_BUDGET") if k in os.environ},
    }

def run_node(args, tag, out_dir, timeout):
    os.makedirs(out_dir, exist_ok=True)
    if not port_free():
        raise SystemExit(f"PRECHECK FAILED: port {PORT} not free")
    log = start_server(tag)
    pw = open(PW_FILE).read().strip()
    url = f"postgres://{ROLE}:{pw}@127.0.0.1:{PORT}/{DB}"
    t0 = time.time(); rc = None; timed_out = False
    try:
        tables = reset_schema()
        env = base_env(url, out_dir)
        env["R2B_TABLES"] = str(tables)
        env["R2B_TAG"] = tag
        env["R2B_SCRIPTS"] = SCRIPTS
        for p in (env["R2B_EGRESS_LOG"], env["R2B_HTTP_LOG"]):
            if os.path.exists(p): os.unlink(p)
        node_log = f"{out_dir}/node.log"
        prot = subprocess.Popen([NODE, *args], cwd=f"{TREE}/artifacts/api-server", env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            out, _ = prot.communicate(timeout=timeout); rc = prot.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            try: os.killpg(prot.pid, 9)
            except Exception: pass
            out, _ = prot.communicate(timeout=10); rc = prot.returncode
        text = redact(out.decode("utf-8", "replace"), pw)
        open(node_log, "w").write(text)
        print("NODE_TAIL:", "\n".join(text.splitlines()[-10:])[-2000:], flush=True)
    finally:
        st = stop_server()
        try: open(f"{out_dir}/postgres-server.log", "w").write(redact(open(log, errors="replace").read(), pw))
        except Exception: pass
        summary = {"tag": tag, "exitCode": rc, "timedOut": timed_out, "durationSec": round(time.time() - t0, 1),
                   "stop": st, "portFree": port_free(), "postmasterPidExists": os.path.exists(f"{PGDATA}/postmaster.pid"),
                   "httpCalls": sum(1 for _ in open(env["R2B_HTTP_LOG"])) if os.path.exists(env["R2B_HTTP_LOG"]) else 0,
                   "egressBlocked": sum(1 for _ in open(env["R2B_EGRESS_LOG"])) if os.path.exists(env["R2B_EGRESS_LOG"]) else 0}
        with open(f"{out_dir}/summary.json", "w") as fh: json.dump(summary, fh, ensure_ascii=False, indent=1)
        print("RUN_SUMMARY:", json.dumps(summary, ensure_ascii=False), flush=True)
    return rc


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
        conf = (f"\n# D-03 R15-A isolated overrides\nshared_buffers = 64MB\nmax_wal_size = 64MB\nmin_wal_size = 32MB\n"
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

def cmd_script(args):
    script = args.file if os.path.isabs(args.file) else f"{SCRIPTS}/{args.file}"
    out_dir = f"{RES}/{args.tag}"
    os.makedirs(out_dir, exist_ok=True)
    for p in (f"{out_dir}/egress.jsonl", f"{out_dir}/http.jsonl"):
        if os.path.exists(p): os.unlink(p)
    os.environ["R1G_EGRESS_LOG"] = f"{out_dir}/egress.jsonl"
    rc = run_node([script], args.tag, out_dir, args.timeout)
    # attach egress/http counts after path set by child
    sys.exit(rc if rc is not None else 1)

def cmd_f6(args):
    out_dir = f"{RES}/{args.tag}"
    os.makedirs(out_dir, exist_ok=True)
    if not port_free():
        raise SystemExit(f"PRECHECK FAILED: port {PORT} not free")
    log = start_server(args.tag)
    pw = open(PW_FILE).read().strip()
    url = f"postgres://{ROLE}:{pw}@127.0.0.1:{PORT}/{DB}"
    t0 = time.time(); rc = None; timed_out = False
    try:
        tables = reset_schema()
        http_log = f"{out_dir}/f6.http.jsonl"; egress_log = f"{out_dir}/f6.egress.jsonl"; out_json = f"{out_dir}/f6.json"
        for p in (http_log, egress_log, out_json):
            if os.path.exists(p): os.unlink(p)
        env = base_env(url, out_dir)
        env.update({"NODE_OPTIONS": f"--import {SCRIPTS}/f6_egress_guard.mjs --import {SCRIPTS}/f6_http_probe.mjs",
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
            print("F6_SUMMARY:", json.dumps(res.get("summary") or {}, ensure_ascii=False)[:1200])
        except Exception as e:
            print("F6_OUT_PARSE_ERR", e)
        summary = {"tag": args.tag, "exitCode": rc, "timedOut": timed_out, "durationSec": round(time.time() - t0, 1),
                   "stop": st, "portFree": port_free(), "postmasterPidExists": os.path.exists(f"{PGDATA}/postmaster.pid"),
                   "httpCalls": sum(1 for _ in open(http_log)) if os.path.exists(http_log) else 0,
                   "egressBlocked": sum(1 for _ in open(egress_log)) if os.path.exists(egress_log) else 0}
        with open(f"{out_dir}/summary.json", "w") as fh: json.dump(summary, fh, ensure_ascii=False, indent=1)
        print("RUN_SUMMARY:", json.dumps(summary, ensure_ascii=False), flush=True)
    sys.exit(rc if rc is not None else 1)

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("init")
    s = sub.add_parser("script"); s.add_argument("--tag", required=True); s.add_argument("--file", required=True); s.add_argument("--timeout", type=int, default=220)
    f6 = sub.add_parser("f6"); f6.add_argument("--tag", required=True); f6.add_argument("--timeout", type=int, default=220)
    a = ap.parse_args()
    if a.cmd == "init": cmd_init()
    elif a.cmd == "script": cmd_script(a)
    elif a.cmd == "f6": cmd_f6(a)
    else: ap.print_help()

if __name__ == "__main__":
    main()
