#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final validation for IAAS-REAL-EXECUTION-BRIDGE-01-R6 deliverables.

Checks (all read-only except writing final-validation.json under --output-root):
  * all deliverables UTF-8 text regular files
  * R5 temp root removed (residue 0)
  * R5 37 (SHA 36/36), R4 35 (SHA 34/34), R3 35 (SHA 34/34), R2 32 (SHA 31/31), R1 28 (SHA 27/27),
    bridge-01 21 (SHA 20/20) unchanged
  * preservation-comparison + post-validation: 765 entries 0/0/0, OBS-01 stage separation
  * test-results: 221/221 PASS, preserved 204 IDs, R6 new 17, counter provenance 4 classes
  * pre-fix counterexamples 5/5 reproduced (4 formal defects + 1 observation, R5 read-only)
  * REB5-OBS-02 R4 counterexample field errata: separate record present, R4 original unchanged
  * synthetic pipeline trial completed + pre-completion verification + durable final acceptance
    (confirmation event seq + sealed receipt cross-check + post-commit re-read state)
  * R5 execution-input-manifest self-verified (flash CB-FINAL, AST 9 vs managed 12)
  * output-root guard present in all runner/test scripts; R2 08:49 incident record retained;
    R4-OBS-01 exit-code contract present; REB5-N02 cleanup/replace ownership policy present
  * REB5-N01 / REB5-N02 / REB5-OBS-01 ~ 03 each referenced in the R5 report
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
R6 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
R5 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE01 = Path("/workspace/downloads/iaas-real-execution-bridge-01")
KST = timezone(timedelta(hours=9))
sys.path.insert(0, str(R6))

import bridge_output_guard as GRD  # noqa: E402
import bridge_dependency_manifest as DM  # noqa: E402

TEMP_ROOTS = ["/workspace/.tmp/iaas_bridge_01_r6", "/workspace/.tmp/iaas_bridge_01_r5",
              "/workspace/.tmp/iaas_bridge_01_r4",
              "/workspace/.tmp/iaas_bridge_01_r4_trial", "/workspace/.tmp/iaas_bridge_01_r4_prefix",
              "/workspace/.tmp/iaas_bridge_01_r3", "/workspace/.tmp/iaas_bridge_01_r2",
              "/workspace/.tmp/iaas_bridge_01_r1", "/workspace/.tmp/iaas_bridge_01"]
GUARD_SCRIPTS = ("run_bridge_r6_tests.py", "capture_r6_preservation_snapshot.py",
                 "compare_r6_preservation.py", "post_validate_r6.py",
                 "reproduce_r6_prefix_counterexamples.py", "emit_synthetic_trial_artifact.py",
                 "build_execution_dependency_manifest.py", "finalize_r6_validation.py")
