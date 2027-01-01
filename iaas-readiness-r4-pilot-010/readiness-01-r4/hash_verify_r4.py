#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R4 — 보존 대상(361 / 26 / 기존 READINESS-01 19파일 / R1 36파일 / R2 41파일 / R3 43파일) 전후 SHA-256 대조 도구.

R2-F 교정(RDR2-N06)과 R1/R2 디렉터리 전수 검증을 유지하고, R4 에서는 기존 READINESS-01-R3 43파일(체크섬 42/42)을
디렉터리 전체 열거 + SHA256SUMS.txt 전수 대조로 추가 검증한다(R4-D / RDR4-M03).

  - changed : 실행 전 실측 존재 + 실행 후 실측 존재, bytes 또는 sha256 다름 (전후 바이트·해시 쌍 기록)
  - missing : 실행 전 실측 존재 → 실행 후 부재
  - added   : 승인된 관측 범위(디렉터리를 실제로 열거한 범위)에서 실행 후 신규 파일
  - 관측하지 않은 범위(목록 밖 디렉터리)는 unobserved 로 표시하고 added 로 세지 않는다.

사용(읽기 전용, 쓰기는 --out JSON 한 곳만):
  python3 -I -B -S hash_verify_r4.py snapshot --out <before.json>
  python3 -I -B -S hash_verify_r4.py compare --before <before.json> --out <hash-verification-r4.json>

합성 복제 대상 검증(RR-59/60)용 라이브러리 함수: snapshot_dir_tree(), diagnose_maps().
실제 361/26/19/R1/R2 대상은 절대 변조하지 않는다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

DOWNLOADS = Path("/workspace/downloads")
OLD_R01 = DOWNLOADS / "iaas-independent-execution-readiness-01"
BASELINE_361 = OLD_R01 / "preserved-361-baseline.json"
LEGACY_26 = OLD_R01 / "legacy-26-dependencies.json"
R1_DIR = DOWNLOADS / "iaas-independent-execution-readiness-01-r1"
R2_DIR = DOWNLOADS / "iaas-independent-execution-readiness-01-r2"
R3_DIR = DOWNLOADS / "iaas-independent-execution-readiness-01-r3"

DIR_SETS = {
    "r1_36": {"dir": R1_DIR, "expected_files": 36, "expected_listed": 35},
    "r2_41": {"dir": R2_DIR, "expected_files": 41, "expected_listed": 40},
    "r3_43": {"dir": R3_DIR, "expected_files": 43, "expected_listed": 42},
}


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


def snapshot_dir_tree(root: Path) -> dict:
    """디렉터리 트리 실측 스냅샷(rel → {bytes, sha256}). 합성 복제 대상 검증(RR-59/60)용."""
    root = Path(root)
    out: dict[str, Any] = {}
    if not root.exists():
        return out
    for dp, _dn, fn in os.walk(root):
        for f in sorted(fn):
            fp = Path(dp) / f
            rel = fp.relative_to(root).as_posix()
            out[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}
    return dict(sorted(out.items()))


def diagnose_maps(pre: dict, post: dict) -> dict:
    """실측 전 맵과 실측 후 맵의 파일별 정확 진단(RR-59/60 및 compare 공용)."""
    changed = []
    for rel in sorted(set(pre) & set(post)):
        if pre[rel].get("bytes") != post[rel].get("bytes") or pre[rel].get("sha256") != post[rel].get("sha256"):
            changed.append({"rel": rel, "pre_bytes": pre[rel].get("bytes"), "pre_sha256": pre[rel].get("sha256"),
                            "post_bytes": post[rel].get("bytes"), "post_sha256": post[rel].get("sha256")})
    missing = [{"rel": rel, "pre_bytes": pre[rel].get("bytes"), "pre_sha256": pre[rel].get("sha256")}
               for rel in sorted(set(pre) - set(post))]
    added = [{"rel": rel, "post_bytes": post[rel].get("bytes"), "post_sha256": post[rel].get("sha256")}
             for rel in sorted(set(post) - set(pre))]
    unchanged = sum(1 for rel in set(pre) & set(post)
                    if pre[rel].get("bytes") == post[rel].get("bytes") and pre[rel].get("sha256") == post[rel].get("sha256"))
    return {"changed": changed, "missing": missing, "added": added, "unchanged_count": unchanged,
            "changed_count": len(changed), "missing_count": len(missing), "added_count": len(added),
            "pre_count": len(pre), "post_count": len(post)}


def expected_targets() -> dict:
    """기대 목록(expected) — 기준선 파일에 기록된 기대 항목."""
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


