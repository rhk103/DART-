#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R8-H — FINAL_870_POST_VALIDATION (REB7-OBS-01 + REB8-OBS-02 + REB9-OBS-03: the LAST observation step).

REB3-OBS-01 separation retained: the stage tests (run_bridge_r8_1_tests.py) explicitly do NOT
claim the final 870-entry post-run comparison.  This script is the separate post-run validation
step: it captures a FRESH after snapshot of the 870 protected entries (the 835 prior entries —
existing 598 + R1 28 + R2 32 + R3 35 + R4 35 + R5 37 + R6 35 + R7 35 — plus the 35 R8
deliverables; the R8.1 deliverables themselves are NOT part of the protected 870) and compares
it against the before snapshot written before the test run.

REB7-OBS-01 — the observation is performed AFTER every other R8.1 artifact (synthetic trial,
pre-fix counterexamples, test results, report, final-validation.json) has been fully written.
The observation interval is recorded explicitly, together with the list of preceding R8.1
artifacts and their completion mtimes, and the one expected post-observation artifact
(SHA256SUMS.txt — a checksum manifest of R8.1 deliverables only; it never touches the 870
protected entries).

REB8-OBS-02 — the final EXIT success is NOT decided by content identity alone.  `final_exit_success`
is the conjunction of:
  * content identity: all_identical (870 entries, changed/missing/added 0/0/0, both totals equal);
  * observation procedure: observation_started_after_last_other_artifact (every other R8.1 artifact
    was fully written before this observation started);
  * required prior validation materials: every required preceding validation artifact exists and
    reports success — in particular final-validation.json exists with all_valid=true and issues=[].
Content identity and observation-procedure normality are recorded as SEPARATE results; exit code 0
is returned ONLY when both (and the prior materials) hold.

REB9-OBS-03 — the recorded `observation_interval` is ONLY the protected-target re-hash snapshot
capture + before comparison.  The preceding-artifact inventory, the required prior validation
materials read/check and the final exit decision happen AFTER that interval and are recorded
separately (`prior_materials_confirmation`, with its own start/end timestamps and duration).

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
import capture_r8_1_preservation_snapshot as SNAP  # noqa: E402

KST = timezone(timedelta(hours=9))
EXISTING_SETS = ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                 "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21")
POST_OBSERVATION_ONLY_ARTIFACTS = ("SHA256SUMS.txt",)
PROTECTED_ENTRIES = 870
PROTECTED_BYTES = 42368874
PRIOR_ENTRIES = 835
PRIOR_BYTES = 40035901
REQUIRED_PRIOR_MATERIALS: tuple[str, ...] = (
    "final-validation.json",
    "test-results.json",
    "requirements-trace.json",
    "trace-consistency-check.json",
    "pre-fix-counterexamples-r8-1.json",
    "synthetic-pipeline-trial.json",
    "execution-input-manifest.json",
    "preservation-comparison.json",
    "00-BRIDGE-01-R8.1-REPORT.md",
)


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
    """REB7-OBS-01 — record which R8 artifacts were fully written BEFORE the observation started."""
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


def _read_json(path: Path) -> tuple[dict | None, str | None]:
    if not path.is_file():
        return None, "ABSENT"
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(obj, dict):
            return None, "NOT_OBJECT"
        return obj, None
    except Exception as exc:  # noqa: BLE001
        return None, f"READ_ERROR:{type(exc).__name__}"


