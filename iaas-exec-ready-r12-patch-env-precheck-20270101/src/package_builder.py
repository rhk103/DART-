"""패키지 산출물 빌더 — 민감정보 스캔 매니페스트·SHA256SUMS 생성/검증 (오프라인)."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime

import sensitive_scan

EXCLUDED_FROM_CHECKSUMS = {"SHA256SUMS.txt"}
SKIP_DIRS = {".git", "__pycache__"}


def iter_files(package_dir: str):
    rows = []
    for root, dirs, files in os.walk(package_dir):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(files):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, package_dir).replace(os.sep, "/")
            if rel in EXCLUDED_FROM_CHECKSUMS:
                continue
            with open(full, "rb") as fh:
                data = fh.read()
            rows.append((rel, len(data), hashlib.sha256(data).hexdigest()))
    rows.sort(key=lambda r: r[0])
    return rows


def write_sha256sums(package_dir: str) -> str:
    rows = iter_files(package_dir)
    out = os.path.join(package_dir, "SHA256SUMS.txt")
    with open(out, "w", encoding="utf-8") as fh:
        for rel, _size, digest in rows:
            fh.write(f"{digest}  {rel}\n")
    return out


def verify_sha256sums(package_dir: str) -> dict:
    out = os.path.join(package_dir, "SHA256SUMS.txt")
    if not os.path.isfile(out):
        return {"ok": False, "reason": "SHA256SUMS_MISSING", "entries": 0}
    problems = []
    count = 0
    with open(out, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            digest, rel = line.split("  ", 1)
            path = os.path.join(package_dir, rel)
            if not os.path.isfile(path):
                problems.append(f"MISSING:{rel}")
                continue
            with open(path, "rb") as f:
                actual = hashlib.sha256(f.read()).hexdigest()
            if actual != digest:
                problems.append(f"MISMATCH:{rel}")
            count += 1
    return {"ok": not problems, "entries": count, "problems": problems}


def write_scan_manifest(package_dir: str, case_id: str, scanned_at: str | None = None) -> dict:
    scanned_at = scanned_at or datetime.now().astimezone().isoformat(timespec="seconds")
    manifest = sensitive_scan.build_manifest(package_dir, case_id, scanned_at)
    out = os.path.join(package_dir, "05-SENSITIVE-SCAN.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return manifest


def main(argv) -> int:
    if len(argv) < 2:
        print("usage: package_builder.py <package_dir> [case_id] [scanned_at_kst]", file=sys.stderr)
        return 2
    package_dir = os.path.abspath(argv[1])
    case_id = argv[2] if len(argv) > 2 else "IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2"
    scanned_at = argv[3] if len(argv) > 3 else None
    manifest = write_scan_manifest(package_dir, case_id, scanned_at)
    sums = write_sha256sums(package_dir)
    verify = verify_sha256sums(package_dir)
    print(
        json.dumps(
            {
                "scan_result": manifest["result"],
                "scan_total_hits": manifest["total_hits"],
                "scanned_files_count": manifest["scanned_files_count"],
                "patterns_checked_count": manifest["patterns_checked_count"],
                "pattern_boolean_key_count": manifest["pattern_boolean_key_count"],
                "one_to_one": manifest["pattern_count_boolean_keys_one_to_one"],
                "checksums_file": sums,
                "checksums_entries": verify["entries"],
                "checksums_ok": verify["ok"],
                "checksums_problems": verify.get("problems", []),
            },
            ensure_ascii=False,
        )
    )
    return 0 if (manifest["total_hits"] == 0 and verify["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