def measure_set(set_name: str, expected_rows: list[dict]) -> dict:
    """실측(pre 또는 post). 관측 범위: 361/26 = 기대 목록 파일만(디렉터리 비열거), 19 = 디렉터리 전체 열거."""
    rows = []
    for r in expected_rows:
        p = OLD_R01 / r["rel"] if set_name == "19" else DOWNLOADS / r["rel"]
        if not p.is_file():
            rows.append({"rel": r["rel"], "exists": False})
            continue
        rows.append({"rel": r["rel"], "exists": True, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    present_map = {m["rel"]: {"bytes": m["bytes"], "sha256": m["sha256"]} for m in rows if m["exists"]}
    dir_map = None
    dir_listing = None
    if set_name == "19":
        dir_map = snapshot_dir_tree(OLD_R01)
        dir_listing = sorted(os.listdir(OLD_R01))
    missing_vs_expected = [m["rel"] for m in rows if not m["exists"]]
    changed_vs_expected = [m["rel"] for m, r in zip(rows, expected_rows)
                           if m["exists"] and (m["sha256"] != r["sha256"] or m["bytes"] != r["bytes"])]
    return {
        "expected_count": len(expected_rows),
        "present_count": len(present_map),
        "observed_map": present_map,
        "observed_dir_map": dir_map,
        "observed_dir_listing": dir_listing,
        "observed_scope": ("FULL_DIRECTORY_ENUMERATION" if set_name == "19" else "EXPECTED_TARGET_FILES_ONLY"),
        "unobserved_scope": (None if set_name == "19" else "기대 목록 밖 디렉터리는 무단 스캔하지 않음 (added 미관측)"),
        "expected_aggregate_sha256": aggregate(expected_rows),
        "measured_aggregate_sha256": aggregate([{"rel": k, **v} for k, v in sorted(present_map.items())]) if not missing_vs_expected else None,
        "measured_total_bytes": sum(v["bytes"] for v in present_map.values()),
        "missing_against_expected_list": missing_vs_expected,
        "changed_against_expected_list": changed_vs_expected,
        "matches_expected_list": (not missing_vs_expected and not changed_vs_expected),
    }


def dir_set_measure(set_name: str) -> dict:
    """R1/R2/R3 디렉터리 전체 열거 + SHA256SUMS.txt 전수 대조 (읽기 전용)."""
    spec = DIR_SETS[set_name]
    root: Path = spec["dir"]
    fmap = snapshot_dir_tree(root)
    rows = [{"rel": k, **v} for k, v in sorted(fmap.items())]
    sums_path = root / "SHA256SUMS.txt"
    listed: list[str] = []
    bad_lines: list[str] = []
    if sums_path.is_file():
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                bad_lines.append(line)
                continue
            want_sha, rel = parts[0], parts[1].lstrip("*")
            listed.append(rel)
            got = fmap.get(rel)
            if got is None or got["sha256"] != want_sha:
                bad_lines.append(rel)
    listed_set = set(listed)
    unlisted = sorted(k for k in fmap if k not in listed_set and k != "SHA256SUMS.txt")
    missing_listed = sorted(r for r in listed if r not in fmap)
    return {
        "dir": str(root),
        "expected_files": spec["expected_files"],
        "expected_listed": spec["expected_listed"],
        "files": len(fmap),
        "bytes": sum(v["bytes"] for v in fmap.values()),
        "aggregate_sha256": aggregate(rows),
        "file_map": fmap,
        "sha256sums_file": {"path": str(sums_path), "bytes": sums_path.stat().st_size if sums_path.is_file() else None,
                            "sha256": sha256_file(sums_path) if sums_path.is_file() else None},
        "sha256sums_listed_count": len(listed),
        "sha256sums_bad_lines": bad_lines,
        "sha256sums_unlisted_files": unlisted,
        "sha256sums_missing_listed": missing_listed,
        "sha256sums_all_ok": bool(sums_path.is_file() and not bad_lines and not missing_listed and not unlisted),
        "count_matches_expected": len(fmap) == spec["expected_files"] and len(listed) == spec["expected_listed"],
    }


def cmd_snapshot(args: argparse.Namespace) -> int:
    expected = expected_targets()
    pre = {k: measure_set(k, v) for k, v in expected.items()}
    dir_pre = {k: dir_set_measure(k) for k in DIR_SETS}
    snap = {"record_type": "IAAS_READINESS_01_R4_HASH_SNAPSHOT", "schema": "r4.0",
            "generated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
            "expected": expected, "pre_observation": pre, "dir_pre_observation": dir_pre}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    summary = {k: {kk: vv for kk, vv in v.items() if kk not in ("observed_map", "observed_dir_map")}
               for k, v in pre.items()}
    dir_summary = {k: {kk: vv for kk, vv in v.items() if kk != "file_map"} for k, v in dir_pre.items()}
    print(json.dumps({"snapshot": str(out), "summary": summary, "dir_summary": dir_summary}, ensure_ascii=False))
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    expected_now = expected_targets()
    result = {
        "record_type": "IAAS_READINESS_01_R4_HASH_VERIFICATION", "schema": "r4.0",
        "method": "python3 -I -B -S; per-file SHA-256 + sorted aggregate; expected list vs pre-measured vs post-measured separated; R1/R2/R3 full directory enumeration + SHA256SUMS.txt check; read-only",
        "r2_f_correction_retained": "changed/missing/added are computed from pre-measured vs post-measured maps (not expected-list comparison)",
        "sets": {},
        "preserved_readiness_dirs": {},
    }
    all_ok = True
    for name in ("361", "26", "19"):
        exp_rows = before["expected"][name]
        exp_now_rows = expected_now[name]
        pre = before["pre_observation"][name]
        post = measure_set(name, exp_now_rows)
        pre_map = pre["observed_map"]
        post_map = post["observed_map"]
        diag = diagnose_maps(pre_map, post_map)
        dir_diag = None
        if name == "19" and pre.get("observed_dir_map") is not None and post.get("observed_dir_map") is not None:
            dir_diag = diagnose_maps(pre["observed_dir_map"], post["observed_dir_map"])
        added = dir_diag["added"] if dir_diag is not None else []
        added_scope = ("FULL_DIRECTORY_ENUMERATION" if dir_diag is not None
                       else "NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY")
        expected_list_changed = bool(exp_rows != exp_now_rows)
        identical = bool(
            diag["changed_count"] == 0 and diag["missing_count"] == 0 and len(added) == 0
            and pre["measured_aggregate_sha256"] == post["measured_aggregate_sha256"]
            and post["matches_expected_list"] and not expected_list_changed
        )
        all_ok = all_ok and identical
        result["sets"][name] = {
            "files": post["expected_count"],
            "expected_count": post["expected_count"],
            "observed_present_pre": pre["present_count"],
            "observed_present_post": post["present_count"],
            "bytes": post["measured_total_bytes"],
            "before_aggregate_sha256": pre["measured_aggregate_sha256"],
            "after_aggregate_sha256": post["measured_aggregate_sha256"],
            "expected_aggregate_sha256": post["expected_aggregate_sha256"],
            "identical": identical,
            "changed": diag["changed"], "missing": diag["missing"], "added": added,
            "changed_count": diag["changed_count"], "missing_count": diag["missing_count"],
            "added_count": len(added),
            "unchanged_files_count": diag["unchanged_count"],
            "changed_rels": [c["rel"] for c in diag["changed"]],
            "missing_rels": [m["rel"] for m in diag["missing"]],
            "added_rels": [a["rel"] for a in added],
            "expected_list_unchanged_since_snapshot": not expected_list_changed,
            "matches_frozen_expected_list": post["matches_expected_list"],
            "changed_against_expected_list": post["changed_against_expected_list"],
            "missing_against_expected_list": post["missing_against_expected_list"],
            "observation_scope": {"pre": pre["observed_scope"], "post": post["observed_scope"],
                                  "added_detection_scope": added_scope,
                                  "unobserved_scope": post["unobserved_scope"]},
            "per_file_unchanged": diag["unchanged_count"],
            "file_level_detail": {
                "changed": diag["changed"], "missing": diag["missing"],
                "added_in_observed_scope": added,
            },
        }
    for name in DIR_SETS:
        pre_dir = before["dir_pre_observation"][name]
        post_dir = dir_set_measure(name)
        diag = diagnose_maps(pre_dir["file_map"], post_dir["file_map"])
        identical = bool(
            diag["changed_count"] == 0 and diag["missing_count"] == 0 and diag["added_count"] == 0
            and pre_dir["aggregate_sha256"] == post_dir["aggregate_sha256"]
            and post_dir["sha256sums_all_ok"] and post_dir["count_matches_expected"]
        )
        all_ok = all_ok and identical
        result["preserved_readiness_dirs"][name] = {
            "dir": post_dir["dir"],
            "expected_files": post_dir["expected_files"],
            "expected_listed": post_dir["expected_listed"],
            "files": post_dir["files"],
            "bytes": post_dir["bytes"],
            "before_aggregate_sha256": pre_dir["aggregate_sha256"],
            "after_aggregate_sha256": post_dir["aggregate_sha256"],
            "identical": identical,
            "changed": diag["changed"], "missing": diag["missing"], "added": diag["added"],
            "changed_count": diag["changed_count"], "missing_count": diag["missing_count"],
            "added_count": diag["added_count"],
            "unchanged_files_count": diag["unchanged_count"],
            "sha256sums_file": post_dir["sha256sums_file"],
            "sha256sums_listed_count": post_dir["sha256sums_listed_count"],
            "sha256sums_all_ok": post_dir["sha256sums_all_ok"],
            "sha256sums_bad_lines": post_dir["sha256sums_bad_lines"],
            "sha256sums_unlisted_files": post_dir["sha256sums_unlisted_files"],
            "sha256sums_missing_listed": post_dir["sha256sums_missing_listed"],
            "count_matches_expected": post_dir["count_matches_expected"],
            "observation_scope": "FULL_DIRECTORY_ENUMERATION + SHA256SUMS.txt verification",
        }
    result["all_identical"] = all_ok
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "all_identical": all_ok,
                      "sets": {k: {kk: v[kk] for kk in ("files", "identical", "changed_count", "missing_count",
                                                        "added_count", "after_aggregate_sha256")}
                               for k, v in result["sets"].items()},
                      "dirs": {k: {kk: v[kk] for kk in ("files", "bytes", "identical", "changed_count", "missing_count",
                                                        "added_count", "after_aggregate_sha256", "sha256sums_all_ok",
                                                        "sha256sums_listed_count")}
                               for k, v in result["preserved_readiness_dirs"].items()}}, ensure_ascii=False))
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
