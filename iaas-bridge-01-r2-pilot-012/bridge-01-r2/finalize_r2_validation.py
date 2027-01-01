#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final validation for IAAS-REAL-EXECUTION-BRIDGE-01-R2 deliverables (R2).

Checks:
  * every deliverable file in the R2 output directory is UTF-8 text (no NUL) and a regular file
  * temporary work roots are removed (residue 0)
  * R1 baseline 28 files unchanged (SHA256SUMS 27/27 OK), original bridge-01 20/20 OK (21 files)
  * preservation before/after comparison all_identical (626 entries = 598 + R1 28, 0/0/0)
  * test-results 130/130 PASS, legacy 102 IDs preserved, trace consistency all_consistent
  * pre-fix counterexamples 8/8 reproduced (R1 read-only)
  * synthetic pipeline trial artifact completed (R2)
  * R2 execution-input-manifest.json self-verified
Writes final-validation.json (run before generating SHA256SUMS.txt).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True

R2 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE01 = Path("/workspace/downloads/iaas-real-execution-bridge-01")
KST = timezone(timedelta(hours=9))
TEMP_ROOTS = ["/workspace/.tmp/iaas_bridge_01_r2", "/workspace/.tmp/iaas_bridge_01_r2_prefix",
              "/workspace/.tmp/iaas_bridge_01_r2_trial", "/workspace/.tmp/iaas_bridge_01_r1",
              "/workspace/.tmp/iaas_bridge_01"]