def _required_prior_materials_status(artifact_dir: Path) -> dict:
    """REB8-OBS-02 — every required preceding validation artifact must exist AND report success.

    In particular final-validation.json must exist with all_valid=true and issues=[].
    Pure read-only: never writes.  Used by the exit-code decision (not just recorded).
    """
    d = Path(artifact_dir)
    materials: dict[str, dict] = {}

    fv, fv_err = _read_json(d / "final-validation.json")
    if fv is None:
        materials["final-validation.json"] = {"present": (d / "final-validation.json").is_file(),
                                              "ok": False, "reason": fv_err, "all_valid": None,
                                              "issues": None}
    else:
        issues = fv.get("issues")
        ok = (fv.get("all_valid") is True and isinstance(issues, list) and len(issues) == 0)
        materials["final-validation.json"] = {"present": True, "ok": bool(ok),
                                              "all_valid": fv.get("all_valid"),
                                              "issues": issues,
                                              "reason": None if ok else "FINAL_VALIDATION_NOT_ALL_VALID"}

    tr, tr_err = _read_json(d / "test-results.json")
    if tr is None:
        materials["test-results.json"] = {"present": (d / "test-results.json").is_file(), "ok": False,
                                          "reason": tr_err}
    else:
        ok = (tr.get("all_pass") is True and tr.get("failed") == 0
              and isinstance(tr.get("total"), int) and tr.get("total") == tr.get("passed"))
        materials["test-results.json"] = {"present": True, "ok": bool(ok), "total": tr.get("total"),
                                          "passed": tr.get("passed"), "failed": tr.get("failed"),
                                          "all_pass": tr.get("all_pass")}

    tc, tc_err = _read_json(d / "trace-consistency-check.json")
    materials["trace-consistency-check.json"] = {
        "present": (d / "trace-consistency-check.json").is_file(),
        "ok": bool(tc is not None and tc.get("all_consistent") is True),
        "all_consistent": (tc or {}).get("all_consistent"), "reason": tc_err}

    rt, rt_err = _read_json(d / "requirements-trace.json")
    materials["requirements-trace.json"] = {
        "present": (d / "requirements-trace.json").is_file(),
        "ok": bool(rt is not None and rt.get("all_pass") is True and rt.get("failed") == 0),
        "all_pass": (rt or {}).get("all_pass"), "reason": rt_err}

    pf, pf_err = _read_json(d / "pre-fix-counterexamples-r8-1.json")
    materials["pre-fix-counterexamples-r8-1.json"] = {
        "present": (d / "pre-fix-counterexamples-r8-1.json").is_file(),
        "ok": bool(pf is not None and pf.get("all_defects_reproduced") is True),
        "all_defects_reproduced": (pf or {}).get("all_defects_reproduced"), "reason": pf_err}

    st, st_err = _read_json(d / "synthetic-pipeline-trial.json")
    ps = (st or {}).get("pipeline_summary") or {}
    materials["synthetic-pipeline-trial.json"] = {
        "present": (d / "synthetic-pipeline-trial.json").is_file(),
        "ok": bool(st is not None and ps.get("completed") is True
                   and ps.get("final_acceptance_confirmed") is True),
        "completed": ps.get("completed"),
        "final_acceptance_confirmed": ps.get("final_acceptance_confirmed"), "reason": st_err}

    man, man_err = _read_json(d / "execution-input-manifest.json")
    sv = (man or {}).get("self_verification_on_build") or {}
    materials["execution-input-manifest.json"] = {
        "present": (d / "execution-input-manifest.json").is_file(),
        "ok": bool(man is not None and isinstance(sv, dict) and sv.get("ok") is True),
        "self_verification_ok": sv.get("ok") if isinstance(sv, dict) else None, "reason": man_err}

    pc, pc_err = _read_json(d / "preservation-comparison.json")
    materials["preservation-comparison.json"] = {
        "present": (d / "preservation-comparison.json").is_file(),
        "ok": bool(pc is not None and pc.get("all_identical") is True
                   and pc.get("total_changed") == 0 and pc.get("total_missing") == 0
                   and pc.get("total_added") == 0),
        "all_identical": (pc or {}).get("all_identical"), "reason": pc_err}

    rp = d / "00-BRIDGE-01-R8.1-REPORT.md"
    materials["00-BRIDGE-01-R8.1-REPORT.md"] = {
        "present": rp.is_file(),
        "ok": bool(rp.is_file() and rp.stat().st_size > 0),
        "bytes": (rp.stat().st_size if rp.is_file() else None)}

    missing = [n for n in REQUIRED_PRIOR_MATERIALS if not materials.get(n, {}).get("present")]
    failed = [n for n in REQUIRED_PRIOR_MATERIALS if not materials.get(n, {}).get("ok")]
    return {"rule": "REB8-OBS-02", "required": list(REQUIRED_PRIOR_MATERIALS),
            "materials": materials, "missing": missing, "failed": failed,
            "all_present": not missing, "all_success": not failed,
            "final_validation_all_valid": bool(
                materials["final-validation.json"].get("all_valid") is True
                and materials["final-validation.json"].get("ok") is True),
            "ok": bool(not missing and not failed)}


