#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R2-G / REB2-N07 — latest execution dependency manifest (distinct from legacy REB-01 sets).

Astra Handover v14.1 (REB2-N07 Medium): the legacy REB-01 manifest verifies the four sets
(PRESERVATION 526 / EXECUTION_INPUT 50 / VERIFICATION 64 / EVIDENCE_OUTPUT 20).  Those 50
execution inputs were the ORIGINAL bridge-01 control modules and do NOT automatically cover
the R1/R2 execution dependency closure (command pins, phase evidence, pipeline, manifest
verifier, ledger v2 ...).  This module builds and verifies a separate R2 manifest:

  execution-input-manifest.json (schema reb.r2.execution-input-manifest.1)

  * legacy_reb01_reference     : the untouched REB-01 4-set manifest (counts/bytes/sha256)
  * r2_execution_dependency_set: every R2 module copied into an isolated execution environment,
                                 with bytes/sha256 and an AST-derived import closure of
                                 bridge_pipeline.py
  * frozen_cb_final_measure_in_place : frozen CB-FINAL v1.3.1 dependencies (sha256 pins)
  * r2_correction_tool_set     : verification/correction tools of R2 (NOT execution inputs)
  * preserved_reference_sets   : bridge-01 original 21 + R1 deliverable 28 (read-only)
  * in_place_measurement_targets: VERIFICATION_SET 64 (in place), PRE-A remeasure 387
                                 (361+26, 21,272,165 B), frozen CB-FINAL 4 modules + schema
  * transplant_classification  : copy / measure-in-place / preserve-in-place / create-at-execution

Read-only except the manifest file itself (written by build_execution_dependency_manifest.py).
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE01_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
KST = timezone(timedelta(hours=9))

FINISHED_DEPENDENCY_NAMES = ("bridge_approval", "bridge_boundary", "bridge_command_pins",
                             "bridge_evidence", "bridge_ledger", "bridge_manifest_verify",
                             "bridge_phase_evidence", "bridge_pipeline", "bridge_precheck_guard",
                             "bridge_supervisor")
R2_CONTROL_MODULES = tuple(f"{n}.py" for n in FINISHED_DEPENDENCY_NAMES) + ("bridge_test_child.py",)
R2_CORRECTION_TOOLS = (
    "run_bridge_r2_tests.py", "reproduce_r2_prefix_counterexamples.py", "emit_synthetic_trial_artifact.py",
    "capture_r2_preservation_snapshot.py", "compare_r2_preservation.py",
    "build_execution_dependency_manifest.py", "finalize_r2_validation.py",
)
FROZEN_CB_FINAL = (
    "ex01_approval_contract.py", "iaas_exec_common.py", "ex04_execution_ledger.py",
    "ex06_supervisor.py", "approval-record-v1.1.schema.json",
)
# R1/R2 NEW modules that are NOT part of the legacy REB-01 EXECUTION_INPUT_SET (50).
R1_R2_NEW_MODULES = ("bridge_command_pins.py", "bridge_manifest_verify.py", "bridge_pipeline.py",
                     "bridge_phase_evidence.py")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _entry(base_dir: Path, name: str, *, role: str, dependency_class: str,
           abs_path: str | None = None) -> dict[str, Any]:
    p = Path(abs_path) if abs_path else (base_dir / name)
    return {"path": str(p), "name": name, "bytes": p.stat().st_size, "sha256": sha256_file(p),
            "role": role, "dependency_class": dependency_class, "exists": p.is_file()}


def compute_import_closure() -> dict[str, Any]:
    """AST-parse bridge_pipeline.py and follow local R2 module imports recursively."""
    seen: set[str] = set()
    order: list[str] = []
    edges: dict[str, list[str]] = {}

    def visit(mod_name: str) -> None:
        if mod_name in seen:
            return
        seen.add(mod_name)
        path = R2_DIR / f"{mod_name}.py"
        imports: list[str] = []
        if path.is_file():
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module]
                for nm in names:
                    root = nm.split(".")[0]
                    if (R2_DIR / f"{root}.py").is_file() and root not in imports:
                        imports.append(root)
        edges[mod_name] = sorted(imports)
        order.append(mod_name)
        for dep in imports:
            visit(dep)

    visit("bridge_pipeline")
    return {"root": "bridge_pipeline.py", "closure_modules": sorted(seen),
            "closure_files": sorted(f"{m}.py" for m in seen), "import_edges": edges}


