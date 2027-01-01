"""Shared helpers for the D-03 R1-D startup (index.mjs) F1 scenarios (sandbox only)."""
import base64, hashlib, hmac, json, os, socket, subprocess, time, urllib.request, urllib.error

RUN_DIR = os.environ["F1_RUN_DIR"]
PORT = os.environ["F1_PORT"]
ROLE = os.environ.get("F1_ROLE", "r10g_test")
PASSWORD = os.environ.get("F1_PASSWORD", "")
TREE = os.environ["F1_TREE"]
OUT_DIR = os.environ["F1_OUT_DIR"]
PG_LOG = os.environ["F1_PG_LOG"]
NODE = "/workspace/.tools/node22/bin/node"
PSQL_ENV = json.loads(os.environ["F1_PSQL_ENV"])

def psql(sql=None, user=ROLE, db="r10g_test", tuples=True, timeout=60):
    cmd = ["/usr/bin/psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", RUN_DIR, "-p", str(PORT), "-U", user, "-d", db]
    if tuples:
        cmd.append("-At")
    if sql is not None:
        cmd += ["-c", sql]
    return subprocess.run(cmd, env=PSQL_ENV, capture_output=True, text=True, timeout=timeout)

def psql_ok(sql, user=ROLE, db="r10g_test", tuples=True):
    r = psql(sql=sql, user=user, db=db, tuples=tuples)
    if r.returncode != 0:
        raise RuntimeError(f"psql failed rc={r.returncode}: {r.stderr[:600]}")
    return r.stdout.strip()

def free_port(start=34100, end=34190):
    for p in range(start, end):
        s = socket.socket()
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", p))
            return p
        except OSError:
            continue
        finally:
            s.close()
    raise RuntimeError("no free port")

def csrf_for(token):
    session_hash = hashlib.sha256(token.encode()).hexdigest()
    raw = hmac.new(b"dart-test-session-secret", f"csrf:{session_hash}".encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")

def http(method, url, headers=None, body=None, timeout=60):
    data = None if body is None else json.dumps(body).encode("utf-8")
    h = dict(headers or {})
    if data is not None:
        h.setdefault("content-type", "application/json")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return {"status": resp.status, "body": raw, "durationMs": int((time.time() - t0) * 1000)}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        return {"status": e.code, "body": raw, "durationMs": int((time.time() - t0) * 1000)}

def read_log_from(offset):
    try:
        with open(PG_LOG, "r", encoding="utf-8", errors="replace") as f:
            f.seek(offset)
            return f.read()
    except FileNotFoundError:
        return ""
    except Exception:
        return ""

def json_load(text):
    try:
        return json.loads(text) if text else None
    except Exception:
        return None

def start_index(app_port):
    env = dict(os.environ)
    env["PORT"] = str(app_port)
    env["DART_BIND_HOST"] = "127.0.0.1"
    env["DART_ADMIN_COOKIE_SECURE"] = "false"
    env["NODE_ENV"] = "test"
    env.pop("POWER_MAP_WARMUP", None)
    env.pop("DART_ADMIN_DIST_DIR", None)
    cwd = f"{TREE}/artifacts/api-server"
    log_path = f"{OUT_DIR}/index-server-{app_port}.log"
    logf = open(log_path, "w")
    prot = subprocess.Popen([NODE, f"{TREE}/artifacts/api-server/dist/index.mjs"], cwd=cwd, env=env,
                            stdout=logf, stderr=subprocess.STDOUT, text=True)
    return prot, logf, log_path

def stop_process(prot, logf, timeout=12):
    try:
        prot.terminate()
        try:
            rc = prot.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            prot.kill()
            rc = prot.wait(timeout=5)
    except Exception:
        rc = None
    try:
        logf.close()
    except Exception:
        pass
    return rc

def wait_for_log(log_path, needles, timeout=60, since_line=0):
    """Wait until any needle appears in log file (after since_line); returns (found_needle, lines)."""
    deadline = time.time() + timeout
    lines = []
    while time.time() < deadline:
        try:
            with open(log_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except FileNotFoundError:
            lines = []
        for line in lines[since_line:]:
            for n in needles:
                if n in line:
                    return n, lines
        if os.environ.get("_NEVER") or time.time() >= deadline:
            break
        time.sleep(0.25)
    return None, lines
