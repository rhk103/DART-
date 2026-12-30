#!/usr/bin/env python3
"""D-03 P2-R9-A — 경계 점검(제품 저장소 무변경·허용 범위·입력 지문·격리 트리 상태)."""
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r9a"
TREE = f"{BASE}/dart"

def now():
    return datetime.now(KST).isoformat(timespec="seconds")

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout.strip(), r.stderr.strip()

# 제품 저장소
dart = "/workspace/dart"
_, head, _ = run(["git", "rev-parse", "HEAD"], cwd=dart)
_, tree, _ = run(["git", "rev-parse", "HEAD^{tree}"], cwd=dart)
_, status, _ = run(["git", "status", "--porcelain"], cwd=dart)
status_lines = [l for l in status.splitlines() if l]

# 입력 지문
inputs = {
    "v8.39 audit reply": ("/workspace/downloads/d03-v839-audit-reply-20261230.txt",
                          "9950a5cce668308762d814d076ec378288c24d3a5821e51f19a4a0cb31e70c8a"),
    "cumulative-r8-from-head.patch": ("/workspace/downloads/d03-p2r8-g-final-integrated-20261230/cumulative-r8-from-head.patch",
                                      "4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4"),
    "r8-delta-from-r7g.patch": ("/workspace/downloads/d03-p2r8-g-final-integrated-20261230/r8-delta-from-r7g.patch",
                                "1bab6673f9f00f2def86618aaafe2ef84695dec79cc77fe46b0002bb861845fa"),
}
inp = {}
for k, (p, exp) in inputs.items():
    act = sha_file(p) if os.path.exists(p) else None
    inp[k] = {"path": p, "expectedSha256": exp, "actualSha256": act, "match": exp == act}

# 격리 트리
_, iso_head, _ = run(["git", "rev-parse", "HEAD"], cwd=TREE)
_, iso_tree, _ = run(["git", "rev-parse", "HEAD^{tree}"], cwd=TREE)
_, iso_status, _ = run(["git", "status", "--porcelain"], cwd=TREE)
_, tags, _ = run(["git", "tag", "-l"], cwd=TREE)
_, r8g_commit, _ = run(["git", "rev-parse", "r8g"], cwd=TREE)
_, r8g_tree, _ = run(["git", "rev-parse", "r8g^{tree}"], cwd=TREE)
_, r9a_commit, _ = run(["git", "rev-parse", "r9a"], cwd=TREE)
_, diff_names, _ = run(["git", "diff", "--name-status", "r8g", "r9a"], cwd=TREE)
changed = [l.split("\t") for l in diff_names.splitlines() if l]
allowed_prefixes = (
    "artifacts/api-server/src/dart-bot/parse/",
)
new_test_prefix = "artifacts/api-server/test/"
forbidden = []
for parts in changed:
    p = parts[-1]
    if p.startswith(allowed_prefixes):
        continue
    if parts[0] == "A" and p.startswith(new_test_prefix):
        continue
    forbidden.append(p)
ddl = [parts[-1] for parts in changed if parts[-1].endswith((".sql", ".ddl"))]

out = {
    "schema": "d03-r9a-boundary-check-v1",
    "checkedAt": now(),
    "productRepo": {
        "path": dart, "head": head, "tree": tree, "statusPorcelain": status_lines,
        "expectedHead": "2d06f5234018261301610ca72474a69fda299223",
        "expectedTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
        "unchanged": head == "2d06f5234018261301610ca72474a69fda299223"
                     and tree == "95eee996c889d0c798efe51148efaf2d13bf49b8"
                     and status_lines == ["?? BLOCKED.md", "?? reports/"],
    },
    "inputs": inp,
    "isolatedTree": {
        "path": TREE, "head": iso_head, "tree": iso_tree, "statusPorcelain": iso_status.splitlines(),
        "tags": tags.splitlines(), "r8g": {"commit": r8g_commit, "tree": r8g_tree},
        "r9a": {"commit": r9a_commit, "tree": iso_tree},
        "cleanWorktree": iso_status == "",
    },
    "scope": {
        "changedVsR8g": changed,
        "changedFileCount": len(changed),
        "forbiddenChanged": forbidden,
        "ddlSqlChanges": ddl,
        "onlyParseAndNewTest": len(forbidden) == 0 and len(ddl) == 0,
        "explicitlyUntouched": [
            "artifacts/api-server/src/routes/admin/*",
            "artifacts/api-server/src/lib/correction-history-snapshot.ts",
            "scripts/rollback_guard.mjs",
            "/workspace/dart",
        ],
    },
}
json.dump(out, open(f"{BASE}/results/boundary-check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"productRepo": out["productRepo"], "inputs": {k: v["match"] for k, v in inp.items()},
                  "isolatedTree": {k: out["isolatedTree"][k] for k in ("head", "tree", "tags", "cleanWorktree")},
                  "scope": out["scope"]}, ensure_ascii=False, indent=1))
