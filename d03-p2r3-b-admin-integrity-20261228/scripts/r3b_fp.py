#!/usr/bin/env python3
"""D-03 R3-B 지문 산출 — 소스(추적 파일)·api dist·admin dist·결합 지문, 변경 13파일 목록."""
import hashlib, json, os, re, subprocess

BASE = "/workspace/.tmp/d03_r3b"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
ADMIN = f"{TREE}/artifacts/dart-admin"
OUT = f"{BASE}/results"


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def manifest_hash(entries):
    return sha_bytes(("\n".join(entries) + "\n").encode("utf-8"))


def walk_files(root):
    out = []
    for d, dirs, files in os.walk(root):
        dirs.sort()
        for name in sorted(files):
            full = os.path.join(d, name)
            if os.path.islink(full):
                continue
            out.append(os.path.relpath(full, root))
    return sorted(out)


def norm_stamp(buf):
    text = buf.decode("utf-8", "replace")
    text = re.sub(r"version=\d{8}-\d{4} commit=[0-9a-f]+ buildTime=[^\"'\n]+", "STAMP", text)
    text = re.sub(r"20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", "TIME", text)
    text = re.sub(r"commit=[0-9a-f]{7,40}", "commit=SHA", text)
    text = re.sub(r"20\d{2}\d{2}\d{2}-\d{4}", "VERSION", text)
    return text.encode("utf-8")


def group(dist_root, normalize=False):
    entries_raw, entries_norm = [], []
    for rel in walk_files(dist_root):
        full = os.path.join(dist_root, rel)
        with open(full, "rb") as f:
            buf = f.read()
        entries_raw.append(f"{sha_bytes(buf)}  {rel}")
        if normalize and re.search(r"\.m?js$", rel):
            entries_norm.append(f"{sha_bytes(norm_stamp(buf))}  {rel}")
        else:
            entries_norm.append(f"{sha_bytes(buf)}  {rel}")
    return entries_raw, entries_norm


# 1) source (tracked files)
tracked = subprocess.run(["git", "-C", TREE, "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
source_entries = []
changed_hashes = {}
changed = subprocess.run(["git", "-C", TREE, "diff", "--name-only", "r2g", "r3b"], capture_output=True, text=True, check=True).stdout.splitlines()
changed_set = set(changed)
for rel in tracked:
    full = os.path.join(TREE, rel)
    h = sha_file(full)
    source_entries.append(f"{h}  {rel}")
    if rel in changed_set:
        changed_hashes[rel] = {"sha256": h, "bytes": os.path.getsize(full)}
with open(f"{OUT}/source-files-final.sha256", "w") as f:
    f.write("\n".join(sorted(source_entries)) + "\n")
source_fp = manifest_hash(sorted(source_entries))

# 2) api dist
api_raw, api_norm = group(f"{API}/dist", normalize=True)
with open(f"{OUT}/api-dist-files-final.sha256", "w") as f:
    f.write("\n".join(api_raw) + "\n")
api_raw_fp = manifest_hash(api_raw)
api_norm_fp = manifest_hash(api_norm)

# 3) admin dist
admin_raw, _ = group(f"{ADMIN}/dist/public", normalize=False)
with open(f"{OUT}/admin-dist-files-final.sha256", "w") as f:
    f.write("\n".join(admin_raw) + "\n")
admin_fp = manifest_hash(admin_raw)

# 4) combined single fingerprint (raw & normalized) — 1769 files
combined_raw = [f"{sha_bytes(open(os.path.join(TREE, rel),'rb').read())}  src/{rel}" for rel in sorted(tracked)] \
    + [f"  ".join([e.split("  ")[0], f"api-dist/{e.split('  ',1)[1]}"]) for e in sorted(api_raw)] \
    + [f"  ".join([e.split("  ")[0], f"admin-dist/{e.split('  ',1)[1]}"]) for e in sorted(admin_raw)]
combined_norm = [f"{sha_bytes(open(os.path.join(TREE, rel),'rb').read())}  src/{rel}" for rel in sorted(tracked)] \
    + [f"  ".join([e.split("  ")[0], f"api-dist/{e.split('  ',1)[1]}"]) for e in sorted(api_norm)] \
    + [f"  ".join([e.split("  ")[0], f"admin-dist/{e.split('  ',1)[1]}"]) for e in sorted(admin_raw)]
combined_raw_fp = manifest_hash(combined_raw)
combined_norm_fp = manifest_hash(combined_norm)
with open(f"{OUT}/final-single-fingerprint-final.manifest.sha256", "w") as f:
    f.write("\n".join(combined_raw) + "\n")
with open(f"{OUT}/final-single-fingerprint-normalized.manifest.sha256", "w") as f:
    f.write("\n".join(combined_norm) + "\n")

head = subprocess.run(["git", "-C", TREE, "rev-parse", "r3b"], capture_output=True, text=True, check=True).stdout.strip()
r2g_commit = subprocess.run(["git", "-C", TREE, "rev-parse", "r2g"], capture_output=True, text=True, check=True).stdout.strip()
p0_commit = subprocess.run(["git", "-C", TREE, "rev-parse", "p0"], capture_output=True, text=True, check=True).stdout.strip()
result = {
    "tree": TREE, "commits": {"p0": p0_commit, "r2g": r2g_commit, "r3b": head},
    "source": {"files": len(tracked), "manifestSha256": source_fp, "manifest": "results/source-files-final.sha256"},
    "apiDist": {"files": len(api_raw), "rawManifestSha256": api_raw_fp, "normalizedManifestSha256": api_norm_fp, "manifest": "results/api-dist-files-final.sha256"},
    "adminDist": {"files": len(admin_raw), "rawManifestSha256": admin_fp, "manifest": "results/admin-dist-files-final.sha256"},
    "combined": {"files": len(combined_raw), "rawSha256": combined_raw_fp, "normalizedSha256": combined_norm_fp,
                 "rawManifest": "results/final-single-fingerprint-final.manifest.sha256",
                 "normalizedManifest": "results/final-single-fingerprint-normalized.manifest.sha256"},
    "patch": {"file": "r3b-from-r2g.patch", "files": len(changed), "bytes": os.path.getsize(f"{BASE}/r3b-from-r2g.patch"), "sha256": sha_file(f"{BASE}/r3b-from-r2g.patch")},
    "changedSourceHashes": changed_hashes,
}
with open(f"{OUT}/fingerprints.json", "w") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(json.dumps({k: v for k, v in result.items() if k != "changedSourceHashes"}, ensure_ascii=False, indent=1))
