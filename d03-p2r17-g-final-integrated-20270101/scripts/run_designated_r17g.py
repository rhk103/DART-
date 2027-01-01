#!/usr/bin/env python3
"""D-03 R17-G — designated regression tests runner (33 tests, incl. R17-A F16) (DB-independent, TAP logs)."""
import json, os, re, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r17g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
LOGS = f"{BASE}/logs"
NODE = "/workspace/.tools/node22/bin/node"
EGRESS = f"{BASE}/scripts/r2g_egress_guard.mjs"

TESTS = [
    ("d03-r17a-financial-arithmetic-cost-identity", "test/d03-r17a-financial-arithmetic-cost-identity.test.mjs"),
    ("d03-r16a-maximum-budget-exactness", "test/d03-r16a-maximum-budget-exactness.test.mjs"),
    ("d03-r15a-financial-range-exactness", "test/d03-r15a-financial-range-exactness.test.mjs"),
    ("d03-r14a-ownership-cover-exactness", "test/d03-r14a-ownership-cover-exactness.test.mjs"),
    ("d03-r12a-amount-binding-zk", "test/d03-r12a-amount-binding-zk.test.mjs"),
    ("d03-r13a-physical-origin-feasible-min", "test/d03-r13a-physical-origin-feasible-min.test.mjs"),
    ("d03-r11a-finance-v3-zj", "test/d03-r11a-finance-v3-zj.test.mjs"),
    ("d03-r11a-ownership-ow", "test/d03-r11a-ownership-ow.test.mjs"),
    ("d03-r11a-history-binding-hb", "test/d03-r11a-history-binding-hb.test.mjs"),
    ("d03-r11a-v3-semantic-mapping", "test/d03-r11a-v3-semantic-mapping.test.mjs"),
    ("d03-r10a-finance-overlap-zi", "test/d03-r10a-finance-overlap-zi.test.mjs"),
    ("d03-r10b-ownership-envelope", "test/d03-r10b-ownership-envelope.test.mjs"),
    ("d03-r9a-finance-scope-zh", "test/d03-r9a-finance-scope-zh.test.mjs"),
    ("d03-r8a-finance-identity-zg", "test/d03-r8a-finance-identity-zg.test.mjs"),
    ("d03-r7a-finance-identity-zf", "test/d03-r7a-finance-identity-zf.test.mjs"),
    ("d03-r6a-finance-identity-ze", "test/d03-r6a-finance-identity-ze.test.mjs"),
    ("d03-r4a-attribution-zc", "test/d03-r4a-attribution-zc.test.mjs"),
    ("d03-r5a-financial-cell-authority", "test/d03-r5a-financial-cell-authority.test.mjs"),
    ("d03-r3a-attribution-fallback", "test/d03-r3a-attribution-fallback.test.mjs"),
    ("d03-r2a-event-attribution", "test/d03-r2a-event-attribution.test.mjs"),
    ("d03-p2a-price-regression", "test/d03-p2a-price-regression.test.mjs"),
    ("d03-r1b-price-conflict", "test/d03-r1b-price-conflict.test.mjs"),
    ("d03-p2c-identity-evidence", "test/d03-p2c-identity-evidence.test.mjs"),
    ("d03-p1d-structural-fixes", "test/d03-p1d-structural-fixes.test.mjs"),
    ("d03-r1b-rc2-semantic", "test/d03-r1b-rc2-semantic.test.mjs"),
    ("dart-golden", "test/dart-golden.test.mjs"),
    ("parser-root-cause", "test/parser-root-cause.test.mjs"),
    ("parse-golden-corpus", "test/parse-golden-corpus.test.mjs"),
    ("d03-r5c-history-restore", "test/d03-r5c-history-restore.test.mjs"),
    ("d03-r6c-history-trust", "test/d03-r6c-history-trust.test.mjs"),
    ("d03-r7c-history-attribution", "test/d03-r7c-history-attribution.test.mjs"),
    ("d03-r8c-restore-attribution", "test/d03-r8c-restore-attribution.test.mjs"),
]

def main():
    only = sys.argv[1:] or None
    out = {}
    for name, rel in TESTS:
        if only and name not in only:
            continue
        log = f"{LOGS}/test-{name}.log"
        env = dict(os.environ)
        env.update({
            "PATH": "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin",
            "HOME": "/workspace", "LANG": "C.UTF-8", "NO_COLOR": "1", "FORCE_COLOR": "0",
            "NODE_ENV": "test",
            "DATABASE_URL": "postgres://r5g:r5g@127.0.0.1:5499/r5g_dummy",
            "SESSION_SECRET": "dart-test-session-secret",
            "TELEGRAM_BOT_TOKEN": "123456789:dart-test-bot-token",
            "GEMINI_API_KEY": "dart-test-gemini-key",
            "DART_API_KEY": "dart-test-dart-key",
            "TELEGRAM_CHUNK_RETRY": "off",
            "NODE_OPTIONS": f"--import {EGRESS}",
            "R2C_EGRESS_LOG": f"{LOGS}/test-{name}.egress.jsonl",
        })
        t0 = time.time()
        r = subprocess.run([NODE, "--experimental-strip-types", "--test",
                            "--test-reporter=tap", "--test-timeout=300000", rel],
                           cwd=API, env=env, capture_output=True, text=True, timeout=280)
        text = r.stdout + ("\n" + r.stderr if r.stderr else "")
        open(log, "w").write(text)
        counts = {}
        for key in ("tests", "pass", "fail", "skipped", "cancelled"):
            m = re.search(rf"^# {key} (\d+)$", text, re.M)
            if m: counts[key] = int(m.group(1))
        golden = re.search(r"^# 골든 (\d+)/(\d+) · diff (\d+)", text, re.M)
        mism = re.search(r"스냅샷 불일치 (\d+)건", text)
        rec = {"file": rel, "exitCode": r.returncode, "durationSec": round(time.time() - t0, 1), **counts}
        if golden: rec["golden"] = {"passed": int(golden.group(1)), "total": int(golden.group(2)), "diff": int(golden.group(3))}
        if mism: rec["snapshotMismatch"] = int(mism.group(1))
        out[name] = rec
        print(json.dumps({name: rec}, ensure_ascii=False), flush=True)
    json.dump(out, open(f"{BASE}/results/designated-regressions.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