EXPECTED_FILES = [
    "00-BRIDGE-01-R2-REPORT.md", "pre-fix-counterexamples-r2.json", "synthetic-pipeline-trial.json",
    "execution-input-manifest.json",
    "bridge_approval.py", "bridge_boundary.py", "bridge_command_pins.py", "bridge_dependency_manifest.py",
    "bridge_evidence.py", "bridge_ledger.py", "bridge_manifest_verify.py", "bridge_phase_evidence.py",
    "bridge_pipeline.py", "bridge_precheck_guard.py", "bridge_supervisor.py", "bridge_test_child.py",
    "build_execution_dependency_manifest.py", "capture_r2_preservation_snapshot.py",
    "compare_r2_preservation.py", "emit_synthetic_trial_artifact.py", "finalize_r2_validation.py",
    "reproduce_r2_prefix_counterexamples.py", "run_bridge_r2_tests.py",
    "preservation-before.json", "preservation-after.json", "preservation-comparison.json",
    "requirements-trace.json", "test-log.txt", "test-results.json", "trace-consistency-check.json",
]
LEGACY_102 = ([f"A-{i:02d}" for i in range(1, 7)] + [f"B-{i:02d}" for i in range(1, 14)]
              + [f"C-{i:02d}" for i in range(1, 13)] + [f"D-{i:02d}" for i in range(1, 15)]
              + [f"F-{i:02d}" for i in range(1, 8)] + [f"G-{i:02d}" for i in range(1, 9)]
              + [f"R-{i:02d}" for i in range(1, 6)] + [f"RE-{i:02d}" for i in range(1, 7)]
              + [f"RB-{i:02d}" for i in range(1, 7)] + [f"RC-{i:02d}" for i in range(1, 7)]
              + [f"RF-{i:02d}" for i in range(1, 9)] + [f"RI-{i:02d}" for i in range(1, 11)] + ["Z-01"])


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sums_verify(d: Path, expect_count: int) -> dict:
    sums = {}
    for line in (d / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            sums[name.strip()] = sha
    ok = 0
    bad = []
    for name, sha in sums.items():
        fp = d / name
        if fp.is_file() and sha256_file(fp) == sha:
            ok += 1
        else:
            bad.append(name)
    return {"sha256sums_entries": len(sums), "matched": ok, "mismatched": bad,
            "file_count": len([p for p in d.iterdir() if p.is_file()])}


def main() -> int:
    checks: dict = {}
    issues: list[str] = []

    entries = sorted(p for p in R2.iterdir() if p.name not in ("final-validation.json", "SHA256SUMS.txt"))
    non_regular = [p.name for p in entries if not p.is_file() or p.is_symlink()]
    names = [p.name for p in entries]
    missing_expected = [n for n in EXPECTED_FILES if n not in names]
    extra = [n for n in names if n not in EXPECTED_FILES]
    checks["file_inventory"] = {"count": len(names), "non_regular": non_regular,
                                "missing_expected": missing_expected, "extra_not_expected": extra}
    if non_regular or missing_expected or extra:
        issues.append(f"FILE_INVENTORY_ISSUE:{non_regular}:{missing_expected}:{extra}")

    utf8_files = []
    total_bytes = 0
    bad = []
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
    checks["original_bridge01"] = b01
    if b01["matched"] != 20 or b01["mismatched"] or b01["file_count"] != 21:
        issues.append("ORIGINAL_BRIDGE01_CHANGED")
    r1v = _sums_verify(R1, 27)
    checks["r1_baseline"] = r1v
    if r1v["matched"] != 27 or r1v["mismatched"] or r1v["file_count"] != 28:
        issues.append("R1_BASELINE_CHANGED")

    pc = json.loads((R2 / "preservation-comparison.json").read_text(encoding="utf-8"))
    pres_ok = (pc.get("all_identical") is True and pc.get("total_changed") == 0
               and pc.get("total_missing") == 0 and pc.get("total_added") == 0
               and pc.get("existing_598_identical") is True and pc.get("r1_28_identical") is True
               and pc.get("total_compared_entries") == 626
               and pc.get("management_total_not_deduplicated_after") == {"entries": 626, "bytes": 29055616}
               and "observation_window" in pc and "claim_scope" in pc
               and pc.get("claim_scope", {}).get("proven_whole_period_no_change_warranty") is False)
    checks["preservation"] = {
        "all_identical": pc.get("all_identical"), "total_changed": pc.get("total_changed"),
        "total_missing": pc.get("total_missing"), "total_added": pc.get("total_added"),
        "existing_598_identical": pc.get("existing_598_identical"),
        "r1_28_identical": pc.get("r1_28_identical"),
        "total_compared_entries": pc.get("total_compared_entries"),
        "management_total_not_deduplicated_after": pc.get("management_total_not_deduplicated_after"),
        "observation_window": pc.get("observation_window"),
        "claim_scope_proven_whole_period_no_change_warranty": pc.get("claim_scope", {}).get("proven_whole_period_no_change_warranty"),
        "multi_point_all_identical": pc.get("multi_point_observations", {}).get("all_four_points_identical_per_file"),
    }
    if not pres_ok:
        issues.append("PRESERVATION_COMPARISON_NOT_IDENTICAL_OR_SCOPE_MISSING")

    tr = json.loads((R2 / "test-results.json").read_text(encoding="utf-8"))
    tc = json.loads((R2 / "trace-consistency-check.json").read_text(encoding="utf-8"))
    legacy_present = all(i in [t["id"] for t in tr.get("tests", [])] for i in LEGACY_102)
    checks["tests"] = {"total": tr.get("total"), "passed": tr.get("passed"), "failed": tr.get("failed"),
                       "all_pass": tr.get("all_pass"), "legacy_102_ids_preserved": legacy_present,
                       "legacy_102_flag": tr.get("legacy_102_ids_preserved"),
                       "registered_ids_match_plan": tr.get("registered_ids_match_plan"),
                       "trace_all_consistent": tc.get("all_consistent"),
                       "synthetic_temp_root_cleanup_remaining": tr.get("synthetic_temp_root_cleanup_remaining")}
    if not (tr.get("all_pass") is True and tr.get("total") == 130 and tr.get("passed") == 130
            and tr.get("failed") == 0 and tc.get("all_consistent") is True and legacy_present
            and tr.get("synthetic_temp_root_cleanup_remaining") == 0):
        issues.append("TESTS_NOT_ALL_PASS_OR_TRACE_INCONSISTENT")

    pf = json.loads((R2 / "pre-fix-counterexamples-r2.json").read_text(encoding="utf-8"))
    checks["pre_fix_counterexamples"] = {"count": pf.get("counterexample_count"),
                                         "reproduced": pf.get("defect_reproduced_count"),
                                         "all_reproduced": pf.get("all_defects_reproduced"),
                                         "r1_sha256_all_match": pf.get("r1_sha256_all_match"),
                                         "r1_baseline_file_count": pf.get("r1_baseline_file_count"),
                                         "prefix_temp_root_residue": pf.get("prefix_temp_root_residue")}
    if not (pf.get("all_defects_reproduced") is True and pf.get("defect_reproduced_count") == 8
            and pf.get("r1_sha256_all_match") is True and pf.get("r1_baseline_file_count") == 28):
        issues.append("PREFIX_COUNTEREXAMPLES_INCOMPLETE")

    trial = json.loads((R2 / "synthetic-pipeline-trial.json").read_text(encoding="utf-8"))
    ps = trial.get("pipeline_summary", {})
    checks["synthetic_trial"] = {"completed": ps.get("completed"), "final_state": ps.get("final_state"),
                                 "decision": ps.get("decision"),
                                 "evidence_verdict": (trial.get("synthetic_evidence") or {}).get("final_trust_verdict"),
                                 "generated_equals_disk": ps.get("evidence", {}).get("generated_bytes_equal_disk_bytes"),
                                 "disk_revalidated": ps.get("evidence", {}).get("disk_object_revalidated"),
                                 "comparison_all_match": ps.get("comparison", {}).get("all_match"),
                                 "synthetic_only": trial.get("synthetic_only"),
                                 "real_execution": trial.get("real_execution"),
                                 "approval_issued": trial.get("approval_issued")}
    if not (ps.get("completed") is True and ps.get("final_state") == "COMPLETED"
            and ps.get("decision") == "SYNTHETIC_VALIDATION_PASS"
            and (trial.get("synthetic_evidence") or {}).get("final_trust_verdict") == "PASS"
            and ps.get("evidence", {}).get("generated_bytes_equal_disk_bytes") is True
            and ps.get("evidence", {}).get("disk_object_revalidated") is True
            and trial.get("synthetic_only") is True and trial.get("real_execution") is False
            and trial.get("approval_issued") is False):
        issues.append("SYNTHETIC_TRIAL_NOT_COMPLETED")

    sys.path.insert(0, str(R2))
    import bridge_dependency_manifest as DM  # noqa: E402
    man = DM.load_dependency_manifest()
    mrep = DM.verify_dependency_manifest(man)
    checks["execution_input_manifest"] = {"ok": mrep["ok"], "issues": mrep["issues"],
                                          "r2_dependency_entries": man.get("r2_execution_dependency_set", {}).get("entries_count"),
                                          "pipeline_import_closure": man.get("r2_execution_dependency_set", {}).get("pipeline_import_closure")}
    if not mrep["ok"]:
        issues.append("DEPENDENCY_MANIFEST_INVALID")

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R2_FINAL_VALIDATION",
        "schema": "reb.r2.final-validation.1",
        "validated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "all_valid": not issues,
        "issues": issues,
        "r2_deliverable_file_count_before_validation_and_sums": len(names),
        "r2_deliverable_files": utf8_files,
        "checks": checks,
        "status_boundary": {
            "approval_issued": False, "PRE_A": "NOT_RUN", "EXECUTION": "BLOCKED",
            "REAL_EXECUTION_LAYER": "NOT_READY", "real_product_execution_count": 0,
            "real_approval_issued": 0, "additional_cost_usd": 0,
            "allow_real_dispatch_generated_by_tests": 0,
        },
    }
    (R2 / "final-validation.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"all_valid": out["all_valid"], "issues": issues,
                      "files_checked_utf8": len(utf8_files), "total_bytes": total_bytes,
                      "temp_residue": any(temp.values()), "bridge01": b01["matched"], "r1": r1v["matched"],
                      "tests": checks["tests"], "preservation_ok": pres_ok,
                      "manifest_ok": mrep["ok"]}, ensure_ascii=False))
    return 0 if out["all_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
