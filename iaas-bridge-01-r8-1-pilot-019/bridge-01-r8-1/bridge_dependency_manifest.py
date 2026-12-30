#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R8 — latest execution dependency manifest + frozen pin set mapping (R8).

Carries R3's REB3-N06 separation unchanged:
  * the two "CB-FINAL 5 pin" sets are NOT the same set:
      CB_FINAL_TRUST_BASELINE_5  = A-01 trust baseline (4 code/common + trust-closure doc)
      CB_FINAL_RUNTIME_MEASURE_5 = in-place runtime measurement (4 code/common + approval schema)
      common 4 / trust-only 1 / runtime-only 1; union reference 6 (relationship only,
      NOT a new frozen scope without a separate HK decision)
  * the AST import closure of bridge_pipeline.py (R8: 9 files) and the managed
    execution dependency set (R8: 12 files = AST closure 9 + explicit non-AST 3) are
    documented and machine-mapped exactly.

Read-only except the manifest file written by build_execution_dependency_manifest.py.
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

R8_1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8-1")
R8_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8")
R7_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r7")
R6_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE01_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
KST = timezone(timedelta(hours=9))

# AST import closure roots + explicit non-AST managed modules (R3).
AST_ROOT_MODULE = "bridge_pipeline"
R8_1_EXPLICIT_NON_AST_MODULES = (
    ("bridge_manifest_verify.py", "SUPPORT_MANIFEST_VERIFIER_NOT_IMPORTED_BY_PIPELINE"),
    ("bridge_output_guard.py", "OUTPUT_ROOT_FORCE_GUARD_USED_BY_RUNNERS_AND_PIPELINE_POLICY"),
    ("bridge_test_child.py", "SYNTHETIC_TEST_CHILD_NOT_PRODUCT"),
)
R8_1_CORRECTION_TOOLS = (
    "run_bridge_r8_1_tests.py", "reproduce_r8_1_prefix_counterexamples.py",
    "emit_synthetic_trial_artifact.py", "capture_r8_1_preservation_snapshot.py",
    "compare_r8_1_preservation.py", "post_validate_r8_1.py",
    "build_execution_dependency_manifest.py", "finalize_r8_1_validation.py",
)

# REB3-N06 — two distinct CB-FINAL 5-pin sets.
CB_FINAL_TRUST_BASELINE_5 = (
    "ex01_approval_contract.py", "iaas_exec_common.py", "ex04_execution_ledger.py",
    "ex06_supervisor.py", "01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md",
)
CB_FINAL_RUNTIME_MEASURE_5 = (
    "ex01_approval_contract.py", "iaas_exec_common.py", "ex04_execution_ledger.py",
    "ex06_supervisor.py", "approval-record-v1.1.schema.json",
)
CB_FINAL_COMMON_4 = tuple(n for n in CB_FINAL_TRUST_BASELINE_5 if n in set(CB_FINAL_RUNTIME_MEASURE_5))
CB_FINAL_ONLY_TRUST_1 = tuple(n for n in CB_FINAL_TRUST_BASELINE_5 if n not in set(CB_FINAL_RUNTIME_MEASURE_5))
CB_FINAL_ONLY_RUNTIME_1 = tuple(n for n in CB_FINAL_RUNTIME_MEASURE_5 if n not in set(CB_FINAL_TRUST_BASELINE_5))
CB_FINAL_UNION_6 = tuple(dict.fromkeys(CB_FINAL_TRUST_BASELINE_5 + CB_FINAL_RUNTIME_MEASURE_5))

# R1/R3/R5 NEW modules that are NOT part of the legacy REB-01 EXECUTION_INPUT_SET (50).
R1_R2_NEW_MODULES = ("bridge_command_pins.py", "bridge_manifest_verify.py", "bridge_pipeline.py",
                     "bridge_phase_evidence.py")
