#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R8.1 — before/after comparison of 870 protected entries (read-only).

870 = existing 598 + R1 28 + R2 32 + R3 35 + R4 35 + R5 37 + R6 35 + R7 35 + R8 35 (management
total, not deduplicated, 42,368,874 B).  The previous 835-entry set (598 + ... + R7 35), the
800 (without R7), the 765 (without R6) and the 728 / 693 sets are kept as their own
aggregates so the 693 / 728 / 765 / 800 / 835 / 870 totals are all reported.
REB3-OBS-01 separation retained:
  * stage test-run checks (this before/after observation of the run window)
  * final post-run 835 comparison (post_validate_r8_1.py, separate artifact, run AFTER all other
    R8 artifacts — REB7-OBS-01 + REB8-OBS-02)
  * prior-generation R2/R1/R3/R4/R5/R6 observations (read-only reference)
--output-root is REQUIRED; all reads are read-only; --out is exclusively created (REB4-N04).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bridge_output_guard as GRD  # noqa: E402

KST = timezone(timedelta(hours=9))
EXISTING_SETS = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                 "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21")
MANAGED_SETS = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43")
HIST_SETS = ("readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3")


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--before", required=True)
        ap.add_argument("--after", required=True)
        ap.add_argument("--out", required=True)
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    for p in (args.out,):
        try:
            GRD.assert_write_target(p, root)
        except GRD.OutputRootGuardError as exc:
            print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                             ensure_ascii=False))
            return GRD.EXIT_POLICY_DENIED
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
        total_changed += len(changed); total_missing += len(missing); total_added += len(added)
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
    r2_b, r2_a = _agg(("r2_32",))
    r3_b, r3_a = _agg(("r3_35",))
    r4_b, r4_a = _agg(("r4_35",))
    r5_b, r5_a = _agg(("r5_37",))
    r6_b, r6_a = _agg(("r6_35",))
    r7_b, r7_a = _agg(("r7_35",))
    r8_b, r8_a = _agg(("r8_35",))

    def _sum(pairs):
        return {"entries": sum(b["entries"] for b in pairs), "bytes": sum(b["bytes"] for b in pairs)}

    prev765_b = _sum((existing_b, r1_b, r2_b, r3_b, r4_b, r5_b))
    prev765_a = _sum((existing_a, r1_a, r2_a, r3_a, r4_a, r5_a))
    prev728_b = _sum((existing_b, r1_b, r2_b, r3_b, r4_b))
    prev728_a = _sum((existing_a, r1_a, r2_a, r3_a, r4_a))
    prev693_b = _sum((existing_b, r1_b, r2_b, r3_b))
    prev693_a = _sum((existing_a, r1_a, r2_a, r3_a))
    prev800_b = _sum((prev765_b, r6_b))
    prev800_a = _sum((prev765_a, r6_a))
    prev835_b = _sum((prev800_b, r7_b))
    prev835_a = _sum((prev800_a, r7_a))
    total_b = _sum((prev835_b, r8_b))
    total_a = _sum((prev835_a, r8_a))

    all_identical = (total_changed == 0 and total_missing == 0 and total_added == 0
                     and all(v["identical"] for v in sets_out.values()))
    before_dt, after_dt = _dt(before["captured_at_kst"]), _dt(after["captured_at_kst"])
    window_s = (after_dt - before_dt).total_seconds()

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_PRESERVATION_COMPARISON",
        "schema": "reb.r8_1.preservation-comparison.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "before_captured_at_kst": before.get("captured_at_kst"),
        "after_captured_at_kst": after.get("captured_at_kst"),
        "comparison_rule": "FULL_VS_FULL_PER_FILE_SHA256",
        "observation_window": {
            "start_kst": before.get("captured_at_kst"),
            "end_kst": after.get("captured_at_kst"),
            "duration_seconds": window_s,
            "note": ("이 전후 비교가 관측한 구간은 before~after 두 시점이다. 그 사이 또는 이전의 모든 시각에 변경이 "
                     "없었다는 연속 보증이 아니다 (REB3-OBS-01)."),
        },
        "observation_stage_separation": {
            "stage": "STAGE_TEST_RUN_WINDOW_OBSERVATION",
            "prior_generation_reference": "R6 765-entry / R7 800-entry / R8 835-entry observations (read-only, unaffected)",
            "final_post_validation": "post_validate_r8_1.py (separate step AFTER all other R8 artifacts; REB7-OBS-01 + REB8-OBS-02)",
            "note": "REB3-OBS-01 유지 + REB7-OBS-01 + REB8-OBS-02: 이 대조는 시험 실행 구간 관측이며, 최종 사후 대조(post-validation.json)는 모든 R8 산출물 생성 후 별도 단계로 수행한다.",
        },
        "claim_scope": {
            "proven_same_two_observed_points": all_identical,
            "proven_matches_existing_recorded_pins": bool(
                before.get("sets", {}).get("r1_28", {}).get("sha256sums_all_match") is True
                and before.get("sets", {}).get("r2_32", {}).get("sha256sums_all_match") is True
                and before.get("sets", {}).get("r3_35", {}).get("sha256sums_all_match") is True
                and before.get("sets", {}).get("r4_35", {}).get("sha256sums_all_match") is True
                and before.get("sets", {}).get("r5_37", {}).get("sha256sums_all_match") is True
                and before.get("sets", {}).get("r6_35", {}).get("sha256sums_all_match") is True
                and before.get("sets", {}).get("r7_35", {}).get("sha256sums_all_match") is True
                and before.get("sets", {}).get("r8_35", {}).get("sha256sums_all_match") is True),
            "proven_whole_period_no_change_warranty": False,
            "statement": ("입증 범위: ① 관측 시점 before·after의 파일별 SHA-256 동일성, ② 기존 기록 핀"
                          "(R1 SHA256SUMS 27/27, R2 SHA256SUMS 31/31, R3 SHA256SUMS 34/34, R4 SHA256SUMS 34/34, "
                          "R5 SHA256SUMS 36/36, R6 SHA256SUMS 34/34, R7 SHA256SUMS 34/34, "
                          "R8 SHA256SUMS 34/34)과의 일치. "
                          "비입증: 관측 시점 사이·이전의 전 작업 기간 연속 무변경 보증. 관리상 합계 "
                          "870엔트리/42,368,874B는 중복 미제거 관리 집계이며 신규 동결 범위 확정이 아니다."),
        },
        "all_identical": all_identical,
        "total_changed": total_changed, "total_missing": total_missing, "total_added": total_added,
        "existing_598_before": existing_b, "existing_598_after": existing_a,
        "existing_598_identical": all(sets_out[k]["identical"] for k in EXISTING_SETS)
                                  and existing_b == existing_a == {"entries": 598, "bytes": 27956627},
        "managed_526_before": managed_b, "managed_526_after": managed_a,
        "managed_526_identical": managed_b == managed_a == {"entries": 526, "bytes": 24682815},
        "historical_51_before": hist_b, "historical_51_after": hist_a,
        "historical_51_identical": hist_b == hist_a and hist_b["entries"] == 51,
        "bridge01_21_identical": sets_out["bridge01_21"]["identical"],
        "r1_28_before": r1_b, "r1_28_after": r1_a,
        "r1_28_identical": sets_out["r1_28"]["identical"] and r1_b == r1_a == {"entries": 28, "bytes": 1098989},
        "r2_32_before": r2_b, "r2_32_after": r2_a,
        "r2_32_identical": sets_out["r2_32"]["identical"] and r2_b == r2_a == {"entries": 32, "bytes": 1403369},
        "r3_35_before": r3_b, "r3_35_after": r3_a,
        "r3_35_identical": sets_out["r3_35"]["identical"] and r3_b == r3_a == {"entries": 35, "bytes": 1616811},
        "r4_35_before": r4_b, "r4_35_after": r4_a,
        "r4_35_identical": sets_out["r4_35"]["identical"] and r4_b == r4_a == {"entries": 35, "bytes": 1782078},
        "r5_37_before": r5_b, "r5_37_after": r5_a,
        "r5_37_identical": sets_out["r5_37"]["identical"] and r5_b == r5_a == {"entries": 37, "bytes": 1908761},
        "r6_35_before": r6_b, "r6_35_after": r6_a,
        "r6_35_identical": sets_out["r6_35"]["identical"] and r6_b == r6_a == {"entries": 35, "bytes": 2059765},
        "r7_35_before": r7_b, "r7_35_after": r7_a,
        "r7_35_identical": sets_out["r7_35"]["identical"] and r7_b == r7_a == {"entries": 35, "bytes": 2209501},
        "r8_35_before": r8_b, "r8_35_after": r8_a,
        "r8_35_identical": sets_out["r8_35"]["identical"] and r8_b == r8_a == {"entries": 35, "bytes": 2332973},
        "management_total_not_deduplicated_765_before": prev765_b,
        "management_total_not_deduplicated_765_after": prev765_a,
        "management_total_not_deduplicated_800_before": prev800_b,
        "management_total_not_deduplicated_800_after": prev800_a,
        "management_total_not_deduplicated_835_before": prev835_b,
        "management_total_not_deduplicated_835_after": prev835_a,
        "management_total_not_deduplicated_728_before": prev728_b,
        "management_total_not_deduplicated_728_after": prev728_a,
        "management_total_not_deduplicated_693_before": prev693_b,
        "management_total_not_deduplicated_693_after": prev693_a,
        "management_total_not_deduplicated_870_before": total_b,
        "management_total_not_deduplicated_870_after": total_a,
        "management_total_not_deduplicated_before": total_b,
        "management_total_not_deduplicated_after": total_a,
        "total_compared_entries": sum(v["before_entries"] for v in sets_out.values()),
        "sets": sets_out,
    }
    try:
        rec = GRD.guarded_create_text(args.out, json.dumps(out, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    print(json.dumps({"out": rec["path"], "sha256": rec["sha256"], "all_identical": all_identical,
                      "total_changed": total_changed, "total_missing": total_missing, "total_added": total_added,
                      "total_compared_entries": out["total_compared_entries"],
                      "r2_32_identical": out["r2_32_identical"], "r3_35_identical": out["r3_35_identical"],
                      "r4_35_identical": out["r4_35_identical"], "r5_37_identical": out["r5_37_identical"],
                      "r6_35_identical": out["r6_35_identical"], "r7_35_identical": out["r7_35_identical"],
                      "r8_35_identical": out["r8_35_identical"],
                      "observation_window_seconds": window_s}, ensure_ascii=False))
    return 0 if (all_identical and out["existing_598_identical"] and out["r1_28_identical"]
                 and out["r2_32_identical"] and out["r3_35_identical"] and out["r4_35_identical"]
                 and out["r5_37_identical"] and out["r6_35_identical"] and out["r7_35_identical"]
                 and out["r8_35_identical"]
                 and out["management_total_not_deduplicated_870_after"] == {"entries": 870, "bytes": 42368874}) else 1


if __name__ == "__main__":
    raise SystemExit(main())
