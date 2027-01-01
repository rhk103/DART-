#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only 905-entry preservation scanner for IAAS C1 R2-A.

Baseline = /workspace/downloads/iaas-real-execution-bridge-01-r8-1/preservation-after.json (870 entries)
           + /workspace/downloads/iaas-real-execution-bridge-01-r8-1/ (35 files)
Writes NOTHING to any preserved path. Output JSON written to the given --out path only.
"""
import argparse, hashlib, json, os, sys
from datetime import datetime, timezone, timedelta

ROOT = "/workspace"
KST = timezone(timedelta(hours=9))
P870 = "/workspace/downloads/iaas-real-execution-bridge-01-r8-1/preservation-after.json"
R81_DIR = "/workspace/downloads/iaas-real-execution-bridge-01-r8-1"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_870():
    d = json.load(open(P870, encoding="utf-8"))
    seen = {}
    order = []
    for set_name, s in d.get("sets", {}).items():
        for f in s.get("files", []):
            p = f.get("path")
            if p in seen:
                seen[p]["sets"].append(set_name)
                continue
            order.append(p)
            seen[p] = {"path": p, "bytes": f.get("bytes"), "sha256": f.get("sha256"),
                       "recorded_sha256": f.get("recorded_sha256", f.get("sha256")),
                       "sets": [set_name]}
    return seen, order


def load_r81():
    sums = {}
    for line in open(os.path.join(R81_DIR, "SHA256SUMS.txt"), encoding="utf-8"):
        line = line.rstrip("\n")
        if line.strip():
            h, name = line.split(None, 1)
            sums[name.strip()] = h.strip()
    entries = {}
    for name, h in sums.items():
        entries["downloads/iaas-real-execution-bridge-01-r8-1/" + name] = {"sha256": h, "recorded_sha256": h}
    extra = "downloads/iaas-real-execution-bridge-01-r8-1/SHA256SUMS.txt"
    entries[extra] = {"sha256": None, "recorded_sha256": None}
    return entries, sums


def scan():
    seen, order = load_870()
    r81, sums = load_r81()
    rows = []
    changed = missing = 0
    total_bytes = 0
    for p in order:
        e = seen[p]
        full = os.path.join(ROOT, p)
        if not os.path.isfile(full):
            rows.append({"path": p, "status": "MISSING"}); missing += 1; continue
        b = os.path.getsize(full); h = sha256_file(full)
        total_bytes += b
        rec = e.get("recorded_sha256") or e.get("sha256")
        ok = (h == rec) and (b == e.get("bytes"))
        if not ok: changed += 1
        rows.append({"path": p, "bytes": b, "sha256": h, "recorded_sha256": rec,
                     "status": "OK" if ok else "CHANGED", "sets": e["sets"]})
    r81_bytes = 0
    r81_files = sorted(os.listdir(R81_DIR))
    recorded_names = set(sums.keys()) | {"SHA256SUMS.txt"}
    added = [n for n in r81_files if n not in recorded_names]
    for name in sorted(recorded_names):
        p = "downloads/iaas-real-execution-bridge-01-r8-1/" + name
        full = os.path.join(R81_DIR, name)
        if not os.path.isfile(full):
            rows.append({"path": p, "status": "MISSING"}); missing += 1; continue
        b = os.path.getsize(full); h = sha256_file(full); r81_bytes += b
        if name in sums:
            ok = (h == sums[name]); rec = sums[name]
        else:
            ok = True; rec = h
        if not ok: changed += 1
        rows.append({"path": p, "bytes": b, "sha256": h, "recorded_sha256": rec,
                     "status": "OK" if ok else "CHANGED", "sets": ["R8_1_DELIVERABLES_35"]})
    return {
        "record_type": "IAAS_C1_R2A_PRESERVATION_SCAN",
        "schema": "iaas-c1-r2a.preservation-scan.1",
        "captured_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "read_only": True,
        "root": ROOT,
        "baseline": {"entries": 905, "bytes": 44750230,
                     "breakdown": {"preserved_870_entries": 870, "preserved_870_bytes": 42368874,
                                   "r8_1_deliverables_entries": 35, "r8_1_deliverables_bytes": 2381356}},
        "observed": {"entries": len(rows), "bytes": total_bytes + r81_bytes,
                     "preserved_870_entries": len(order), "preserved_870_bytes": total_bytes,
                     "r8_1_entries": len(recorded_names), "r8_1_bytes": r81_bytes},
        "result": {"changed": changed, "missing": missing, "added_in_r8_1_dir": len(added),
                   "added_names": added,
                   "all_identical": changed == 0 and missing == 0 and len(added) == 0,
                   "bytes_match": (total_bytes + r81_bytes) == 44750230 and len(rows) == 905},
        "note": "단일 시점 관측 스냅샷이며 전후 두 시점의 파일별 SHA-256 동일성만 입증한다. 이 스크립트는 보존 경로에 아무것도 쓰지 않는다. R2-A 패키지 디렉터리는 905 기준선 밖이다.",
        "entries": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = scan()
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ("captured_at_kst", "observed", "result")}, ensure_ascii=False))
    return 0 if res["result"]["all_identical"] and res["result"]["bytes_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
