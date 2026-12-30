#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R2-H / REB2-OBS-01 — before/after preserved-asset comparison (read-only).

Compares preservation-before.json and preservation-after.json:
  * existing 598 = managed 526 (6 subsets) + historical 51 (R4 39 + EXEC-PRE R1 9 + C1 3) + bridge-01 21
  * R1 deliverable 28 files (separately reported, not merged into 598)
  * management total (not deduplicated) = 626 entries / 29,055,616 B
all must be identical before == after (changed/missing/added = 0/0/0).

REB2-OBS-01 transparency fields:
  * observation_window   : the exact observed interval [before, after] (NOT a whole-period claim)
  * multi_point_observations: R1 before/after snapshots vs R2 before/after, per-file identical
  * claim_scope          : exactly which propositions are and are NOT proven
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
KST = timezone(timedelta(hours=9))

EXISTING_SETS = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                 "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21")
MANAGED_SETS = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43")
HIST_SETS = ("readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3")
R1_SNAPSHOT_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def _map_of(snap: dict, sets: tuple[str, ...]) -> dict[str, tuple]:
    m = {}
    for name in sets:
        for f in snap["sets"].get(name, {}).get("files", []):
            m[f["path"]] = (f["bytes"], f["sha256"])
    return m


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    after = json.loads(Path(args.after).read_text(encoding="utf-8"))
    sets_out = {}
    total_changed = total_missing = total_added = 0
    for name in before["sets"]:
        b_map = {f["path"]: (f["bytes"], f["sha256"]) for f in before["sets"][name]["files"]}
        a_map = {f["path"]: (f["bytes"], f["sha256"]) for f in after["sets"].get(name, {}).get("files", [])}
        changed = sorted(p for p in b_map if p in a_map and b_map[p] != a_map[p])
        missing = sorted(p for p in b_map if p not in a_map)
        added = sorted(p for p in a_map if p not in b_map)
        total_changed += len(changed)
        total_missing += len(missing)
        total_added += len(added)
        sets_out[name] = {
            "before_entries": len(b_map), "after_entries": len(a_map),
            "before_bytes": sum(v[0] or 0 for v in b_map.values()),
            "after_bytes": sum(v[0] or 0 for v in a_map.values()),
            "before_aggregate_sha256": before["sets"][name].get("aggregate_sha256"),
            "after_aggregate_sha256": after["sets"].get(name, {}).get("aggregate_sha256"),
            "identical": (not changed and not missing and not added and len(b_map) > 0
                          and before["sets"][name].get("aggregate_sha256")
                          == after["sets"].get(name, {}).get("aggregate_sha256")),
            "changed_count": len(changed), "missing_count": len(missing), "added_count": len(added),
            "changed_sample": changed[:5], "missing_sample": missing[:5], "added_sample": added[:5],
        }

    def _agg(keys):
        b = {"entries": sum(sets_out[k]["before_entries"] for k in keys),
             "bytes": sum(sets_out[k]["before_bytes"] for k in keys)}
        a = {"entries": sum(sets_out[k]["after_entries"] for k in keys),
             "bytes": sum(sets_out[k]["after_bytes"] for k in keys)}
        return b, a

    managed_b, managed_a = _agg(MANAGED_SETS)
    hist_b, hist_a = _agg(HIST_SETS)
    existing_b, existing_a = _agg(EXISTING_SETS)
    r1_b, r1_a = _agg(("r1_28",))
    all_existing_identical = all(sets_out[k]["identical"] for k in EXISTING_SETS)
    r1_identical = sets_out["r1_28"]["identical"]
    all_identical = (total_changed == 0 and total_missing == 0 and total_added == 0
                     and all(v["identical"] for v in sets_out.values()))

    # multi-point observation: R1 before/after snapshots vs R2 before/after (per-file identical)
    multi_point = {"available": False}
    r1b_path = R1_SNAPSHOT_DIR / "preservation-before.json"
    r1a_path = R1_SNAPSHOT_DIR / "preservation-after.json"
    if r1b_path.is_file() and r1a_path.is_file():
        r1b = json.loads(r1b_path.read_text(encoding="utf-8"))
        r1a = json.loads(r1a_path.read_text(encoding="utf-8"))
        m_r1b = _map_of(r1b, EXISTING_SETS)
        m_r1a = _map_of(r1a, EXISTING_SETS)
        m_before = _map_of(before, EXISTING_SETS)
        m_after = _map_of(after, EXISTING_SETS)
        multi_point = {
            "available": True,
            "points_kst": {
                "r1_preservation_before": r1b.get("captured_at_kst"),
                "r1_preservation_after": r1a.get("captured_at_kst"),
                "r2_preservation_before": before.get("captured_at_kst"),
                "r2_preservation_after": after.get("captured_at_kst"),
            },
            "r1_before_equals_r1_after_per_file": m_r1b == m_r1a,
            "r1_after_equals_r2_before_per_file": m_r1a == m_before,
            "r2_before_equals_r2_after_per_file": m_before == m_after,
            "all_four_points_identical_per_file": m_r1b == m_r1a == m_before == m_after,
            "files_compared": len(m_before),
        }

    before_dt = _dt(before["captured_at_kst"])
    after_dt = _dt(after["captured_at_kst"])
    window_s = (after_dt - before_dt).total_seconds()
    recorded_pins_match = bool(
        before.get("sets", {}).get("r1_28", {}).get("sha256sums_all_match") is True
        and multi_point.get("all_four_points_identical_per_file") is True)

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R2_PRESERVATION_COMPARISON",
        "schema": "reb.r2.preservation-comparison.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "before_captured_at_kst": before.get("captured_at_kst"),
        "after_captured_at_kst": after.get("captured_at_kst"),
        "comparison_rule": "FULL_VS_FULL_PER_FILE_SHA256",
        "observation_window": {
            "start_kst": before.get("captured_at_kst"),
            "end_kst": after.get("captured_at_kst"),
            "duration_seconds": window_s,
            "note": ("이 전후 비교가 관측한 구간은 start~end 두 시점이다. 그 사이 또는 이전의 모든 시각에 변경이 "
                     "없었다는 연속 보증이 아니다(REB2-OBS-01)."),
        },
        "multi_point_observations": multi_point,
        "claim_scope": {
            "proven_same_two_observed_points": all_identical,
            "proven_matches_existing_recorded_pins": recorded_pins_match,
            "proven_whole_period_no_change_warranty": False,
            "statement": ("입증 범위: ① 관측 시점 before·after(및 R1 전후 스냅샷)의 파일별 SHA-256 동일성, "
                          "② 기존 기록 핀(R1 SHA256SUMS 27/27, 보존 집계 해시)과의 일치. "
                          "비입증: 관측 시점 사이·이전의 전 작업 기간 연속 무변경 보증. "
                          "관리상 합계 626엔트리/29,055,616B는 중복 미제거 관리 집계이며 고유 파일·신규 동결 범위 확정이 아니다."),
        },
        "all_identical": all_identical,
        "total_changed": total_changed, "total_missing": total_missing, "total_added": total_added,
        "existing_598_before": existing_b, "existing_598_after": existing_a,
        "existing_598_identical": all_existing_identical and existing_b == existing_a == {"entries": 598, "bytes": 27956627},
        "managed_526_before": managed_b, "managed_526_after": managed_a,
        "managed_526_identical": managed_b == managed_a == {"entries": 526, "bytes": 24682815},
        "historical_51_before": hist_b, "historical_51_after": hist_a,
        "historical_51_identical": hist_b == hist_a and hist_b["entries"] == 51,
        "bridge01_21_before": {"entries": sets_out["bridge01_21"]["before_entries"],
                               "bytes": sets_out["bridge01_21"]["before_bytes"]},
        "bridge01_21_identical": sets_out["bridge01_21"]["identical"],
        "r1_28_before": r1_b, "r1_28_after": r1_a,
        "r1_28_identical": r1_identical and r1_b == r1_a == {"entries": 28, "bytes": 1098989},
        "management_total_not_deduplicated_before": {
            "entries": existing_b["entries"] + r1_b["entries"],
            "bytes": existing_b["bytes"] + r1_b["bytes"]},
        "management_total_not_deduplicated_after": {
            "entries": existing_a["entries"] + r1_a["entries"],
            "bytes": existing_a["bytes"] + r1_a["bytes"]},
        "total_compared_entries": sum(v["before_entries"] for v in sets_out.values()),
        "sets": sets_out,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"all_identical": all_identical,
                      "existing_598_identical": out["existing_598_identical"],
                      "r1_28_identical": out["r1_28_identical"],
                      "total_changed": total_changed, "total_missing": total_missing, "total_added": total_added,
                      "total_compared_entries": out["total_compared_entries"],
                      "observation_window_seconds": window_s,
                      "multi_point_all_identical": multi_point.get("all_four_points_identical_per_file")},
                     ensure_ascii=False))
    return 0 if all_identical and out["existing_598_identical"] and out["r1_28_identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
