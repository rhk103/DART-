#!/usr/bin/env python3
"""P2-D isolated PostgreSQL 18 runner (sandbox only).

One invocation = one harness shell call (fresh PID namespace):
  precheck -> start PG18 (127.0.0.1:55434) -> [reset schema -> run files] -> stop PG18.
No system install, no external egress (loopback only, test egress guard).
"""
import argparse, json, os, re, secrets, shutil, signal, socket, subprocess, sys, threading, time
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
def now():
    return datetime.now(KST).isoformat(timespec="seconds")

BASE = "/workspace/.tmp/d03_p2d"
SYSROOT = f"{BASE}/sysroot"
PGHOME = f"{SYSROOT}/usr/lib/postgresql/18/bin"
PGSHARE = f"{SYSROOT}/usr/share/postgresql/18"
PGDATA = "/workspace/.tmp/p2d-pgdata"
RUN = "/workspace/.tmp/p2d-run"
PORT = 55434
ROLE = "p2d_test"
DB = "p2d_test"
PW_FILE = f"{RUN}/p2d_test.pw"
LOGS = f"{BASE}/logs"
RESLOG = f"{LOGS}/resource-samples.jsonl"
NODE = "/workspace/.tools/node22/bin/node"
PSQL = "/usr/bin/psql"
EGRESS_GUARD = f"{BASE}/p2d_egress_guard.mjs"
HTTP_PROBE = f"{BASE}/p2d_http_probe.mjs"

TREES = {
    "candidate": f"{BASE}/dart",
    "head": f"{BASE}/dart-head",
    "auths": f"{BASE}/dart-auths",
    "fix": f"{BASE}/dart-fix",
}

def pg_env(extra=None):
    e = dict(os.environ)
    e.update({
        "LD_LIBRARY_PATH": f"{SYSROOT}/usr/lib/x86_64-linux-gnu",
        "LD_PRELOAD": f"{SYSROOT}/usr/lib/x86_64-linux-gnu/libnss_wrapper.so",
        "NSS_WRAPPER_PASSWD": f"{RUN}/passwd",
        "NSS_WRAPPER_GROUP": f"{RUN}/group",
        "PATH": f"{PGHOME}:/usr/local/bin:/usr/bin:/bin",
    })
    if extra:
        e.update(extra)
    return e

def du(path):
    total = 0
    if not os.path.isdir(path):
        return 0
    for root, dirs, files in os.walk(path, followlinks=False):
        for f in files:
            p = os.path.join(root, f)
            try:
                if os.path.islink(p):
                    continue
                st = os.stat(p)
                total += st.st_size
            except OSError:
                pass
    return total

def mem_available_bytes():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    return 0

def disk_free(path="/workspace"):
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize

def port_free(port=PORT):
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()

