#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R1 — 보존 대상(361 / 26 / 기존 READINESS-01 19파일) 전후 SHA-256 대조 도구.

사용(읽기 전용, 쓰기는 --out JSON 한 곳만):
  python3 -I -B -S hash_verify.py snapshot --out <before.json>
  python3 -I -B -S hash_verify.py compare --before <before.json> --out <hash-verification-r1.json>

대상 판정 기준:
  - 361 파일: 기존 `preserved-361-baseline.json`의 `files_361` 목록(rel_to_downloads → /workspace/downloads/<rel>)
  - 26 파일: 기존 `legacy-26-dependencies.json`의 `files` 목록
  - 19 파일: `/workspace/downloads/iaas-independent-execution-readiness-01/` 디렉터리의 파일 전체(19개)
집계(aggregate)는 sorted `"{sha256}  {rel}\n"` 문자열의 SHA-256(기존 기준선과 동일 방식).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

DOWNLOADS = Path("/workspace/downloads")
OLD_R01 = DOWNLOADS / "iaas-independent-execution-readiness-01"
BASELINE_361 = OLD_R01 / "preserved-361-baseline.json"
LEGACY_26 = OLD_R01 / "legacy-26-dependencies.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def aggregate(rows: list[dict]) -> str:
    rows_sorted = sorted(rows, key=lambda r: r["rel"])
    text = "".join(f"{r['sha256']}  {r['rel']}\n" for r in rows_sorted)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_targets() -> dict:
    b = json.loads(BASELINE_361.read_text(encoding="utf-8"))
    l = json.loads(LEGACY_26.read_text(encoding="utf-8"))
    t361 = [{"rel": r["rel_to_downloads"], "bytes": r["bytes"], "sha256": r["sha256"]} for r in b["files_361"]]
    t26 = [{"rel": r["rel_to_downloads"], "bytes": r["bytes"], "sha256": r["sha256"]} for r in l["files"]]
    t19 = []
    for name in sorted(os.listdir(OLD_R01)):
        p = OLD_R01 / name
        if p.is_file():
            t19.append({"rel": name, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    return {"361": t361, "26": t26, "19": t19}


def measure(set_name: str, rows: list[dict]) -> dict:
    measured = []
    for r in rows:
        p = DOWNLOADS / r["rel"] if set_name != "19" else OLD_R01 / r["rel"]
        if not p.is_file():
            measured.append({"rel": r["rel"], "exists": False})
            continue
        measured.append({"rel": r["rel"], "exists": True, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    missing_now = [m["rel"] for m in measured if not m["exists"]]
    changed = [m["rel"] for m, r in zip(measured, rows)
               if m["exists"] and (m["sha256"] != r["sha256"] or m["bytes"] != r["bytes"])]
    present = [m for m in measured if m["exists"]]
    return {
        "expected_count": len(rows),
        "measured_present": len(present),
        "missing_against_expected_list": missing_now,
        "changed_against_expected_list": changed,
        "expected_aggregate_sha256": aggregate(rows),
        "measured_aggregate_sha256": aggregate(present) if not missing_now else None,
        "expected_total_bytes": sum(r["bytes"] for r in rows),
        "measured_total_bytes": sum(m["bytes"] for m in present),
        "matches_expected_list": (not missing_now and not changed),
        "files": measured,
    }


def cmd_snapshot(args: argparse.Namespace) -> int:
    targets = build_targets()
    snap = {"record_type": "IAAS_READINESS_01_R1_HASH_SNAPSHOT", "targets": targets,
            "measurement": {k: measure(k, v) for k, v in targets.items()}}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    summary = {k: {kk: vv for kk, vv in v.items() if kk != "files"} for k, v in snap["measurement"].items()}
    print(json.dumps({"snapshot": str(out), "summary": summary}, ensure_ascii=False))
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    after_targets = build_targets()
    result = {"record_type": "IAAS_READINESS_01_R1_HASH_VERIFICATION",
              "method": "python3 -I -B -S; per-file SHA-256 + sorted aggregate (\"{sha256}  {rel}\\n\"); read-only",
              "sets": {}}
    all_ok = True
    for name in ("361", "26", "19"):
        bmap = {r["rel"]: r for r in before["targets"][name]}
        amap = {r["rel"]: r for r in after_targets[name]}
        bm = before["measurement"][name]
        am = measure(name, after_targets[name])
        changed = sorted(k for k in bmap if k in amap and bmap[k].get("sha256") != amap[k].get("sha256"))
        missing = sorted(k for k in bmap if k not in amap)
        added = sorted(k for k in amap if k not in bmap)
        identical = (not changed and not missing and not added
                     and bm["measured_aggregate_sha256"] == am["measured_aggregate_sha256"]
                     and am["matches_expected_list"])
        all_ok = all_ok and identical
        result["sets"][name] = {
            "files": am["expected_count"],
            "bytes": am["measured_total_bytes"],
            "before_aggregate_sha256": bm["measured_aggregate_sha256"],
            "after_aggregate_sha256": am["measured_aggregate_sha256"],
            "expected_aggregate_sha256": am["expected_aggregate_sha256"],
            "identical": identical,
            "changed": changed, "missing": missing, "added": added,
            "changed_count": len(changed), "missing_count": len(missing), "added_count": len(added),
            "matches_frozen_expected_list": am["matches_expected_list"],
            "per_file_unchanged": sum(1 for r in am["files"] if r["exists"] and bmap.get(r["rel"], {}).get("sha256") == r["sha256"]),
        }
    result["all_identical"] = all_ok
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "all_identical": all_ok,
                      "sets": {k: {kk: v[kk] for kk in ("files", "identical", "changed_count", "missing_count", "added_count", "after_aggregate_sha256")} for k, v in result["sets"].items()}},
                     ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", allow_abbrev=False)
    s.add_argument("--out", required=True)
    c = sub.add_parser("compare", allow_abbrev=False)
    c.add_argument("--before", required=True)
    c.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "snapshot":
        return cmd_snapshot(args)
    return cmd_compare(args)


if __name__ == "__main__":
    raise SystemExit(main())
