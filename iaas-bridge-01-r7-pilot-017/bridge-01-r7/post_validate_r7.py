#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R7-H — FINAL_800_POST_VALIDATION (REB7-OBS-01: the LAST observation step).

REB3-OBS-01 separation retained: the stage tests (run_bridge_r7_tests.py) explicitly do NOT
claim the final 800-entry post-run comparison.  This script is the separate post-run validation
step: it captures a FRESH after snapshot of the 800 protected entries (the 765 prior entries —
existing 598 + R1 28 + R2 32 + R3 35 + R4 35 + R5 37 — plus the 35 R6 deliverables; the R7
deliverables themselves are NOT part of the protected 800) and compares it against the before
snapshot written before the test run.

REB7-OBS-01 — the observation is performed AFTER every other R7 artifact (synthetic trial,
pre-fix counterexamples, test results, report, final-validation.json) has been fully written.
The observation interval is recorded explicitly, together with the list of preceding R7
artifacts and their completion mtimes, and the one expected post-observation artifact
(SHA256SUMS.txt — a checksum manifest of R7 deliverables only; it never touches the 800
protected entries).

Result: post-validation.json.

REB4-N04: the output root is forced via bridge_output_guard before any work, and the final
file is written ONLY through guarded_create_text (O_EXCL + file-object identity check).
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bridge_output_guard as GRD  # noqa: E402
import capture_r7_preservation_snapshot as SNAP  # noqa: E402

KST = timezone(timedelta(hours=9))
EXISTING_SETS = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                 "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21")
POST_OBSERVATION_ONLY_ARTIFACTS = ("SHA256SUMS.txt",)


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


