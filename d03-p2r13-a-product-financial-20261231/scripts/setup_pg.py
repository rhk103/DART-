#!/usr/bin/env python3
"""Sandbox-only PostgreSQL 18.7 official PGDG/Debian .deb fetch + unprivileged extract."""
import gzip, hashlib, json, lzma, os, re, subprocess, sys, urllib.request

BASE = "/workspace/.tmp/d03_r13a"
SETUP = f"{BASE}/pgsetup"
SYSROOT = f"{SETUP}/sysroot"
os.makedirs(SETUP, exist_ok=True)
os.makedirs(SYSROOT, exist_ok=True)

def fetch(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "d03-r2g-sandbox/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk: break
            f.write(chunk)
    return os.path.getsize(dest)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def parse_stanzas(text):
    out = []
    for block in text.split("\n\n"):
        st = {}
        key = None
        for line in block.splitlines():
            if not line: continue
            if line[0] in " \t":
                continue
            if ":" in line:
                k, v = line.split(":", 1)
                st[k.strip()] = v.strip()
        if "Package" in st: out.append(st)
    return out

report = {"components": []}

# --- PGDG postgresql-18 ---
pgdg_idx = f"{SETUP}/Packages.gz"
fetch("https://apt.postgresql.org/pub/repos/apt/dists/trixie-pgdg/main/binary-amd64/Packages.gz", pgdg_idx)
report["pgdgIndex"] = {"sha256": sha256(pgdg_idx), "bytes": os.path.getsize(pgdg_idx)}
text = gzip.open(pgdg_idx, "rt", encoding="utf-8", errors="replace").read()
stanzas = parse_stanzas(text)
target = [s for s in stanzas if s.get("Package") == "postgresql-18" and s.get("Version") == "18.7-1.pgdg13+5"]
assert len(target) == 1, f"postgresql-18 stanza count {len(target)}"
def grab(st, base_url):
    fname = st["Filename"]
    deb = f"{SETUP}/{os.path.basename(fname)}"
    url = f"{base_url}/{fname}"
    fetch(url, deb)
    got = sha256(deb)
    ok = got == st["SHA256"]
    assert ok, f"sha mismatch {fname}: {got} != {st['SHA256']}"
    subprocess.run(["dpkg-deb", "-x", deb, SYSROOT], check=True)
    rec = {"package": st["Package"], "version": st["Version"], "url": url, "deb": deb,
           "bytes": os.path.getsize(deb), "sha256": got, "indexShaMatch": ok}
    report["components"].append(rec)
    print("OK", st["Package"], st["Version"], got[:16])
grab(target[0], "https://apt.postgresql.org/pub/repos/apt")

# --- Debian trixie libs ---
deb_idx = f"{SETUP}/Packages.xz"
fetch("https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz", deb_idx)
report["debianIndex"] = {"sha256": sha256(deb_idx), "bytes": os.path.getsize(deb_idx)}
with lzma.open(deb_idx, "rt", encoding="utf-8", errors="replace") as f:
    dtext = f.read()
dstanzas = parse_stanzas(dtext)
want = [("libicu76", "76.1-4"), ("libnuma1", "2.0.19-1"), ("liburing2", "2.9-1"),
        ("libxslt1.1", "1.1.35-1.2+deb13u3"), ("libnss-wrapper", "1.1.16-1")]
bykey = {}
for s in dstanzas:
    bykey.setdefault((s.get("Package"), s.get("Version")), s)
for pkg, ver in want:
    st = bykey.get((pkg, ver))
    if st is None:
        cands = sorted({s.get("Version") for s in dstanzas if s.get("Package") == pkg})
        print("MISSING", pkg, ver, "available:", cands[-5:])
        sys.exit(2)
    grab(st, "https://deb.debian.org/debian")

for p in [f"{SYSROOT}/usr/lib/postgresql/18/bin/postgres", f"{SYSROOT}/usr/lib/postgresql/18/bin/initdb",
          f"{SYSROOT}/usr/lib/postgresql/18/bin/pg_ctl", f"{SYSROOT}/usr/lib/x86_64-linux-gnu/libnss_wrapper.so"]:
    assert os.path.exists(p), f"missing {p}"
    report.setdefault("binaries", {})[os.path.basename(p)] = os.path.getsize(p)
with open(f"{SETUP}/setup-report.json", "w") as f:
    json.dump(report, f, indent=1)
print("SETUP_OK")
