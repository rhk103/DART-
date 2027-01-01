import importlib.util, subprocess, sys, time
spec = importlib.util.spec_from_file_location("pgm", "/workspace/.tmp/d03_r11g/scripts/r5g_pg.py")
pgm = importlib.util.module_from_spec(spec); spec.loader.exec_module(pgm)
f = sys.argv[1]
log = pgm.start_server("diag")
pw = open(pgm.PW_FILE).read().strip()
url = f"postgres://{pgm.ROLE}:{pw}@127.0.0.1:{pgm.PORT}/{pgm.DB}"
try:
    pgm.reset_schema()
    env = pgm.base_env(url)
    env["NODE_OPTIONS"] = f"--import {pgm.SCRIPTS}/r2g_egress_guard.mjs --import {pgm.SCRIPTS}/diag.mjs"
    t0 = time.time()
    p = subprocess.Popen([pgm.NODE, "--experimental-strip-types", "--test", "--test-reporter=tap", "--test-timeout=300000", f],
                         cwd=f"{pgm.TREE}/artifacts/api-server", env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        out, _ = p.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        p.kill(); out, _ = p.communicate()
    print("elapsed", round(time.time() - t0, 1), "rc", p.returncode)
    txt = out.decode("utf-8", "replace")
    print("\n".join(l for l in txt.splitlines() if ("[diag" in l) or ("[timerdiag" in l) or ("at " in l and "file://" in l))[-4000:])
finally:
    pgm.stop_server()
