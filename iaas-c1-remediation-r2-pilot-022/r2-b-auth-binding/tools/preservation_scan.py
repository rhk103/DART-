#!/usr/bin/env python3
"""Read-only 905-entry preservation scanner for IAAS C1 R2-B.

Re-hashes the 905 baseline entries recorded by the R1 package
(downloads/iaas-c1-remediation-design-r1-20261231/evidence/preservation-905-before.json)
against /workspace and writes ONE output JSON (the --out path).
It never writes to any preserved path.
"""
import argparse
import datetime
import hashlib
import json
import os

ROOT = "/workspace"
R1_BEFORE = os.path.join(
    ROOT,
    "downloads/iaas-c1-remediation-design-r1-20261231/evidence/preservation-905-before.json",
)
R81_PREFIX = "downloads/iaas-real-execution-bridge-01-r8-1/"


def kst_now():
    tz = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S+09:00")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    baseline = json.load(open(R1_BEFORE, encoding="utf-8"))
    base_entries = baseline["entries"]
    assert len(base_entries) == 905, len(base_entries)
    assert sum(e["bytes"] for e in base_entries) == 44750230

    entries = []
    changed = missing = 0
    total_bytes = 0
    for e in base_entries:
        p = os.path.join(ROOT, e["path"])
        if not os.path.isfile(p) or os.path.islink(p):
            missing += 1
            entries.append({"path": e["path"], "status": "MISSING", "recorded_sha256": e["sha256"]})
            continue
        obs_bytes = os.path.getsize(p)
        obs_sha = sha256_file(p)
        total_bytes += obs_bytes
        ok = obs_bytes == e["bytes"] and obs_sha == e["sha256"]
        if not ok:
            changed += 1
        entries.append(
            {
                "path": e["path"],
                "bytes": obs_bytes,
                "sha256": obs_sha,
                "recorded_sha256": e["sha256"],
                "status": "OK" if ok else "CHANGED",
                "sets": e.get("sets", []),
            }
        )

    base_r81 = {e["path"] for e in base_entries if e["path"].startswith(R81_PREFIX)}
    r81_dir = os.path.join(ROOT, "downloads/iaas-real-execution-bridge-01-r8-1")
    added_names = []
    for dirpath, _dirnames, filenames in os.walk(r81_dir):
        for fn in filenames:
            rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
            if rel not in base_r81 and rel not in added_names:
                added_names.append(rel)
    added_names.sort()

    out = {
        "record_type": "IAAS_C1_R2B_PRESERVATION_SCAN",
        "schema": "iaas-c1-r2b.preservation-scan.1",
        "captured_at_kst": kst_now(),
        "read_only": True,
        "root": ROOT,
        "baseline_source": "downloads/iaas-c1-remediation-design-r1-20261231/evidence/preservation-905-before.json",
        "baseline": {"entries": 905, "bytes": 44750230},
        "observed": {"entries": len(base_entries), "bytes": total_bytes},
        "result": {
            "changed": changed,
            "missing": missing,
            "added_in_r8_1_dir": len(added_names),
            "added_names": added_names,
            "all_identical": changed == 0 and missing == 0 and len(added_names) == 0,
            "bytes_match": total_bytes == 44750230,
        },
        "note": "단일 시점 관측 스냅샷이며 전후 두 시점의 파일별 SHA-256 동일성만 입증한다. 이 스크립트는 보존 경로에 아무것도 쓰지 않는다.",
        "entries": entries,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out["result"], ensure_ascii=False))
    print("observed", out["observed"], "captured", out["captured_at_kst"])


if __name__ == "__main__":
    main()