R8_1_NEW_MODULES = R1_R2_NEW_MODULES + ("bridge_output_guard.py", "bridge_dependency_manifest.py")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _entry(base_dir: Path, name: str, *, role: str, dependency_class: str) -> dict[str, Any]:
    p = base_dir / name
    return {"path": str(p), "name": name, "bytes": p.stat().st_size, "sha256": sha256_file(p),
            "role": role, "dependency_class": dependency_class, "exists": p.is_file()}


def compute_import_closure(base_dir: Path = R8_1_DIR, root_module: str = AST_ROOT_MODULE) -> dict[str, Any]:
    """AST-parse root module and follow local imports recursively (R3 directory)."""
    seen: set[str] = set()
    edges: dict[str, list[str]] = {}

    def visit(mod_name: str) -> None:
        if mod_name in seen:
            return
        seen.add(mod_name)
        path = base_dir / f"{mod_name}.py"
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
                    r = nm.split(".")[0]
                    if (base_dir / f"{r}.py").is_file() and r not in imports:
                        imports.append(r)
        edges[mod_name] = sorted(imports)
        for dep in imports:
            visit(dep)

    visit(root_module)
    return {"root": f"{root_module}.py", "closure_modules": sorted(seen),
            "closure_files": sorted(f"{m}.py" for m in seen), "import_edges": edges}