def sample(tag, extra=None):
    os.makedirs(LOGS, exist_ok=True)
    rec = {
        "at": now(), "tag": tag,
        "diskFreeBytes": disk_free(),
        "memAvailableBytes": mem_available_bytes(),
        "pgdataBytes": du(PGDATA),
        "sysrootBytes": du(SYSROOT),
        "candidateTreeBytes": du(TREES["candidate"]),
        "headTreeBytes": du(TREES["head"]),
        "authsTreeBytes": du(TREES["auths"]),
        "fixTreeBytes": du(TREES["fix"]),
    }
    rec["envTotalBytes"] = rec["pgdataBytes"] + rec["sysrootBytes"] + rec["candidateTreeBytes"] + rec["headTreeBytes"] + rec["authsTreeBytes"] + rec["fixTreeBytes"]
    rec["portFree"] = port_free()
    if extra:
        rec.update(extra)
    with open(RESLOG, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

def precheck():
    disk = disk_free(); mem = mem_available_bytes(); pf = port_free()
    rec = {"at": now(), "diskFreeGiB": round(disk / 2**30, 3), "memAvailableGiB": round(mem / 2**30, 3),
           "portFree": pf, "gatePass": disk >= 50 * 2**30 and mem >= int(1.5 * 2**30) and pf}
    return rec

def tail(path, n=40):
    try:
        return "\n".join(open(path, errors="replace").read().splitlines()[-n:])
    except Exception as e:
        return f"<no log: {e}>"

def psql_super(sql=None, input_file=None, db=DB, tuples=False):
    cmd = [PSQL, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", RUN, "-p", str(PORT), "-U", "postgres", "-d", db]
    if tuples:
        cmd.append("-At")
    if sql is not None:
        cmd += ["-c", sql]
    if input_file:
        cmd += ["-f", input_file]
    return subprocess.run(cmd, env=pg_env(), capture_output=True, text=True, timeout=120)

def psql_role(sql=None, input_file=None, tuples=False, extra_args=None):
    cmd = [PSQL, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", RUN, "-p", str(PORT), "-U", ROLE, "-d", DB]
    if tuples:
        cmd.append("-At")
    if extra_args:
        cmd += extra_args
    if sql is not None:
        cmd += ["-c", sql]
    if input_file:
        cmd += ["-f", input_file]
    return subprocess.run(cmd, env=pg_env(), capture_output=True, text=True, timeout=180)

def start_server(tag, verify_tcp=True):
    for p in [f"{PGDATA}/postmaster.pid", f"{RUN}/.s.PGSQL.{PORT}", f"{RUN}/.s.PGSQL.{PORT}.lock"]:
        try:
            os.unlink(p)
        except FileNotFoundError:
            pass
    log = f"{RUN}/postgres-{tag}.log"
    try:
        os.unlink(log)
    except FileNotFoundError:
        pass
    r = subprocess.run([f"{PGHOME}/pg_ctl", "-D", PGDATA, "-l", log, "-w", "-t", "60", "start"],
                       env=pg_env(), capture_output=True, text=True, timeout=90)
    if r.returncode != 0:
        raise RuntimeError(f"pg_ctl start failed rc={r.returncode}: {r.stdout} {r.stderr}\nlog tail: {tail(log)}")
    if verify_tcp:
        # verify TCP auth as ROLE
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
    if r.returncode != 0:
        raise RuntimeError(f"reset schema failed: {r.stderr[:800]}")
    schema = f"{TREES['candidate']}/tests/fixtures/local-db-schema.sql"
    r = psql_role(extra_args=["-c", "SET check_function_bodies = false"], input_file=schema)
    if r.returncode != 0:
        raise RuntimeError(f"schema apply failed: {r.stderr[:800]}")
    r = psql_role(sql="INSERT INTO dart_bot_settings (id) VALUES (1) ON CONFLICT (id) DO NOTHING;")
    if r.returncode != 0:
        raise RuntimeError(f"seed failed: {r.stderr[:800]}")
    r = psql_role(sql="select count(*) from information_schema.tables where table_schema='public';", tuples=True)
    try:
        return int(r.stdout.strip() or 0)
    except Exception:
        return None

def db_size():
    r = psql_role(sql=f"select pg_database_size('{DB}');", tuples=True)
    try:
        return int(r.stdout.strip())
    except Exception:
        return None

def child_env(tree, http_log=None, egress_log=None):
    api = f"{tree}/artifacts/api-server"
    pw = open(PW_FILE).read().strip()
    url = f"postgres://{ROLE}:{pw}@127.0.0.1:{PORT}/{DB}"
    env = {
        "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin",
        "HOME": "/workspace",
        "LANG": "C.UTF-8",
        "NO_COLOR": "1",
        "FORCE_COLOR": "0",
        "NODE_OPTIONS": f"--import {EGRESS_GUARD} --import {HTTP_PROBE}",
        "NODE_ENV": "test",
        "DATABASE_URL": url,
        "TEST_CLIENT_DATABASE_URL": url,
        "SESSION_SECRET": "dart-test-session-secret",
        "TELEGRAM_BOT_TOKEN": "123456789:dart-test-bot-token",
        "GEMINI_API_KEY": "dart-test-gemini-key",
        "DART_API_KEY": "dart-test-dart-key",
        "TELEGRAM_CHUNK_RETRY": "off",
        "P2D_HTTP_LOG": http_log or "",
        "P2D_EGRESS_LOG": egress_log or "",
    }
    return env

TAP_RE_OK = re.compile(r"^ok (\d+) - (.*?)(?: # (SKIP|TODO)(.*))?$")
TAP_RE_NOT = re.compile(r"^not ok (\d+) - (.*)$")

def parse_tap(text):
    tap = {"tests": 0, "suites": 0, "pass": 0, "fail": 0, "cancelled": 0, "skipped": 0, "todo": 0, "durationMs": None}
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
            if m.group(3) == "SKIP":
                tap["skipped"] += 1
            continue
        m = TAP_RE_NOT.match(line)
        if m:
            failures.append(m.group(2))
    return tap, failures

class ActivitySampler(threading.Thread):
    def __init__(self, out_path, stop_event):
        super().__init__(daemon=True)
        self.out_path = out_path
        self.stop_event = stop_event
        self.samples = 0
        self.interesting = 0
    def run(self):
        q_act = """
        SELECT COALESCE(json_agg(row_to_json(x)), '[]'::json) FROM (
          SELECT a.pid, a.usename, a.state, a.wait_event_type, a.wait_event,
            round(extract(epoch from (now()-a.xact_start))::numeric,2) AS xact_age_s,
            round(extract(epoch from (now()-a.query_start))::numeric,2) AS query_age_s,
            left(a.query, 260) AS query
          FROM pg_stat_activity a
          WHERE a.datname='p2d_test' AND a.pid <> pg_backend_pid()
            AND (a.wait_event_type IN ('Lock','LWLock') OR a.state='idle in transaction')
        ) x;
        """
        q_lock = """
        SELECT COALESCE(json_agg(row_to_json(y)), '[]'::json) FROM (
          SELECT l.pid, l.locktype, l.mode, l.granted, COALESCE(l.relation::regclass::text,'') AS rel,
                 a.state, left(a.query,180) AS query
          FROM pg_locks l LEFT JOIN pg_stat_activity a ON a.pid=l.pid
          WHERE l.database=(SELECT oid FROM pg_database WHERE datname='p2d_test')
            AND l.pid IN (SELECT pid FROM pg_stat_activity
                          WHERE datname='p2d_test' AND (wait_event_type='Lock' OR state='idle in transaction'))
          ORDER BY l.granted, l.pid, l.locktype
        ) y;
        """
        while not self.stop_event.is_set():
            self.samples += 1
            try:
                ra = psql_super(sql=q_act, tuples=True)
                rl = psql_super(sql=q_lock, tuples=True)
                acts = json.loads(ra.stdout.strip() or "[]") if ra.returncode == 0 else []
                locks = json.loads(rl.stdout.strip() or "[]") if rl.returncode == 0 else []
                interesting = len(acts) > 0 or any(not l.get("granted", True) for l in locks)
                if interesting:
                    self.interesting += 1
                    with open(self.out_path, "a") as f:
                        f.write(json.dumps({"ts": now(), "activities": acts, "locks": locks}, ensure_ascii=False) + "\n")
            except Exception as e:
                try:
                    with open(self.out_path, "a") as f:
                        f.write(json.dumps({"ts": now(), "samplerError": str(e)}, ensure_ascii=False) + "\n")
                except Exception:
                    pass
            self.stop_event.wait(0.35)

def redact(text, pw):
    if pw:
        text = text.replace(pw, "***")
    return text

def run_file(tree, rel, log_path, timeout_s, http_log=None, egress_log=None, sampler_out=None, pattern=None):
    pw = open(PW_FILE).read().strip()
    env = child_env(tree, http_log=http_log, egress_log=egress_log)
    api = f"{tree}/artifacts/api-server"
    shim = f"{tree}/tests/test-db-shim.mjs"
    cmd = [NODE, "--experimental-strip-types", "--test", "--test-force-exit",
           "--test-reporter=tap", "--import", shim, f"--test-timeout={timeout_s*1000}"]
    if pattern:
        cmd.append(f"--test-name-pattern={pattern}")
    cmd.append(rel)
    t0 = time.time(); started = now(); timed_out = False
    prot = None
    try:
        prot = subprocess.Popen(cmd, cwd=api, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            out, _ = prot.communicate(timeout=timeout_s)
            rc = prot.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(prot.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            out, _ = prot.communicate(timeout=10)
            rc = prot.returncode
    finally:
        if prot is None:
            rc = -1; out = b""
    dur = round(time.time() - t0, 3)
    text = redact(out.decode("utf-8", errors="replace"), pw)
    with open(log_path, "w") as f:
        f.write(text)
    tap, failures = parse_tap(text)
    # error signatures of interest
    sigs = sorted({s for s in ["57014", "42P01", "42703", "25P02", "40P01", "55P03", "statement timeout", "ECONNREFUSED", "ENETUNREACH", "DatabaseError", "HTTP 500", "500 !== 200"] if s in text})
    return {
        "relativeFile": rel, "status": "timeout" if timed_out else "completed",
        "exitCode": rc, "timedOut": timed_out, "durationSec": dur,
        "startedAt": started, "finishedAt": now(), "tap": tap,
        "notOkTests": failures, "notOkCount": len(failures), "errorSignatures": sigs,
    }

def cmd_init():
    os.makedirs(RUN, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    # nss-wrapper fake passwd/group (uid 1000)
    with open(f"{RUN}/passwd", "w") as f:
        f.write(f"p2d:x:1000:1000:p2d:{RUN}:/bin/sh\npostgres:x:1000:1000:postgres:{RUN}:/bin/sh\n")
    with open(f"{RUN}/group", "w") as f:
        f.write("p2d:x:1000:\npostgres:x:1000:\n")
    pw = secrets.token_hex(16)
    with open(PW_FILE, "w") as f:
        f.write(pw + "\n")
    os.chmod(PW_FILE, 0o600)
    if os.path.isdir(PGDATA) and os.path.exists(f"{PGDATA}/PG_VERSION"):
        print("PGDATA already initialized", PGDATA)
    else:
        if os.path.isdir(PGDATA):
            shutil.rmtree(PGDATA)
        r = subprocess.run([f"{PGHOME}/initdb", "-D", PGDATA, "-U", "postgres", "--auth-local=trust", "--auth-host=scram-sha-256",
                            "--encoding=UTF8", "--locale=C", "-E", "UTF8"],
                           env=pg_env(), capture_output=True, text=True, timeout=180)
        open(f"{LOGS}/initdb.log", "w").write(r.stdout + "\n" + r.stderr)
        if r.returncode != 0:
            raise RuntimeError(f"initdb failed rc={r.returncode}: {r.stderr[-1000:]}")
        conf = f"\n# P2-D isolated overrides\nshared_buffers = 64MB\nmax_wal_size = 64MB\nmin_wal_size = 32MB\ntemp_file_limit = 64MB\nfsync = off\nfull_page_writes = off\njit = off\ntimezone = 'Asia/Seoul'\nlisten_addresses = '127.0.0.1'\nport = {PORT}\nunix_socket_directories = '{RUN}'\nlog_lock_waits = on\ndeadlock_timeout = 1s\nlog_min_error_statement = error\nlog_error_verbosity = verbose\nlog_line_prefix = '%m [%p] %q%u@%d '\n"
        with open(f"{PGDATA}/postgresql.conf", "a") as f:
            f.write(conf)
    log = start_server("init", verify_tcp=False)
    try:
        r = psql_super(sql=f"CREATE ROLE {ROLE} LOGIN PASSWORD '{pw}' NOSUPERUSER NOCREATEDB NOCREATEROLE;", db="postgres")
        open(f"{LOGS}/initdb-role.log", "w").write(r.stdout + "\n" + r.stderr)
        if r.returncode != 0:
            raise RuntimeError(f"role create failed: {r.stderr}")
        r = psql_super(sql=f"CREATE DATABASE {DB} OWNER {ROLE};", db="postgres")
        open(f"{LOGS}/initdb-db.log", "w").write(r.stdout + "\n" + r.stderr)
        if r.returncode != 0:
            raise RuntimeError(f"db create failed: {r.stderr}")
        tables = reset_schema()
        print(json.dumps({"init": "ok", "tables": tables, "pgVersion": subprocess.run([PSQL, "--version"], capture_output=True, text=True).stdout.strip(),
                          "serverVersion": psql_super(sql="select version();", tuples=True).stdout.strip()}, ensure_ascii=False))
    finally:
        st = stop_server()
        sample("init_stop", {"stop": st})
        print("stop", st)

def cmd_run(args):
    tree = TREES[args.tree]
    files = args.files
    results_dir = f"{LOGS}/run-{args.tag}"
    os.makedirs(results_dir, exist_ok=True)
    pre = precheck()
    sample(f"precheck-{args.tag}", {"precheck": pre})
    if not pre["gatePass"]:
        raise SystemExit(f"PRECHECK FAILED: {pre}")
    log = start_server(args.tag)
    res = {"tag": args.tag, "tree": args.tree, "treePath": tree, "startedAt": now(), "files": [], "precheck": pre}
    try:
        for i, rel in enumerate(files):
            tables = reset_schema() if args.reset_per_file else None
            base = os.path.basename(rel)
            log_path = f"{results_dir}/{i:02d}-{base}.log"
            http_log = f"{results_dir}/{i:02d}-{base}.http.jsonl"
            egress_log = f"{results_dir}/{i:02d}-{base}.egress.jsonl"
            sampler_out = f"{results_dir}/{i:02d}-{base}.activity.jsonl"
            for p in (http_log, egress_log, sampler_out):
                if os.path.exists(p):
                    os.unlink(p)
            stop_ev = threading.Event()
            sampler = None
            if args.sampler:
                sampler = ActivitySampler(sampler_out, stop_ev)
                sampler.start()
            t0 = time.time()
            r = run_file(tree, rel, log_path, args.file_timeout, http_log=http_log, egress_log=egress_log)
            stop_ev.set()
            if sampler:
                sampler.join(timeout=2)
            r["resetTables"] = tables
            r["httpCalls"] = sum(1 for _ in open(http_log)) if os.path.exists(http_log) else 0
            r["egressBlocked"] = sum(1 for _ in open(egress_log)) if os.path.exists(egress_log) else 0
            r["activitySamples"] = sampler.samples if sampler else 0
            r["activityInteresting"] = sampler.interesting if sampler else 0
            r["log"] = log_path
            r["httpLog"] = http_log if os.path.exists(http_log) else None
            r["activityLog"] = sampler_out if os.path.exists(sampler_out) else None
            r["dbSizeAfter"] = db_size()
            res["files"].append(r)
            save_json(f"{results_dir}/results.json", res)
            s = sample(f"after-file-{args.tag}", {"file": rel, "durationSec": r["durationSec"], "dbSize": r["dbSizeAfter"]})
            print(f"[{i:02d}] {rel} rc={r['exitCode']} t={r['durationSec']}s P={r['tap']['pass']} F={r['tap']['fail']} S={r['tap']['skipped']} http={r['httpCalls']} actInt={r['activityInteresting']} pg={s['pgdataBytes']/2**20:.1f}MiB", flush=True)
            if s["pgdataBytes"] > 600 * 2**20:
                res["abort"] = "PGDATA_OVER_600MiB"
                break
    finally:
        st = stop_server()
        res["stop"] = st
        res["finishedAt"] = now()
        # copy server log (redacted)
        try:
            pw = open(PW_FILE).read().strip()
            txt = redact(open(log, errors="replace").read(), pw)
            open(f"{results_dir}/postgres-server.log", "w").write(txt)
            res["serverLog"] = f"{results_dir}/postgres-server.log"
        except Exception as e:
            res["serverLogError"] = str(e)
        save_json(f"{results_dir}/results.json", res)
        sample(f"after-stop-{args.tag}", {"stop": st, "postmasterPidExists": os.path.exists(f"{PGDATA}/postmaster.pid")})
        print("stop", st, "portFree", port_free())

def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)

def cmd_focus(args):
    tree = TREES[args.tree]
    out_dir = f"{LOGS}/focus-{args.tag}"
    os.makedirs(out_dir, exist_ok=True)
    pre = precheck()
    sample(f"precheck-focus-{args.tag}", {"precheck": pre})
    if not pre["gatePass"]:
        raise SystemExit(f"PRECHECK FAILED: {pre}")
    log = start_server(args.tag)
    tables = reset_schema()
    pw = open(PW_FILE).read().strip()
    http_log = f"{out_dir}/focus.http.jsonl"
    egress_log = f"{out_dir}/focus.egress.jsonl"
    out_json = f"{out_dir}/focus.json"
    for p in (http_log, egress_log, out_json):
        if os.path.exists(p): os.unlink(p)
    env = child_env(tree, http_log=http_log, egress_log=egress_log)
    env["P2D_TREE"] = tree
    env["P2D_FOCUS_OUT"] = out_json
    t0 = time.time(); started = now(); timed_out = False
    rc = None
    try:
        prot = subprocess.Popen([NODE, f"{BASE}/p2d_focus_verify.mjs"], cwd=f"{tree}/artifacts/api-server",
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            out, _ = prot.communicate(timeout=args.timeout)
            rc = prot.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(prot.pid, signal.SIGKILL)
            except Exception:
                pass
            out = b"[TIMEOUT]\n"
        open(f"{out_dir}/focus-node.log", "w").write(redact(out.decode("utf-8", "replace"), pw))
    finally:
        st = stop_server()
        try:
            open(f"{out_dir}/postgres-server.log", "w").write(redact(open(log, errors="replace").read(), pw))
        except Exception:
            pass
        summary = {
            "tag": args.tag, "tree": args.tree, "startedAt": started, "finishedAt": now(),
            "exitCode": rc, "timedOut": timed_out, "durationSec": round(time.time() - t0, 1),
            "tables": tables, "stop": st, "portFree": port_free(),
            "memAvailableAfterBytes": mem_available_bytes(), "pgdataBytes": du(PGDATA), "outJson": out_json,
        }
        save_json(f"{out_dir}/summary.json", summary)
        sample(f"after-stop-focus-{args.tag}", {"stop": st, "portFree": port_free(), "memAvailableBytes": mem_available_bytes()})
    print(json.dumps({"exitCode": rc, "timedOut": timed_out, "durationSec": round(time.time() - t0, 1), "out": out_json}, ensure_ascii=False))


def cmd_status():
    print(json.dumps({"pgdata": PGDATA, "pgVersionFile": open(f"{PGDATA}/PG_VERSION").read().strip() if os.path.exists(f"{PGDATA}/PG_VERSION") else None,
                      "portFree": port_free(), "memGiB": round(mem_available_bytes()/2**30, 3), "diskFreeGiB": round(disk_free()/2**30, 3),
                      "pgdataBytes": du(PGDATA), "envTotalBytes": du(PGDATA)+du(SYSROOT)+du(TREES["candidate"])+du(TREES["head"])+du(TREES["auths"])+du(TREES["fix"])}, ensure_ascii=False))

def cmd_patterns(args):
    tree = TREES[args.tree]
    specs = json.load(open(args.spec))
    out_dir = f"{LOGS}/patterns-{args.tag}"
    os.makedirs(out_dir, exist_ok=True)
    pre = precheck()
    sample(f"precheck-patterns-{args.tag}", {"precheck": pre})
    if not pre["gatePass"]:
        raise SystemExit(f"PRECHECK FAILED: {pre}")
    log = start_server(args.tag)
    res = {"tag": args.tag, "tree": args.tree, "startedAt": now(), "runs": []}
    try:
        for i, spec in enumerate(specs):
            rel = spec["file"]; pattern = spec["pattern"]
            tables = reset_schema()
            log_path = f"{out_dir}/{i:02d}.log"
            http_log = f"{out_dir}/{i:02d}.http.jsonl"
            egress_log = f"{out_dir}/{i:02d}.egress.jsonl"
            for p in (http_log, egress_log):
                if os.path.exists(p): os.unlink(p)
            r = run_file(tree, rel, log_path, args.file_timeout, http_log=http_log, egress_log=egress_log, pattern=pattern)
            r["pattern"] = pattern
            r["label"] = spec.get("label", pattern)
            r["log"] = log_path
            r["httpLog"] = http_log if os.path.exists(http_log) else None
            res["runs"].append(r)
            save_json(f"{out_dir}/results.json", res)
            print(f"[{i:02d}] {spec.get('label', pattern)} :: rc={r['exitCode']} t={r['durationSec']}s P={r['tap']['pass']} F={r['tap']['fail']} S={r['tap']['skipped']} notOk={r['notOkTests']}", flush=True)
    finally:
        st = stop_server()
        res["stop"] = st; res["finishedAt"] = now()
        try:
            pw = open(PW_FILE).read().strip()
            open(f"{out_dir}/postgres-server.log", "w").write(redact(open(log, errors="replace").read(), pw))
        except Exception:
            pass
        save_json(f"{out_dir}/results.json", res)
        sample(f"after-stop-patterns-{args.tag}", {"stop": st, "postmasterPidExists": os.path.exists(f"{PGDATA}/postmaster.pid")})
        print("stop", st, "portFree", port_free())

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sub.add_parser("status")
    rp = sub.add_parser("run")
    rp.add_argument("--tree", choices=list(TREES), default="candidate")
    rp.add_argument("--tag", required=True)
    rp.add_argument("--files", nargs="+", required=True)
    rp.add_argument("--file-timeout", type=int, default=120)
    rp.add_argument("--reset-per-file", action="store_true")
    rp.add_argument("--sampler", action="store_true")
    fp = sub.add_parser("focus")
    fp.add_argument("--tree", choices=list(TREES), default="fix")
    fp.add_argument("--tag", required=True)
    fp.add_argument("--timeout", type=int, default=150)
    pp = sub.add_parser("patterns")
    pp.add_argument("--tree", choices=list(TREES), default="candidate")
    pp.add_argument("--tag", required=True)
    pp.add_argument("--spec", required=True)
    pp.add_argument("--file-timeout", type=int, default=120)
    args = ap.parse_args()
    if args.cmd == "init":
        cmd_init()
    elif args.cmd == "status":
        cmd_status()
    elif args.cmd == "run":
        cmd_run(args)
    elif args.cmd == "patterns":
        cmd_patterns(args)
    elif args.cmd == "focus":
        cmd_focus(args)

if __name__ == "__main__":
    main()
