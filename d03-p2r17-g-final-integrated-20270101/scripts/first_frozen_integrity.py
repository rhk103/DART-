#!/usr/bin/env python3
"""D-03 P2-R14-G — verify the read-only first-build frozen dist copies still match the first manifests."""
import hashlib, json, os
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r17g"
RES = f"{BASE}/results"
FROZEN = f"{BASE}/dist-first-frozen"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def parse_manifest(p):
    d = {}
    for line in open(p, encoding="utf-8").read().splitlines():
        if not line: continue
        h, rel = line.split("  ", 1)
        d[rel] = h
    return d

def check(root, manifest_path):
    man = parse_manifest(manifest_path)
    files = []
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            p = os.path.join(dp, f)
            if os.path.islink(p) or not os.path.isfile(p): continue
            files.append(os.path.relpath(p, root).replace(os.sep, "/"))
    files = sorted(files, key=lambda s: s.encode())
    mismatches = [rel for rel in files if man.get(rel) != sha_file(os.path.join(root, rel))]
    missing = sorted(set(man) - set(files))
    return {"files": len(files), "manifestFiles": len(man), "matchesFirstManifest": files == sorted(man, key=lambda s: s.encode()) and not mismatches,
            "mismatches": mismatches[:10], "missing": missing[:10]}

api = check(f"{FROZEN}/api-dist", f"{RES}/api-dist-files-first.sha256")
adm = check(f"{FROZEN}/admin-dist", f"{RES}/admin-dist-files-first.sha256")
out = {"schema": "d03-r16g-first-frozen-integrity-v1",
       "checkedAt": datetime.now(KST).isoformat(timespec="seconds"),
       "frozenCopyModification": "none (chmod -R a-w applied after copy)",
       "apiDist": api, "adminDist": adm}
json.dump(out, open(f"{RES}/first-frozen-integrity.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False))
