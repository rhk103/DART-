#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final validation for IAAS-REAL-EXECUTION-BRIDGE-01-R1 deliverables.

Checks:
  * every file in the R1 output directory is UTF-8 text (no NUL) and a regular file
  * temporary work roots are removed (residue 0)
  * original bridge-01 SHA256SUMS 20/20 OK and file count 21
  * preservation before/after comparison all_identical (598 entries, 0/0/0)
  * test-results 102/102 PASS, trace consistency all_consistent
  * pre-fix counterexamples 8/8 reproduced
  * synthetic pipeline trial artifact completed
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

R1 = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE01 = Path("/workspace/downloads/iaas-real-execution-bridge-01")
KST = timezone(timedelta(hours=9))
TEMP_ROOTS = ["/workspace/.tmp/iaas_bridge_01_r1", "/workspace/.tmp/iaas_bridge_01_r1_prefix",
              "/workspace/.tmp/iaas_bridge_01_r1_trial", "/workspace/.tmp/iaas_bridge_01"]
EXPECTED_FILES = [
    "00-BRIDGE-01-R1-REPORT.md", "01-prefix-counterexamples.json", "02-synthetic-pipeline-trial.json",
    "bridge_approval.py", "bridge_boundary.py", "bridge_command_pins.py", "bridge_evidence.py",
    "bridge_ledger.py", "bridge_manifest_verify.py", "bridge_pipeline.py", "bridge_precheck_guard.py",
    "bridge_supervisor.py", "bridge_test_child.py", "capture_r1_preservation_snapshot.py",
    "compare_r1_preservation.py", "emit_synthetic_trial_artifact.py", "reproduce_prefix_counterexamples.py",
    "run_bridge_r1_tests.py", "preservation-before.json", "preservation-after.json",
    "preservation-comparison.json", "requirements-trace.json", "test-log.txt", "test-results.json",
    "trace-consistency-check.json", "finalize_r1_validation.py",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    checks: dict = {}
    issues: list[str] = []

    entries = sorted(p for p in R1.iterdir() if p.name not in ("final-validation.json", "SHA256SUMS.txt"))
    non_regular = [p.name for p in entries if not p.is_file() or p.is_symlink()]
    names = [p.name for p in entries]
    missing_expected = [n for n in EXPECTED_FILES if n not in names]
    extra = [n for n in names if n not in EXPECTED_FILES]
    checks["file_inventory"] = {"count": len(names), "non_regular": non_regular,
                                "missing_expected": missing_expected, "extra_not_expected": extra}
    if non_regular or missing_expected or extra:
        issues.append(f"FILE_INVENTORY_ISSUE:{non_regular}:{missing_expected}:{extra}")

    # UTF-8 text check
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

    # temp roots
    temp = {r: os.path.lexists(r) for r in TEMP_ROOTS}
    checks["temp_roots_removed"] = {"residue_zero": not any(temp.values()), "roots": temp}
    if any(temp.values()):
        issues.append("TEMP_ROOT_RESIDUE")

    # bridge-01 integrity
    bridge_files = sorted(p for p in BRIDGE01.iterdir() if p.is_file())
    sha_entries = {}
    for line in (BRIDGE01 / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            sha_entries[name.strip()] = sha
    b01_ok = 0
    b01_bad = []
    for name, sha in sha_entries.items():
        actual = sha256_file(BRIDGE01 / name)
        if actual == sha:
            b01_ok += 1
        else:
            b01_bad.append(name)
    checks["original_bridge01"] = {"sha256sums_entries": len(sha_entries), "matched": b01_ok,
                                   "mismatched": b01_bad, "file_count": len(bridge_files)}
    if b01_ok != len(sha_entries) or len(bridge_files) != 21 or b01_bad:
        issues.append("ORIGINAL_BRIDGE01_CHANGED")

    # preservation comparison
    pc = json.loads((R1 / "preservation-comparison.json").read_text(encoding="utf-8"))
    checks["preservation"] = {
        "all_identical": pc.get("all_identical"),
        "total_changed": pc.get("total_changed"), "total_missing": pc.get("total_missing"),
        "total_added": pc.get("total_added"), "managed_526_identical": pc.get("managed_526_identical"),
        "historical_51_identical": pc.get("historical_51_identical"),
        "bridge01_21_identical": pc.get("bridge01_21_identical"),
        "total_compared_entries": pc.get("total_compared_entries"),
    }
    if not (pc.get("all_identical") is True and pc.get("total_changed") == 0 and pc.get("total_missing") == 0
            and pc.get("total_added") == 0 and pc.get("managed_526_identical") is True
            and pc.get("historical_51_identical") is True and pc.get("bridge01_21_identical") is True
            and pc.get("total_compared_entries") == 598):
        issues.append("PRESERVATION_COMPARISON_NOT_IDENTICAL")

    # tests
    tr = json.loads((R1 / "test-results.json").read_text(encoding="utf-8"))
    tc = json.loads((R1 / "trace-consistency-check.json").read_text(encoding="utf-8"))
    checks["tests"] = {"total": tr.get("total"), "passed": tr.get("passed"), "failed": tr.get("failed"),
                       "all_pass": tr.get("all_pass"),
                       "legacy_66_ids_preserved": tr.get("legacy_66_ids_preserved"),
                       "registered_ids_match_plan": tr.get("registered_ids_match_plan"),
                       "trace_all_consistent": tc.get("all_consistent"),
                       "synthetic_temp_root_cleanup_remaining": tr.get("synthetic_temp_root_cleanup_remaining")}
    if not (tr.get("all_pass") is True and tr.get("total") == 102 and tr.get("passed") == 102
            and tr.get("failed") == 0 and tc.get("all_consistent") is True
            and tr.get("synthetic_temp_root_cleanup_remaining") == 0):
        issues.append("TESTS_NOT_ALL_PASS_OR_TRACE_INCONSISTENT")

    # pre-fix counterexamples
    pf = json.loads((R1 / "01-prefix-counterexamples.json").read_text(encoding="utf-8"))
    checks["prefix_counterexamples"] = {"count": pf.get("counterexample_count"),
                                        "reproduced": pf.get("defect_reproduced_count"),
                                        "all_reproduced": pf.get("all_defects_reproduced"),
                                        "original_sha_all_match": pf.get("original_bridge01_sha256_all_match"),
                                        "prefix_temp_root_residue": pf.get("prefix_temp_root_residue")}
    if not (pf.get("all_defects_reproduced") is True and pf.get("defect_reproduced_count") == 8
            and pf.get("original_bridge01_sha256_all_match") is True):
        issues.append("PREFIX_COUNTEREXAMPLES_INCOMPLETE")

    # synthetic trial artifact
    trial = json.loads((R1 / "02-synthetic-pipeline-trial.json").read_text(encoding="utf-8"))
    ps = trial.get("pipeline_summary", {})
    checks["synthetic_trial"] = {"completed": ps.get("completed"), "final_state": ps.get("final_state"),
                                 "decision": ps.get("decision"),
                                 "evidence_verdict": (trial.get("synthetic_evidence") or {}).get("final_trust_verdict"),
                                 "comparison_all_match": ps.get("comparison", {}).get("all_match"),
                                 "synthetic_only": trial.get("synthetic_only"),
                                 "real_execution": trial.get("real_execution"),
                                 "approval_issued": trial.get("approval_issued")}
    if not (ps.get("completed") is True and ps.get("final_state") == "COMPLETED"
            and ps.get("decision") == "SYNTHETIC_VALIDATION_PASS"
            and (trial.get("synthetic_evidence") or {}).get("final_trust_verdict") == "PASS"
            and trial.get("synthetic_only") is True and trial.get("real_execution") is False
            and trial.get("approval_issued") is False):
        issues.append("SYNTHETIC_TRIAL_NOT_COMPLETED")

    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R1_FINAL_VALIDATION",
        "schema": "reb.r1.final-validation.1",
        "validated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "all_valid": not issues,
        "issues": issues,
        "r1_deliverable_file_count_before_validation_and_sums": len(names),
        "r1_deliverable_files": utf8_files,
        "checks": checks,
        "status_boundary": {
            "approval_issued": False, "PRE_A": "NOT_RUN", "EXECUTION": "BLOCKED",
            "REAL_EXECUTION_LAYER": "NOT_READY", "real_product_execution_count": 0,
            "real_approval_issued": 0, "additional_cost_usd": 0,
        },
    }
    (R1 / "final-validation.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"all_valid": out["all_valid"], "issues": issues,
                      "files_checked_utf8": len(utf8_files), "total_bytes": total_bytes,
                      "temp_residue": any(temp.values()), "bridge01_ok": f"{b01_ok}/{len(sha_entries)}",
                      "tests": checks["tests"]}, ensure_ascii=False))
    return 0 if out["all_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