def build_manifest() -> dict[str, Any]:
    legacy_manifest_path = BRIDGE01_DIR / "execution-input-manifest.json"
    legacy = json.loads(legacy_manifest_path.read_text(encoding="utf-8"))
    ss = legacy.get("sets_summary", {})
    legacy_counts = {k: {"entries": ss.get(k, {}).get("entries"), "bytes": ss.get(k, {}).get("bytes")}
                     for k in ("PRESERVATION_SET", "EXECUTION_INPUT_SET", "VERIFICATION_SET", "EVIDENCE_OUTPUT_SET")}
    legacy_pin_aggs = legacy.get("baseline_pins", {}) if isinstance(legacy.get("baseline_pins"), dict) else {}
    legacy_exec_paths = {e.get("path") for e in legacy.get("sets", {}).get("EXECUTION_INPUT_SET", [])
                         if isinstance(e, dict)}
    legacy_verification_paths = {e.get("path") for e in legacy.get("sets", {}).get("VERIFICATION_SET", [])
                                 if isinstance(e, dict)}

    r2_dep = []
    for name in R2_CONTROL_MODULES:
        if name == "bridge_test_child.py":
            role = "SYNTHETIC_TEST_CHILD_NOT_PRODUCT"
        else:
            role = "BRIDGE_CONTROL_MODULE"
        r2_dep.append(_entry(R2_DIR, name, role=role,
                             dependency_class="COPY_TO_ISOLATED_EXECUTION_ENV",
                             abs_path=str(R2_DIR / name)))
    frozen = []
    for name in FROZEN_CB_FINAL:
        frozen.append(_entry(CB_FINAL_DIR, name, role="FROZEN_CB_FINAL_DEPENDENCY",
                             dependency_class="FROZEN_MEASURE_IN_PLACE",
                             abs_path=str(CB_FINAL_DIR / name)))
    tools = []
    for name in R2_CORRECTION_TOOLS:
        if (R2_DIR / name).is_file():
            tools.append(_entry(R2_DIR, name, role="R2_VERIFICATION_OR_CORRECTION_TOOL",
                                dependency_class="TOOL_NOT_EXECUTION_INPUT",
                                abs_path=str(R2_DIR / name)))
        else:
            tools.append({"name": name, "path": str(R2_DIR / name), "exists": False,
                          "role": "R2_VERIFICATION_OR_CORRECTION_TOOL",
                          "dependency_class": "TOOL_NOT_EXECUTION_INPUT"})

    closure = compute_import_closure()
    pipeline_closure = closure["closure_files"]

    # legacy scope overlap analysis
    r2_names = set(R2_CONTROL_MODULES)
    legacy_exec_names = {Path(p).name for p in legacy_exec_paths}
    legacy_ver_names = {Path(p).name for p in legacy_verification_paths}
    new_in_r2 = sorted(set(R1_R2_NEW_MODULES) & r2_names)
    not_in_legacy_50 = sorted(n for n in r2_names if n not in legacy_exec_names)
    in_legacy_50 = sorted(n for n in r2_names if n in legacy_exec_names)
    in_legacy_64 = sorted(n for n in r2_names if n in legacy_ver_names)

    sealed_obj = json.loads((BRIDGE01_DIR / "preservation-before.json").read_text(encoding="utf-8")) \
        if (BRIDGE01_DIR / "preservation-before.json").is_file() else {}

    manifest: dict[str, Any] = {
        "record_type": "IAAS_BRIDGE_R2_EXECUTION_INPUT_MANIFEST",
        "schema": "reb.r2.execution-input-manifest.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "scope_note": ("기존 REB-01 4집합(PRESERVATION 526 / EXECUTION_INPUT 50 / VERIFICATION 64 / "
                       "EVIDENCE_OUTPUT 20) 검증은 기존 입력 계약의 범위이며, 최신 R1/R2 실제 실행 의존성의 "
                       "완전한 입력 목록이 아니다(REB2-N07). R2 실행 의존성은 이 문서의 "
                       "r2_execution_dependency_set 으로 확정한다."),
        "legacy_reb01_reference": {
            "manifest_path": str(legacy_manifest_path),
            "manifest_sha256": sha256_file(legacy_manifest_path),
            "set_counts": legacy_counts,
            "covers_r2_execution_dependency_set": False,
            "note": "참조용. 기존 50개 실행 입력은 원본 bridge-01 제어 모듈 6개를 포함하지만 R1/R2 신규 모듈은 포함하지 않는다.",
        },
        "r2_execution_dependency_set": {
            "transplant_class": "COPY_TO_ISOLATED_EXECUTION_ENV",
            "entries": r2_dep,
            "entries_count": len(r2_dep),
            "total_bytes": sum(e["bytes"] for e in r2_dep if e.get("exists")),
            "pipeline_import_closure": pipeline_closure,
            "import_closure_edges": closure["import_edges"],
            "r1_r2_new_modules_not_in_legacy_50": new_in_r2,
            "modules_not_in_legacy_50": not_in_legacy_50,
            "modules_already_in_legacy_50": in_legacy_50,
            "modules_already_in_legacy_64": in_legacy_64,
        },
        "frozen_cb_final_measure_in_place": {
            "transplant_class": "FROZEN_MEASURE_IN_PLACE",
            "entries": frozen,
            "entries_count": len(frozen),
        },
        "r2_correction_tool_set": {
            "transplant_class": "TOOL_NOT_EXECUTION_INPUT",
            "entries": tools,
            "entries_count": len(tools),
            "note": "검증·교정 스크립트는 격리 실행환경 입력이 아니다.",
        },
        "preserved_reference_sets": {
            "bridge01_original_21": {"dir": str(BRIDGE01_DIR), "entries": len(list(BRIDGE01_DIR.iterdir())),
                                     "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
            "r1_deliverable_28": {"dir": str(R1_DIR), "entries": len(list(R1_DIR.iterdir())),
                                  "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
        },
        "in_place_measurement_targets": {
            "verification_set_64": {"entries": legacy_counts["VERIFICATION_SET"]["entries"],
                                    "bytes": legacy_counts["VERIFICATION_SET"]["bytes"],
                                    "class": "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER",
                                    "source": "legacy REB-01 VERIFICATION_SET"},
            "pre_a_remeasure_387": {"entries": 387, "bytes": 21272165,
                                    "breakdown": {"preserved_361": 361, "legacy_26": 26},
                                    "class": "PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A"},
            "frozen_cb_final_5_pins": {"entries": len(FROZEN_CB_FINAL),
                                       "class": "MEASURE_IN_PLACE_FROZEN_PIN",
                                       "names": list(FROZEN_CB_FINAL)},
        },
        "transplant_classification": {
            "COPY_TO_ISOLATED_EXECUTION_ENV": [e["name"] for e in r2_dep],
            "FROZEN_MEASURE_IN_PLACE": list(FROZEN_CB_FINAL),
            "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER": "legacy VERIFICATION_SET 64",
            "PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A": "legacy PRESERVATION_SET subset 361+26 = 387 (21,272,165 B)",
            "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE": ["bridge-01 original 21", "R1 deliverable 28"],
            "CREATE_AT_REAL_EXECUTION_PENDING_HK": "legacy EVIDENCE_OUTPUT_SET 20 (not created)",
            "TOOL_NOT_EXECUTION_INPUT": [t["name"] for t in tools],
        },
        "legacy_manifest_snapshot_ref": {"bridge01_preservation_before_entries": sealed_obj.get("arithmetic", {})},
    }
    return manifest


def verify_dependency_manifest(manifest: Any) -> dict[str, Any]:
    issues: list[str] = []
    checks: dict[str, Any] = {}
    if not isinstance(manifest, dict) or manifest.get("record_type") != "IAAS_BRIDGE_R2_EXECUTION_INPUT_MANIFEST":
        return {"ok": False, "issues": ["MANIFEST_TYPE_INVALID"], "checks": checks}
    legacy_ref = manifest.get("legacy_reb01_reference", {})
    legacy_path = BRIDGE01_DIR / "execution-input-manifest.json"
    checks["legacy_reference_sha_matches"] = legacy_ref.get("manifest_sha256") == sha256_file(legacy_path)
    if not checks["legacy_reference_sha_matches"]:
        issues.append("LEGACY_REFERENCE_SHA_MISMATCH")
    lc = legacy_ref.get("set_counts", {})
    legacy_ok = (lc.get("PRESERVATION_SET", {}).get("entries") == 526
                 and lc.get("EXECUTION_INPUT_SET", {}).get("entries") == 50
                 and lc.get("VERIFICATION_SET", {}).get("entries") == 64
                 and lc.get("EVIDENCE_OUTPUT_SET", {}).get("entries") == 20)
    checks["legacy_set_counts_526_50_64_20"] = legacy_ok
    if not legacy_ok:
        issues.append("LEGACY_SET_COUNTS_MISMATCH")

    dep = manifest.get("r2_execution_dependency_set", {})
    entries = dep.get("entries", [])
    missing_entries, mismatched = [], []
    for e in entries:
        p = Path(e.get("path", ""))
        if not p.is_file():
            missing_entries.append(e.get("name"))
            continue
        if p.stat().st_size != e.get("bytes") or sha256_file(p) != e.get("sha256"):
            mismatched.append(e.get("name"))
    checks["r2_dependency_entries_count"] = len(entries)
    checks["r2_dependency_all_exist_and_match"] = (not missing_entries and not mismatched
                                                   and len(entries) == len(R2_CONTROL_MODULES))
    if missing_entries:
        issues.append(f"R2_DEPENDENCY_MISSING:{missing_entries}")
    if mismatched:
        issues.append(f"R2_DEPENDENCY_HASH_OR_BYTES_MISMATCH:{mismatched}")
    if len(entries) != len(R2_CONTROL_MODULES):
        issues.append(f"R2_DEPENDENCY_COUNT_MISMATCH:{len(entries)}!={len(R2_CONTROL_MODULES)}")

    closure_live = compute_import_closure()["closure_files"]
    checks["pipeline_import_closure_matches_disk"] = (sorted(dep.get("pipeline_import_closure", [])) == closure_live)
    if not checks["pipeline_import_closure_matches_disk"]:
        issues.append("PIPELINE_IMPORT_CLOSURE_MISMATCH")
    checks["closure_inside_dependency_set"] = set(closure_live) <= {e.get("name") for e in entries}
    if not checks["closure_inside_dependency_set"]:
        issues.append("PIPELINE_CLOSURE_NOT_COVERED_BY_DEPENDENCY_SET")

    new_mods = set(dep.get("r1_r2_new_modules_not_in_legacy_50", []))
    checks["new_r1_r2_modules_identified"] = set(R1_R2_NEW_MODULES) <= new_mods
    if not checks["new_r1_r2_modules_identified"]:
        issues.append("R1_R2_NEW_MODULES_NOT_IDENTIFIED")
    checks["dependency_not_equal_to_legacy_50"] = (dep.get("covers_r2_execution_dependency_set") is False
                                                  if "covers_r2_execution_dependency_set" in dep
                                                  else legacy_ref.get("covers_r2_execution_dependency_set") is False)
    if not checks["dependency_not_equal_to_legacy_50"]:
        issues.append("LEGACY_50_NOT_DISTINGUISHED_FROM_R2_DEPENDENCIES")
    checks["legacy_50_omits_new_modules"] = bool(dep.get("modules_not_in_legacy_50"))
    if not checks["legacy_50_omits_new_modules"]:
        issues.append("LEGACY_50_COVERS_NEW_MODULES_UNEXPECTEDLY")

    frozen = manifest.get("frozen_cb_final_measure_in_place", {}).get("entries", [])
    frozen_bad = []
    for e in frozen:
        p = Path(e.get("path", ""))
        if not p.is_file() or p.stat().st_size != e.get("bytes") or sha256_file(p) != e.get("sha256"):
            frozen_bad.append(e.get("name"))
    checks["frozen_cb_final_entries_match"] = (not frozen_bad and len(frozen) == len(FROZEN_CB_FINAL))
    if frozen_bad or len(frozen) != len(FROZEN_CB_FINAL):
        issues.append(f"FROZEN_CB_FINAL_PIN_MISMATCH:{frozen_bad}")

    targets = manifest.get("in_place_measurement_targets", {})
    t_ok = (targets.get("verification_set_64", {}).get("entries") == 64
            and targets.get("pre_a_remeasure_387", {}).get("entries") == 387
            and targets.get("pre_a_remeasure_387", {}).get("bytes") == 21272165
            and targets.get("frozen_cb_final_5_pins", {}).get("entries") == 5)
    checks["in_place_measurement_targets_identified"] = t_ok
    if not t_ok:
        issues.append("IN_PLACE_MEASUREMENT_TARGETS_INCOMPLETE")
    tc = manifest.get("transplant_classification", {})
    need_classes = ("COPY_TO_ISOLATED_EXECUTION_ENV", "FROZEN_MEASURE_IN_PLACE",
                    "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER", "PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A",
                    "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE", "CREATE_AT_REAL_EXECUTION_PENDING_HK",
                    "TOOL_NOT_EXECUTION_INPUT")
    checks["transplant_classes_present"] = all(k in tc for k in need_classes)
    if not checks["transplant_classes_present"]:
        issues.append("TRANSPLANT_CLASSIFICATION_INCOMPLETE")
    return {"ok": not issues, "issues": issues, "checks": checks}


def load_dependency_manifest(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else (R2_DIR / "execution-input-manifest.json")
    return json.loads(p.read_text(encoding="utf-8"))