def _artifact_inventory(artifact_dir: Path, observation_started_epoch: float) -> dict:
    """REB7-OBS-01 — record which R7 artifacts were fully written BEFORE the observation started."""
    items = []
    if artifact_dir.is_dir():
        for p in sorted(artifact_dir.iterdir(), key=lambda x: x.name):
            if not p.is_file() or p.is_symlink():
                continue
            if p.name == "post-validation.json":
                continue
            st = p.stat()
            items.append({
                "name": p.name, "bytes": int(st.st_size),
                "mtime_epoch": float(st.st_mtime),
                "mtime_kst": datetime.fromtimestamp(st.st_mtime, KST).isoformat(timespec="milliseconds"),
                "completed_before_observation_start": bool(st.st_mtime <= observation_started_epoch),
            })
    other = [i for i in items if i["name"] not in POST_OBSERVATION_ONLY_ARTIFACTS]
    last_other = max(other, key=lambda i: i["mtime_epoch"]) if other else None
    return {
        "artifact_dir": str(artifact_dir),
        "preceding_artifacts": items,
        "preceding_artifact_count": len(items),
        "last_other_artifact": last_other,
        "max_other_artifact_mtime_epoch": (last_other["mtime_epoch"] if last_other else None),
        "max_other_artifact_mtime_kst": (last_other["mtime_kst"] if last_other else None),
    }


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--before", required=True)
        ap.add_argument("--out", required=True)
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    before_path = Path(args.before).resolve()
    artifact_dir = before_path.parent
    observation_started_epoch = time.time()
    observation_started_kst = datetime.fromtimestamp(observation_started_epoch, KST).isoformat(timespec="milliseconds")

    before = json.loads(before_path.read_text(encoding="utf-8"))
    after = SNAP.capture_snapshot()
    cmp_ = _compare(before, after)
    observation_ended_epoch = time.time()
    observation_ended_kst = datetime.fromtimestamp(observation_ended_epoch, KST).isoformat(timespec="milliseconds")
    inv = _artifact_inventory(artifact_dir, observation_started_epoch)

    sets = cmp_["sets"]
    existing = {k: sets[k] for k in EXISTING_SETS}
    total_ok = (cmp_["total_changed"] == 0 and cmp_["total_missing"] == 0 and cmp_["total_added"] == 0
                and sets["r1_28"]["identical"] is True and sets["r2_32"]["identical"] is True
                and sets["r3_35"]["identical"] is True and sets["r4_35"]["identical"] is True
                and sets["r5_37"]["identical"] is True and sets["r6_35"]["identical"] is True
                and all(v["identical"] for v in existing.values()))
    before_total = before.get("arithmetic", {}).get("management_total_not_deduplicated_800")
    after_total = after.get("arithmetic", {}).get("management_total_not_deduplicated_800")
    before_total_765 = before.get("arithmetic", {}).get("previous_management_total_not_deduplicated_765")
    after_total_765 = after.get("arithmetic", {}).get("previous_management_total_not_deduplicated_765")
    obs_after_all = bool(inv["max_other_artifact_mtime_epoch"] is not None
                         and inv["max_other_artifact_mtime_epoch"] <= observation_started_epoch
                         and all(i["completed_before_observation_start"] for i in inv["preceding_artifacts"]))

    tests = {}
    p_tests = artifact_dir / "test-results.json"
    if p_tests.is_file():
        tr = json.loads(p_tests.read_text(encoding="utf-8"))
        tests = {"total": tr.get("total"), "passed": tr.get("passed"), "failed": tr.get("failed"),
                 "preserved_221_ids_preserved": tr.get("preserved_221_ids_preserved"),
                 "r7_new_tests_total": tr.get("r7_new_tests_total"),
                 "counter_provenance_present": bool(tr.get("counter_provenance"))}
    p_prefix = artifact_dir / "pre-fix-counterexamples-r7.json"
    prefix = {}
    if p_prefix.is_file():
        pf = json.loads(p_prefix.read_text(encoding="utf-8"))
        prefix = {"counterexample_count": pf.get("counterexample_count"),
                  "defect_reproduced_count": pf.get("defect_reproduced_count"),
                  "all_defects_reproduced": pf.get("all_defects_reproduced")}
    fv = {}
    p_fv = artifact_dir / "final-validation.json"
    if p_fv.is_file():
        try:
            f = json.loads(p_fv.read_text(encoding="utf-8"))
            fv = {"present": True, "all_valid": f.get("all_valid"), "issues": f.get("issues"),
                  "validated_at_kst": f.get("validated_at_kst")}
        except Exception as exc:
            fv = {"present": True, "all_valid": None, "read_error": f"{type(exc).__name__}:{exc}"}
    else:
        fv = {"present": False, "all_valid": None}

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R7_FINAL_800_POST_VALIDATION",
        "schema": "reb.r7.post-validation.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "obs01_stage_separation": {
            "stage_tests": "STAGE_SYNTHETIC_TEST_RUN_ONLY (R7 stage tests; does not claim final 800 comparison)",
            "final_post_validation": "FINAL_800_POST_VALIDATION (this separate artifact — LAST observation)",
            "note": ("REB3-OBS-01 유지 + REB7-OBS-01: 시험 단계 검사와 시험 종료 후 최종 800엔트리(765+R6 35) 사후 대조를 "
                     "별도 단계·별도 산출물로 분리하고, 이 최종 관측은 모든 후속 R7 산출물 생성이 완료된 뒤 수행했다."),
        },
        "observation_interval": {
            "started_at_kst": observation_started_kst,
            "ended_at_kst": observation_ended_kst,
            "started_epoch": observation_started_epoch,
            "ended_epoch": observation_ended_epoch,
            "duration_seconds": round(observation_ended_epoch - observation_started_epoch, 6),
            "what_happened_in_interval": ("800 보호 엔트리 전수 재해시 스냅샷 캡처 + before 대조만 수행 (그 외 파일 생성·변경 없음)"),
        },
        "obs01_observation_after_all_other_artifacts": {
            "rule": "REB7-OBS-01",
            "all_other_r7_artifacts_completed_before_observation": obs_after_all,
            "other_r7_artifact_count": inv["preceding_artifact_count"],
            "last_other_artifact": inv["last_other_artifact"],
            "latest_other_artifact_mtime_kst": inv["max_other_artifact_mtime_kst"],
            "latest_other_artifact_mtime_epoch": inv["max_other_artifact_mtime_epoch"],
            "observation_started_epoch": observation_started_epoch,
            "observation_started_after_last_other_artifact": obs_after_all,
            "preceding_artifacts": inv["preceding_artifacts"],
            "artifacts_expected_after_observation": [
                "SHA256SUMS.txt (checksum manifest of R7 deliverables only; it never touches the 800 protected entries)"
            ],
            "final_validation_summary": fv,
        },
        "write_protection": {
            "output_root_guard": "bridge_output_guard.require_cli_output_root",
            "artifact_write": "bridge_output_guard.guarded_create_text (O_EXCL + file-object identity)",
            "reb4_n04_consistent_boundary": True,
            "reb5_n02_ownership_cleanup_policy_present": bool(GRD.FILE_OBJECT_CLEANUP_POLICY),
            "reb6_n01_n02_work_unit_ownership_and_cleanup_policy_present": bool(GRD.REPLACE_OWNERSHIP_POLICY.get("ownership_registry_key")),
            "reb7_n01_active_anchor_policy_present": bool(GRD.WORK_UNIT_ANCHOR_POLICY.get("active_anchor_source")),
            "reb7_n02_prefer_preserve_and_report": bool(GRD.FILE_OBJECT_CLEANUP_POLICY.get("prefer_preserve_and_report_over_unproven_automatic_deletion") is True),
        },
        "before_captured_at_kst": before.get("captured_at_kst"),
        "after_captured_at_kst": after.get("captured_at_kst"),
        "comparison_rule": "FULL_VS_FULL_PER_FILE_SHA256_POST_TEST_FRESH_READ",
        "before_total_800": before_total,
        "after_total_800": after_total,
        "before_total_765": before_total_765,
        "after_total_765": after_total_765,
        "total_compared_entries": sum(v["before_entries"] for v in sets.values()),
        "total_changed": cmp_["total_changed"], "total_missing": cmp_["total_missing"],
        "total_added": cmp_["total_added"],
        "existing_598_identical": all(v["identical"] for v in existing.values()),
        "r1_28_identical": sets["r1_28"]["identical"],
        "r2_32_identical": sets["r2_32"]["identical"],
        "r3_35_identical": sets["r3_35"]["identical"],
        "r4_35_identical": sets["r4_35"]["identical"],
        "r5_37_identical": sets["r5_37"]["identical"],
        "r6_35_identical": sets["r6_35"]["identical"],
        "all_identical": bool(total_ok
                              and before_total == {"entries": 800, "bytes": 37826400}
                              and after_total == {"entries": 800, "bytes": 37826400}),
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
                      "total_compared_entries": out["total_compared_entries"],
                      "observation_started_after_last_other_artifact": obs_after_all,
                      "last_other_artifact": (inv["last_other_artifact"] or {}).get("name")}, ensure_ascii=False))
    return 0 if out["all_identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
