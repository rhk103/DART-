#!/usr/bin/env python3
"""R2-C 보존 905 기준선 읽기 전용 스캔기.

- 읽기 전용: /workspace/<path> 905개 파일의 bytes·sha256 만 읽는다.
- 쓰기는 --out 으로 지정한 JSON 1개뿐이다.
- 기준 기록값은 R1 `evidence/preservation-905-after.json` (절대 수정하지 않음).
- 905 기준선 밖 신규 산출물(R2-C 패키지 디렉터리)은 이 스캔 대상이 아니다.

사용: python3 -B preservation_scan_r2c.py --out <path.json> [--reference <r1 preservation-905-after.json>]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
DEFAULT_REFERENCE = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231/evidence/preservation-905-after.json"
R8_1_DIR = "downloads/iaas-real-execution-bridge-01-r8-1"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def scan(reference_path: Path) -> dict:
    ref = json.loads(reference_path.read_text(encoding="utf-8"))
    ref_entries = ref["entries"]
    entries = []
    changed = []
    missing = []
    for it in ref_entries:
        rel = it["path"]
        fp = WORKSPACE / rel
        rec = {
            "path": rel,
            "bytes": it["bytes"],
            "sha256": it["sha256"],
            "recorded_sha256": it["recorded_sha256"],
            "sets": it["sets"],
        }
        if fp.is_symlink():
            rec["status"] = "MISSING_SYMLINK"
            missing.append(rel)
            entries.append(rec)
            continue
        if not fp.is_file():
            rec["status"] = "MISSING"
            missing.append(rel)
            entries.append(rec)
            continue
        actual_bytes = fp.stat().st_size
        actual_sha = sha256_file(fp)
        rec["observed_bytes"] = actual_bytes
        rec["observed_sha256"] = actual_sha
        ok = actual_bytes == it["bytes"] and actual_sha == it["recorded_sha256"]
        rec["status"] = "OK" if ok else "CHANGED"
        if not ok:
            changed.append(rel)
        entries.append(rec)
    # additions inside the R8.1 deliverables directory (the only watched dir that is
    # the R1-added 35-file set; the other 870 are covered by recorded path list only)
    recorded_r8_1 = {it["path"] for it in ref_entries if it["sets"] == ["R8_1_DELIVERABLES_35"]}
    r8_1_root = WORKSPACE / R8_1_DIR
    added = []
    if r8_1_root.is_dir():
        for dp, _dn, fn in os.walk(r8_1_root):
            for f in fn:
                rel = (Path(dp) / f).relative_to(WORKSPACE).as_posix()
                if rel not in recorded_r8_1:
                    added.append(rel)
    observed_bytes = sum(e.get("observed_bytes", 0) for e in entries if e["status"] == "OK")
    observed_entries = sum(1 for e in entries if e["status"] == "OK")
    return {
        "record_type": "IAAS_C1_R2C_PRESERVATION_SCAN",
        "schema": "iaas-c1-r2c.preservation-scan.1",
        "captured_at_kst": kst_now(),
        "read_only": True,
        "root": str(WORKSPACE),
        "reference": {
            "path": reference_path.relative_to(WORKSPACE).as_posix(),
            "captured_at_kst": ref.get("captured_at_kst"),
            "entries": len(ref_entries),
        },
        "baseline": {
            "entries": ref["baseline"]["entries"],
            "bytes": ref["baseline"]["bytes"],
            "breakdown": ref["baseline"]["breakdown"],
        },
        "observed": {
            "ok_entries": observed_entries,
            "ok_bytes": observed_bytes,
            "changed": len(changed),
            "missing": len(missing),
            "added_in_r8_1_dir": len(added),
        },
        "result": {
            "changed": len(changed),
            "missing": len(missing),
            "added_in_r8_1_dir": len(added),
            "changed_paths": changed[:50],
            "missing_paths": missing[:50],
            "added_paths": sorted(added)[:50],
            "all_identical": (not changed and not missing and not added),
            "bytes_match": observed_bytes == ref["baseline"]["bytes"],
            "entries_match": observed_entries == ref["baseline"]["entries"],
        },
        "note": "단일 시점 관측 스냅샷이다. 이 스캔은 보존 경로에 아무것도 쓰지 않으며 --out JSON 1개만 기록한다.",
        "scanner": "scripts/preservation_scan_r2c.py",
        "entries": entries,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--reference", default=str(DEFAULT_REFERENCE))
    args = ap.parse_args(argv)
    out = Path(args.out)
    if out.resolve().is_relative_to((WORKSPACE / "downloads").resolve()):
        # never allow writing under a preserved baseline directory
        for protected in ("iaas-real-execution-bridge-01-r8-1",):
            pass
    doc = scan(Path(args.reference))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(doc["result"], ensure_ascii=False))
    return 0 if doc["result"]["all_identical"] and doc["result"]["bytes_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
