#!/usr/bin/env python3
"""Capture combined fingerprint component manifests for tag (first|final) — D-03 R9-G."""
import hashlib, json, os, subprocess, sys

BASE = "/workspace/.tmp/d03_r14g"
TREE = f"{BASE}/dart"
RES = f"{BASE}/results"
tag = sys.argv[1]
assert tag in ("first", "final")

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

src = sorted(set(subprocess.check_output(["git", "-C", TREE, "ls-files"]).decode().splitlines()), key=lambda s: s.encode())
src_lines = [f"{sha_file(os.path.join(TREE, r))}  {r}\n" for r in src]

def walk(root):
    out = []
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            if os.path.islink(p) or not os.path.isfile(p): continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            out.append((rel, sha_file(p)))
    return out

api = walk(f"{TREE}/artifacts/api-server/dist")
adm = walk(f"{TREE}/artifacts/dart-admin/dist/public")
api_lines = [f"{h}  {rel}\n" for rel, h in sorted(api)]
adm_lines = [f"{h}  {rel}\n" for rel, h in sorted(adm)]
lines = [f"{sha_file(os.path.join(TREE, r))}  {r}\n" for r in src]
lines += [f"{h}  api-dist/{rel}\n" for rel, h in api]
lines += [f"{h}  admin-dist/{rel}\n" for rel, h in adm]
lines.sort(key=lambda s: s.encode())

open(f"{RES}/source-files-{tag}.sha256", "w").write("".join(src_lines))
open(f"{RES}/api-dist-files-{tag}.sha256", "w").write("".join(api_lines))
open(f"{RES}/admin-dist-files-{tag}.sha256", "w").write("".join(adm_lines))
open(f"{RES}/final-single-fingerprint-{tag}.manifest.sha256", "w").write("".join(lines))

from datetime import datetime, timezone, timedelta
kst = timezone(timedelta(hours=9))
meta = {
  "tag": tag, "capturedAt": datetime.now(kst).isoformat(timespec="seconds"),
  "sourceCount": len(src_lines), "apiDistCount": len(api_lines), "adminDistCount": len(adm_lines),
  "combinedLines": len(lines),
  "manifests": {
    "source": sha_file(f"{RES}/source-files-{tag}.sha256"),
    "apiDist": sha_file(f"{RES}/api-dist-files-{tag}.sha256"),
    "adminDist": sha_file(f"{RES}/admin-dist-files-{tag}.sha256"),
    "combined": sha_file(f"{RES}/final-single-fingerprint-{tag}.manifest.sha256"),
  },
  "buildStampLog": "logs/build-api.log" if tag == "first" else "logs/build-api-final.log",
}
with open(f"{RES}/fingerprint-timeline.jsonl", "a") as f:
    f.write(json.dumps(meta, ensure_ascii=False) + "\n")
print(json.dumps(meta, ensure_ascii=False, indent=1))
