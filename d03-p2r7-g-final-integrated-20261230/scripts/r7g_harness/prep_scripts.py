#!/usr/bin/env python3
"""Prepare R7-G scripts: copy R6-G script set + overlay R7 track scripts, adapt paths/ports/labels."""
import os, re, shutil, glob

BASE = "/workspace/.tmp/d03_r7g"
DST = f"{BASE}/scripts"
os.makedirs(DST, exist_ok=True)

srcs = [
    "/workspace/downloads/d03-p2r6-g-final-integrated-20261229/scripts",
]
overlays = [
    "/workspace/downloads/d03-p2r7-a-finance-identity-20261230/scripts",
    "/workspace/downloads/d03-p2r7-b-admin-consistency-20261230/scripts",
    "/workspace/downloads/d03-p2r7-c-rollback-history-20261230/scripts",
]

def copy_tree(src):
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel = os.path.relpath(root, src)
        out = DST if rel == "." else os.path.join(DST, rel)
        os.makedirs(out, exist_ok=True)
        for f in files:
            if f.endswith(".pyc"): continue
            s = os.path.join(root, f)
            d = os.path.join(out, f)
            # do not overwrite existing files from earlier copy unless overlay
            shutil.copyfile(s, d)

copy_tree(srcs[0])
# overlay selected R7 track scripts (keep R6-G ones unless R7 replaced)
overlay_names = set([
    "run_r7a_mutations.py",
    "r7b_fc_verify.mjs", "r7b_m05_verify.mjs", "r7b_verify_w.mjs", "run_r7b_mutations.py",
    "rollback_guard.mjs", "r7c_rb_verify.mjs", "r7c_ht_probe.mjs", "r7c_rollback_legacy_verify.mjs",
    "run_r7c_mutations.py", "r7c_iso_runner.py", "r7c_iso_pg.py", "serve_tree.mjs",
    "run_full_tests.sh",
])
for ov in overlays:
    for f in sorted(os.listdir(ov)):
        p = os.path.join(ov, f)
        if os.path.isfile(p) and f in overlay_names:
            shutil.copyfile(p, os.path.join(DST, f))
            print("overlay", f)

# substitutions (text files only)
repls = [
    (r"/workspace/\.tmp/d03_r6g", "/workspace/.tmp/d03_r7g"),
    (r"/workspace/\.tmp/d03_r7a", "/workspace/.tmp/d03_r7g"),
    (r"/workspace/\.tmp/d03_r7b", "/workspace/.tmp/d03_r7g"),
    (r"/workspace/\.tmp/d03_r7c", "/workspace/.tmp/d03_r7g"),
    (r"/workspace/\.tmp/d03_r6c", "/workspace/.tmp/d03_r7g"),
    (r"\b55451\b", "55455"),
    (r"\b55452\b", "55455"),
    (r"\b55453\b", "55455"),
    (r"\b55454\b", "55455"),
    (r"\br6g_test\b", "r7g_test"),
    (r"\br7a_test\b", "r7g_test"),
    (r"\br7b_test\b", "r7g_test"),
    (r"\br7c_test\b", "r7g_test"),
    (r"\br6c_test\b", "r7g_test"),
]
changed = 0
for root, dirs, files in os.walk(DST):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for f in files:
        if not f.endswith((".py", ".mjs", ".sh", ".js", ".json")): continue
        p = os.path.join(root, f)
        try:
            t = open(p, encoding="utf-8").read()
        except Exception:
            continue
        orig = t
        for a, b in repls:
            t = re.sub(a, b, t)
        if t != orig:
            open(p, "w", encoding="utf-8").write(t); changed += 1
print("substituted files:", changed)
# leftover token scan
left = []
for root, dirs, files in os.walk(DST):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for f in files:
        if not f.endswith((".py", ".mjs", ".sh", ".js")): continue
        t = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"d03_r[67][abcg]|\b5545[1-4]\b|\br[67][abcg]_test\b", t):
            left.append((os.path.relpath(os.path.join(root, f), DST), m.group(0)))
print("leftover:", sorted(set(left))[:20])