REPORT_NAME = "00-BRIDGE-01-R6-REPORT.md"
R6_NEW_IDS = ([f"R6-OWN-{i:02d}" for i in range(1, 6)] + [f"R6-CLN-{i:02d}" for i in range(1, 4)]
              + [f"R6-FA-{i:02d}" for i in range(1, 6)] + [f"R6-REC-{i:02d}" for i in range(1, 4)]
              + ["R6-SEQ-01"])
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
    if root != str(R6):
        print(json.dumps({"ok": False, "reason": "FINALIZE_REQUIRES_R6_OUTPUT_ROOT"}, ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    out_path = str(R6 / "final-validation.json")
    if os.path.lexists(out_path):
        print(json.dumps({"ok": False, "guard_refused": True,
                          "code": "WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED",
                          "detail": out_path}, ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    checks: dict = {}
    issues: list[str] = []

    entries = sorted(p for p in R6.iterdir()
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
    r5v = _sums_verify(R5, 36)
    r1v = _sums_verify(R1, 27)
    r2v = _sums_verify(R2, 31)
    r3v = _sums_verify(R3, 34)
    r4v = _sums_verify(R4, 34)
    checks["original_bridge01"] = b01
    checks["r5_baseline"] = r5v
    checks["r1_baseline"] = r1v
    checks["r2_baseline"] = r2v
    checks["r3_baseline"] = r3v
    checks["r4_baseline"] = r4v
    if b01["matched"] != 20 or b01["mismatched"] or b01["file_count"] != 21:
        issues.append("ORIGINAL_BRIDGE01_CHANGED")
    if r5v["matched"] != 36 or r5v["mismatched"] or r5v["file_count"] != 37:
        issues.append("R5_BASELINE_CHANGED")
    if r1v["matched"] != 27 or r1v["mismatched"] or r1v["file_count"] != 28:
        issues.append("R1_BASELINE_CHANGED")
    if r2v["matched"] != 31 or r2v["mismatched"] or r2v["file_count"] != 32:
        issues.append("R2_BASELINE_CHANGED")
    if r3v["matched"] != 34 or r3v["mismatched"] or r3v["file_count"] != 35:
        issues.append("R3_BASELINE_CHANGED")
    if r4v["matched"] != 34 or r4v["mismatched"] or r4v["file_count"] != 35:
        issues.append("R4_BASELINE_CHANGED")

    pc = json.loads((R6 / "preservation-comparison.json").read_text(encoding="utf-8"))
    pres_ok = (pc.get("all_identical") is True and pc.get("total_changed") == 0
               and pc.get("total_missing") == 0 and pc.get("total_added") == 0
               and pc.get("existing_598_identical") is True and pc.get("r1_28_identical") is True
               and pc.get("r2_32_identical") is True and pc.get("r3_35_identical") is True
               and pc.get("r4_35_identical") is True and pc.get("r5_37_identical") is True
               and pc.get("total_compared_entries") == 765
               and pc.get("management_total_not_deduplicated_after") == {"entries": 765, "bytes": 35766635}
               and pc.get("management_total_not_deduplicated_728_after") == {"entries": 728, "bytes": 33857874}
               and pc.get("management_total_not_deduplicated_693_after") == {"entries": 693, "bytes": 32075796}
               and "observation_window" in pc and "claim_scope" in pc
               and pc.get("claim_scope", {}).get("proven_whole_period_no_change_warranty") is False)
    pv = json.loads((R6 / "post-validation.json").read_text(encoding="utf-8"))
    post_ok = (pv.get("all_identical") is True and pv.get("total_changed") == 0
               and pv.get("total_missing") == 0 and pv.get("total_added") == 0
               and pv.get("total_compared_entries") == 765
               and pv.get("after_total_765") == {"entries": 765, "bytes": 35766635}
               and pv.get("r5_37_identical") is True
               and pv.get("r4_35_identical") is True and pv.get("r3_35_identical") is True
               and "REB3-OBS-01" in json.dumps(pv, ensure_ascii=False)
               and "FINAL_765_POST_VALIDATION" in json.dumps(pv, ensure_ascii=False)
               and (pv.get("write_protection") or {}).get("reb4_n04_consistent_boundary") is True
               and (pv.get("write_protection") or {}).get("reb5_n02_ownership_cleanup_policy_present") is True
               and (pv.get("write_protection") or {}).get("reb6_n01_n02_work_unit_ownership_and_cleanup_policy_present") is True)
    checks["preservation"] = {"comparison": {"all_identical": pc.get("all_identical"),
                                              "changed": pc.get("total_changed"),
                                              "missing": pc.get("total_missing"),
                                              "added": pc.get("total_added"),
                                              "total_compared_entries": pc.get("total_compared_entries"),
                                              "existing_598_identical": pc.get("existing_598_identical"),
                                              "r1_28_identical": pc.get("r1_28_identical"),
                                              "r2_32_identical": pc.get("r2_32_identical"),
                                              "r3_35_identical": pc.get("r3_35_identical"),
                                              "r4_35_identical": pc.get("r4_35_identical")},
                               "post_validation": {"all_identical": pv.get("all_identical"),
                                                   "total_compared_entries": pv.get("total_compared_entries"),
                                                   "before": pv.get("before_captured_at_kst"),
                                                   "after": pv.get("after_captured_at_kst")}}
    if not pres_ok:
        issues.append("PRESERVATION_COMPARISON_NOT_IDENTICAL_OR_SCOPE_MISSING")
    if not post_ok:
        issues.append("POST_VALIDATION_728_NOT_IDENTICAL")

    tr = json.loads((R6 / "test-results.json").read_text(encoding="utf-8"))
    tc = json.loads((R6 / "trace-consistency-check.json").read_text(encoding="utf-8"))
    prov = tr.get("counter_provenance", {})
    classes = sorted({v.get("classification") for v in prov.values() if isinstance(v, dict)})
    tested_ids = [t["id"] for t in tr.get("tests", [])]
    tests_ok = (tr.get("all_pass") is True and tr.get("total") == 221 and tr.get("passed") == 221
                and tr.get("failed") == 0 and tc.get("all_consistent") is True
                and tr.get("preserved_190_ids_preserved") is True
                and tr.get("preserved_204_ids_preserved") is True
                and tr.get("r6_new_tests_total") == 17
                and len(R6_NEW_IDS) == 17 and all(i in tested_ids for i in R6_NEW_IDS)
                and tr.get("synthetic_temp_root_cleanup_remaining") == 0
                and classes == ["CODE_PATH_BLOCKED", "DECLARED", "MEASURED", "UNOBSERVED"]
                and tr.get("output_root_guard", {}).get("required_arg") == "--output-root")
    checks["tests"] = {"total": tr.get("total"), "passed": tr.get("passed"), "failed": tr.get("failed"),
                       "preserved_190_ids": tr.get("preserved_190_ids_preserved"),
                       "preserved_204_ids": tr.get("preserved_204_ids_preserved"),
                       "r6_new_tests_total": tr.get("r6_new_tests_total"),
                       "r6_new_ids_present": all(i in tested_ids for i in R6_NEW_IDS),
                       "trace_all_consistent": tc.get("all_consistent"),
                       "counter_provenance_classes": classes}
    if not tests_ok:
        issues.append("TESTS_NOT_ALL_PASS_OR_TRACE_INCONSISTENT")

    pf = json.loads((R6 / "pre-fix-counterexamples-r6.json").read_text(encoding="utf-8"))
    pf_ok = (pf.get("all_defects_reproduced") is True and pf.get("counterexample_count") == 5
             and pf.get("defect_reproduced_count") == 5 and pf.get("r5_sha256_all_match") is True
             and pf.get("r4_sha256_all_match") is True
             and pf.get("r3_sha256_all_match") is True
             and pf.get("r2_sha256_all_match") is True and pf.get("r1_sha256_all_match") is True
             and pf.get("r4_baseline_file_count") == 35
             and pf.get("r5_baseline_file_count") == 37
             and pf.get("prefix_temp_root_residue") == 0
             and {"REB6-N01", "REB6-N02", "REB6-N03", "REB6-N04", "REB6-OBS-01"} <= {c.get("id") for c in pf.get("counterexamples", [])})
    checks["pre_fix_counterexamples"] = {"count": pf.get("counterexample_count"),
                                         "reproduced": pf.get("defect_reproduced_count"),
                                         "all_defects_reproduced": pf.get("all_defects_reproduced"),
                                         "r5_sha256_all_match": pf.get("r5_sha256_all_match"),
                                         "r4_sha256_all_match": pf.get("r4_sha256_all_match"),
                                         "r3_sha256_all_match": pf.get("r3_sha256_all_match"),
                                         "r2_sha256_all_match": pf.get("r2_sha256_all_match"),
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

    trial = json.loads((R6 / "synthetic-pipeline-trial.json").read_text(encoding="utf-8"))
    ps = trial.get("pipeline_summary", {})
    events = ps.get("ledger_events", [])
    fa_rec = ps.get("final_acceptance_record") or {}
    post_state = ps.get("final_acceptance_post_state") or {}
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
                and (ps.get("final_acceptance_post_read_evaluation") or {}).get("verified") is True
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
                and trial.get("approval_issued") is False)
    checks["synthetic_trial"] = {"completed": ps.get("completed"), "final_state": ps.get("final_state"),
                                 "decision": ps.get("decision"),
                                 "pre_completion_confirmed": ps.get("pre_completion_verification", {}).get("confirmed"),
                                 "final_acceptance_confirmed": ps.get("final_acceptance_confirmed"),
                                 "final_acceptance_transaction_committed": ps.get("final_acceptance_transaction_committed"),
                                 "final_acceptance_post_read_state": ps.get("final_acceptance_post_read_state"),
                                 "final_acceptance_post_state_checks": post_state.get("checks")}
    if not trial_ok:
        issues.append("SYNTHETIC_TRIAL_NOT_COMPLETED")

    man = DM.load_dependency_manifest()
    mrep = DM.verify_dependency_manifest(man)
    dep = man.get("r6_execution_dependency_set", {})
    checks["execution_input_manifest"] = {"ok": mrep["ok"], "issues": mrep["issues"],
                                          "r6_dependency_entries": dep.get("entries_count"),
                                          "ast_closure_count": dep.get("ast_import_closure_count")}
    if not mrep["ok"]:
        issues.append("DEPENDENCY_MANIFEST_INVALID")

    guard_ok = True
    guard_detail = {}
    for s in GUARD_SCRIPTS:
        src = (R6 / s).read_text(encoding="utf-8")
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
    guard_ok = guard_ok and bool(GRD.FILE_OBJECT_CLEANUP_POLICY.get("unlink_precondition")) \
        and bool(GRD.FILE_OBJECT_CLEANUP_POLICY.get("unlink_mechanism")) \
        and bool(GRD.REPLACE_OWNERSHIP_POLICY.get("explicit_replace_scope")) \
        and GRD.REPLACE_OWNERSHIP_POLICY.get("ownership_registry_key") == "(path, dev, ino, work_unit_id)" \
        and str(GRD.REPLACE_OWNERSHIP_POLICY.get("caller_supplied_identity", "")).startswith("NEVER_OWNERSHIP_EVIDENCE") \
        and rec.get("r6_new_protected_write_incidents_reported") == 0 \
        and GRD.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA.get("r4_original_modified") is False
    checks["output_root_guard"] = {"scripts": guard_detail, "incident_record_retained": rec,
                                   "guard_rejects_r1": GRD.check_output_root(str(R1))["ok"] is False,
                                   "guard_rejects_r2": GRD.check_output_root(str(R2))["ok"] is False,
                                   "guard_rejects_r3": GRD.check_output_root(str(R3))["ok"] is False,
                                   "guard_rejects_r4": GRD.check_output_root(str(R4))["ok"] is False,
                                   "guard_rejects_r5": GRD.check_output_root(str(R5))["ok"] is False,
                                   "exit_code_contract": ec,
                                   "file_object_cleanup_policy": GRD.FILE_OBJECT_CLEANUP_POLICY,
                                   "replace_ownership_policy": GRD.REPLACE_OWNERSHIP_POLICY,
                                   "write_target_exclusive_api": hasattr(GRD, "guarded_create_text")}
    if not guard_ok:
        issues.append("OUTPUT_GUARD_OR_INCIDENT_RECORD_MISSING")

    report_path = R6 / REPORT_NAME
    report_txt = report_path.read_text(encoding="utf-8") if report_path.is_file() else ""
    report_keys = ("REB6-N01", "REB6-N02", "REB6-N03", "REB6-N04", "REB6-OBS-01")
    report_ok = (report_path.is_file() and all(k in report_txt for k in report_keys)
                 and "765" in report_txt and "221" in report_txt and "204" in report_txt
                 and "OUT-14" in report_txt and "FT-14" in report_txt)
    checks["report"] = {"present": report_path.is_file(), "bytes": len(report_txt.encode("utf-8")),
                        "mentions_all_reb5_findings": all(k in report_txt for k in report_keys),
                        "errata_present": "정오표" in report_txt}
    if not report_ok:
        issues.append("REPORT_MISSING_OR_INCOMPLETE")

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R6_FINAL_VALIDATION",
        "schema": "reb.r6.final-validation.1",
        "validated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "all_valid": not issues,
        "issues": issues,
        "r6_deliverable_file_count_before_final_and_sums": len(names),
        "r6_deliverable_files": utf8_files,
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
                      "preservation_ok": pres_ok, "post_ok": post_ok, "manifest_ok": mrep["ok"],
                      "final_validation_sha256": wrec["sha256"]}, ensure_ascii=False))
    return 0 if out["all_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
