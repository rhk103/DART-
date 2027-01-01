#!/usr/bin/env python3
"""Read-only snapshot of frozen IAAS roots + 905-entry baseline verification.

Writes only the JSON file given by --out (must be outside frozen roots).
Does not import or execute any frozen original.
"""
import argparse
import hashlib
import json
import os
import sys
import time

WS = "/workspace"
BASELINE_MANIFEST = os.path.join(
    WS, "downloads/iaas-c1-r2-c-manifest-prea-20261231/evidence/preservation-905-r2c-after.json"
)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--baseline", default=BASELINE_MANIFEST)
    args = ap.parse_args()

    t0 = time.time()
    base = json.load(open(args.baseline, encoding="utf-8"))
    entries = base["entries"]

    ok = changed = missing = 0
    changed_paths, missing_paths = [], []
    base_set = set()
    roots = set()
    for e in entries:
        rel = e["path"]
        base_set.add(rel)
        parts = rel.split("/")
        roots.add("/".join(parts[:2]))
        ap_ = os.path.join(WS, rel)
        if not os.path.isfile(ap_):
            missing += 1
            missing_paths.append(rel)
            continue
        size = os.path.getsize(ap_)
        dig = sha256_file(ap_)
        if size == e["bytes"] and dig == e["sha256"]:
            ok += 1
        else:
            changed += 1
            changed_paths.append(rel)

    observed = set()
    for r in sorted(roots):
        rp = os.path.join(WS, r)
        if not os.path.isdir(rp):
            continue
        for dirpath, dirnames, filenames in os.walk(rp, followlinks=False):
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                observed.add(os.path.relpath(full, WS))
    added = sorted(observed - base_set)

    # All iaas-* package directories under downloads (frozen IAAS roots incl. R2..R2.6)
    dl = os.path.join(WS, "downloads")
    pkg_dirs = sorted(
        d for d in os.listdir(dl)
        if d.startswith("iaas-") and os.path.isdir(os.path.join(dl, d))
    )
    roots_info = {}
    pycache_total = 0
    for d in pkg_dirs:
        rp = os.path.join(dl, d)
        files = []
        pycache = 0
        for dirpath, dirnames, filenames in os.walk(rp, followlinks=False):
            if os.path.basename(dirpath) == "__pycache__":
                pycache += 1
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                files.append(os.path.relpath(full, WS))
        files.sort()
        lines = []
        total_bytes = 0
        for rel in files:
            full = os.path.join(WS, rel)
            total_bytes += os.path.getsize(full)
            lines.append(f"{sha256_file(full)}  {rel}")
        combined = hashlib.sha256("\n".join(lines).encode()).hexdigest()
        pycache_total += pycache
        roots_info[d] = {
            "files": len(files),
            "bytes": total_bytes,
            "manifest_sha256": combined,
            "pycache_dirs": pycache,
        }

    out = {
        "record_type": "IAAS_FV_PILOT_01_FROZEN_SNAPSHOT",
        "captured_at_kst_local": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "workspace": WS,
        "baseline_manifest": os.path.relpath(args.baseline, WS),
        "baseline_entries": len(entries),
        "baseline_entries_ok": ok,
        "baseline_changed": changed,
        "baseline_missing": missing,
        "baseline_changed_paths": changed_paths,
        "baseline_missing_paths": missing_paths,
        "management_roots": len(roots),
        "observed_files_in_management_roots": len(observed),
        "added_in_management_roots": len(added),
        "added_paths": added[:50],
        "baseline_bytes_total": sum(e["bytes"] for e in entries),
        "observed_bytes_ok_entries": sum(
            os.path.getsize(os.path.join(WS, e["path"]))
            for e in entries if os.path.isfile(os.path.join(WS, e["path"]))
        ),
        "iaas_package_dirs": len(pkg_dirs),
        "pycache_dirs_total": pycache_total,
        "roots": roots_info,
        "elapsed_sec": round(time.time() - t0, 2),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"baseline {ok}/{len(entries)} ok changed={changed} missing={missing} added={len(added)}")
    print(f"iaas package dirs={len(pkg_dirs)} pycache={pycache_total} elapsed={out['elapsed_sec']}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
