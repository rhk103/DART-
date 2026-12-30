#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final validation for IAAS-REAL-EXECUTION-BRIDGE-01-R8.1 deliverables.

Runs BEFORE the last observation step (post_validate_r8_1.py — REB7-OBS-01 + REB8-OBS-02 +
REB9-OBS-03): this file is one of the "other R8.1 artifacts" that must be complete before the
final 870-entry observation.

Checks (all read-only except writing final-validation.json under --output-root):
  * all deliverables UTF-8 text regular files
  * R8.1 temp root removed (residue 0)
  * R8 35 (SHA 34/34, aggregate e838860d...c08eefb), R7 35 (SHA 34/34, aggregate 5f84f596...0508cd),
    R6 35 (SHA 34/34), R5 37 (SHA 36/36), R4 35 (SHA 34/34), R3 35 (SHA 34/34), R2 32 (SHA 31/31),
    R1 28 (SHA 27/27), bridge-01 21 (SHA 20/20) unchanged
  * preservation-comparison: 870 entries 0/0/0 (835 previous = 40,035,901 B kept as identity),
    OBS-01 stage separation, final post-validation is a separate later step (not yet created)
  * test-results: 244/244 PASS, preserved 244 IDs (238 prior + R8 6, none added or dropped),
    R8-FA-02 REB9-N01 targeted subcases 5/5 ok, counter provenance 4 classes
  * pre-fix counterexamples 5/5 reproduced (REB9-N01 strict comparison subcases, R8 read-only)
  * REB5-OBS-02 R4 counterexample field errata: separate record present, R4 original unchanged
  * synthetic pipeline trial completed + pre-completion verification + durable final acceptance
    (confirmation event seq + sealed receipt cross-check + post-commit re-read state + REB7-N03
    semantic evaluation + REB8-N01 mandatory separate row verified + R8.1 trial identifiers)
  * R8.1 execution-input-manifest self-verified (flash CB-FINAL, AST 9 vs managed 12)
  * output-root guard present in all runner/test scripts; R2 08:49 incident record retained;
    R4-OBS-01 exit-code contract present; REB7-N01 active anchor policy + REB7-N02 fail-safe
    cleanup policy present; R8.1 report mentions all four REB9 findings and 870/244
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
R8_1 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8-1")
R8 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8")
R7 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r7")
R6 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
R5 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE01 = Path("/workspace/downloads/iaas-real-execution-bridge-01")
KST = timezone(timedelta(hours=9))
sys.path.insert(0, str(R8_1))

import bridge_output_guard as GRD  # noqa: E402
import bridge_dependency_manifest as DM  # noqa: E402

TEMP_ROOTS = ["/workspace/.tmp/iaas_bridge_01_r8_1", "/workspace/.tmp/iaas_bridge_01_r8",
              "/workspace/.tmp/iaas_bridge_01_r7",
              "/workspace/.tmp/iaas_bridge_01_r7_prefix", "/workspace/.tmp/iaas_bridge_01_r6",
              "/workspace/.tmp/iaas_bridge_01_r5",
              "/workspace/.tmp/iaas_bridge_01_r4",
              "/workspace/.tmp/iaas_bridge_01_r4_trial", "/workspace/.tmp/iaas_bridge_01_r4_prefix",
              "/workspace/.tmp/iaas_bridge_01_r3", "/workspace/.tmp/iaas_bridge_01_r2",
              "/workspace/.tmp/iaas_bridge_01_r1", "/workspace/.tmp/iaas_bridge_01"]
GUARD_SCRIPTS = ("run_bridge_r8_1_tests.py", "capture_r8_1_preservation_snapshot.py",
                 "compare_r8_1_preservation.py", "post_validate_r8_1.py",
                 "reproduce_r8_1_prefix_counterexamples.py", "emit_synthetic_trial_artifact.py",
                 "build_execution_dependency_manifest.py", "finalize_r8_1_validation.py")
