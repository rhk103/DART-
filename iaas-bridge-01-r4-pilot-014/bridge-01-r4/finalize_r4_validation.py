#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final validation for IAAS-REAL-EXECUTION-BRIDGE-01-R4 deliverables.

Checks (all read-only except writing final-validation.json under --output-root):
  * all deliverables UTF-8 text regular files
  * R4 temp root removed (residue 0)
  * R3 35 (SHA 34/34), R2 32 (SHA 31/31), R1 28 (SHA 27/27), bridge-01 21 (SHA 20/20) unchanged
  * preservation-comparison + post-validation: 693 entries 0/0/0, OBS-01 stage separation
  * test-results: 190/190 PASS, preserved 164 IDs, R4 new 26, counter provenance 4 classes
  * pre-fix counterexamples 8/8 reproduced (R3 read-only), R3/R2/R1 hashes match
  * synthetic pipeline trial completed + pre-completion verification + durable final acceptance
  * R4 execution-input-manifest self-verified (flash CB-FINAL, AST 9 vs managed 12)
  * output-root guard present in all runner/test scripts; R2 08:49 incident record retained;
    R4-OBS-01 exit-code contract present; R4-OBS-02 errata in the R4 report
  * REB4-N01~06 / REB4-OBS-01~02 each referenced in the R4 report
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
R4 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE01 = Path("/workspace/downloads/iaas-real-execution-bridge-01")
KST = timezone(timedelta(hours=9))
sys.path.insert(0, str(R4))

import bridge_output_guard as GRD  # noqa: E402
import bridge_dependency_manifest as DM  # noqa: E402

TEMP_ROOTS = ["/workspace/.tmp/iaas_bridge_01_r4", "/workspace/.tmp/iaas_bridge_01_r3",
              "/workspace/.tmp/iaas_bridge_01_r2", "/workspace/.tmp/iaas_bridge_01_r1",
              "/workspace/.tmp/iaas_bridge_01"]
GUARD_SCRIPTS = ("run_bridge_r4_tests.py", "capture_r4_preservation_snapshot.py",
                 "compare_r4_preservation.py", "post_validate_r4.py",
                 "reproduce_r4_prefix_counterexamples.py", "emit_synthetic_trial_artifact.py",
                 "build_execution_dependency_manifest.py", "finalize_r4_validation.py")
