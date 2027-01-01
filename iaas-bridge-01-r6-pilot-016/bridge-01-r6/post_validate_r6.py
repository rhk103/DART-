#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R6-H — FINAL_765_POST_VALIDATION (separate step after the test run).

REB3-OBS-01 separation retained: the stage tests (run_bridge_r6_tests.py) explicitly do NOT
claim the final 765-entry post-run comparison.  This script is the separate post-run
validation step: it captures a FRESH after snapshot of the 765 protected entries (the 728
prior entries — existing 598 + R1 28 + R2 32 + R3 35 + R4 35 — plus the 37 R5 deliverables; the R6
deliverables themselves are NOT part of the protected 765) and compares it against the before
snapshot written before the test run.
Result: post-validation.json.

REB4-N04: the output root is forced via bridge_output_guard before any work, and the final
file is written ONLY through guarded_create_text (O_EXCL + file-object identity check) — the
target is not merely pre-checked and written later with a plain open().
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bridge_output_guard as GRD  # noqa: E402
import capture_r6_preservation_snapshot as SNAP  # noqa: E402

KST = timezone(timedelta(hours=9))
EXISTING_SETS = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                 "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21")


def _compare(before: dict, after: dict) -> dict:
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
            "identical": (not changed and not missing and not added and len(b_map) > 0
                          and before["sets"][name].get("aggregate_sha256")
                          == after["sets"].get(name, {}).get("aggregate_sha256")),
            "changed_count": len(changed), "missing_count": len(missing), "added_count": len(added),
            "changed_sample": changed[:5], "missing_sample": missing[:5], "added_sample": added[:5],
        }
    return {"total_changed": total_changed, "total_missing": total_missing, "total_added": total_added,
            "sets": sets_out}


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--before", required=True)
        ap.add_argument("--out", required=True)
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    # R4-N04: the target is validated AND created exclusively inside guarded_create_text;
    # no separate check-then-write gap.
    before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    after = SNAP.capture_snapshot()
    cmp_ = _compare(before, after)
    sets = cmp_["sets"]
    existing = {k: sets[k] for k in EXISTING_SETS}
    total_ok = (cmp_["total_changed"] == 0 and cmp_["total_missing"] == 0 and cmp_["total_added"] == 0
                and sets["r1_28"]["identical"] is True and sets["r2_32"]["identical"] is True
                and sets["r3_35"]["identical"] is True and sets["r4_35"]["identical"] is True
                and sets["r5_37"]["identical"] is True
                and all(v["identical"] for v in existing.values()))
    before_total = before.get("arithmetic", {}).get("management_total_not_deduplicated_765")
    after_total = after.get("arithmetic", {}).get("management_total_not_deduplicated_765")
    tests = {}
    p_tests = Path(root) / "test-results.json"
    if p_tests.is_file():
        tr = json.loads(p_tests.read_text(encoding="utf-8"))
        tests = {"total": tr.get("total"), "passed": tr.get("passed"), "failed": tr.get("failed"),
                 "preserved_204_ids_preserved": tr.get("preserved_204_ids_preserved"),
                 "r6_new_tests_total": tr.get("r6_new_tests_total"),
                 "counter_provenance_present": bool(tr.get("counter_provenance"))}
    p_prefix = Path(root) / "pre-fix-counterexamples-r6.json"
    prefix = {}
    if p_prefix.is_file():
        pf = json.loads(p_prefix.read_text(encoding="utf-8"))
        prefix = {"counterexample_count": pf.get("counterexample_count"),
                  "defect_reproduced_count": pf.get("defect_reproduced_count"),
                  "all_defects_reproduced": pf.get("all_defects_reproduced")}
    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R6_FINAL_765_POST_VALIDATION",
        "schema": "reb.r6.post-validation.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "obs01_stage_separation": {
            "stage_tests": "STAGE_SYNTHETIC_TEST_RUN_ONLY (R6 stage tests; does not claim final 765 comparison)",
            "final_post_validation": "FINAL_765_POST_VALIDATION (this separate artifact)",
            "note": ("REB3-OBS-01 유지 + REB4/R5/R6: 시험 단계 검사와 시험 종료 후 최종 765엔트리(728+R5 37) 사후 대조를 "
                     "별도 단계·별도 산출물로 분리했다."),
        },
        "write_protection": {
            "output_root_guard": "bridge_output_guard.require_cli_output_root",
            "artifact_write": "bridge_output_guard.guarded_create_text (O_EXCL + file-object identity)",
            "reb4_n04_consistent_boundary": True,
            "reb5_n02_ownership_cleanup_policy_present": bool(GRD.FILE_OBJECT_CLEANUP_POLICY),
            "reb6_n01_n02_work_unit_ownership_and_cleanup_policy_present": bool(GRD.REPLACE_OWNERSHIP_POLICY.get("ownership_registry_key") and GRD.FILE_OBJECT_CLEANUP_POLICY.get("unlink_mechanism")),
        },
        "before_captured_at_kst": before.get("captured_at_kst"),
        "after_captured_at_kst": after.get("captured_at_kst"),
        "comparison_rule": "FULL_VS_FULL_PER_FILE_SHA256_POST_TEST_FRESH_READ",
        "before_total_765": before_total,
        "after_total_765": after_total,
        "total_compared_entries": sum(v["before_entries"] for v in sets.values()),
        "total_changed": cmp_["total_changed"], "total_missing": cmp_["total_missing"],
        "total_added": cmp_["total_added"],
        "existing_598_identical": all(v["identical"] for v in existing.values()),
        "r1_28_identical": sets["r1_28"]["identical"],
        "r2_32_identical": sets["r2_32"]["identical"],
        "r3_35_identical": sets["r3_35"]["identical"],
        "r4_35_identical": sets["r4_35"]["identical"],
        "r5_37_identical": sets["r5_37"]["identical"],
        "all_identical": bool(total_ok
                              and before_total == {"entries": 765, "bytes": 35766635}
                              and after_total == {"entries": 765, "bytes": 35766635}),
        "claim_scope": {
            "proven_same_two_observed_points": bool(total_ok),
            "proven_whole_period_no_change_warranty": False,
            "note": "두 관측 시점(before와 이 사후 관측)의 파일별 SHA-256 동일성만 입증한다.",
        },
        "sets": sets,
        "stage_test_summary": tests,
        "prefix_counterexamples_summary": prefix,
    }
    try:
        rec = GRD.guarded_create_text(args.out, json.dumps(out, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    print(json.dumps({"out": rec["path"], "sha256": rec["sha256"], "exclusive_create": rec["exclusive_create"],
                      "all_identical": out["all_identical"], "total_changed": out["total_changed"],
                      "total_missing": out["total_missing"], "total_added": out["total_added"],
                      "total_compared_entries": out["total_compared_entries"]}, ensure_ascii=False))
    return 0 if out["all_identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