REPORT_NAME = "00-BRIDGE-01-R8.1-REPORT.md"
R7_NEW_IDS = ([f"R7-OWN-{i:02d}" for i in range(1, 5)] + [f"R7-CLN-{i:02d}" for i in range(1, 7)]
              + [f"R7-FA-{i:02d}" for i in range(1, 6)] + ["R7-POST-01", "R7-POST-02"])
R8_NEW_IDS = ["R8-FA-01", "R8-FA-02", "R8-FA-03", "R8-REC-01", "R8-OWN-01", "R8-POST-01"]
assert len(R8_NEW_IDS) == 6
REB9_TARGETED_SUBCASES = (
    "nullable_required_field_missing_from_separate_record",
    "additional_null_valued_field",
    "explicit_null_present_in_both_records",
    "strict_confirmation_event_seq_type_equality",
    "normal_equal_record_acceptance_retained",
)
ERRATA_FILE = "r4-counterexample-field-errata.json"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sums_verify(d: Path, expect_entries: int) -> dict:
    sums = {}
    for line in (d / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            sums[name.strip()] = sha
    ok = sum(1 for name, sha in sums.items() if (d / name).is_file() and sha256_file(d / name) == sha)
    return {"sha256sums_entries": len(sums), "matched": ok,
            "mismatched": [n for n, s in sums.items() if not ((d / n).is_file() and sha256_file(d / n) == s)],
            "file_count": len([p for p in d.iterdir() if p.is_file()]),
            "expected_entries": expect_entries}


def main(argv: list[str] | None = None) -> int:
    args, root = GRD.require_cli_output_root(argv)
    if root != str(R8_1):
        print(json.dumps({"ok": False, "reason": "FINALIZE_REQUIRES_R8_1_OUTPUT_ROOT"}, ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    out_path = str(R8_1 / "final-validation.json")
    if os.path.lexists(out_path):
        print(json.dumps({"ok": False, "guard_refused": True,
                          "code": "WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED",
                          "detail": out_path}, ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    checks: dict = {}
    issues: list[str] = []

    entries = sorted(p for p in R8_1.iterdir()
                     if p.name not in ("final-validation.json", "SHA256SUMS.txt"))
    names = [p.name for p in entries]
    non_regular = [p.name for p in entries if not p.is_file() or p.is_symlink()]
    checks["file_inventory"] = {"count_excluding_final_and_sums": len(names), "non_regular": non_regular}
    if non_regular:
        issues.append(f"NON_REGULAR_FILES:{non_regular}")
    utf8_files, bad, total_bytes = [], [], 0
    for p in entries:
        raw = p.read_bytes()
        total_bytes += len(raw)
        try:
            text = raw.decode("utf-8")
            if "\x00" in text:
                raise ValueError("NUL_BYTE_PRESENT")
            utf8_files.append({"file": p.name, "bytes": len(raw), "sha256": sha256_file(p)})
        except Exception as exc:
            bad.append({"file": p.name, "error": str(exc)})
    checks["utf8_text_check"] = {"all_utf8_text": not bad, "file_count": len(utf8_files),
                                 "total_bytes": total_bytes, "bad": bad}
    if bad:
        issues.append("NON_UTF8_FILES")

    temp = {r: os.path.lexists(r) for r in TEMP_ROOTS}
    checks["temp_roots_removed"] = {"residue_zero": not any(temp.values()), "roots": temp}
    if any(temp.values()):
        issues.append("TEMP_ROOT_RESIDUE")

    b01 = _sums_verify(BRIDGE01, 20)
    r1v = _sums_verify(R1, 27)
    r2v = _sums_verify(R2, 31)
    r3v = _sums_verify(R3, 34)
    r4v = _sums_verify(R4, 34)
    r5v = _sums_verify(R5, 36)
    r6v = _sums_verify(R6, 34)
    r7v = _sums_verify(R7, 34)
    r8v = _sums_verify(R8, 34)
    checks["original_bridge01"] = b01
    checks["r1_baseline"] = r1v
    checks["r2_baseline"] = r2v
    checks["r3_baseline"] = r3v
    checks["r4_baseline"] = r4v
    checks["r5_baseline"] = r5v
    checks["r6_baseline"] = r6v
    checks["r7_baseline"] = r7v
    checks["r8_baseline"] = r8v
    if b01["matched"] != 20 or b01["mismatched"] or b01["file_count"] != 21:
        issues.append("ORIGINAL_BRIDGE01_CHANGED")
    if r1v["matched"] != 27 or r1v["mismatched"] or r1v["file_count"] != 28:
        issues.append("R1_BASELINE_CHANGED")
    if r2v["matched"] != 31 or r2v["mismatched"] or r2v["file_count"] != 32:
        issues.append("R2_BASELINE_CHANGED")
    if r3v["matched"] != 34 or r3v["mismatched"] or r3v["file_count"] != 35:
        issues.append("R3_BASELINE_CHANGED")
    if r4v["matched"] != 34 or r4v["mismatched"] or r4v["file_count"] != 35:
        issues.append("R4_BASELINE_CHANGED")
    if r5v["matched"] != 36 or r5v["mismatched"] or r5v["file_count"] != 37:
        issues.append("R5_BASELINE_CHANGED")
    if r6v["matched"] != 34 or r6v["mismatched"] or r6v["file_count"] != 35:
        issues.append("R6_BASELINE_CHANGED")
    if r7v["matched"] != 34 or r7v["mismatched"] or r7v["file_count"] != 35:
        issues.append("R7_BASELINE_CHANGED")
    if r8v["matched"] != 34 or r8v["mismatched"] or r8v["file_count"] != 35:
        issues.append("R8_BASELINE_CHANGED")

    pc = json.loads((R8_1 / "preservation-comparison.json").read_text(encoding="utf-8"))
    pres_ok = (pc.get("all_identical") is True and pc.get("total_changed") == 0
               and pc.get("total_missing") == 0 and pc.get("total_added") == 0
               and pc.get("existing_598_identical") is True and pc.get("r1_28_identical") is True
               and pc.get("r2_32_identical") is True and pc.get("r3_35_identical") is True
               and pc.get("r4_35_identical") is True and pc.get("r5_37_identical") is True
               and pc.get("r6_35_identical") is True and pc.get("r7_35_identical") is True
               and pc.get("r8_35_identical") is True
               and pc.get("total_compared_entries") == 870
               and pc.get("management_total_not_deduplicated_870_after") == {"entries": 870, "bytes": 42368874}
               and pc.get("management_total_not_deduplicated_835_after") == {"entries": 835, "bytes": 40035901}
               and pc.get("management_total_not_deduplicated_800_after") == {"entries": 800, "bytes": 37826400}
               and pc.get("management_total_not_deduplicated_765_after") == {"entries": 765, "bytes": 35766635}
               and pc.get("management_total_not_deduplicated_728_after") == {"entries": 728, "bytes": 33857874}
               and pc.get("management_total_not_deduplicated_693_after") == {"entries": 693, "bytes": 32075796}
               and "observation_window" in pc and "claim_scope" in pc
               and pc.get("claim_scope", {}).get("proven_whole_period_no_change_warranty") is False)
    # REB7-OBS-01: the final 870 post-validation must NOT exist yet — it is the LAST step after
    # this final-validation.json (all other artifacts complete first).
    post_pending = not os.path.lexists(str(R8_1 / "post-validation.json"))
    post_script = R8_1 / "post_validate_r8_1.py"
    post_script_txt = post_script.read_text(encoding="utf-8") if post_script.is_file() else ""
    post_script_ok = (post_script.is_file() and "FINAL_870_POST_VALIDATION" in post_script_txt
                      and "REB7-OBS-01" in post_script_txt and "REB8-OBS-02" in post_script_txt
                      and "REB9-OBS-03" in post_script_txt
                      and "prior_materials_confirmation" in post_script_txt
                      and "observation_interval" in post_script_txt
                      and "obs01_observation_after_all_other_artifacts" in post_script_txt
                      and "required_prior_validation_materials" in post_script_txt
                      and "final_exit_success" in post_script_txt
                      and "_final_exit_decision" in post_script_txt)
    checks["preservation"] = {"comparison": {
        "all_identical": pc.get("all_identical"), "changed": pc.get("total_changed"),
        "missing": pc.get("total_missing"), "added": pc.get("total_added"),
        "total_compared_entries": pc.get("total_compared_entries"),
        "r5_37_identical": pc.get("r5_37_identical"), "r6_35_identical": pc.get("r6_35_identical"),
        "r7_35_identical": pc.get("r7_35_identical"),
        "r8_35_identical": pc.get("r8_35_identical"),
        "management_total_not_deduplicated_870_after": pc.get("management_total_not_deduplicated_870_after")},
        "final_post_validation_step": {
            "rule": "REB7-OBS-01 + REB8-OBS-02",
            "post_validation_json_created_before_finalize": not post_pending,
            "pending_after_this_file": post_pending,
            "post_validate_script_present_and_marked": post_script_ok,
            "note": ("최종 870엔트리 사후 관측(post_validate_r8_1.py -> post-validation.json)은 이 "
                     "final-validation.json을 포함한 모든 R8.1 산출물 생성이 끝난 뒤 마지막 단계로 수행한다."),
        }}
    if not pres_ok:
        issues.append("PRESERVATION_COMPARISON_NOT_IDENTICAL_OR_SCOPE_MISSING")
    if not post_pending:
        issues.append("POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER")
    if not post_script_ok:
        issues.append("POST_VALIDATE_R8_SCRIPT_MISSING_OR_UNMARKED")

    tr = json.loads((R8_1 / "test-results.json").read_text(encoding="utf-8"))
    tc = json.loads((R8_1 / "trace-consistency-check.json").read_text(encoding="utf-8"))
    prov = tr.get("counter_provenance", {})
    classes = sorted({v.get("classification") for v in prov.values() if isinstance(v, dict)})
    tested_ids = [t["id"] for t in tr.get("tests", [])]
    tests_ok = (tr.get("all_pass") is True and tr.get("total") == 244 and tr.get("passed") == 244
                and tr.get("failed") == 0 and tc.get("all_consistent") is True
                and tr.get("preserved_221_ids_preserved") is True
                and tr.get("preserved_238_ids_preserved") is True
                and tr.get("r7_new_tests_total") == 17
                and tr.get("r8_new_tests_total") == 6
                and len(R7_NEW_IDS) == 17 and all(i in tested_ids for i in R7_NEW_IDS)
                and len(R8_NEW_IDS) == 6 and all(i in tested_ids for i in R8_NEW_IDS)
                and tr.get("r8_post_confirm_faults_total") == 9
                and tr.get("synthetic_temp_root_cleanup_remaining") == 0
                and classes == ["CODE_PATH_BLOCKED", "DECLARED", "MEASURED", "UNOBSERVED"]
                and tr.get("output_root_guard", {}).get("required_arg") == "--output-root"
                and tr.get("r8_1_preserved_244_ids_preserved") is True
                and (tr.get("r8_1_correction") or {}).get("test_ids_added") == 0
                and (tr.get("r8_1_correction") or {}).get("r8_fa02_targeted_subcases_all_ok") is True
                and (tr.get("r8_1_correction") or {}).get("r8_fa02_strict_ok") is True
                and sorted(((tr.get("r8_1_correction") or {}).get("r8_fa02_targeted_subcases") or {}).keys())
                == sorted(REB9_TARGETED_SUBCASES))
    checks["tests"] = {"total": tr.get("total"), "passed": tr.get("passed"), "failed": tr.get("failed"),
                       "preserved_221_ids": tr.get("preserved_221_ids_preserved"),
                       "preserved_238_ids": tr.get("preserved_238_ids_preserved"),
                       "r7_new_tests_total": tr.get("r7_new_tests_total"),
                       "r7_new_ids_present": all(i in tested_ids for i in R7_NEW_IDS),
                       "r8_new_tests_total": tr.get("r8_new_tests_total"),
                       "r8_new_ids_present": all(i in tested_ids for i in R8_NEW_IDS),
                       "trace_all_consistent": tc.get("all_consistent"),
                       "counter_provenance_classes": classes,
                       "r8_1_preserved_244_ids_preserved": tr.get("r8_1_preserved_244_ids_preserved"),
                       "r8_1_correction": tr.get("r8_1_correction")}
    if not tests_ok:
        issues.append("TESTS_NOT_ALL_PASS_OR_TRACE_INCONSISTENT")

    pf = json.loads((R8_1 / "pre-fix-counterexamples-r8-1.json").read_text(encoding="utf-8"))
    pf_ok = (pf.get("all_defects_reproduced") is True and pf.get("counterexample_count") == 5
             and pf.get("defect_reproduced_count") == 5 and pf.get("all_pre_fix_defects_reproduced") is True
             and pf.get("r8_sha256_all_match") is True
             and pf.get("r8_aggregate_sha256_matches_recorded") is True
             and pf.get("r7_sha256_all_match") is True
             and pf.get("r6_sha256_all_match") is True
             and pf.get("r5_sha256_all_match") is True
             and pf.get("r4_sha256_all_match") is True
             and pf.get("r3_sha256_all_match") is True
             and pf.get("r2_sha256_all_match") is True and pf.get("r1_sha256_all_match") is True
             and pf.get("r8_baseline_file_count") == 35 and pf.get("r8_baseline_bytes") == 2332973
             and pf.get("prefix_temp_root_residue") == 0
             and pf.get("formal_defect_ids") == ["REB9-N01"]
             and set(pf.get("targeted_subcases") or []) == set(REB9_TARGETED_SUBCASES)
             and {c.get("id") for c in pf.get("counterexamples", [])} == set(REB9_TARGETED_SUBCASES))
    checks["pre_fix_counterexamples"] = {"count": pf.get("counterexample_count"),
                                         "reproduced": pf.get("defect_reproduced_count"),
                                         "all_defects_reproduced": pf.get("all_defects_reproduced"),
                                         "r8_sha256_all_match": pf.get("r8_sha256_all_match"),
                                         "r8_aggregate_sha256_matches_recorded": pf.get("r8_aggregate_sha256_matches_recorded"),
                                         "r7_sha256_all_match": pf.get("r7_sha256_all_match"),
                                         "r1_sha256_all_match": pf.get("r1_sha256_all_match"),
                                         "ids": [c.get("id") for c in pf.get("counterexamples", [])]}
    if not pf_ok:
        issues.append("PRE_FIX_COUNTEREXAMPLES_INCOMPLETE")

    er_path = R5 / ERRATA_FILE
    er = json.loads(er_path.read_text(encoding="utf-8")) if er_path.is_file() else {}
    sep = er.get("separated_observations", {})
    er_ok = (er_path.is_file() and er.get("finding") == "REB5-OBS-02"
             and er.get("r4_original_modified") is False
             and sep.get("transition_failure_injected") is True
             and sep.get("transition_attempts") == 1
             and sep.get("transition_failure_directly_observed") is True
             and sep.get("failure_string_exposed_in_returned_summary") is False
             and sep.get("reread_persistent_state_after") == "RUNNING"
             and er.get("r4_original_sha256") == sha256_file(R4 / "pre-fix-counterexamples-r4.json"))
    checks["r4_counterexample_field_errata"] = {"present": er_path.is_file(),
                                                "separated_observations": sep,
                                                "r4_original_unchanged": bool(
                                                    er.get("r4_original_sha256")
                                                    == sha256_file(R4 / "pre-fix-counterexamples-r4.json")),
                                                "r4_original_modified": er.get("r4_original_modified")}
    if not er_ok:
        issues.append("R4_COUNTEREXAMPLE_FIELD_ERRATA_MISSING_OR_INVALID")

    trial = json.loads((R8_1 / "synthetic-pipeline-trial.json").read_text(encoding="utf-8"))
    ps = trial.get("pipeline_summary", {})
    events = ps.get("ledger_events", [])
    fa_rec = ps.get("final_acceptance_record") or {}
    post_state = ps.get("final_acceptance_post_state") or {}
    post_eval = ps.get("final_acceptance_post_read_evaluation") or {}
    trial_ok = (ps.get("completed") is True and ps.get("final_state") == "COMPLETED"
                and ps.get("decision") == "SYNTHETIC_VALIDATION_PASS"
                and (trial.get("synthetic_evidence") or {}).get("final_trust_verdict") == "PASS"
                and ps.get("pre_completion_verification", {}).get("confirmed") is True
                and ps.get("final_acceptance_confirmed") is True
                and ps.get("final_acceptance_confirmation_recorded") is True
                and ps.get("final_acceptance_transaction_committed") is True
                and ps.get("final_acceptance_post_commit_reread_verified") is True
                and ps.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_VERIFIED"
                and ps.get("final_acceptance_content_verified") is True
                and post_eval.get("verified") is True
                and post_eval.get("mismatch_reasons_is_list") is True
                and post_eval.get("separate_record_required") is True
                and post_eval.get("separate_record_present") is True
                and post_eval.get("separate_record_consistent") is True
                and post_eval.get("record_valid") is True
                and post_eval.get("execution_state_ok") is True
                and ps.get("final_acceptance_event_present") is True
                and "FINAL_ACCEPTANCE_CONFIRMED" in events
                and events.index("FINAL_ACCEPTANCE_CONFIRMED") > events.index("EXECUTION_COMPLETED")
                and isinstance(fa_rec, dict) and fa_rec.get("evidence_sha256") == ps.get("evidence", {}).get("sha256")
                and isinstance(fa_rec.get("confirmation_event_seq"), int)
                and post_state.get("confirmed") is True
                and (post_state.get("checks") or {}).get("confirmation_event_seq_bound") is True
                and (post_state.get("checks") or {}).get("sealed_receipt_matches_completion_event") is True
                and post_state.get("reason") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT"
                and ps.get("evidence", {}).get("generated_bytes_equal_disk_bytes") is True
                and ps.get("evidence", {}).get("disk_object_revalidated") is True
                and trial.get("synthetic_only") is True and trial.get("real_execution") is False
                and trial.get("approval_issued") is False
                and trial.get("execution_id") == "EXEC-SYNTH-TRIAL-R8.1"
                and ps.get("execution_id") == "EXEC-SYNTH-TRIAL-R8.1"
                and (trial.get("synthetic_evidence") or {}).get("execution_id") == "EXEC-SYNTH-TRIAL-R8.1"
                and (trial.get("synthetic_evidence") or {}).get("approval_record_id") == "SYNTH-TRIAL-APPROVAL-R8.1"
                and (trial.get("sealed_receipt") or {}).get("approval_record_id") == "SYNTH-TRIAL-APPROVAL-R8.1"
                and "EXEC-SYNTH-TRIAL-R7" not in json.dumps(trial, ensure_ascii=False)
                and "SYNTH-TRIAL-APPROVAL-R7" not in json.dumps(trial, ensure_ascii=False))
    checks["synthetic_trial"] = {"completed": ps.get("completed"), "final_state": ps.get("final_state"),
                                 "decision": ps.get("decision"),
                                 "pre_completion_confirmed": ps.get("pre_completion_verification", {}).get("confirmed"),
                                 "final_acceptance_confirmed": ps.get("final_acceptance_confirmed"),
                                 "final_acceptance_transaction_committed": ps.get("final_acceptance_transaction_committed"),
                                 "final_acceptance_post_read_state": ps.get("final_acceptance_post_read_state"),
                                 "final_acceptance_post_state_checks": post_state.get("checks"),
                                 "post_read_evaluation_verified": post_eval.get("verified")}
    if not trial_ok:
        issues.append("SYNTHETIC_TRIAL_NOT_COMPLETED")

    man = DM.load_dependency_manifest()
    mrep = DM.verify_dependency_manifest(man)
    dep = man.get("r8_1_execution_dependency_set", {})
    manifest_type_ok = man.get("record_type") == "IAAS_BRIDGE_R8_1_EXECUTION_INPUT_MANIFEST"
    checks["execution_input_manifest"] = {"ok": bool(mrep["ok"] and manifest_type_ok),
                                          "issues": mrep["issues"],
                                          "record_type_ok": manifest_type_ok,
                                          "r8_1_dependency_entries": dep.get("entries_count"),
                                          "ast_closure_count": dep.get("ast_import_closure_count")}
    if not (mrep["ok"] and manifest_type_ok):
        issues.append("DEPENDENCY_MANIFEST_INVALID")

    guard_ok = True
    guard_detail = {}
    for s in GUARD_SCRIPTS:
        src = (R8_1 / s).read_text(encoding="utf-8")
        has_guard = ("require_cli_output_root" in src
                     and ("guarded_create_text" in src or "guarded_write_text" in src))
        guard_detail[s] = {"has_required_output_root_and_guard": has_guard}
        guard_ok = guard_ok and has_guard
    rec = GRD.R2_WRITE_INCIDENT_RECORD
    guard_ok = guard_ok and rec.get("incident_disclosed") is True and rec.get("affected_count") == 4 \
        and rec.get("original_write_prohibition_complied") is False
    ec = GRD.EXIT_CODE_CONTRACT
    guard_ok = guard_ok and GRD.EXIT_CLI_USAGE_ERROR == 2 and GRD.EXIT_POLICY_DENIED == 78 \
        and sorted(ec.get("codes", {}).keys()) == ["0", "2", "78"]
    cp = GRD.FILE_OBJECT_CLEANUP_POLICY
    rp = GRD.REPLACE_OWNERSHIP_POLICY
    ap_ = GRD.WORK_UNIT_ANCHOR_POLICY
    guard_ok = guard_ok and cp.get("prefer_preserve_and_report_over_unproven_automatic_deletion") is True \
        and str(cp.get("automatic_deletion_of_failed_artifact", "")).startswith("ABANDONED") \
        and str(cp.get("delete_mechanism", "")).startswith("NONE") \
        and cp.get("quarantine_restore_performed") is False \
        and cp.get("residue_zero_prioritized_over_safety") is False \
        and rp.get("ownership_registry_key") == "(path, dev, ino, work_unit_id)" \
        and "activation_token" in str(rp.get("ownership_record_binding_fields", "")) \
        and rp.get("caller_work_unit_argument_role") == "CLAIM_ONLY_NEVER_AUTHORIZES" \
        and str(rp.get("caller_supplied_identity", "")).startswith("NEVER_OWNERSHIP_EVIDENCE") \
        and ap_.get("active_anchor_source") == "GUARD_INTERNAL_CONSTANT_MODULE_IMPORT" \
        and ap_.get("inactive_same_id_string_claim") == "REFUSED_INDEPENDENTLY_OF_STRING_EQUALITY" \
        and GRD._ACTIVE_WORK_UNIT_ANCHOR.active is True \
        and rec.get("r6_new_protected_write_incidents_reported") == 0 \
        and rec.get("r7_new_protected_write_incidents_reported") == 0 \
        and rec.get("r8_new_protected_write_incidents_reported") == 0 \
        and rec.get("r8_1_new_protected_write_incidents_reported") == 0 \
        and "R8 reported 0 new protected-write incidents" in GRD.R8_INCIDENT_STATUS_NOTE \
        and "R8.1 reported 0 new protected-write incidents" in GRD.R8_1_INCIDENT_STATUS_NOTE \
        and GRD.WORK_UNIT_ID == "IAAS-REAL-EXECUTION-BRIDGE-01-R8.1" \
        and GRD.WORK_UNIT_GENERATION == "R8.1" \
        and "IAAS-REAL-EXECUTION-BRIDGE-01-R8" in GRD.PREVIOUS_WORK_UNIT_IDS \
        and GRD.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA.get("r4_original_modified") is False
    checks["output_root_guard"] = {"scripts": guard_detail, "incident_record_retained": rec,
                                   "guard_rejects_r1": GRD.check_output_root(str(R1))["ok"] is False,
                                   "guard_rejects_r2": GRD.check_output_root(str(R2))["ok"] is False,
                                   "guard_rejects_r3": GRD.check_output_root(str(R3))["ok"] is False,
                                   "guard_rejects_r4": GRD.check_output_root(str(R4))["ok"] is False,
                                   "guard_rejects_r5": GRD.check_output_root(str(R5))["ok"] is False,
                                   "guard_rejects_r6": GRD.check_output_root(str(R6))["ok"] is False,
                                   "guard_rejects_r7": GRD.check_output_root(str(R7))["ok"] is False,
                                   "guard_rejects_r8": GRD.check_output_root(str(R8))["ok"] is False,
                                   "exit_code_contract": ec,
                                   "file_object_cleanup_policy": cp,
                                   "replace_ownership_policy": rp,
                                   "work_unit_anchor_policy": ap_,
                                   "work_unit_anchor": GRD._ACTIVE_WORK_UNIT_ANCHOR.describe(),
                                   "write_target_exclusive_api": hasattr(GRD, "guarded_create_text")}
    if not guard_ok:
        issues.append("OUTPUT_GUARD_OR_INCIDENT_RECORD_MISSING")

    report_path = R8_1 / REPORT_NAME
    report_txt = report_path.read_text(encoding="utf-8") if report_path.is_file() else ""
    report_keys = ("REB9-N01", "REB9-OBS-01", "REB9-OBS-02", "REB9-OBS-03")
    report_ok = (report_path.is_file() and all(k in report_txt for k in report_keys)
                 and "870" in report_txt and "244" in report_txt and "238" in report_txt
                 and "OUT-09" in report_txt and "FINAL_870_POST_VALIDATION" in report_txt
                 and "REB8-N01" in report_txt and "42,368,874" in report_txt)
    checks["report"] = {"present": report_path.is_file(), "bytes": len(report_txt.encode("utf-8")),
                        "mentions_all_reb9_findings": all(k in report_txt for k in report_keys)}
    if not report_ok:
        issues.append("REPORT_MISSING_OR_INCOMPLETE")

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_FINAL_VALIDATION",
        "schema": "reb.r8_1.final-validation.1",
        "validated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "all_valid": not issues,
        "issues": issues,
        "r8_deliverable_file_count_before_final_and_sums": len(names),
        "r8_deliverable_files": utf8_files,
        "checks": checks,
        "status_boundary": {
            "approval_issued": False, "PRE_A": "NOT_RUN", "EXECUTION": "BLOCKED",
            "REAL_EXECUTION_LAYER": "NOT_READY", "real_product_execution_count": 0,
            "real_approval_issued": 0, "additional_cost_usd": 0,
            "allow_real_dispatch_generated_by_tests": 0, "D03_isolated": True,
        },
    }
    try:
        wrec = GRD.guarded_create_text(out_path, json.dumps(out, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    print(json.dumps({"all_valid": out["all_valid"], "issues": issues, "files_checked_utf8": len(utf8_files),
                      "total_bytes": total_bytes, "tests": checks["tests"],
                      "preservation_ok": pres_ok, "post_pending_obs01": post_pending,
                      "manifest_ok": mrep["ok"],
                      "final_validation_sha256": wrec["sha256"]}, ensure_ascii=False))
    return 0 if out["all_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
