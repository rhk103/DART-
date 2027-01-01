#!/usr/bin/env python3
"""Prepare R8-G scripts: copy R7-G script set + overlay R8 track scripts, adapt paths/ports/labels."""
import os, re, shutil

BASE = "/workspace/.tmp/d03_r8g"
DST = f"{BASE}/scripts"
os.makedirs(DST, exist_ok=True)

src = "/workspace/downloads/d03-p2r7-g-final-integrated-20261230/scripts"
overlays = [
    ("/workspace/downloads/d03-p2r8-b-admin-warnings-20261230/scripts", {
        "r8b_verify.mjs", "run_r8b_mutations.py",
    }),
    ("/workspace/downloads/d03-p2r8-c-restore-guard-20261230/scripts", {
        "r8c_route_verify.mjs", "r8c_rb_verify.mjs", "r8c_ht_probe.mjs", "r8c_check_truth.py",
        "run_r8c_mutations.py", "run_designated_r8c.py", "r8c_iso_pg.py", "r8c_iso_runner.py",
        "rollback_guard.mjs", "r7c_rb_verify.mjs", "r7c_rollback_legacy_verify.mjs",
        "r5c_h_verify.mjs", "r6c_verify.mjs", "r5g_history_browser.mjs",
        "r1g_egress_guard.mjs", "r2g_egress_guard.mjs", "serve_tree.mjs",
    }),
]

def copy_tree(src_dir):
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel = os.path.relpath(root, src_dir)
        out = DST if rel == "." else os.path.join(DST, rel)
        os.makedirs(out, exist_ok=True)
        for f in files:
            if f.endswith(".pyc"): continue
            shutil.copyfile(os.path.join(root, f), os.path.join(out, f))

copy_tree(src)
for ov, names in overlays:
    for f in sorted(os.listdir(ov)):
        p = os.path.join(ov, f)
        if os.path.isfile(p) and f in names:
            shutil.copyfile(p, os.path.join(DST, f))
            print("overlay", f)

# substitutions (text files only)
repls = [
    (r"/workspace/\.tmp/d03_r7g", "/workspace/.tmp/d03_r8g"),
    (r"/workspace/\.tmp/d03_r7a", "/workspace/.tmp/d03_r8g"),
    (r"/workspace/\.tmp/d03_r7b", "/workspace/.tmp/d03_r8g"),
    (r"/workspace/\.tmp/d03_r7c", "/workspace/.tmp/d03_r8g"),
    (r"/workspace/\.tmp/d03_r8a", "/workspace/.tmp/d03_r8g"),
    (r"/workspace/\.tmp/d03_r8b", "/workspace/.tmp/d03_r8g"),
    (r"/workspace/\.tmp/d03_r8c", "/workspace/.tmp/d03_r8g"),
    (r"\b55451\b", "55458"),
    (r"\b55452\b", "55458"),
    (r"\b55453\b", "55458"),
    (r"\b55454\b", "55458"),
    (r"\b55455\b", "55458"),
    (r"\b55456\b", "55458"),
    (r"\b55457\b", "55458"),
    (r"\br6g_test\b", "r8g_test"),
    (r"\br7g_test\b", "r8g_test"),
    (r"\br7a_test\b", "r8g_test"),
    (r"\br7b_test\b", "r8g_test"),
    (r"\br7c_test\b", "r8g_test"),
    (r"\br8a_test\b", "r8g_test"),
    (r"\br8b_test\b", "r8g_test"),
    (r"\br8c_test\b", "r8g_test"),
    (r"\br6c_test\b", "r8g_test"),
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
        for m in re.finditer(r"d03_r[67][abcg]|d03_r8[abc]|\b5545[1-7]\b|\br[678][abcg]_test\b", t):
            left.append((os.path.relpath(os.path.join(root, f), DST), m.group(0)))
print("leftover:", sorted(set(left))[:40])
