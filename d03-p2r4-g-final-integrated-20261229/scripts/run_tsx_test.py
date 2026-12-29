#!/usr/bin/env python3
"""Run dart-admin tsx tests inside the already-started isolated PG runner env."""
import glob, os, subprocess, sys

tree = os.environ["F1_TREE"]
cwd = os.path.join(tree, "artifacts", "dart-admin")
patterns = sys.argv[1:] or ["test/*.test.ts"]
files = []
for pattern in patterns:
    matches = sorted(glob.glob(os.path.join(cwd, pattern)))
    for m in matches:
        rel = os.path.relpath(m, cwd)
        if rel not in files:
            files.append(rel)
cmd = ["./node_modules/.bin/tsx", "--test", *files]
print("RUN:", " ".join(cmd), flush=True)
rc = subprocess.run(cmd, cwd=cwd).returncode
sys.exit(rc)