def _final_exit_decision(*, all_identical: bool, observation_started_after_last_other_artifact: bool,
                         required_materials_ok: bool) -> bool:
    """REB8-OBS-02 — exit success = content identity AND observation procedure AND prior materials.

    Content identity alone is NOT enough (a late-run artifact after the observation, or a missing /
    invalid final-validation.json, must forbid exit 0 even when every hash is identical).
    """
    return bool(all_identical is True
                and observation_started_after_last_other_artifact is True
                and required_materials_ok is True)


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--before", required=True)
        ap.add_argument("--out", required=True)
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    before_path = Path(args.before).resolve()
    artifact_dir = before_path.parent
    observation_started_epoch = time.time()
    observation_started_kst = datetime.fromtimestamp(observation_started_epoch, KST).isoformat(timespec="milliseconds")

    # REB9-OBS-03: `observation_interval` = protected-target re-hash snapshot + before comparison ONLY.
    before = json.loads(before_path.read_text(encoding="utf-8"))
    after = SNAP.capture_snapshot()
    cmp_ = _compare(before, after)
    observation_ended_epoch = time.time()
    observation_ended_kst = datetime.fromtimestamp(observation_ended_epoch, KST).isoformat(timespec="milliseconds")
    # After the observation interval: inventory, required prior validation materials, exit decision.
    post_observation_started_epoch = time.time()
    inv = _artifact_inventory(artifact_dir, observation_started_epoch)

    sets = cmp_["sets"]
    existing = {k: sets[k] for k in EXISTING_SETS}
    total_ok = (cmp_["total_changed"] == 0 and cmp_["total_missing"] == 0 and cmp_["total_added"] == 0
                and sets["r1_28"]["identical"] is True and sets["r2_32"]["identical"] is True
                and sets["r3_35"]["identical"] is True and sets["r4_35"]["identical"] is True
                and sets["r5_37"]["identical"] is True and sets["r6_35"]["identical"] is True
                and sets["r7_35"]["identical"] is True and sets["r8_35"]["identical"] is True
                and all(v["identical"] for v in existing.values()))
    before_total = before.get("arithmetic", {}).get("management_total_not_deduplicated_870")
    after_total = after.get("arithmetic", {}).get("management_total_not_deduplicated_870")
    before_total_835 = before.get("arithmetic", {}).get("previous_management_total_not_deduplicated_835")
    after_total_835 = after.get("arithmetic", {}).get("previous_management_total_not_deduplicated_835")
    before_total_800 = before.get("arithmetic", {}).get("previous_management_total_not_deduplicated_800")
    after_total_800 = after.get("arithmetic", {}).get("previous_management_total_not_deduplicated_800")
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
                 "preserved_238_ids_preserved": tr.get("preserved_238_ids_preserved"),
                 "r7_new_tests_total": tr.get("r7_new_tests_total"),
                 "r8_new_tests_total": tr.get("r8_new_tests_total"),
                 "counter_provenance_present": bool(tr.get("counter_provenance"))}
    p_prefix = artifact_dir / "pre-fix-counterexamples-r8-1.json"
    prefix = {}
    if p_prefix.is_file():
        pf = json.loads(p_prefix.read_text(encoding="utf-8"))
        prefix = {"counterexample_count": pf.get("counterexample_count"),
                  "defect_reproduced_count": pf.get("defect_reproduced_count"),
                  "all_defects_reproduced": pf.get("all_defects_reproduced")}

    prior_materials_check_started_epoch = time.time()
    required_materials = _required_prior_materials_status(artifact_dir)
    prior_materials_check_ended_epoch = time.time()
    fv = required_materials["materials"]["final-validation.json"]

    all_identical = bool(total_ok
                         and before_total == {"entries": PROTECTED_ENTRIES, "bytes": PROTECTED_BYTES}
                         and after_total == {"entries": PROTECTED_ENTRIES, "bytes": PROTECTED_BYTES})
    content_identity_ok = bool(all_identical)
    observation_procedure_ok = bool(obs_after_all)
    required_materials_ok = bool(required_materials.get("ok") is True)
    final_exit_success = _final_exit_decision(
        all_identical=content_identity_ok,
        observation_started_after_last_other_artifact=observation_procedure_ok,
        required_materials_ok=required_materials_ok)
    final_decision_epoch = time.time()

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_FINAL_870_POST_VALIDATION",
        "schema": "reb.r8_1.post-validation.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "obs01_stage_separation": {
            "stage_tests": "STAGE_SYNTHETIC_TEST_RUN_ONLY (R8.1 stage tests; does not claim final 870 comparison)",
            "final_post_validation": "FINAL_870_POST_VALIDATION (this separate artifact — LAST observation)",
            "note": ("REB3-OBS-01 유지 + REB7-OBS-01 + REB8-OBS-02: 시험 단계 검사와 시험 종료 후 최종 "
                     "870엔트리(835+R8 35) 사후 대조를 별도 단계·별도 산출물로 분리하고, 이 최종 관측은 모든 "
                     "R8.1 산출물 생성이 완료된 뒤 수행했다. 종료 성공은 내용 동일성 단독이 아니라 관측 순서와 "
                     "필수 선행 검증 자료 성공(final-validation.json all_valid=true)을 모두 결합해 결정한다."),
        },
        "observation_interval": {
            "rule": "REB9-OBS-03",
            "scope": "PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY",
            "excludes_prior_material_checks": True,
            "started_at_kst": observation_started_kst,
            "ended_at_kst": observation_ended_kst,
            "started_epoch": observation_started_epoch,
            "ended_epoch": observation_ended_epoch,
            "duration_seconds": round(observation_ended_epoch - observation_started_epoch, 6),
            "what_happened_in_interval": ("870 보호 엔트리 전수 재해시 스냅샷 캡처 + before 대조만 수행 "
                                           "(그 외 파일 생성·변경 없음). 선행 산출물 inventory·필수 선행 검증 자료 읽기·"
                                           "종료 결정은 이 구간 종료 후 별도로 수행한다 — prior_materials_confirmation 참조."),
        },
        "observation_time_fields_separation": {
            "rule": "REB9-OBS-03",
            "observation_interval_scope": "PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY (observation_interval)",
            "prior_materials_confirmation_scope": ("AFTER observation_interval — artifact inventory + required prior "
                                                    "validation materials read/check + final exit decision"),
            "fields": {
                "observation_interval_started_at_kst": observation_started_kst,
                "observation_interval_ended_at_kst": observation_ended_kst,
                "prior_materials_check_started_at_kst": datetime.fromtimestamp(prior_materials_check_started_epoch, KST).isoformat(timespec="milliseconds"),
                "prior_materials_check_ended_at_kst": datetime.fromtimestamp(prior_materials_check_ended_epoch, KST).isoformat(timespec="milliseconds"),
                "final_exit_decision_at_kst": datetime.fromtimestamp(final_decision_epoch, KST).isoformat(timespec="milliseconds"),
            },
            "note": ("Astra REB9-OBS-03: 보호 대상 관측·대조 구간(observation_interval)과 선행 자료 확인 구간을 "
                     "분리 기록한다. 선행 검증 자료 읽기·판정 종료 시각은 prior_materials_confirmation에 별도 기록하며 "
                     "observation_interval에는 포함되지 않는다."),
        },
        "prior_materials_confirmation": {
            "rule": "REB9-OBS-03",
            "started_at_kst": datetime.fromtimestamp(prior_materials_check_started_epoch, KST).isoformat(timespec="milliseconds"),
            "ended_at_kst": datetime.fromtimestamp(prior_materials_check_ended_epoch, KST).isoformat(timespec="milliseconds"),
            "started_epoch": prior_materials_check_started_epoch,
            "ended_epoch": prior_materials_check_ended_epoch,
            "duration_seconds": round(prior_materials_check_ended_epoch - prior_materials_check_started_epoch, 6),
            "final_exit_decision_at_kst": datetime.fromtimestamp(final_decision_epoch, KST).isoformat(timespec="milliseconds"),
            "final_exit_decision_epoch": final_decision_epoch,
            "post_observation_phase_started_at_kst": datetime.fromtimestamp(post_observation_started_epoch, KST).isoformat(timespec="milliseconds"),
            "what_happened_in_interval": ("선행 산출물 inventory + 필수 선행 검증 자료 9종 존재·성공 확인 + "
                                           "final_exit_success 논리곱 결정 (파일 생성·변경 없음)."),
        },
        "obs01_observation_after_all_other_artifacts": {
            "rule": "REB7-OBS-01 + REB8-OBS-02",
            "all_other_r8_artifacts_completed_before_observation": obs_after_all,
            "other_r8_artifact_count": inv["preceding_artifact_count"],
            "last_other_artifact": inv["last_other_artifact"],
            "latest_other_artifact_mtime_kst": inv["max_other_artifact_mtime_kst"],
            "latest_other_artifact_mtime_epoch": inv["max_other_artifact_mtime_epoch"],
            "observation_started_epoch": observation_started_epoch,
            "observation_started_after_last_other_artifact": obs_after_all,
            "preceding_artifacts": inv["preceding_artifacts"],
            "artifacts_expected_after_observation": [
                "SHA256SUMS.txt (checksum manifest of R8.1 deliverables only; it never touches the 870 protected entries)"
            ],
            "final_validation_summary": fv,
        },
        "obs02_final_exit_criteria": {
            "rule": "REB8-OBS-02",
            "content_identity_result": {
                "all_identical": content_identity_ok,
                "total_changed": cmp_["total_changed"], "total_missing": cmp_["total_missing"],
                "total_added": cmp_["total_added"],
                "before_total_870": before_total, "after_total_870": after_total,
                "before_total_835": before_total_835, "after_total_835": after_total_835,
                "before_total_800": before_total_800, "after_total_800": after_total_800,
                "before_total_765": before_total_765, "after_total_765": after_total_765,
            },
            "observation_procedure_result": {
                "observation_started_after_last_other_artifact": observation_procedure_ok,
                "all_other_artifacts_completed_before_observation": obs_after_all,
            },
            "required_prior_validation_materials_result": {
                "ok": required_materials_ok,
                "final_validation_all_valid": required_materials.get("final_validation_all_valid"),
                "missing": required_materials.get("missing"),
                "failed": required_materials.get("failed"),
            },
            "decision_rule": ("final_exit_success = content_identity_ok AND observation_procedure_ok "
                              "AND required_materials_ok; all_identical alone never yields exit 0"),
            "final_exit_success": final_exit_success,
            "exit_code": (0 if final_exit_success else 1),
        },
        "required_prior_validation_materials": required_materials,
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
        "before_total_870": before_total,
        "after_total_870": after_total,
        "before_total_835": before_total_835,
        "after_total_835": after_total_835,
        "before_total_800": before_total_800,
        "after_total_800": after_total_800,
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
        "r7_35_identical": sets["r7_35"]["identical"],
        "r8_35_identical": sets["r8_35"]["identical"],
        "all_identical": all_identical,
        "observation_started_after_last_other_artifact": obs_after_all,
        "required_prior_validation_materials_ok": required_materials_ok,
        "final_exit_success": final_exit_success,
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
                      "required_prior_validation_materials_ok": required_materials_ok,
                      "final_exit_success": final_exit_success,
                      "last_other_artifact": (inv["last_other_artifact"] or {}).get("name")}, ensure_ascii=False))
    return 0 if final_exit_success else 1


if __name__ == "__main__":
    raise SystemExit(main())
