#!/usr/bin/env python3
"""R2-C — 905 보존 before/after 스캔 비교 JSON 생성기."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PKG = Path("/workspace/downloads/iaas-c1-r2-c-manifest-prea-20261231")
BEFORE = PKG / "evidence/preservation-905-r2c-before.json"
AFTER = PKG / "evidence/preservation-905-r2c-after.json"
OUT = PKG / "evidence/preservation-905-r2c-comparison.json"


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def main() -> int:
    b = json.loads(BEFORE.read_text(encoding="utf-8"))
    a = json.loads(AFTER.read_text(encoding="utf-8"))
    bmap = {e["path"]: e for e in b["entries"]}
    amap = {e["path"]: e for e in a["entries"]}
    diffs = []
    changed = missing = added = 0
    for p, be in bmap.items():
        ae = amap.get(p)
        if ae is None:
            missing += 1
            diffs.append({"path": p, "kind": "MISSING_AFTER"})
            continue
        bs = be.get("observed_sha256", be["recorded_sha256"])
        as_ = ae.get("observed_sha256", ae["recorded_sha256"])
        if bs != as_ or be.get("observed_bytes") != ae.get("observed_bytes"):
            changed += 1
            diffs.append({"path": p, "kind": "CHANGED"})
    for p in amap:
        if p not in bmap:
            added += 1
            diffs.append({"path": p, "kind": "ADDED"})
    doc = {
        "record_type": "IAAS_C1_R2C_PRESERVATION_COMPARISON",
        "schema": "iaas-c1-r2c.preservation-comparison.1",
        "generated_at_kst": kst_now(),
        "before_captured_at_kst": b["captured_at_kst"],
        "after_captured_at_kst": a["captured_at_kst"],
        "comparison_rule": "FULL_VS_FULL_PER_FILE_SHA256 (905 baseline entries; R1 preservation-905-after.json recorded values)",
        "baseline": b["baseline"],
        "before": b["observed"],
        "after": a["observed"],
        "before_vs_after": {"changed": changed, "missing": missing, "added": added, "diffs": diffs[:50]},
        "result": {
            "entries_match": b["baseline"]["entries"] == a["observed"]["ok_entries"] == 905,
            "bytes_match": b["baseline"]["bytes"] == a["observed"]["ok_bytes"] == 44750230,
            "all_identical": (changed == 0 and missing == 0 and added == 0
                              and a["result"]["all_identical"] and b["result"]["all_identical"]),
            "changed_missing_added": f"{changed}/{missing}/{added}",
        },
        "note": "단일 시점 관측 스냅샷 두 개의 파일별 SHA-256 동일성 비교이며, 그 사이 또는 이전의 모든 시각에 변경이 없었다는 보증이 아니다. R2-C 패키지 디렉터리(/workspace/downloads/iaas-c1-r2-c-manifest-prea-20261231/)는 905 기준선 밖 신규 산출물이다.",
        "scanner": "scripts/preservation_scan_r2c.py",
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"result": doc["result"], "before": doc["before_captured_at_kst"], "after": doc["after_captured_at_kst"]}, ensure_ascii=False))
    return 0 if doc["result"]["all_identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