REPORT_NAME = "00-BRIDGE-01-R4-REPORT.md"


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
    if root != str(R4):
        print(json.dumps({"ok": False, "reason": "FINALIZE_REQUIRES_R4_OUTPUT_ROOT"}, ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    out_path = str(R4 / "final-validation.json")
    if os.path.lexists(out_path):
        print(json.dumps({"ok": False, "guard_refused": True,
                          "code": "WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED",
                          "detail": out_path}, ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    checks: dict = {}
    issues: list[str] = []

    entries = sorted(p for p in R4.iterdir()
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
    checks["original_bridge01"] = b01
    checks["r1_baseline"] = r1v
    checks["r2_baseline"] = r2v
    checks["r3_baseline"] = r3v
    if b01["matched"] != 20 or b01["mismatched"] or b01["file_count"] != 21:
        issues.append("ORIGINAL_BRIDGE01_CHANGED")
    if r1v["matched"] != 27 or r1v["mismatched"] or r1v["file_count"] != 28:
        issues.append("R1_BASELINE_CHANGED")
    if r2v["matched"] != 31 or r2v["mismatched"] or r2v["file_count"] != 32:
        issues.append("R2_BASELINE_CHANGED")
    if r3v["matched"] != 34 or r3v["mismatched"] or r3v["file_count"] != 35:
        issues.append("R3_BASELINE_CHANGED")

    pc = json.loads((R4 / "preservation-comparison.json").read_text(encoding="utf-8"))
    pres_ok = (pc.get("all_identical") is True and pc.get("total_changed") == 0
               and pc.get("total_missing") == 0 and pc.get("total_added") == 0
               and pc.get("existing_598_identical") is True and pc.get("r1_28_identical") is True
               and pc.get("r2_32_identical") is True and pc.get("r3_35_identical") is True
               and pc.get("total_compared_entries") == 693
               and pc.get("management_total_not_deduplicated_after") == {"entries": 693, "bytes": 32075796}
               and "observation_window" in pc and "claim_scope" in pc
               and pc.get("claim_scope", {}).get("proven_whole_period_no_change_warranty") is False)
    pv = json.loads((R4 / "post-validation.json").read_text(encoding="utf-8"))
    post_ok = (pv.get("all_identical") is True and pv.get("total_changed") == 0
               and pv.get("total_missing") == 0 and pv.get("total_added") == 0
               and pv.get("total_compared_entries") == 693
               and pv.get("after_total_693") == {"entries": 693, "bytes": 32075796}
               and pv.get("r3_35_identical") is True
               and "REB3-OBS-01" in json.dumps(pv, ensure_ascii=False)
               and "FINAL_693_POST_VALIDATION" in json.dumps(pv, ensure_ascii=False)
               and (pv.get("write_protection") or {}).get("reb4_n04_consistent_boundary") is True)
    checks["preservation"] = {"comparison": {"all_identical": pc.get("all_identical"),
                                              "changed": pc.get("total_changed"),
                                              "missing": pc.get("total_missing"),
                                              "added": pc.get("total_added"),
                                              "total_compared_entries": pc.get("total_compared_entries"),
                                              "existing_598_identical": pc.get("existing_598_identical"),
                                              "r1_28_identical": pc.get("r1_28_identical"),
                                              "r2_32_identical": pc.get("r2_32_identical"),
                                              "r3_35_identical": pc.get("r3_35_identical")},
                               "post_validation": {"all_identical": pv.get("all_identical"),
                                                   "total_compared_entries": pv.get("total_compared_entries"),
                                                   "before": pv.get("before_captured_at_kst"),
                                                   "after": pv.get("after_captured_at_kst")}}
    if not pres_ok:
        issues.append("PRESERVATION_COMPARISON_NOT_IDENTICAL_OR_SCOPE_MISSING")
    if not post_ok:
        issues.append("POST_VALIDATION_693_NOT_IDENTICAL")

    tr = json.loads((R4 / "test-results.json").read_text(encoding="utf-8"))
    tc = json.loads((R4 / "trace-consistency-check.json").read_text(encoding="utf-8"))
    prov = tr.get("counter_provenance", {})
    classes = sorted({v.get("classification") for v in prov.values() if isinstance(v, dict)})
    r4_new_ids = ([f"PA-{i:02d}" for i in range(6, 11)] + [f"TS-{i:02d}" for i in range(4, 7)]
                  + [f"FT-{i:02d}" for i in range(7, 13)] + [f"OUT-{i:02d}" for i in range(7, 11)]
                  + [f"CF-{i:02d}" for i in range(1, 5)] + [f"AR-{i:02d}" for i in range(1, 4)]
                  + ["POST-03"])
    tested_ids = [t["id"] for t in tr.get("tests", [])]
    tests_ok = (tr.get("all_pass") is True and tr.get("total") == 190 and tr.get("passed") == 190
                and tr.get("failed") == 0 and tc.get("all_consistent") is True
                and tr.get("preserved_164_ids_preserved") is True
                and tr.get("r4_new_tests_total") == 26
                and len(r4_new_ids) == 26 and all(i in tested_ids for i in r4_new_ids)
                and tr.get("synthetic_temp_root_cleanup_remaining") == 0
                and classes == ["CODE_PATH_BLOCKED", "DECLARED", "MEASURED", "UNOBSERVED"]
                and tr.get("output_root_guard", {}).get("required_arg") == "--output-root")
    checks["tests"] = {"total": tr.get("total"), "passed": tr.get("passed"), "failed": tr.get("failed"),
                       "preserved_164_ids": tr.get("preserved_164_ids_preserved"),
                       "r4_new_tests_total": tr.get("r4_new_tests_total"),
                       "r4_new_ids_present": all(i in tested_ids for i in r4_new_ids),
                       "trace_all_consistent": tc.get("all_consistent"),
                       "counter_provenance_classes": classes}
    if not tests_ok:
        issues.append("TESTS_NOT_ALL_PASS_OR_TRACE_INCONSISTENT")

    pf = json.loads((R4 / "pre-fix-counterexamples-r4.json").read_text(encoding="utf-8"))
    pf_ok = (pf.get("all_defects_reproduced") is True and pf.get("counterexample_count") == 8
             and pf.get("defect_reproduced_count") == 8 and pf.get("r3_sha256_all_match") is True
             and pf.get("r2_sha256_all_match") is True and pf.get("r1_sha256_all_match") is True
             and pf.get("r3_baseline_file_count") == 35
             and pf.get("prefix_temp_root_residue") == 0)
    checks["pre_fix_counterexamples"] = {"count": pf.get("counterexample_count"),
                                         "reproduced": pf.get("defect_reproduced_count"),
                                         "all_defects_reproduced": pf.get("all_defects_reproduced"),
                                         "r3_sha256_all_match": pf.get("r3_sha256_all_match"),
                                         "r2_sha256_all_match": pf.get("r2_sha256_all_match"),
                                         "r1_sha256_all_match": pf.get("r1_sha256_all_match")}
    if not pf_ok:
        issues.append("PRE_FIX_COUNTEREXAMPLES_INCOMPLETE")

    trial = json.loads((R4 / "synthetic-pipeline-trial.json").read_text(encoding="utf-8"))
    ps = trial.get("pipeline_summary", {})
    events = ps.get("ledger_events", [])
    fa_rec = ps.get("final_acceptance_record") or {}
    trial_ok = (ps.get("completed") is True and ps.get("final_state") == "COMPLETED"
                and ps.get("decision") == "SYNTHETIC_VALIDATION_PASS"
                and (trial.get("synthetic_evidence") or {}).get("final_trust_verdict") == "PASS"
                and ps.get("pre_completion_verification", {}).get("confirmed") is True
                and ps.get("final_acceptance_confirmed") is True
                and ps.get("final_acceptance_confirmation_recorded") is True
                and ps.get("final_acceptance_event_present") is True
                and "FINAL_ACCEPTANCE_CONFIRMED" in events
                and events.index("FINAL_ACCEPTANCE_CONFIRMED") > events.index("EXECUTION_COMPLETED")
                and isinstance(fa_rec, dict) and fa_rec.get("evidence_sha256") == ps.get("evidence", {}).get("sha256")
                and ps.get("evidence", {}).get("generated_bytes_equal_disk_bytes") is True
                and ps.get("evidence", {}).get("disk_object_revalidated") is True
                and trial.get("synthetic_only") is True and trial.get("real_execution") is False
                and trial.get("approval_issued") is False)
    checks["synthetic_trial"] = {"completed": ps.get("completed"), "final_state": ps.get("final_state"),
                                 "decision": ps.get("decision"),
                                 "pre_completion_confirmed": ps.get("pre_completion_verification", {}).get("confirmed"),
                                 "final_acceptance_confirmed": ps.get("final_acceptance_confirmed"),
                                 "final_acceptance_confirmation_recorded": ps.get("final_acceptance_confirmation_recorded"),
                                 "final_acceptance_event_present": ps.get("final_acceptance_event_present")}
    if not trial_ok:
        issues.append("SYNTHETIC_TRIAL_NOT_COMPLETED")

    man = DM.load_dependency_manifest()
    mrep = DM.verify_dependency_manifest(man)
    dep = man.get("r4_execution_dependency_set", {})
    checks["execution_input_manifest"] = {"ok": mrep["ok"], "issues": mrep["issues"],
                                          "r4_dependency_entries": dep.get("entries_count"),
                                          "ast_closure_count": dep.get("ast_import_closure_count")}
    if not mrep["ok"]:
        issues.append("DEPENDENCY_MANIFEST_INVALID")

    guard_ok = True
    guard_detail = {}
    for s in GUARD_SCRIPTS:
        src = (R4 / s).read_text(encoding="utf-8")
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
    checks["output_root_guard"] = {"scripts": guard_detail, "incident_record_retained": rec,
                                   "guard_rejects_r1": GRD.check_output_root(str(R1))["ok"] is False,
                                   "guard_rejects_r2": GRD.check_output_root(str(R2))["ok"] is False,
                                   "guard_rejects_r3": GRD.check_output_root(str(R3))["ok"] is False,
                                   "exit_code_contract": ec,
                                   "write_target_exclusive_api": hasattr(GRD, "guarded_create_text")}
    if not guard_ok:
        issues.append("OUTPUT_GUARD_OR_INCIDENT_RECORD_MISSING")

    report_path = R4 / REPORT_NAME
    report_txt = report_path.read_text(encoding="utf-8") if report_path.is_file() else ""
    report_ok = (report_path.is_file()
                 and all(k in report_txt for k in ("REB4-N01", "REB4-N02", "REB4-N03", "REB4-N04",
                                                    "REB4-N05", "REB4-N06", "REB4-OBS-01", "REB4-OBS-02"))
                 and "13:01:15" in report_txt and "13:01:11" in report_txt
                 and "정오표" in report_txt)
    checks["report"] = {"present": report_path.is_file(), "bytes": len(report_txt.encode("utf-8")),
                        "mentions_all_reb4_findings": all(k in report_txt for k in (
                            "REB4-N01", "REB4-N02", "REB4-N03", "REB4-N04", "REB4-N05", "REB4-N06",
                            "REB4-OBS-01", "REB4-OBS-02")),
                        "errata_present": ("13:01:15" in report_txt and "13:01:11" in report_txt
                                           and "정오표" in report_txt)}
    if not report_ok:
        issues.append("REPORT_MISSING_OR_INCOMPLETE")

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R4_FINAL_VALIDATION",
        "schema": "reb.r4.final-validation.1",
        "validated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "all_valid": not issues,
        "issues": issues,
        "r4_deliverable_file_count_before_final_and_sums": len(names),
        "r4_deliverable_files": utf8_files,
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
