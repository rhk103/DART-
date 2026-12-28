#!/usr/bin/env python3
"""R2-C fingerprint manifest utility (read-only over isolated tree)."""
import hashlib, os, subprocess, sys, json

TREE = "/workspace/.tmp/d03_r2c/dart"
OUT = "/workspace/.tmp/d03_r2c/results"
BR = "/workspace/downloads/d03-p2r1-g-final-integrated-20261228/results"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def walk_manifest(root, prefix_prefix):
    lines = []
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            lines.append((prefix_prefix + rel, sha_file(p)))
    lines.sort(key=lambda x: x[0].encode())
    return [f"{h}  {rel}\n" for rel, h in lines]

def source_manifest():
    files = subprocess.check_output(["git", "ls-files"], cwd=TREE).decode().splitlines()
    files = sorted(set(files), key=lambda s: s.encode())
    lines = []
    for rel in files:
        p = os.path.join(TREE, rel)
        lines.append(f"{sha_file(p)}  {rel}\n")
    return lines

def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "first"
    src = source_manifest()
    api = walk_manifest(f"{TREE}/artifacts/api-server/dist", "")
    adm = walk_manifest(f"{TREE}/artifacts/dart-admin/dist/public", "")
    api_c = walk_manifest(f"{TREE}/artifacts/api-server/dist", "api-dist/")
    adm_c = walk_manifest(f"{TREE}/artifacts/dart-admin/dist/public", "admin-dist/")
    for name, lines in (("source-files", src), ("api-dist-files", api), ("admin-dist-files", adm)):
        p = f"{OUT}/{name}-{tag}.sha256"
        open(p, "w").write("".join(lines))
    combined = sorted(src + api_c + adm_c, key=lambda s: s.encode())
    cp = f"{OUT}/final-single-fingerprint-{tag}.manifest.sha256"
    open(cp, "w").write("".join(combined))
    res = {
        "tag": tag,
        "source": {"count": len(src), "manifestSha256": sha_file(f"{OUT}/source-files-{tag}.sha256")},
        "apiDist": {"count": len(api), "manifestSha256": sha_file(f"{OUT}/api-dist-files-{tag}.sha256")},
        "adminDist": {"count": len(adm), "manifestSha256": sha_file(f"{OUT}/admin-dist-files-{tag}.sha256")},
        "combined": {"count": len(combined), "sha256": sha_file(cp)},
    }
    print(json.dumps(res, indent=1))

if __name__ == "__main__":
    main()