def build_manifest() -> dict[str, Any]:
    legacy_manifest_path = BRIDGE01_DIR / "execution-input-manifest.json"
    legacy = json.loads(legacy_manifest_path.read_text(encoding="utf-8"))
    ss = legacy.get("sets_summary", {})
    legacy_counts = {k: {"entries": ss.get(k, {}).get("entries"), "bytes": ss.get(k, {}).get("bytes")}
                     for k in ("PRESERVATION_SET", "EXECUTION_INPUT_SET", "VERIFICATION_SET", "EVIDENCE_OUTPUT_SET")}
    legacy_exec_paths = {e.get("path") for e in legacy.get("sets", {}).get("EXECUTION_INPUT_SET", [])
                         if isinstance(e, dict)}
    legacy_verification_paths = {e.get("path") for e in legacy.get("sets", {}).get("VERIFICATION_SET", [])
                                 if isinstance(e, dict)}

    closure = compute_import_closure()
    ast_files = closure["closure_files"]
    ast_set = set(ast_files)
    explicit_names = [n for n, _ in R8_1_EXPLICIT_NON_AST_MODULES]
    for n in explicit_names:
        if not (R8_1_DIR / n).is_file():
            raise FileNotFoundError(f"R3 explicit module missing: {n}")
    overlap = sorted(ast_set & set(explicit_names))
    if overlap:
        raise ValueError(f"AST_CLOSURE_AND_EXPLICIT_OVERLAP:{overlap}")

    dep_entries: list[dict[str, Any]] = []
    for name in ast_files:
        dep_entries.append(_entry(R8_1_DIR, name, role="BRIDGE_CONTROL_MODULE_AST_IMPORT_CLOSURE",
                                  dependency_class="COPY_TO_ISOLATED_EXECUTION_ENV"))
    for name, role in R8_1_EXPLICIT_NON_AST_MODULES:
        dep_entries.append(_entry(R8_1_DIR, name, role=role,
                                  dependency_class="COPY_TO_ISOLATED_EXECUTION_ENV"))

    frozen_runtime = [_entry(CB_FINAL_DIR, n, role="FROZEN_CB_FINAL_RUNTIME_MEASURE_DEPENDENCY",
                             dependency_class="FROZEN_MEASURE_IN_PLACE")
                      for n in CB_FINAL_RUNTIME_MEASURE_5]
    trust_baseline = [_entry(CB_FINAL_DIR, n, role="CB_FINAL_TRUST_BASELINE_PIN",
                             dependency_class="FROZEN_TRUST_BASELINE_IN_PLACE")
                      for n in CB_FINAL_TRUST_BASELINE_5]
    union_entries = [_entry(CB_FINAL_DIR, n, role="CB_FINAL_UNION_REFERENCE_ONLY",
                            dependency_class="REFERENCE_RELATION_ONLY_NOT_NEW_FREEZE_SCOPE")
                     for n in CB_FINAL_UNION_6]

    tools = []
    for name in R8_1_CORRECTION_TOOLS:
        p = R8_1_DIR / name
        if p.is_file():
            tools.append(_entry(R8_1_DIR, name, role="R8_1_VERIFICATION_OR_CORRECTION_TOOL",
                                dependency_class="TOOL_NOT_EXECUTION_INPUT"))
        else:
            tools.append({"name": name, "path": str(p), "exists": False,
                          "role": "R8_1_VERIFICATION_OR_CORRECTION_TOOL",
                          "dependency_class": "TOOL_NOT_EXECUTION_INPUT"})

    dep_names = {e["name"] for e in dep_entries}
    legacy_exec_names = {Path(p).name for p in legacy_exec_paths}
    legacy_ver_names = {Path(p).name for p in legacy_verification_paths}
    new_in_r3 = sorted(set(R8_1_NEW_MODULES) & dep_names)
    not_in_legacy_50 = sorted(n for n in dep_names if n not in legacy_exec_names)
    in_legacy_50 = sorted(n for n in dep_names if n in legacy_exec_names)
    in_legacy_64 = sorted(n for n in dep_names if n in legacy_ver_names)

    manifest: dict[str, Any] = {
        "record_type": "IAAS_BRIDGE_R8_1_EXECUTION_INPUT_MANIFEST",
        "schema": "reb.r8_1.execution-input-manifest.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "scope_note": ("R8.1 실행 의존성 집합은 R3 집합과 별개로 다시 계산했다. "
                       "AST import closure(bridge_pipeline.py 기준 9파일)와 관리 의존 집합(명시 비-AST 3파일 포함 12파일)의 "
                       "관계를 기계 매핑으로 분리 제시한다(R3 REB3-N06 유지, R8.1 재생성 — R8과 동일 집합)."),
        "legacy_reb01_reference": {
            "manifest_path": str(legacy_manifest_path),
            "manifest_sha256": sha256_file(legacy_manifest_path),
            "set_counts": legacy_counts,
            "covers_r8_1_execution_dependency_set": False,
            "note": "참조용. legacy 50개는 원본 bridge-01 제어 모듈만 포함하며 R1/R3/R5/R6/R7/R8 신규 모듈을 포함하지 않는다.",
        },
        "cb_final_pin_sets": {
            "note": ("두 5핀 집합은 목적이 다르다 — 동일 집합으로 사용하지 않는다(REB3-N06). "
                     "CB_FINAL_UNION_REFERENCE_6 은 관계 표현용이며 HK 별도 결정 없이 새로운 동결 범위를 설정하지 않는다."),
            "CB_FINAL_TRUST_BASELINE_5": {
                "set_id": "CB_FINAL_TRUST_BASELINE_5",
                "role": "A-01 직접 신뢰 기준 검증용 5핀 (ex01/common/ex04/ex06 + trust-closure 문서)",
                "names": list(CB_FINAL_TRUST_BASELINE_5), "entries": trust_baseline,
                "entries_count": len(trust_baseline),
                "total_bytes": sum(e["bytes"] for e in trust_baseline),
            },
            "CB_FINAL_RUNTIME_MEASURE_5": {
                "set_id": "CB_FINAL_RUNTIME_MEASURE_5",
                "role": "실행환경 원위치 동결 측정용 5핀 (ex01/common/ex04/ex06 + approval-record 스키마)",
                "names": list(CB_FINAL_RUNTIME_MEASURE_5), "entries": frozen_runtime,
                "entries_count": len(frozen_runtime),
                "total_bytes": sum(e["bytes"] for e in frozen_runtime),
            },
            "CB_FINAL_UNION_REFERENCE_6": {
                "set_id": "CB_FINAL_UNION_REFERENCE_6",
                "role": "두 목적의 전체 참조 관계 (관리 관계 표현 전용, 신규 동결 범위 아님)",
                "names": list(CB_FINAL_UNION_6), "entries": union_entries,
                "entries_count": len(union_entries),
                "common_4": list(CB_FINAL_COMMON_4),
                "only_trust_baseline_1": list(CB_FINAL_ONLY_TRUST_1),
                "only_runtime_measure_1": list(CB_FINAL_ONLY_RUNTIME_1),
                "new_frozen_scope_approved": False,
            },
        },
        "r8_1_execution_dependency_set": {
            "transplant_class": "COPY_TO_ISOLATED_EXECUTION_ENV",
            "entries": dep_entries,
            "entries_count": len(dep_entries),
            "total_bytes": sum(e["bytes"] for e in dep_entries),
            "ast_import_closure_9": ast_files,
            "ast_import_closure_count": len(ast_files),
            "explicit_non_ast_members": [{"name": n, "role": r, "in_ast_closure": False}
                                         for n, r in R8_1_EXPLICIT_NON_AST_MODULES],
            "explicit_non_ast_count": len(explicit_names),
            "managed_set_equals_ast_closure_plus_explicit": (
                sorted(dep_names) == sorted(ast_set | set(explicit_names))),
            "import_closure_edges": closure["import_edges"],
            "r1_r2_new_modules_not_in_legacy_50": new_in_r3,
            "modules_not_in_legacy_50": not_in_legacy_50,
            "modules_already_in_legacy_50": in_legacy_50,
            "modules_already_in_legacy_64": in_legacy_64,
        },
        "r3_dependency_relationship": {
            "r2_ast_import_closure_count": 9,
            "r2_managed_explicit_non_ast": ["bridge_manifest_verify.py", "bridge_test_child.py"],
            "r2_managed_total": 11,
            "r3_ast_import_closure_count": 9,
            "r3_managed_explicit_non_ast": ["bridge_manifest_verify.py", "bridge_output_guard.py",
                                            "bridge_test_child.py"],
            "r3_managed_total": 12,
            "r4_ast_import_closure_count": 9,
            "r4_managed_total": 12,
            "r5_ast_import_closure_count": 9,
            "r5_managed_explicit_non_ast": explicit_names,
            "r5_managed_total": 12,
            "r6_ast_import_closure_count": 9,
            "r6_managed_explicit_non_ast": explicit_names,
            "r6_managed_total": 12,
            "r7_ast_import_closure_count": 9,
            "r7_managed_explicit_non_ast": explicit_names,
            "r7_managed_total": 12,
            "r8_ast_import_closure_count": 9,
            "r8_managed_explicit_non_ast": explicit_names,
            "r8_managed_total": 12,
            "r8_1_ast_import_closure_count": len(ast_files),
            "r8_1_managed_explicit_non_ast": explicit_names,
            "r8_1_managed_total": len(dep_entries),
            "delta_note": ("R2: AST 9 + 명시 2 = 11. R3: AST 9 + 명시 3(bridge_manifest_verify, "
                           "bridge_output_guard, bridge_test_child) = 12. R4: R3와 동일 집합 "
                           "AST 9 + 명시 3 = 12. R5: R4와 동일 집합 AST 9 + 명시 3 = 12. "
                           "R6: R5와 동일 집합 AST 9 + 명시 3 = 12. "
                           "R7: R6와 동일 집합 AST 9 + 명시 3 = 12. "
                           "R8: R7과 동일 집합 AST 9 + 명시 3 = 12. "
                           "R8.1: R8과 동일 집합 AST 9 + 명시 3 = 12 "
                           "(R8.1 최소 비교 교정은 같은 모듈 내부 변경이며 신규 실행 모듈 없음)."),
        },
        "frozen_cb_final_measure_in_place": {
            "transplant_class": "FROZEN_MEASURE_IN_PLACE",
            "set_id": "CB_FINAL_RUNTIME_MEASURE_5",
            "entries": frozen_runtime,
            "entries_count": len(frozen_runtime),
        },
        "r8_1_correction_tool_set": {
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
            "r2_deliverable_32": {"dir": str(R2_DIR), "entries": len(list(R2_DIR.iterdir())),
                                  "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
            "r3_deliverable_35": {"dir": str(R3_DIR), "entries": len(list(R3_DIR.iterdir())),
                                  "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
            "r4_deliverable_35": {"dir": str(R4_DIR), "entries": len(list(R4_DIR.iterdir())),
                                  "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
            "r5_deliverable_37": {"dir": str(R5_DIR), "entries": len(list(R5_DIR.iterdir())),
                                  "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
            "r6_deliverable_35": {"dir": str(R6_DIR), "entries": len(list(R6_DIR.iterdir())),
                                  "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
            "r7_deliverable_35": {"dir": str(R7_DIR), "entries": len(list(R7_DIR.iterdir())),
                                  "class": "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE"},
            "r8_deliverable_35": {"dir": str(R8_DIR), "entries": len(list(R8_DIR.iterdir())),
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
            "cb_final_trust_baseline_5": {"set_id": "CB_FINAL_TRUST_BASELINE_5", "entries": 5,
                                          "class": "A01_TRUST_BASELINE_DIRECT_PIN",
                                          "names": list(CB_FINAL_TRUST_BASELINE_5)},
            "cb_final_runtime_measure_5": {"set_id": "CB_FINAL_RUNTIME_MEASURE_5", "entries": 5,
                                           "class": "MEASURE_IN_PLACE_FROZEN_PIN",
                                           "names": list(CB_FINAL_RUNTIME_MEASURE_5)},
        },
        "transplant_classification": {
            "COPY_TO_ISOLATED_EXECUTION_ENV": [e["name"] for e in dep_entries],
            "FROZEN_MEASURE_IN_PLACE": list(CB_FINAL_RUNTIME_MEASURE_5),
            "FROZEN_TRUST_BASELINE_IN_PLACE": list(CB_FINAL_TRUST_BASELINE_5),
            "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER": "legacy VERIFICATION_SET 64",
            "PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A": "legacy PRESERVATION_SET subset 361+26 = 387 (21,272,165 B)",
            "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE": ["bridge-01 original 21", "R1 deliverable 28",
                                                      "R2 deliverable 32", "R3 deliverable 35",
                                                      "R4 deliverable 35", "R5 deliverable 37",
                                                      "R6 deliverable 35", "R7 deliverable 35",
                                                      "R8 deliverable 35"],
            "CREATE_AT_REAL_EXECUTION_PENDING_HK": "legacy EVIDENCE_OUTPUT_SET 20 (not created)",
            "TOOL_NOT_EXECUTION_INPUT": [t["name"] for t in tools],
        },
    }
    return manifest


def verify_dependency_manifest(manifest: Any) -> dict[str, Any]:
    issues: list[str] = []
    checks: dict[str, Any] = {}
    if not isinstance(manifest, dict) or manifest.get("record_type") != "IAAS_BRIDGE_R8_1_EXECUTION_INPUT_MANIFEST":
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

    dep = manifest.get("r8_1_execution_dependency_set", {})
    entries = dep.get("entries", [])
    missing, mismatched = [], []
    for e in entries:
        p = Path(e.get("path", ""))
        if not p.is_file():
            missing.append(e.get("name")); continue
        if p.stat().st_size != e.get("bytes") or sha256_file(p) != e.get("sha256"):
            mismatched.append(e.get("name"))
    closure_live = compute_import_closure()["closure_files"]
    explicit_live = [n for n, _ in R8_1_EXPLICIT_NON_AST_MODULES]
    entry_names = [e.get("name") for e in entries]
    checks["r8_1_dependency_all_exist_and_match"] = (not missing and not mismatched)
    checks["pipeline_import_closure_matches_disk"] = sorted(dep.get("ast_import_closure_9", [])) == closure_live
    checks["ast_closure_is_9"] = len(closure_live) == 9 and len(dep.get("ast_import_closure_9", [])) == 9
    checks["managed_set_equals_ast_closure_plus_explicit"] = (
        sorted(entry_names) == sorted(set(closure_live) | set(explicit_live))
        and dep.get("managed_set_equals_ast_closure_plus_explicit") is True)
    checks["ast_and_explicit_disjoint"] = not (set(closure_live) & set(explicit_live))
    checks["explicit_non_ast_mapping_exact"] = (
        [m.get("name") for m in dep.get("explicit_non_ast_members", [])] == explicit_live
        and all(m.get("in_ast_closure") is False for m in dep.get("explicit_non_ast_members", [])))
    checks["r8_1_dependency_entries_count_matches"] = (
        len(entries) == len(R8_1_NEW_MODULES) - len({"bridge_dependency_manifest.py"})
        or len(entries) == len(closure_live) + len(explicit_live))
    if not checks["r8_1_dependency_all_exist_and_match"]:
        issues.append(f"R8_1_DEPENDENCY_MISMATCH:missing={missing}:mismatched={mismatched}")
    if not checks["pipeline_import_closure_matches_disk"]:
        issues.append("PIPELINE_IMPORT_CLOSURE_MISMATCH")
    if not checks["managed_set_equals_ast_closure_plus_explicit"]:
        issues.append("MANAGED_SET_MAPPING_MISMATCH")

    r3rel = manifest.get("r3_dependency_relationship", {})
    checks["r8_12_vs_r8_1_12_relationship_documented"] = (
        r3rel.get("r2_ast_import_closure_count") == 9 and r3rel.get("r2_managed_total") == 11
        and r3rel.get("r3_ast_import_closure_count") == 9 and r3rel.get("r3_managed_total") == 12
        and r3rel.get("r4_ast_import_closure_count") == 9 and r3rel.get("r4_managed_total") == 12
        and r3rel.get("r5_ast_import_closure_count") == 9 and r3rel.get("r5_managed_total") == 12
        and r3rel.get("r6_ast_import_closure_count") == 9 and r3rel.get("r6_managed_total") == 12
        and r3rel.get("r7_ast_import_closure_count") == 9 and r3rel.get("r7_managed_total") == 12
        and r3rel.get("r8_ast_import_closure_count") == 9 and r3rel.get("r8_managed_total") == 12
        and r3rel.get("r8_managed_explicit_non_ast") == explicit_live
        and r3rel.get("r8_1_ast_import_closure_count") == 9
        and r3rel.get("r8_1_managed_total") == len(entries) == 12
        and r3rel.get("r8_1_managed_explicit_non_ast") == explicit_live)
    if not checks["r8_12_vs_r8_1_12_relationship_documented"]:
        issues.append("R8_R8_1_DEPENDENCY_RELATIONSHIP_MISMATCH")

    cbs = manifest.get("cb_final_pin_sets", {})
    tb = cbs.get("CB_FINAL_TRUST_BASELINE_5", {})
    rt = cbs.get("CB_FINAL_RUNTIME_MEASURE_5", {})
    un = cbs.get("CB_FINAL_UNION_REFERENCE_6", {})
    tb_names = tb.get("names", [])
    rt_names = rt.get("names", [])
    un_names = un.get("names", [])
    checks["cb_final_trust_baseline_5_definition"] = sorted(tb_names) == sorted(CB_FINAL_TRUST_BASELINE_5) and len(tb_names) == 5
    checks["cb_final_runtime_measure_5_definition"] = sorted(rt_names) == sorted(CB_FINAL_RUNTIME_MEASURE_5) and len(rt_names) == 5
    checks["cb_final_sets_common_4_only_1_each"] = (
        sorted(set(tb_names) & set(rt_names)) == sorted(CB_FINAL_COMMON_4) and len(CB_FINAL_COMMON_4) == 4
        and sorted(set(tb_names) - set(rt_names)) == sorted(CB_FINAL_ONLY_TRUST_1) and len(CB_FINAL_ONLY_TRUST_1) == 1
        and sorted(set(rt_names) - set(tb_names)) == sorted(CB_FINAL_ONLY_RUNTIME_1) and len(CB_FINAL_ONLY_RUNTIME_1) == 1
        and un.get("common_4") == list(CB_FINAL_COMMON_4)
        and un.get("only_trust_baseline_1") == list(CB_FINAL_ONLY_TRUST_1)
        and un.get("only_runtime_measure_1") == list(CB_FINAL_ONLY_RUNTIME_1))
    checks["cb_final_union_reference_6"] = (
        sorted(un_names) == sorted(CB_FINAL_UNION_6) and len(un_names) == 6
        and un.get("new_frozen_scope_approved") is False)
    # disk pins match entries
    pin_bad = []
    for group in (tb.get("entries", []), rt.get("entries", []), un.get("entries", [])):
        for e in group:
            p = Path(e.get("path", ""))
            if not p.is_file() or sha256_file(p) != e.get("sha256") or p.stat().st_size != e.get("bytes"):
                pin_bad.append(e.get("name"))
    checks["cb_final_entries_match_disk"] = not pin_bad
    if pin_bad:
        issues.append(f"CB_FINAL_PIN_MISMATCH:{pin_bad}")
    if not (checks["cb_final_trust_baseline_5_definition"] and checks["cb_final_runtime_measure_5_definition"]
            and checks["cb_final_sets_common_4_only_1_each"] and checks["cb_final_union_reference_6"]):
        issues.append("CB_FINAL_PIN_SET_DEFINITION_MISMATCH")

    new_mods = set(dep.get("r1_r2_new_modules_not_in_legacy_50", []))
    checks["new_r1_r2_r3_modules_identified"] = (
        set(R8_1_NEW_MODULES) - {"bridge_dependency_manifest.py"}) <= new_mods
    checks["legacy_50_omits_new_modules"] = bool(dep.get("modules_not_in_legacy_50"))
    if not checks["new_r1_r2_r3_modules_identified"]:
        issues.append("NEW_MODULES_NOT_IDENTIFIED")
    checks["dependency_not_equal_to_legacy_50"] = legacy_ref.get("covers_r8_1_execution_dependency_set") is False
    if not checks["dependency_not_equal_to_legacy_50"]:
        issues.append("LEGACY_50_NOT_DISTINGUISHED")

    targets = manifest.get("in_place_measurement_targets", {})
    checks["in_place_measurement_targets_identified"] = (
        targets.get("verification_set_64", {}).get("entries") == 64
        and targets.get("pre_a_remeasure_387", {}).get("entries") == 387
        and targets.get("pre_a_remeasure_387", {}).get("bytes") == 21272165
        and targets.get("cb_final_trust_baseline_5", {}).get("entries") == 5
        and targets.get("cb_final_runtime_measure_5", {}).get("entries") == 5)
    if not checks["in_place_measurement_targets_identified"]:
        issues.append("IN_PLACE_MEASUREMENT_TARGETS_INCOMPLETE")

    tc = manifest.get("transplant_classification", {})
    need_classes = ("COPY_TO_ISOLATED_EXECUTION_ENV", "FROZEN_MEASURE_IN_PLACE",
                    "FROZEN_TRUST_BASELINE_IN_PLACE",
                    "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER", "PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A",
                    "PRESERVE_IN_PLACE_READ_ONLY_REFERENCE", "CREATE_AT_REAL_EXECUTION_PENDING_HK",
                    "TOOL_NOT_EXECUTION_INPUT")
    checks["transplant_classes_present"] = all(k in tc for k in need_classes)
    if not checks["transplant_classes_present"]:
        issues.append("TRANSPLANT_CLASSIFICATION_INCOMPLETE")
    return {"ok": not issues, "issues": issues, "checks": checks}


def load_dependency_manifest(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else (R8_1_DIR / "execution-input-manifest.json")
    return json.loads(p.read_text(encoding="utf-8"))
